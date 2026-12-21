"""Sequenzielle Disposition, Fristen und Prozessgrenzen."""

import time
from datetime import timedelta
from uuid import uuid4

from playwright.sync_api import expect
from psycopg.types.json import Jsonb
from test_T02 import client, login
from test_T04 import enter, live, start, wait
from test_T09 import order, page_login, stored
from test_T10 import launch

from apps.api.storage import connect
from apps.worker.queue import ROOT, receive
from apps.worker.scopes import advance, expire


def limits(c, window=1800, duration=7200, login_seconds=900):
    profile = c.get("profiles/web").raise_for_status().json()
    return (
        c.put(
            "profiles/web",
            json={
                **profile,
                "window_seconds": window,
                "duration_seconds": duration,
                "login_seconds": login_seconds,
            },
        )
        .raise_for_status()
        .json()
    )


def test_EXEC_016_A03_EXEC_016_A04_EXEC_023_A01_EXEC_033_A02_EXEC_033_A03():
    from leitstand_rf.state import State

    from apps.api.executions import move
    from apps.api.scopes import load

    g = next(g for g in load()["graphs"] if g.key == "auftrag")
    for started in [True, False]:
        with connect() as db, db.transaction(force_rollback=True):
            run = uuid4()
            db.execute(
                "insert into scope_run values(%s,'admin',%s,%s,%s,%s)",
                (
                    run,
                    uuid4(),
                    load()["revision"],
                    Jsonb(g.model_dump(mode="json")),
                    Jsonb({}),
                ),
            )
            keys = {node.suite: uuid4() for node in g.nodes}
            for suite, key in keys.items():
                db.execute(
                    """insert into execution(execution_id,run_id,suite_id,variant_id,actor,scenario,request_id,plan,state)
                values (%s,%s,%s,'V1','admin','normal',%s,%s,'Geplant')""",
                    (
                        key,
                        run,
                        suite,
                        uuid4(),
                        Jsonb(
                            {
                                "inputs": {
                                    "mapping": {"number": "4711", "customer": "K-4711"}
                                }
                            }
                        ),
                    ),
                )

            def rows(run=run):
                return {
                    r["suite_id"]: r
                    for r in db.execute(
                        "select * from execution where run_id=%s", (run,)
                    )
                }

            a, b, d = keys["order-read"], keys["order-demo"], keys["stock"]
            advance(db)
            first = rows()
            deadline = first["order-read"]["deadline"]
            assert first["order-demo"]["ready"] is None
            assert deadline - first["order-read"]["ready"] == timedelta(minutes=30)
            expire(db, deadline - timedelta(microseconds=1))
            assert rows()["order-read"]["state"] == "Wartend"
            if started:
                move(db, d, State.RUNNING)
            expire(db, deadline)
            expire(db, deadline)
            current = rows()
            assert current["order-read"]["state"] == "Verpasst"
            assert current["order-demo"]["state"] == (
                "Blockiert" if started else "Verpasst"
            )
            assert current["stock"]["state"] == ("Laufend" if started else "Verpasst")
            if started:
                assert current["order-demo"]["blocked_by"] == a
            for key in (a, b):
                assert not (ROOT / str(key)).exists()
                assert not db.execute(
                    "select * from outcome where execution_id=%s", (key,)
                ).fetchone()
                assert not db.execute(
                    "select 1 from execution where execution_id=%s and (rf_calls>0 or session_id is not null)",
                    (key,),
                ).fetchone()


def test_EXEC_032_A01_EXEC_032_A04_EXEC_032_A05_EXEC_032_A08_EXEC_032_A11_EXEC_032_A12():
    with client() as c, client() as other:
        login(c, "admin")
        login(other, "sap")
        assert (
            other.put("profiles/web", json=c.get("profiles/web").json()).status_code
            == 403
        )
        try:
            old = limits(c, 4, 14, 20)
            url = start(c, "mfa")
            r = wait(c, url, "login")
            conn = str(uuid4())
            assert live(c, r, "login", conn).is_success
            assert live(other, r, "frame", conn).status_code == 403
            assert live(c, r, "login", str(uuid4())).status_code == 409
            assert live(c, r, "release", conn).is_success
            conn = str(uuid4())
            assert live(c, r, "login", conn).is_success
            limits(c, 4, 14, 3)
            assert c.put("profiles/web", json=old).status_code == 409
            time.sleep(15)
            now = c.get(url).json()
            assert (
                now["login_deadline"] == r["login_deadline"]
                and now["session_id"] == r["session_id"]
            )
            assert now["phase"] == "login" and not [
                e for e in now["events"] if e["kind"] == "step"
            ]
            assert enter(c, r, conn, action="click", x=200, y=290).is_success
            end = wait(c, url)
            assert (
                end["state"] == "Abgeschlossen"
                and end["result"]["tests"][0]["status"] == "PASS"
            )
            body = {"request_id": str(uuid4())}
            ticket = c.post(url + "/restart", json=body).raise_for_status().json()
            assert c.post(url + "/restart", json=body).json() == ticket
            path = "runs/" + ticket["entries"][0]["execution_id"]
            fresh = wait(c, path, "login")
            assert (
                fresh["session_id"] != r["session_id"]
                and fresh["run_id"] != r["run_id"]
            )
            assert live(c, r, "frame", conn).status_code == 403
            assert (
                live(
                    c, {**fresh, "session_id": r["session_id"]}, "frame", conn
                ).status_code
                == 403
            )
            expired = wait(c, path)
            assert (
                expired["reason"] == "Anmeldefrist abgelaufen"
                and expired["state"] == "Abgebrochen"
            )
            assert not [e for e in expired["events"] if e["kind"] == "step"]
        finally:
            limits(c)


def test_EXEC_003_A01_EXEC_028_A01_EXEC_029_A01_EXEC_033_A01():
    with client() as c:
        login(c, "team")
        ids = launch(c, "missing")

        def finished(ids):
            source = wait(c, "runs/" + ids["order-read"])
            target = wait(c, "runs/" + ids["order-demo"])
            independent = wait(c, "runs/" + ids["stock"])
            assert independent["result"]["tests"][0]["status"] == "PASS"
            assert (
                target["blocked_by"] == source["execution_id"]
                and target["result"] is None
            )
            assert (
                source["ended"] <= independent["started"]
                or independent["ended"] <= source["started"]
            )
            assert source["run_id"] == independent["run_id"] == target["run_id"]
            return source

        first = finished(ids)
        tests = first["result"]["tests"]
        assert [t["status"] for t in tests] == ["FAIL"] * 3
        assert ["robot:exit" in t["tags"] for t in tests] == [False, True, True]
        again = launch(c, "customer-missing")
        source = finished(again)
        assert [t["status"] for t in source["result"]["tests"]] == [
            "PASS",
            "FAIL",
            "FAIL",
        ]
        path = "runs/" + again["order-demo"] + "/restart"
        body = {"request_id": str(uuid4())}
        ticket = c.post(path, json=body).raise_for_status().json()
        assert c.post(path, json=body).json() == ticket
        fresh = {e["suite_id"]: e["execution_id"] for e in ticket["entries"]}
        assert set(fresh) == set(again) and not set(fresh.values()) & set(
            again.values()
        )
        result = finished(fresh)
        assert result["run_id"] != source["run_id"]
        assert result["result"]["tests"][0]["status"] == "PASS"
        assert result["result"]["manifest"]["execution_id"] == fresh["order-read"]
        xml = (
            c.get("runs/" + fresh["order-read"] + "/files/output.xml")
            .raise_for_status()
            .text
        )
        assert 'type="SETUP"' in xml and "Sitzung verbinden" in xml
        with connect() as db:
            receive(db, stored(fresh["order-read"]), ROOT / fresh["order-read"])
            assert (
                db.execute(
                    "select count(*) n from outcome where execution_id=%s",
                    (fresh["order-read"],),
                ).fetchone()["n"]
                == 1
            )


def test_EXEC_025_A01_EXEC_025_A02_EXEC_016_A04():
    with client() as c:
        login(c, "admin")
        try:
            limits(c, 90, 2)
            ids = launch(c, "missing")
            limits(c)
            a = wait(c, "runs/" + ids["order-read"])
            assert a["state"] == "Abgebrochen" and a["reason"] == "Laufdauergrenze"
            assert (
                a["error_class"] == "Zeitgrenze erreicht" and a["duration_seconds"] == 2
            )
            b = wait(c, "runs/" + ids["order-demo"])
            assert (
                b["state"] == "Blockiert" and not b["rf_calls"] and b["result"] is None
            )
            d = wait(c, "runs/" + ids["stock"])
            assert d["result"]["tests"][0]["status"] == "PASS"
            assert d["run_state"] == "Abgebrochen"
        finally:
            limits(c)


def test_REPORT_011_A02_EXEC_033_A03():
    with client() as c:
        login(c, "admin")
        from apps.api.releases import record, resolve

        revision = c.get("catalog").json()["commit"]
        with connect() as db:
            record(
                db,
                "sales-orders",
                revision,
                "admin",
                "activate",
                resolve(revision, "sales-orders"),
                "admin",
            )
        cfg = c.get("scopes").json()
        payload = {
            "key": "kette",
            "title": "Abbruchkette",
            "parent": cfg["revision"],
            "nodes": [
                {"suite": "order-read"},
                {"suite": "order-demo", "predecessors": ["order-read"]},
                {"suite": "sales-orders", "predecessors": ["order-demo"]},
                {"suite": "stock"},
            ],
        }
        revision = c.put("scopes", json=payload).raise_for_status().json()["revision"]
        data = order(c.get("parameters").json())
        ticket = (
            c.post("scopes/kette/start", json={**data, "revision": revision})
            .raise_for_status()
            .json()
        )
        ids = {e["suite_id"]: e["execution_id"] for e in ticket["entries"]}
        url = "runs/" + ids["order-read"]
        wait(c, url, "view")
        c.post(url + "/stop").raise_for_status()
        assert wait(c, url)["state"] == "Abgebrochen"
        for suite in ("order-demo", "sales-orders"):
            key = ids[suite]
            end = wait(c, "runs/" + key)
            assert (
                end["state"] == "Blockiert" and end["blocked_by"] == ids["order-read"]
            )
            assert (
                not end["rf_calls"]
                and end["result"] is None
                and not (ROOT / key).exists()
            )
        assert wait(c, "runs/" + ids["stock"])["result"]["tests"][0]["status"] == "PASS"


def test_EXEC_025_A01_native_timeout_and_stop(tmp_path):
    import asyncio

    from leitstand_rf.plan import Limits
    from robot.api import ExecutionResult

    from apps.runner.process import execute

    suite = tmp_path / "block.robot"
    suite.write_text("""*** Test Cases ***
Grenze
    Hängender Schritt

*** Keywords ***
Hängender Schritt
    [Timeout]    150 milliseconds
    Sleep    3 seconds
""")
    asyncio.run(execute(tmp_path, suite, [], Limits()))
    test = ExecutionResult(tmp_path / "output.xml").suite.tests[0]
    assert test.status == "FAIL" and "timeout" in test.message.lower()
    suite.write_text("""*** Settings ***
Suite Teardown    Log    Ende

*** Test Cases ***
Grenze
    Sleep    45 seconds
""")
    asyncio.run(execute(tmp_path, suite, [], Limits(duration_seconds=2)))
    result = ExecutionResult(tmp_path / "output.xml")
    assert (tmp_path / "limit").exists() and result.suite.teardown.status == "PASS"


def test_EXEC_032_A12_EXEC_032_A01_EXEC_032_A05_EXEC_032_A08_browser(page):
    page_login(page, "admin")
    page.get_by_text("Zeitgrenzen verwalten").click()
    page.get_by_label("Startfenster").fill("1800")
    page.get_by_text("Zeitgrenzen speichern").click()
    expect(page.get_by_text("Profil für neue Starts gespeichert")).to_be_visible()
    with client() as c, client() as viewer:
        login(c, "admin")
        login(viewer, "sap")
        url = start(c, "normal")
        run = wait(c, url, "view")
        conn = str(uuid4())
        assert live(c, run, "take", conn).is_success
        assert live(viewer, run, "take", conn).status_code == 403
        assert live(c, run, "take", str(uuid4())).status_code == 409
        assert enter(c, run, conn, action="click", x=480, y=257).is_success
        assert enter(c, run, conn, action="type", text="A").is_success
        assert enter(c, run, conn, action="click", x=120, y=405).is_success
        time.sleep(0.35)
        assert live(c, run, "frame", conn).headers["X-Tabs"] == "2"
        assert live(c, run, "release", conn).is_success
        assert enter(c, run, conn, action="scroll", delta=50).status_code == 403
        end = wait(c, url)
        assert end["manual"] and end["state"] == "Abgeschlossen"
        page.goto("http://api:8000/#" + end["execution_id"])
        page.reload()
        page.get_by_text("Suite neu starten", exact=True).click()
        expect(page.get_by_text("Browser live öffnen")).to_be_visible(timeout=15000)
        second = page.url.split("#")[-1]
        assert second != end["execution_id"]
        page.get_by_text("Abbrechen", exact=True).click()
        assert wait(c, "runs/" + second)["state"] == "Abgebrochen"
        assert live(c, run, "take", conn).status_code == 403


def test_EXEC_016_A04_EXEC_023_A01_EXEC_033_A02_live_queue():
    with client() as c, client() as other:
        login(c, "admin")
        login(other, "sap")
        try:
            limits(c, 4, 90, 20)
            ids = launch(c, "mfa")
            a = wait(c, "runs/" + ids["order-read"], "login")
            conn = str(uuid4())
            assert live(c, a, "login", conn).is_success
            second = order(c.get("parameters").json(), "B")
            path = (
                "runs/"
                + c.post("runs", json=second).raise_for_status().json()["execution_id"]
            )
            assert other.post(path + "/stop-all").status_code == 403
            extra = wait(c, path)
            assert (
                extra["state"] == "Verpasst"
                and not extra["result"]
                and not extra["rf_calls"]
            )
            assert c.get("runs/" + ids["order-demo"]).json()["ready"] is None
            assert enter(c, a, conn, action="click", x=200, y=290).is_success
            b = wait(c, "runs/" + ids["order-demo"], seconds=70)
            assert (
                b["state"] == "Abgeschlossen"
                and b["result"]["tests"][0]["status"] == "PASS"
            )
            source = c.get("runs/" + a["execution_id"]).json()
            assert b["ready"] == source["ended"] and b["ready"] > a["accepted"]
            assert b["started"] >= source["ended"] and b["ready"] > a["deadline"]
        finally:
            limits(c)


def test_EXEC_016_A03_EXEC_033_A03_stop_all():
    with client() as c:
        login(c, "admin")
        active = start(c, "mfa")
        wait(c, active, "login")
        try:
            limits(c, 2)
            ids = launch(c)
            for key in ids.values():
                r = wait(c, "runs/" + key)
                assert r["state"] == "Verpasst" and r["run_state"] == "Verpasst"
                assert (
                    r["session_id"] is None
                    and not r["rf_calls"]
                    and r["result"] is None
                )
            limits(c)
            ids = launch(c)
            url = "runs/" + ids["order-read"] + "/stop-all"
            c.post(url).raise_for_status()
            c.post(url).raise_for_status()
            for key in ids.values():
                r = wait(c, "runs/" + key)
                assert r["state"] == "Abgebrochen" and r["run_state"] == "Abgebrochen"
                assert not r["rf_calls"] and r["result"] is None
        finally:
            limits(c)
            c.post(active + "/stop").raise_for_status()
            wait(c, active)


def test_EXEC_033_A02_EXEC_033_A01_EXEC_023_A01_double_delivery():
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier

    import pytest
    from leitstand_rf.plan import Entry, Plan

    with pytest.raises(ValueError, match="Mehrfachplanung"):
        Plan(
            commit="a" * 40, entries=(Entry(suite_id="stock"), Entry(suite_id="stock"))
        )
    gate = Barrier(2)
    with client() as c:
        login(c, "team")
        body = {**order(c.get("parameters").json()), "suite_id": "stock"}

        def post():
            with client() as sender:
                login(sender, "team")
                gate.wait(timeout=8)
                return sender.post("runs", json=body).raise_for_status().json()

        with ThreadPoolExecutor(2) as pool:
            responses = list(pool.map(lambda _: post(), range(2)))
        assert responses[0] == responses[1]
        key = responses[0]["execution_id"]
        other = {**order(c.get("parameters").json(), "B"), "suite_id": "stock"}
        assert (
            c.post("runs", json={**other, "request_id": body["request_id"]}).status_code
            == 409
        )
        second = c.post("runs", json=other).raise_for_status().json()
        left = wait(c, "runs/" + key)
        right = wait(c, "runs/" + second["execution_id"])
        assert left["rf_calls"] == right["rf_calls"] == 1
        assert left["ended"] <= right["started"]
        assert len(left["siblings"]) == len(right["siblings"]) == 1
        assert left["variant_id"] != right["variant_id"]
        assert c.post("runs", json=body).json() == responses[0]
        assert c.get("runs/" + key).json()["rf_calls"] == 1


def test_EXEC_025_A01_no_result(tmp_path):
    from leitstand_rf.state import State

    from apps.api.executions import move
    from apps.worker.queue import finish

    key = uuid4()
    with connect() as db, db.transaction(force_rollback=True):
        row = db.execute(
            """insert into execution(execution_id,run_id,suite_id,variant_id,actor,scenario,request_id,plan,state)
            values(%s,%s,'stock','V1','admin','normal',%s,'{}','Wartend') returning *""",
            (key, uuid4(), uuid4()),
        ).fetchone()
        move(db, key, State.RUNNING)
        finish(db, row, tmp_path, False)
        state = db.execute(
            "select state,reason from execution where execution_id=%s", (key,)
        ).fetchone()
        assert state == {"state": "Abgebrochen", "reason": "Runner ohne Ergebnis"}
        assert not db.execute(
            "select 1 from outcome where execution_id=%s", (key,)
        ).fetchone()


def test_EXEC_025_A02_incomplete_xml(tmp_path):
    from leitstand_rf.plan import Entry, Plan
    from leitstand_rf.state import State

    from apps.api.executions import move
    from apps.worker.queue import finish

    entry = Entry(suite_id="stock", variant_id="V1")
    key = entry.execution_id
    folder = tmp_path / str(key)
    folder.mkdir()
    plan = Plan(entries=(entry,), commit="a" * 40)
    (folder / "started").touch()
    (folder / "limit").touch()
    (folder / "output.xml").write_text("<robot>")
    with connect() as db, db.transaction(force_rollback=True):
        row = db.execute(
            """insert into execution(execution_id,run_id,suite_id,variant_id,actor,scenario,request_id,plan,state)
            values(%s,%s,'stock','V1','admin','normal',%s,%s,'Wartend') returning *""",
            (key, plan.run_id, uuid4(), Jsonb(plan.model_dump(mode="json"))),
        ).fetchone()
        move(db, key, State.RUNNING)
        finish(db, row, folder, True)
        state = db.execute(
            "select state,reason,error_class,rf_calls from execution where execution_id=%s",
            (key,),
        ).fetchone()
        assert state == {
            "state": "Abgebrochen",
            "reason": "Laufdauergrenze",
            "error_class": "Zeitgrenze erreicht",
            "rf_calls": 1,
        }
        assert not db.execute(
            "select 1 from outcome where execution_id=%s", (key,)
        ).fetchone()
        assert [
            r["detail"]
            for r in db.execute(
                "select detail from event where execution_id=%s and kind='technical' order by sequence",
                (key,),
            )
        ] == ["Laufdauergrenze", "Unvollständiges oder ungültiges RF-Ergebnis"]
