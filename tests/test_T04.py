import subprocess
import time
from datetime import datetime
from pathlib import Path
from uuid import uuid4

import pytest
from leitstand_rf.plan import Plan
from leitstand_rf.state import State as S
from leitstand_rf.state import aggregate, transition
from playwright.sync_api import expect
from test_T02 import client, login

from apps.api.executions import ROOT
from apps.api.security import vault
from apps.api.storage import connect
from apps.worker.queue import native, receive


def start(c, scenario):
    order = {"request_id": str(uuid4()), "scenario": scenario}
    response = c.post("runs", json=order)
    assert response.status_code == 202
    assert c.post("runs", json=order).json() == response.json()
    assert (
        c.post(
            "runs",
            json={**order, "scenario": "normal" if scenario != "normal" else "missing"},
        ).status_code
        == 409
    )
    return "runs/" + response.json()["execution_id"]


def wait(c, url, phase="ended", seconds=38):
    limit = time.monotonic() + seconds
    while time.monotonic() < limit:
        row = c.get(url).json()
        if (phase == "ended" and row["ended"]) or (
            phase != "ended" and row["phase"] == phase
        ):
            return row
        time.sleep(0.15)
    pytest.fail("Frist überschritten")


def live(c, run, operation, conn, **command):
    url = f"runs/{run['execution_id']}/live/{run['session_id']}"
    return c.post(
        url, json={"action": operation, "connection": conn, "command": command or None}
    )


def test_REPORT_011_A01_A03():
    for terminal in [S.BLOCKED, S.MISSED, S.ABORTED]:
        for initial in [S.PLANNED, S.WAITING]:
            assert transition(initial, terminal) == terminal
    assert (
        transition(transition(transition(S.PLANNED, S.WAITING), S.RUNNING), S.FINISHED)
        == S.FINISHED
    )
    assert transition(S.RUNNING, S.ABORTED) == S.ABORTED
    for state in [S.FINISHED, S.MISSED, S.BLOCKED, S.ABORTED]:
        with pytest.raises(ValueError):
            transition(state, S.RUNNING)
    with pytest.raises(ValueError):
        transition(S.RUNNING, S.BLOCKED)


def test_REPORT_011_A03():
    with pytest.raises(ValueError):
        aggregate([])
    for states, expected in [
        ([S.PLANNED], S.PLANNED),
        ([S.FINISHED, S.PLANNED], S.WAITING),
        ([S.ABORTED, S.WAITING], S.WAITING),
        ([S.RUNNING, S.ABORTED], S.RUNNING),
        ([S.ABORTED, S.FINISHED], S.ABORTED),
        ([S.FINISHED, S.MISSED], S.FINISHED),
        ([S.MISSED, S.BLOCKED], S.MISSED),
        ([S.BLOCKED], S.BLOCKED),
    ]:
        assert aggregate(states) == aggregate(reversed(states)) == expected


def test_EXEC_032_A01_EXEC_032_A02_REPORT_008_A01_EXEC_033_A01(page):
    page.goto("http://api:8000")
    page.get_by_label("Benutzername").fill("admin")
    page.get_by_label("Passwort").fill(vault.resolve("admin").value)
    page.get_by_role("button", name="Anmelden").click()
    page.get_by_text("Test starten").click()
    page.get_by_text("Browser live öffnen").click(timeout=12000)
    expect(page.get_by_alt_text("Live-Browser")).to_be_visible()
    page.get_by_text("Ansicht schließen").click()
    page.reload()
    page.get_by_text("Browser live öffnen").click()
    expect(page.get_by_alt_text("Live-Browser")).to_be_visible()
    expect(page.get_by_text("Schritt · Nummer prüfen")).to_be_visible()
    key = page.url.split("#")[-1]
    with client() as c:
        login(c, "admin")
        url = "runs/" + key
        run = c.get(url).json()
        assert run["phase"] == "view" and not run["login_deadline"]
        step = next(e for e in run["events"] if e["kind"] == "step")
        lag = time.time() - datetime.fromisoformat(step["at"]).timestamp()
        print("Listener bis Anzeige", lag)
        assert 0 <= lag < 5
        conn = str(uuid4())
        assert live(c, run, "input", conn, action2="bad").status_code == 422
        picture = live(c, run, "frame", conn)
        assert picture.content.startswith(b"\xff\xd8")
        print("Bildverzug", time.time() - float(picture.headers["X-Captured"]))
        final = wait(c, url)
        assert final["result"]["tests"][0]["status"] == "PASS"
        assert final["session_id"] == run["session_id"] and final["rf_calls"] == 1
        assert sum(1 for e in final["events"] if e["kind"] == "step") == 2
        assert not [e for e in final["events"] if e["kind"] == "retry"]
        assert c.get(url + "/files/report.html").status_code == 200
        assert all(e["sequence"] > 2 for e in c.get(url + "?after=2").json()["events"])
        with connect() as db:
            plan = Plan.model_validate(
                db.execute(
                    "select plan from execution where execution_id=%s", (key,)
                ).fetchone()["plan"]
            )
            assert (
                str(plan.run_id) == final["run_id"]
                and str(plan.entries[0].execution_id) == key
            )
            receive(db, plan, ROOT / key)
            receive(db, plan, ROOT / key)
            assert (
                db.execute(
                    "select count(*) as n from outcome where execution_id=%s", (key,)
                ).fetchone()["n"]
                == 1
            )
            assert (
                db.execute(
                    "select count(*) as n from transfer where execution_id=%s", (key,)
                ).fetchone()["n"]
                == 3
            )
    expect(page.get_by_text("PASS · Auftrag prüfen")).to_be_visible()
    page.reload()
    expect(page.get_by_text("PASS · Auftrag prüfen")).to_be_visible()


def enter(c, run, conn, **data):
    return live(c, run, "input", conn, phase=run["phase"], expires=0, **data)


def test_EXEC_032_A03_EXEC_032_A05_EXEC_032_A08_EXEC_032_A09():
    with client() as c, client() as other:
        login(c, "admin")
        login(other, "sap")
        url = start(c, "mfa")
        run = wait(c, url, "login")
        conn = str(uuid4())
        assert live(other, run, "frame", conn).status_code == 403
        assert live(other, run, "login", conn).status_code == 403
        assert live(c, run, "frame", conn).status_code == 403
        assert live(c, run, "login", conn).status_code == 200
        assert live(c, run, "frame", conn).headers["Content-Type"] == "image/jpeg"
        assert live(c, run, "login", str(uuid4())).status_code == 409
        assert live(c, run, "release", conn).is_success
        conn = str(uuid4())
        assert live(c, run, "login", conn).is_success
        time.sleep(13)
        again = c.get(url).json()
        assert (
            again["login_deadline"] == run["login_deadline"]
            and again["session_id"] == run["session_id"]
        )
        assert not [e for e in again["events"] if e["kind"] == "step"]
        assert enter(c, run, conn, action="click", x=200, y=290).is_success
        resumed = wait(c, url, "view")
        assert resumed["session_id"] == run["session_id"] and not resumed["controller"]
        assert enter(c, resumed, conn, action="click", x=20, y=20).status_code == 403
        final = wait(c, url)
        assert (
            final["result"]["tests"][0]["status"] == "PASS" and final["rf_calls"] == 1
        )
        assert live(c, run, "frame", conn).status_code == 403
        second = start(c, "mfa")
        fresh = wait(c, second, "login")
        assert (
            fresh["session_id"] != run["session_id"]
            and fresh["execution_id"] != run["execution_id"]
        )
        assert (
            live(
                c, {**fresh, "session_id": run["session_id"]}, "frame", conn
            ).status_code
            == 403
        )
        c.post(second + "/stop").raise_for_status()
        assert wait(c, second)["state"] == "Abgebrochen"


def test_EXEC_032_A04():
    with client() as c:
        login(c, "admin")
        url = start(c, "mfa")
        run = wait(c, url, "login")
        end = wait(c, url)
        assert run["session_id"] == end["session_id"]
        assert (
            end["state"] == "Abgebrochen" and end["reason"] == "Anmeldefrist abgelaufen"
        )
        assert not [e for e in end["events"] if e["kind"] == "step"]


def test_EXEC_032_A12_EXEC_032_A13():
    with client() as c, client() as viewer:
        login(c, "admin")
        login(viewer, "sap")
        url = start(c, "normal")
        run = wait(c, url, "view")
        conn = str(uuid4())
        assert live(c, run, "take", conn).is_success
        with connect() as db:
            duration = db.execute(
                "select extract(epoch from control_until-clock_timestamp()) as seconds from execution where execution_id=%s",
                (run["execution_id"],),
            ).fetchone()["seconds"]
            assert 895 < duration <= 900
        assert live(viewer, run, "take", conn).status_code == 403
        assert live(c, run, "take", str(uuid4())).status_code == 409
        assert enter(viewer, run, conn, action="click", x=30, y=100).status_code == 403
        assert enter(c, run, conn, action="click", x=480, y=257).is_success
        assert enter(c, run, conn, action="type", text="Ω").is_success
        assert enter(c, run, conn, action="click", x=120, y=405).is_success
        time.sleep(0.35)
        assert live(c, run, "frame", conn).headers["X-Tabs"] == "2"
        assert live(c, run, "release", conn).is_success
        assert enter(c, run, conn, action="scroll", delta=50).status_code == 403
        assert live(c, run, "take", conn).is_success
        with connect() as db:
            db.execute(
                "update execution set control_until=now() where execution_id=%s",
                (run["execution_id"],),
            )
        assert enter(c, run, conn, action="type", text="Z").status_code == 403
        assert live(c, run, "take", conn).is_success
        final = wait(c, url)
        assert final["manual"] and all(i["ended"] for i in final["influence"])
        assert final["result"]["tests"][0]["status"] == "PASS"
        assert "Ω" not in c.get(url + "/files/output.xml").text


def test_REPORT_006_A01(tmp_path):
    with client() as c:
        login(c, "admin")
        result = wait(c, start(c, "missing"))["result"]["tests"][0]
        assert result["status"] == "FAIL" and "app:SAP" in result["tags"]
        assert [s["status"] for s in result["steps"]] == ["FAIL", "NOT RUN"]
    suite = tmp_path / "skip.robot"
    suite.write_text(
        "*** Test Cases ***\nDemo\n    [Tags]    app:SAP\n    Skip    Nicht benötigt\n"
    )
    subprocess.run(["robot", "-d", tmp_path, suite], check=True)
    assert native(tmp_path / "output.xml")[0]["status"] == "SKIP"


def test_CREATE_011_A02():
    from tools.starter import command

    image = "sha256:" + "a" * 64
    key = str(uuid4())
    job = {"execution": key, "image": image, "profile": "demo", "scenario": "normal"}
    args = command("aitf-m01", image, job)
    assert args[args.index("--network") + 1] == "none"
    assert args[args.index("--user") + 1] == "1000:1000"
    assert args[args.index("--cap-drop") + 1] == "ALL"
    assert "--read-only" in args and "--privileged" not in args
    assert args.count("--mount") == 1 and args[args.index("--mount") + 1].endswith(
        "volume-subpath=" + key
    )
    assert not Path("/var/run/docker.sock").exists()
    for bad in [
        {"image": "latest"},
        {"mount": "/"},
        {"scenario": "unknown"},
        {"profile": "qs"},
        {"execution": "../"},
    ]:
        with pytest.raises(ValueError):
            command("aitf-m01", image, job | bad)


def test_EXEC_032_A13_revocation():
    with client() as c, client() as second:
        login(c, "admin")
        login(second, "team")
        team = second.get("session").json()
        team["role"] = "Admin"
        assert c.put("users", json=team).is_success
        try:
            url = start(second, "normal")
            run = wait(second, url, "view")
            conn = str(uuid4())
            assert live(second, run, "take", conn).is_success
            team.update(role="Fachanwender", apps=[])
            assert c.put("users", json=team).is_success
            assert live(second, run, "frame", conn).status_code == 403
            assert enter(second, run, conn, action="type", text="x").status_code == 403
            assert second.get(url).status_code == 200
            assert wait(c, url)["influence"][0]["ended"]
        finally:
            team.update(role="Fachanwender", apps=["SAP", "Salesforce"])
            c.put("users", json=team).raise_for_status()


def test_EXEC_032_A03_browser(page):
    page.goto("http://api:8000")
    page.get_by_label("Benutzername").fill("admin")
    page.get_by_label("Passwort").fill(vault.resolve("admin").value)
    page.get_by_role("button", name="Anmelden").click()
    page.get_by_label("Szenario").select_option("mfa")
    page.get_by_text("Test starten").click()
    page.get_by_text("Jetzt anmelden").click(timeout=12000)
    screen = page.get_by_alt_text("Live-Browser")
    expect(screen).to_be_visible()
    page.get_by_text("Ansicht schließen").click()
    page.get_by_text("Jetzt anmelden").click()
    expect(screen).to_be_visible()
    screen.scroll_into_view_if_needed()
    box = screen.bounding_box()
    assert box["height"] > 300
    page.mouse.click(box["x"] + box["width"] * 0.20, box["y"] + box["height"] * 0.54)
    expect(page.get_by_text("Schritt · Nummer prüfen")).to_be_visible(timeout=7000)
    expect(page.get_by_text("PASS · Auftrag prüfen")).to_be_visible(timeout=12000)


def test_run_access():
    with client() as c:
        order = {"scenario": "normal", "request_id": str(uuid4())}
        assert c.post("runs", json=order).status_code == 401
        login(c, "sap")
        assert c.post("runs", json=order).status_code == 403
        assert c.get("runs").status_code == 200
        assert (
            c.get("runs", headers={"Origin": "https://fremd.invalid"}).status_code
            == 403
        )
        login(c, "admin")
        assert c.post("runs", json=order | {"scenario": "unknown"}).status_code == 422
        assert c.post("runs", json=order | {"image": "other"}).status_code == 422
        assert c.get("runs/" + str(uuid4())).status_code == 404
