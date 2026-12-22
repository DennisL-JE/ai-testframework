"""Läuft ausschließlich im synthetischen Prüfprojekt der Rücksicherungsprobe."""

import json
import sys

from test_T02 import client, login
from test_T04 import start, wait
from test_T09 import stored
from test_T25 import ask, prepare

from apps.api.storage import connect
from apps.worker.queue import ROOT, receive


def count(db, relation):
    return db.execute(f"select count(*) as n from {relation}").fetchone()["n"]


def measure(restored):
    with connect() as db:
        assert count(db, "execution") == int(restored)
        if restored:
            assert not count(db, "active_suite where enabled")
            assert not count(db, "portal_session")
            assert not count(
                db,
                "(select distinct on(skill) skill,revision from ai_binding order by skill,version desc) latest where revision is not null",
            )
            assert (
                count(
                    db,
                    "ai_job j join ai_binding b on j.binding=b.version where b.revision=j.revision and j.skill='Bericht'",
                )
                >= 4
            )
            assert not count(db, "installation where send_images or jira_write")
            key = str(
                db.execute("select execution_id from execution").fetchone()[
                    "execution_id"
                ]
            )
            assert count(db, "outcome") == 1 and count(db, "transfer") == 1
            receive(db, stored(key), ROOT / key)
    with client() as c:
        login(c, "admin")
        prepare(c)
        if not restored:
            key = start(c, "missing").split("/")[-1]
        run = wait(c, "runs/" + key)
        assert run["result"]["tests"][0]["status"] == "FAIL"
        assert run["rf_calls"] == 1
        answers = []
        for role in ("admin", "sap"):
            with client() as actor:
                login(actor, role)
                first = (
                    ask(actor, "Fehler je Suite in den letzten 7 Tagen")
                    .raise_for_status()
                    .json()
                )
                follow = (
                    ask(actor, "Nur QS-A", first["dialog"]).raise_for_status().json()
                )
                direct = (
                    actor.post("reports/saved/uebersicht", json={}, timeout=30)
                    .raise_for_status()
                    .json()["data"]
                )
                assert len(direct["rows"]) == 1
                overview = dict(
                    zip(
                        [x["name"] for x in direct["cols"]],
                        direct["rows"][0],
                        strict=True,
                    )
                )
                assert overview["ursachen"] == 1
                assert first["rows"] == follow["rows"] and len(follow["rows"]) == 1
                assert (
                    follow["rows"][0]["count"] == 1
                    and follow["rows"][0]["suite"] == overview["suite"]
                )
                answers.append(
                    (
                        overview["lauf"],
                        overview["variante"],
                        first["rows"],
                        follow["rows"],
                    )
                )
        assert answers[0] == answers[1]
    with connect() as db:
        row = db.execute(
            "select execution_id,run_id,variant_id,session_id,rf_calls from execution"
        ).fetchone()
        assert (
            str(row["run_id"]) == answers[0][0]
            and str(row["variant_id"]) == answers[0][1]
        )
        assert (
            row["rf_calls"] == 1
            and count(db, "execution")
            == count(db, "outcome")
            == count(db, "receipt_history")
            == 1
        )
        assert count(db, "transfer") == 1 + int(restored)
        print(
            "PROBE="
            + json.dumps(
                dict(
                    row,
                    deliveries=count(db, "transfer"),
                    causes=answers[0][2][0]["count"],
                    users=2,
                ),
                default=str,
            )
        )


if __name__ == "__main__":
    assert sys.argv[1] in ("before", "after")
    measure(sys.argv[1] == "after")
