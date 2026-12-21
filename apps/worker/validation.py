import json
import shutil
import sys
import time

from apps.api.catalog import checkout
from apps.api.executions import ROOT
from apps.api.storage import connect

from .queue import State, claim, dispatch, move
from .queue import lost as mark_lost


def main():
    with connect() as db:
        db.autocommit = True
        if not db.execute("select pg_try_advisory_lock(15317) as acquired").fetchone()[
            "acquired"
        ]:
            return
        db.execute(
            "update validation set status='error',finished=now() where status='running'"
        )
        with db.transaction():
            for lost in db.execute(
                "select execution_id from execution where state='Laufend' and channel='probe' for update"
            ):
                mark_lost(db, lost["execution_id"], "Runner-Verbindung verloren")
                move(
                    db,
                    lost["execution_id"],
                    State.ABORTED,
                    "Runner-Verbindung verloren",
                )
        while True:
            with db.transaction():
                first = db.execute("""select execution_id from execution where state='Wartend' and channel='probe'
                    and earliest<=clock_timestamp() and not exists(select 1 from validation where status='queued' and requested<execution.ready)
                    limit 1""").fetchone()
                probe = claim(db, "probe") if first else None
            if probe:
                if not dispatch(db, probe):
                    return
                continue
            row = db.execute(
                "update validation set status='running' where validation_id=(select validation_id from validation where status='queued' order by requested limit 1 for update skip locked) returning *"
            ).fetchone()
            if not row:
                time.sleep(0.3)
                continue
            key = str(row["validation_id"])
            folder = ROOT / key
            status = "error"
            try:
                with checkout(row["revision"]) as source:
                    folder.mkdir(mode=0o700)
                    if row["policy"] == "correction-v1":
                        (folder / "suites").mkdir()
                        for file in ("demo.robot", "handoff.py"):
                            shutil.copyfile(
                                source / "managed" / file, folder / "suites" / file
                            )
                        (folder / "correction").touch()
                    if row["policy"] == "guided-v1":
                        shutil.copytree(
                            source / "guide", folder / "suites", symlinks=True
                        )
                        (folder / "guided").touch()
                    for directory in (
                        ()
                        if row["policy"] in ("guided-v1", "correction-v1")
                        else ("suites", "resources", "catalog")
                    ):
                        shutil.copytree(
                            source / directory, folder / directory, symlinks=True
                        )
                print(
                    json.dumps(
                        {
                            "validation": key,
                            "profile": "validation",
                            "image": sys.argv[1],
                        }
                    ),
                    flush=True,
                )
                response = sys.stdin.readline().strip()
                if not response:
                    return
                if response in {"passed", "policy", "lint", "dryrun"}:
                    status = response
            except Exception:  # noqa: BLE001 - Auftrag als Fehler abschließen
                status = "error"
            finally:
                db.execute(
                    "update validation set status=%s,finished=now() where validation_id=%s",
                    (status, key),
                )
                shutil.rmtree(folder, ignore_errors=True)


if __name__ == "__main__":
    main()
