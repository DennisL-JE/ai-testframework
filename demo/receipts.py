"""Prüfquelle nur für lokale Simulation. Eine Datei je isolierter Umgebung."""

import os
import sqlite3
import time
from contextlib import closing
from pathlib import Path
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

router = APIRouter(prefix="/simulation")
KEY = r"^REF-[A-F0-9]{32}$"


class Booking(BaseModel):
    business_key: str = Field(pattern=KEY)
    execution: UUID
    scenario: Literal[
        "normal", "lost", "uncertain", "not-sent", "delayed", "rejected", "fail-after"
    ]


def path(site):
    if site not in ("QS-A", "QS-B"):
        raise ValueError("Unbekannte Simulation")
    return Path(os.environ.get("SIM_STORE", "/sim-store")) / (site + ".sqlite")


def database():
    db = sqlite3.connect(path(os.environ["SITE"]))
    db.execute("""create table if not exists booking(
        reference text primary key, creator text, effect text not null, attempts integer not null,
        available real not null, created real not null)""")
    db.execute("""create table if not exists object_record(
        application text not null, identifier text not null, creator text not null, created real not null,
        primary key(application,identifier))""")
    # Bei der Übernahme eines T14-Bestands nur tatsächlich bestätigte Anlagen übernehmen.
    for app, prefix in (("SAP", "AU-"), ("Salesforce", "SF-")):
        db.execute(
            """insert or ignore into object_record
                    select ?,? || substr(reference,5),creator,created from booking where effect='confirmed'""",
            (app, prefix),
        )
    db.commit()
    return db


def generated(site):
    if not path(site).is_file():
        return []
    with closing(sqlite3.connect(path(site).as_uri() + "?mode=ro", uri=True)) as db:
        return db.execute(
            "select application,identifier,creator,created from object_record"
        ).fetchall()


def lookup(db, key):
    row = db.execute(
        "select creator,effect,attempts,available,created from booking where reference=?",
        (key,),
    ).fetchone()
    if not row:
        return {"effect": "unregistered", "attempts": 0, "confirmed": 0}
    creator, effect, attempts, available, created = row
    if available > time.time():
        effect = "unknown"
    return {
        "effect": effect,
        "attempts": attempts,
        "confirmed": int(effect == "confirmed"),
        "creator": creator,
        "created": created,
    }


def snapshot(site, key):
    # Auswertung nur mit Leserecht. Der Runner prüft vor dem Schreiben per REST.
    with closing(sqlite3.connect(path(site).as_uri() + "?mode=ro", uri=True)) as db:
        return lookup(db, key)


@router.get("/receipts/{reference}")
def receipt(reference: str):
    with closing(database()) as db:
        return lookup(db, reference)


@router.post("/orders", status_code=201)
def post(order: Booking):
    mode = order.scenario
    with closing(database()) as db, db:
        db.execute("begin immediate")
        prior = lookup(db, order.business_key)
        if prior["effect"] not in ("unregistered", "absent"):
            db.execute(
                "update booking set attempts=attempts+1 where reference=?",
                (order.business_key,),
            )
            db.commit()
            raise HTTPException(409, "Geschäftsschlüssel bereits verwendet")
        effect = {"uncertain": "unknown", "rejected": "rejected"}.get(mode, "confirmed")
        if mode == "not-sent" and prior["attempts"] == 0:
            effect = "absent"
        now = time.time()
        db.execute(
            "insert or replace into booking values (?,?,?,?,?,?)",
            (
                order.business_key,
                str(order.execution),
                effect,
                prior["attempts"] + 1,
                now + 30 if mode == "delayed" else now,
                now,
            ),
        )
        if effect == "confirmed":
            for app, prefix in (("SAP", "AU-"), ("Salesforce", "SF-")):
                db.execute(
                    "insert into object_record values(?,?,?,?)",
                    (app, prefix + order.business_key[4:], str(order.execution), now),
                )
    if effect == "rejected":
        raise HTTPException(422, "Fachlich abgelehnt")
    if effect == "absent":
        raise HTTPException(503, "Nachweislich nicht ausgeführt")
    if mode == "delayed":
        # Die Transaktion ist abgeschlossen. Auch bei einem Abbruch des Aufrufers bleibt die Anlage erhalten.
        time.sleep(3)
    if mode in ("lost", "uncertain", "delayed"):
        raise HTTPException(504, "Antwort im Simulator verloren")
    return {"reference": order.business_key, "state": "confirmed"}
