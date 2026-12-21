import pytest
from test_T02 import client, login
from test_T04 import wait
from test_T09 import order

from apps.api.metabase_mcp import PATH, Credentials, Reader
from apps.api.metabase_mcp import client as tls
from apps.api.storage import connect
from tools.mb_authorize import authorize


def test_REPORT_005_A02(page, tmp_path):
    with client() as c:
        login(c, "admin")
        req = {**order(c.get("parameters").json()), "suite_id": "stock"}
        ticket = c.post("runs", json=req).raise_for_status().json()
        run = wait(c, "runs/" + ticket["execution_id"])
        assert run["state"] == "Abgeschlossen"
    with connect() as db:
        card = db.execute(
            "select question from board where name='uebersicht'"
        ).fetchone()["question"]
    with tls() as session:
        assert (
            session.post(
                PATH,
                json={"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}},
            ).status_code
            == 401
        )
    with client() as c:
        assert c.post("reports/saved/uebersicht", json={}).status_code == 401
        login(c, "team")
        assert (
            c.post("reports/saved/uebersicht", json={"sql": "SELECT 1"}).status_code
            == 422
        )
        assert c.post("reports/saved/unbekannt", json={}).status_code == 422
        answer = (
            c.post(
                "reports/saved/uebersicht", json={"state": "Abgeschlossen"}, timeout=30
            )
            .raise_for_status()
            .json()
        )
        assert ticket["execution_id"] in str(answer["data"]) and answer["filters"] == {
            "state": "Abgeschlossen"
        }
    credentials = Credentials(tmp_path)
    authorize(page, credentials)
    page.close()
    for _ in range(2):
        with tls() as session:
            reader = Reader(session, credentials, [card])
            assert "question_write" in reader.advertised
            for tool in ("question_write", "execute_sql", "execute_query"):
                with pytest.raises(PermissionError):
                    reader.invoke(tool, {"id": card})
            found = reader.invoke("search", {"term": "Laufübersicht"})
            assert found["data"] and found["data"][0]["id"] == card
            info = reader.invoke("get_content", {"id": card})
            assert "zustand" in str(info)
            result = reader.invoke(
                "run_saved_question", {"id": card, "state": "Abgeschlossen"}
            )
            assert ticket["execution_id"] in str(result)
            assert "Abgebrochen" not in str(result)
            other = reader.invoke(
                "run_saved_question", {"id": card, "state": "Verpasst"}
            )
            assert ticket["execution_id"] not in str(other)


def test_REPORT_014_A01_REPORT_014_A02(page):
    from test_T09 import page_login

    with connect() as db:

        def light(value, n=5, expired=False, minimum=0):
            return db.execute(
                "select traffic(%s,%s::numeric[],%s,20,50,%s) as color",
                (value, [100] * n, expired, minimum),
            ).fetchone()["color"]

        assert [light(v) for v in (120, 121, 150, 151)] == [
            "Grün",
            "Gelb",
            "Gelb",
            "Rot",
        ]
        assert light(151, minimum=52) == "Grün"
        assert light(151, 4) == "Grau"
        assert light(101, 4, True) == "Rot"
    with client() as c:
        login(c, "team")
        url = "reports/thresholds"
        assert c.get(url).status_code == 403
        assert c.put(url, json={"samples": 3}).status_code == 403
        login(c, "admin")
        original = c.get(url).raise_for_status().json()
        assert c.put(url, json={"yellow": 51, "red": 50}).status_code == 422
        page_login(page, "admin")
        page.get_by_text("Stabilität und Laufzeit bewerten").click()
        page.get_by_label("Stabilitätsfenster").select_option("3")
        page.get_by_text("Vergleichsgrenzen speichern").click()
        page.get_by_text("Vergleichsgrenzen gespeichert").wait_for()
        assert c.get(url).json()["samples"] == 3
        c.put(url, json=original).raise_for_status()


def test_REPORT_002_A02_REPORT_010_A02():
    from datetime import UTC, datetime, timedelta

    from leitstand_rf.intervals import elapsed, export

    early = datetime(2026, 10, 25, 0, 30, tzinfo=UTC)
    late = early + timedelta(hours=1)
    for expected, point in [("+02:00", early), ("+01:00", late)]:
        value = export(point, "Europe/Berlin")
        assert value.endswith(expected) and datetime.fromisoformat(value) == point
        assert "T02:30" in value

    def t(n):
        return early + timedelta(seconds=n)

    gross, waited, net = elapsed(
        t(0), t(20), [(t(3), t(10)), (t(5), t(13)), (t(20), t(25))]
    )
    assert (gross.total_seconds(), waited.total_seconds(), net.total_seconds()) == (
        20,
        10,
        10,
    )


def test_REPORT_002_A01_REPORT_003_A01_REPORT_004_A01_REPORT_004_A02_MANAGE_003_A02(
    page,
):
    from playwright.sync_api import expect
    from test_T08 import credentials
    from test_T09 import page_login

    with client() as c, connect() as db:
        login(c, "admin")
        boards = list(db.execute("select * from board order by name"))
        assert len(boards) == 4
        overview = next(row for row in boards if row["name"] == "uebersicht")
        req = {**order(c.get("parameters").json()), "suite_id": "stock"}
        key = c.post("runs", json=req).raise_for_status().json()["execution_id"]
        row = wait(c, "runs/" + key)
        assert row["state"] == "Abgeschlossen"
        exported = []
        for name in ("admin", "sap"):
            login(c, "admin")
            with credentials(c, name) as session:
                for board in boards:
                    details = (
                        session.get("dashboard/" + str(board["dashboard"]))
                        .raise_for_status()
                        .json()
                    )
                    assert details["dashcards"][0]["card_id"] == board["question"]
                    csv = (
                        session.post(f"card/{board['question']}/query/csv")
                        .raise_for_status()
                        .text
                    )
                    assert (
                        "password_hash" not in csv
                        and "geschäftsschlüssel" not in csv.lower()
                    )
                    if board["name"] == "uebersicht":
                        assert key in csv and "+00:00" in csv and "SAP demo-1" in csv
                        exported.append(csv)
                    if board["name"] == "laufzeiten":
                        assert "S01" in csv and "Bestand prüfen" in csv and key in csv
                page.context.clear_cookies()
                page.context.add_cookies(
                    [
                        {
                            "name": "metabase.SESSION",
                            "value": session.headers["X-Metabase-Session"],
                            "url": "http://reportproxy:3000",
                            "httpOnly": True,
                        }
                    ]
                )
                page.goto(
                    "http://reportproxy:3000/dashboard/" + str(overview["dashboard"])
                )
                expect(
                    page.get_by_text("Abgeschlossen", exact=True).first
                ).to_be_visible(timeout=30000)
                page.context.clear_cookies()
            page_login(page, name)
            expect(page.get_by_role("link", name="Laufübersicht")).to_be_visible()
            page.goto("http://api:8000/#" + key)
            page.reload()
            expect(page.locator(".summary")).to_contain_text("S01 · Aufruf 1")
            expect(page.locator(".summary")).to_contain_text("Bestand prüfen")
            page.context.clear_cookies()
            login(c, name)
            assert c.get("runs/" + key + "/files/output.xml").status_code == 200
        assert exported[0] == exported[1]


def test_REPORT_013_A01_REPORT_014_A01_MANAGE_003_A02():
    import copy
    from uuid import uuid4

    from psycopg.types.json import Jsonb

    with client() as c:
        login(c, "admin")
        req = {**order(c.get("parameters").json()), "suite_id": "stock"}
        original = c.post("runs", json=req).raise_for_status().json()["execution_id"]
        run = wait(c, "runs/" + original)
    with connect() as db, db.transaction(force_rollback=True):
        db.execute("update report_settings set samples=3")
        version = uuid4().hex + "00000000"

        def sample(i, status, duration, changed=False):
            key = uuid4()
            tests = copy.deepcopy(run["result"]["tests"])
            tests[0].update(status=status, exit=status == "EXIT")
            step = tests[0]["steps"][0]
            step.update(status=status, duration_ms=duration, net_ms=duration)
            if status == "EXIT":
                tests[0]["status"] = "FAIL"
                step["status"] = "FAIL"
            db.execute(
                """insert into execution(execution_id,run_id,variant_id,suite_id,actor,request_id,scenario,plan,state,accepted)
                select %s,%s,variant_id,suite_id,actor,%s,scenario,
                jsonb_set(plan,'{commit}',to_jsonb(%s::text)),'Abgeschlossen',now()+make_interval(secs=>%s)
                from execution where execution_id=%s""",
                (
                    key,
                    uuid4(),
                    uuid4(),
                    uuid4().hex + "00000000" if changed else version,
                    i,
                    original,
                ),
            )
            db.execute(
                "insert into outcome values(%s,'{}',%s,%s)",
                (key, str(key), Jsonb(tests)),
            )
            return str(key)

        for i in range(5):
            sample(i, "PASS", 100)
        sample(6, "FAIL", 155, changed=True)
        sample(7, "EXIT", 300)
        sample(8, "FAIL", 900)
        last = sample(9, "PASS", 121)
        measurement = db.execute(
            "select * from reporting.laufzeiten where ausfuehrung=%s", (last,)
        ).fetchone()
        assert measurement["ampel"] == "Gelb" and measurement["median_ms"] == 100
        assert measurement["schritt"] == "S01"
        group = db.execute(
            "select * from reporting.stabilitaet where testversion=%s", (version,)
        ).fetchone()
        assert (
            group["instabil"]
            and group["folge"] == "PASS → FAIL → PASS"
            and group["von"] < group["bis"]
        )
