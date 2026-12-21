"""Fristen über denselben Pfad im täglichen Dienst und vor Freigabe einer Rücksicherung."""

import shutil
import sys
import time
from pathlib import Path
from uuid import UUID

from apps.api.storage import connect


def erase(root, key):
    path = root / str(UUID(str(key)))
    if path.is_symlink():
        path.unlink()
    elif path.is_dir():
        shutil.rmtree(path)
    elif path.exists():
        raise OSError("Unerwarteter Belegpfad")


def sweep(db, root, now=None, force=False):
    db.execute("select pg_advisory_xact_lock(15329)")
    if now is None:
        now = db.execute("select clock_timestamp() as value").fetchone()["value"]
    if (
        not force
        and db.execute(
            "select 1 from sweep_log where finished>(%s::timestamptz-interval '1 day')",
            (now,),
        ).fetchone()
    ):
        return None
    db.execute(
        "update finding set details=null where details is not null and report_until<=%s",
        (now,),
    )
    db.execute(
        """delete from followup where cause_id in (select f.cause_id from finding f join expiry x using(execution_id)
        where least(f.report_until,x.detail_at,x.overview_at,x.cause_at)<=%s)""",
        (now,),
    )
    db.execute("delete from service_event where recorded+keep_for('audit')<=%s", (now,))
    total = 0
    for row in db.execute(
        """select * from expiry where raw_at<=%s or detail_at<=%s or overview_at<=%s or cause_at<=%s
      order by execution_id for update""",
        (now, now, now, now),
    ):
        key = row["execution_id"]
        if min(row["cause_at"], row["overview_at"]) <= now:
            db.execute("delete from finding where execution_id=%s", (key,))
        elif row["detail_at"] <= now:
            db.execute("update finding set details=null where execution_id=%s", (key,))
        if row["raw_at"] <= now or row["overview_at"] <= now or row["detail_at"] <= now:
            # Auch bei bereits gesetzter Sperre erneut prüfen, falls Dateien aus einem Backup zurückkamen.
            erase(root, key)
            db.execute("delete from evidence_copy where execution_id=%s", (key,))
            db.execute(
                "update expiry set raw_removed=true where execution_id=%s", (key,)
            )
            total += int(not row["raw_removed"])
        if row["detail_at"] <= now or row["overview_at"] <= now:
            db.execute(
                "delete from binding where execution_id=%s or source_id=%s", (key, key)
            )
            for table in ("outcome", "intervention", "published", "probe"):
                db.execute("delete from " + table + " where execution_id=%s", (key,))
            db.execute(
                "delete from event where execution_id=%s and kind!='state'", (key,)
            )
            db.execute(
                """update execution set plan=plan-'inputs',selection=null,session_id=null
               where execution_id=%s""",
                (key,),
            )
            db.execute(
                "update expiry set details_removed=true where execution_id=%s", (key,)
            )
        if row["cause_at"] <= now or row["overview_at"] <= now:
            db.execute(
                "update execution set reason=null,error_class=null where execution_id=%s",
                (key,),
            )
            db.execute(
                "update expiry set cause_removed=true where execution_id=%s", (key,)
            )
        if row["overview_at"] <= now:
            db.execute(
                "update expiry set overview_removed=true where execution_id=%s", (key,)
            )
            db.execute("delete from event where execution_id=%s", (key,))
            db.execute(
                "update execution set plan='{}',apps='{}',requested_revision=null where execution_id=%s",
                (key,),
            )
    db.execute("""delete from scope_run s where not exists(select 1 from execution e left join expiry x using(execution_id)
          where e.run_id=s.run_id and x.details_removed is not true)""")
    db.execute("""delete from run_verdict r where not exists(select 1 from execution e left join expiry x using(execution_id)
          where e.run_id=r.run_id and x.overview_removed is not true)""")
    db.execute("delete from transfer where at+keep_for('transfer')<=%s", (now,))
    db.execute(
        "delete from receipt_history where verified+keep_for('receipts')<=%s", (now,)
    )
    db.execute("delete from ai_job where created+keep_for('usage')<=%s", (now,))
    db.execute(
        "delete from recording where created+keep_for('details')<=%s or (not saved and created+interval '20 minutes'<=%s)",
        (now, now),
    )
    db.execute("delete from portal_session where expires<=%s", (now,))
    db.execute(
        """delete from audit where at+keep_for(case when action='Gespeicherten Bericht angefordert'
           then 'usage' else 'audit' end)<=%s""",
        (now,),
    )
    for intent in db.execute(
        """select business_key from operation_intent i where resolved+keep_for('operations')<=%s
           and not exists(select from operation_journal j left join produced_record r using(execution_id)
             where j.business_key=i.business_key and (j.effect in ('planned','unknown') or r.id is not null and r.cleared_at is null))
           for update""",
        (now,),
    ):
        ref = intent["business_key"]
        db.execute(
            "delete from produced_record where execution_id in (select execution_id from operation_journal where business_key=%s)",
            (ref,),
        )
        db.execute("delete from operation_journal where business_key=%s", (ref,))
        db.execute("delete from operation_intent where business_key=%s", (ref,))
    db.execute(
        """insert into sweep_log(finished,removed) values(%s,%s) on conflict(singleton) do update
        set finished=excluded.finished,removed=excluded.removed""",
        (now, total),
    )
    return total


def main():
    once = "--restore" in sys.argv
    while True:
        with connect() as db:
            count = sweep(db, Path("/jobs"), force=once)
        if count is not None:
            print("Bereinigte Belegsätze", count, flush=True)
        if once:
            return
        time.sleep(300)


if __name__ == "__main__":
    main()
