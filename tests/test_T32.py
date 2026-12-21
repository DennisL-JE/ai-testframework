from pathlib import Path
from uuid import uuid4

import pytest
from test_T02 import client, login
from test_T04 import start, wait

from apps.api.storage import connect, migrate


def test_NFR_013_A01():
    with client() as c:
        login(c, "admin")
        first = start(c, "normal")
        current = wait(c, first, "view")
        with connect() as db:
            before = db.execute("select id from installation").fetchone()
            db.execute("update maintenance set enabled=true")
        try:
            rejected = c.post(
                "runs", json={"request_id": str(uuid4()), "scenario": "normal"}
            )
            assert (
                rejected.status_code == 503 and "Wartung" in rejected.json()["detail"]
            )
            completed = wait(c, first)
            assert (
                completed["state"] == "Abgeschlossen"
                and completed["result"]["tests"][0]["status"] == "PASS"
            )
            assert (
                completed["rf_calls"] == 1
                and completed["execution_id"] == current["execution_id"]
            )
            with connect() as db:
                migrate(db)
                installed = db.execute(
                    "select name from migration order by name"
                ).fetchall()
                assert [s["name"] for s in installed] == sorted(
                    p.name for p in Path("deploy/migrations").glob("*.sql")
                )
                assert db.execute("select id from installation").fetchone() == before
                with (
                    pytest.raises(RuntimeError, match="Migration verändert"),
                    db.transaction(),
                ):
                    db.execute(
                        "update migration set digest='ungültig' where name='021.sql'"
                    )
                    migrate(db)
                migrate(db)
        finally:
            with connect() as db:
                db.execute("update maintenance set enabled=false")


def test_NFR_013_A01_unlock_only_after_reconciliation(tmp_path):
    from tools import update

    folder = tmp_path / "deploy/migrations"
    folder.mkdir(parents=True)
    path = folder / "001.sql"
    path.write_text("select 1;")

    class Project:
        pending = 0
        active = True
        changed = False

        def compose(self, *args, capture):
            if args[0] == "ps":
                return "api" if self.active else ""
            sql = args[-1]
            if "from migration" in sql:
                return "001.sql|" + expected
            if "from execution" in sql:
                return str(self.pending)
            assert "update maintenance set enabled=false" in sql
            self.changed = True
            return ""

    expected = update.backup.sha(path)
    project = Project()
    project.active = False
    with pytest.raises(RuntimeError, match="Anwendung starten"):
        update.release(project, tmp_path)
    project.active = True
    path.write_text("select 2;")
    with pytest.raises(RuntimeError, match="Programmstand"):
        update.release(project, tmp_path)
    path.write_text("select 1;")
    project.pending = 1
    with pytest.raises(RuntimeError, match="Offene Vorgänge"):
        update.release(project, tmp_path)
    assert not project.changed
    project.pending = 0
    update.release(project, tmp_path)
    assert project.changed


def test_ACCESS_002_A01_browser_layout(page):
    from playwright.sync_api import expect
    from test_T09 import page_login

    pending = []

    def unavailable(route):
        pending.append(page.get_by_role("status").inner_text())
        route.fulfill(status=503)

    page.route("**/api/v1/health", unavailable, times=1)
    page.goto("http://api:8000/")
    expect(page.get_by_role("status")).to_contain_text("Dienst nicht erreichbar")
    assert len(pending) == 1 and "Verbindung wird geprüft" in pending[0]
    page.get_by_role("button", name="Erneut versuchen").click()
    page.get_by_label("Benutzername").wait_for()
    for name in ("admin", "team", "sap"):
        page_login(page, name)
        page.get_by_role("heading", name="Tests vorbereiten").wait_for()
        page.get_by_role("link", name="Laufübersicht", exact=True).wait_for()
        settings = page.get_by_role("heading", name="Administration", exact=True)
        expect(settings).to_have_count(int(name == "admin"))
        for width in (1440, 768, 390):
            page.set_viewport_size({"width": width, "height": 900})
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        panel = page.get_by_text("Test mit KI entwerfen", exact=True)
        panel.focus()
        page.keyboard.press("Enter")
        expect(panel.locator("..")).to_have_attribute("open", "")
        expect(page.get_by_role("navigation", name="Hauptmenü")).to_be_visible()
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.keyboard.press("Enter")
        page.get_by_role("button", name="Abmelden").click()
        page.get_by_label("Benutzername").wait_for()
