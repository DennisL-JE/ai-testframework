import time
from pathlib import Path

from playwright.sync_api import expect
from test_T02 import client, login
from test_T04 import start, wait
from test_T09 import page_login

from apps.api.storage import connect


def test_NFR_009_A01(page):
    with client() as c:
        assert c.get("service").status_code == 401
        login(c, "sap")
        assert c.get("service").status_code == 403
        login(c, "admin")
        path = start(c, "normal")
        run = wait(c, path, "view")
        initial = c.get("service").raise_for_status().json()
        assert initial["probe"]["ready"] and not initial["probe"]["stale"]
        marker = Path("/recovery/check")
        assert not marker.exists()
        marker.touch()
        limit = time.monotonic() + 48
        while not Path("/recovery/verified").is_file() and time.monotonic() < limit:
            time.sleep(0.2)
        assert Path("/recovery/verified").read_text() == "1"
        end = wait(c, path)
        assert (
            run["execution_id"] == end["execution_id"]
            and run["session_id"] == end["session_id"]
        )
        assert end["rf_calls"] == 1 and end["result"]["tests"][0]["status"] == "PASS"
        with connect() as db:
            assert (
                db.execute(
                    "select count(*) n from execution where run_id=%s", (end["run_id"],)
                ).fetchone()["n"]
                == 1
            )
        data = c.get("service").raise_for_status().json()
        events = [
            r["event"] for r in data["events"] if r["id"] > initial["events"][0]["id"]
        ]
        assert events == ["Portal erreichbar", "Portal gestartet", "Portal ausgefallen"]
        assert data["probe"]["ready"] and not data["probe"]["stale"]
    page_login(page, "admin")
    page.get_by_text("Dienstzustand und Neustarts").click()
    expect(page.get_by_text("Portal ausgefallen", exact=False).first).to_be_visible()
    expect(page.get_by_text("Portal gestartet", exact=False).first).to_be_visible()
    page.route(
        "**/api/v1/service",
        lambda x: x.fulfill(status=503, json={"detail": "Keine Messung verfügbar"}),
    )
    page.get_by_role("button", name="Zustand aktualisieren").click()
    expect(page.get_by_text("Keine Messung verfügbar")).to_be_visible()
    page.unroute("**/api/v1/service")
    page.get_by_role("button", name="Profilmenü").click()
    page.get_by_role("button", name="Abmelden").click()
    page_login(page, "sap")
    page.get_by_role("button", name="Profilmenü").click()
    expect(page.get_by_role("button", name="Abmelden")).to_be_visible()
    expect(page.get_by_text("Dienstzustand und Neustarts")).to_have_count(0)
