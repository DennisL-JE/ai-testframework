"""Verwaltete lokale Schreibabsichten. Nur die geprüfte Demonstrationssuite."""

import sqlite3
from uuid import uuid4

from fastapi import HTTPException

CREATE = "order-create"
MODES = ("normal", "lost", "delayed", "uncertain", "rejected", "not-sent", "fail-after")


def validate(data):
    if not data or data.get("operationKeyRef") != "Bestellreferenz":
        raise HTTPException(409, "Schlüsselquelle Bestellreferenz fehlt")
    if data.get("checkRef") != "AuftragNachReferenz":
        raise HTTPException(409, "Prüfquelle AuftragNachReferenz fehlt")
    if data.get("keyword") != "Auftrag anlegen" or data.get("id") != "S01":
        raise HTTPException(409, "Unbekannte Schreibaktion")


def register_guided(db, key, site):
    ref = "REF-" + uuid4().hex.upper()
    db.execute(
        "insert into operation_intent(business_key,target,action,check_ref) values(%s,%s,'Auftrag anlegen','AuftragNachReferenz')",
        (ref, site),
    )
    db.execute(
        "insert into operation_journal(execution_id,business_key,target,action,check_ref) select %s,business_key,target,action,check_ref from operation_intent where business_key=%s",
        (key, ref),
    )


def register(db, entry, site, manifest, parent=None):
    if entry.suite_id != CREATE:
        return
    validate(manifest.get("operation"))
    predecessor = None
    if parent:
        predecessor = db.execute(
            """select j.execution_id,j.business_key from operation_journal j
        join execution e using(execution_id) where e.run_id=%s and e.suite_id=%s and e.variant_id=%s and j.target=%s""",
            (parent, entry.suite_id, entry.variant_id, site),
        ).fetchone()
        if not predecessor:
            raise HTTPException(409, "Keine eindeutige frühere Schreibabsicht")
        key = predecessor["business_key"]
        db.execute(
            "update operation_intent set resolved=null where business_key=%s", (key,)
        )
    else:
        key = "REF-" + uuid4().hex.upper()
        db.execute(
            "insert into operation_intent(business_key,target,action,check_ref) values(%s,%s,'Auftrag anlegen','AuftragNachReferenz')",
            (key, site),
        )
    db.execute(
        """insert into operation_journal(execution_id,previous_id,business_key,target,action,check_ref)
        select %s,%s,business_key,target,action,check_ref from operation_intent where business_key=%s""",
        (entry.execution_id, predecessor["execution_id"] if predecessor else None, key),
    )


def journal(db, key):
    return db.execute(
        "select * from operation_journal where execution_id=%s", (key,)
    ).fetchone()


def collect(db):
    # Unabhängig von Runner und RF-Ergebnis, auch nach Verbindungsabbruch.
    from demo.receipts import generated

    for site in ("QS-A", "QS-B"):
        try:
            records = generated(site)
        except sqlite3.Error:
            continue
        for app, identifier, creator, created in records:
            db.execute(
                """insert into produced_record(execution_id,target,application,identifier,created)
            select execution_id,target,%s,%s,to_timestamp(%s) from operation_journal
            where execution_id=%s and target=%s and substr(business_key,5)=substr(%s,4)
            on conflict(target,application,identifier) do nothing""",
                (app, identifier, created, creator, site, identifier),
            )


def reconcile(db, key):
    from demo.receipts import snapshot

    operation = journal(db, key)
    if not operation:
        return
    collect(db)
    try:
        receipt = snapshot(operation["target"], operation["business_key"])
        if receipt["effect"] == "unregistered":
            receipt["effect"] = "unknown"
    except sqlite3.Error:
        receipt = {"effect": "unknown", "attempts": 0}
    db.execute(
        "update operation_journal set effect=%s,attempts=%s,checked=clock_timestamp() where execution_id=%s",
        (receipt["effect"], receipt["attempts"], key),
    )
    if receipt["effect"] in ("absent", "rejected"):
        db.execute(
            "update operation_intent set resolved=clock_timestamp() where business_key=%s",
            (operation["business_key"],),
        )
