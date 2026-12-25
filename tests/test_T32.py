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
        expect(
            page.get_by_role("heading", name="Administration", exact=True)
        ).to_have_count(0)
        settings = page.get_by_role("button", name="KI und Integration", exact=True)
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
        page.get_by_role("button", name="Profilmenü").click()
        page.get_by_role("button", name="Abmelden").click()
        page.get_by_label("Benutzername").wait_for()


def test_ACCESS_020_A01(page):
    from playwright.sync_api import expect
    from test_T09 import page_login

    page_login(page, "admin")
    nav = page.get_by_role("navigation", name="Hauptmenü")
    prompt = page.get_by_placeholder("mein Prompt oder Suche")
    profile = page.get_by_role("button", name="Profilmenü")
    expect(prompt).to_be_visible()
    wide = nav.bounding_box()["width"]
    nav.get_by_role("button", name="Menü einklappen").click()
    compact = nav.bounding_box()["width"]
    assert compact < wide
    for name, heading in [
        ("Benutzer verwalten", "Benutzerverwaltung"),
        ("Parameter verwalten", "Umgebungen und Parameter"),
        ("Definitionen", "Definitionen"),
        ("Statusbezeichnungen", "Statusbezeichnungen"),
        ("Analyseregeln", "Analyseregeln"),
        ("Zeitgrenzen verwalten", "Zeitgrenzen verwalten"),
        ("Stabilität und Laufzeit bewerten", "Stabilität und Laufzeit bewerten"),
        ("KI-Zugänge und Verbrauch", "KI-Zugänge und Verbrauch"),
        ("Skills und Lesequellen", "Skills und Lesequellen"),
        ("Jira und Übergaben", "Entwicklungseingang und Jira-Zugang"),
        ("Aufbewahrungsfristen", "Aufbewahrungsfristen"),
        ("Erzeugte Daten", "Erzeugte Datensätze"),
        ("Testkatalog", "Testkatalog"),
        ("Testläufe", "Auftrag prüfen"),
    ]:
        nav.get_by_role("button", name=name, exact=True).click()
        expect(page.get_by_role("heading", name=heading, exact=True)).to_be_visible()
        page.evaluate("window.scrollTo(0,document.body.scrollHeight)")
        expect(prompt).to_be_in_viewport()
        expect(profile).to_be_in_viewport()
        expect(nav.get_by_role("button", name="Menü ausklappen")).to_be_in_viewport()
        assert nav.bounding_box()["width"] == compact
    nav.get_by_role("button", name="Menü ausklappen").click()
    nav.get_by_role("button", name="Benutzer verwalten").click()
    expect(page.locator(".account").first).to_be_visible()
    page.get_by_label("Konten filtern").fill("gibt-es-hier-nicht")
    expect(page.get_by_text("Keine passenden Konten.")).to_be_visible()
    for width in (1440, 768, 390):
        page.set_viewport_size({"width": width, "height": 840})
        expect(prompt).to_be_in_viewport()
        expect(profile).to_be_in_viewport()
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    profile.click()
    page.get_by_role("button", name="Profil", exact=True).click()
    expect(page.get_by_role("heading", name="Mein Profil")).to_be_visible()
    profile.click()
    page.get_by_role("button", name="Abmelden").click()
    page.get_by_label("Benutzername").wait_for()
    page_login(page, "team")
    expect(prompt).to_be_visible()
    for name in (
        "Benutzer verwalten",
        "Parameter verwalten",
        "Definitionen",
        "Statusbezeichnungen",
        "KI-Zugänge und Verbrauch",
        "Analyseregeln",
        "Zeitgrenzen verwalten",
        "Stabilität und Laufzeit bewerten",
        "Skills und Lesequellen",
        "Jira und Übergaben",
        "Aufbewahrungsfristen",
        "Erzeugte Daten",
        "Dienstzustand und Neustarts",
    ):
        expect(nav.get_by_role("button", name=name)).to_have_count(0)


def test_ACCESS_020_A02(page):
    from playwright.sync_api import expect
    from test_T09 import page_login
    from test_T21 import config, save, use, verify

    with client() as c:
        assert c.get("ai/agents").status_code == 401
        login(c, "admin")
        assignments = {
            r["skill"]: r["revision"] for r in c.get("ai").json()["assignments"]
        }
        rev = save(c, config("Kopfzeile"))
        verify(c, rev).raise_for_status()
        try:
            use(c, "Bericht", rev).raise_for_status()
            use(c, "Erstellen", None).raise_for_status()
            with client() as reader:
                login(reader, "team")
                assert reader.get("ai").status_code == 403
                rows = reader.get("ai/agents").raise_for_status().json()
                assert all(set(row) == {"agent", "reason"} for row in rows)
                assert {r["agent"] for r in rows if not r["reason"]} == {"Bericht"}
            page_login(page, "team")
            choose = page.get_by_role("button", name="Agent auswählen")
            prompt = page.get_by_placeholder("mein Prompt oder Suche")
            choose.click()
            create = page.get_by_role("button", name="Test erstellen")
            expect(create).to_be_disabled()
            expect(create).to_contain_text("Kein aktiver Zugang")
            page.get_by_role("button", name="Report", exact=True).click()
            prompt.fill("Fehler je Suite in den letzten 7 Tagen")
            with page.expect_response("**/insights/report") as first:
                prompt.press("Enter")
            dialog = first.value.json()["dialog"]
            expect(
                page.get_by_role("region", name="Unterhaltung").get_by_text(
                    "Quelle · Laufübersicht"
                )
            ).to_be_visible()
            nav = page.get_by_role("navigation", name="Hauptmenü")
            nav.get_by_role("button", name="Testkatalog").click()
            prompt.fill("Nur QS-A")
            with page.expect_response("**/insights/report") as follow:
                prompt.press("Enter")
            assert follow.value.request.post_data_json["dialog"] == dialog
            assert follow.value.json()["filters"]["environment"] == "QS-A"
            choose.click()
            page.get_by_role("button", name="Ohne Agent suchen").click()
            prompt.fill("Auftrag")
            with page.expect_response("**/api/v1/catalog"):
                prompt.press("Enter")
            expect(
                page.get_by_role("region", name="Suchergebnisse")
                .get_by_role("button")
                .filter(has_text="Auftrag")
                .first
            ).to_be_visible()
            page.get_by_role("region", name="Suchergebnisse").locator(".hit").filter(
                has_text="Auftrag"
            ).first.click()
            expect(page.locator(".catalog-test:focus")).to_have_count(1)
            nav.get_by_role("button", name="Testläufe").click()
            choose.click()
            page.get_by_role("button", name="Report", exact=True).click()
            expect(
                page.get_by_role("region", name="Unterhaltung").get_by_text(
                    "Nur QS-A", exact=True
                )
            ).to_be_visible()
            use(c, "Bericht", None).raise_for_status()
            use(c, "Erstellen", rev).raise_for_status()
            choose.click()
            expect(
                page.get_by_role("button", name="Report", exact=True)
            ).to_be_disabled()
            create.click()
            prompt.fill("Auftrag anzeigen und die Nummer prüfen")
            with page.expect_response("**/api/v1/authoring") as proposal:
                prompt.press("Enter")
            assert proposal.value.status == 201
            page.get_by_role("button", name="Entwurf bearbeiten").click()
            expect(page.get_by_label("Prüfziel", exact=True)).to_have_value(
                proposal.value.json()["guide"]["description"]
            )
        finally:
            for skill in ("Bericht", "Erstellen"):
                use(c, skill, assignments.get(skill)).raise_for_status()


def test_ACCESS_020_A01_ACCESS_020_A02_feedback(page):
    from playwright.sync_api import expect
    from test_T09 import page_login

    pending = []
    page_login(page, "admin")
    page.route("**/api/v1/users", lambda route: pending.append(route), times=1)
    with page.expect_request("**/api/v1/users"):
        page.get_by_role("button", name="Benutzer verwalten").click()
    expect(page.get_by_text("Konten werden geladen …")).to_be_visible()
    expect(page.get_by_role("button", name="Konto anlegen")).to_be_disabled()
    assert pending
    pending.pop().fulfill(status=403, json={"detail": "Admin-Rechte erforderlich"})
    expect(page.get_by_role("alert")).to_contain_text("Admin-Rechte erforderlich")
    expect(page.locator(".account")).to_have_count(0)
    page.get_by_role("button", name="Erneut laden").click()
    expect(page.locator(".account").first).to_be_visible()
    page.route(
        "**/api/v1/ai/agents",
        lambda route: route.fulfill(
            status=503, json={"detail": "Skill-Stand nicht lesbar"}
        ),
        times=1,
    )
    page.get_by_role("button", name="Agent auswählen").click()
    expect(page.get_by_role("alert")).to_contain_text("Skill-Stand nicht lesbar")
    page.get_by_role("button", name="Ohne Agent suchen").click()
    prompt = page.get_by_placeholder("mein Prompt oder Suche")
    prompt.fill("nicht-vorhandene-suite-404")
    prompt.press("Enter")
    expect(page.get_by_role("region", name="Suchergebnisse")).to_contain_text(
        "Keine Tests"
    )
    prompt.press("Escape")
    expect(page.get_by_role("region", name="Suchergebnisse")).to_have_count(0)


def test_ACCESS_020_A01_EXEC_017_A02_sources(page):
    from playwright.sync_api import expect
    from test_T09 import page_login

    page_login(page, "admin")
    nav = page.get_by_role("navigation", name="Hauptmenü")
    for title, first in [
        ("Arbeitsbereich", "Testläufe"),
        ("Stammdaten", "Definitionen"),
        ("Teststeuerung", "Zeitgrenzen verwalten"),
        ("KI und Integration", "Skills und Lesequellen"),
        ("Betrieb", "Aufbewahrungsfristen"),
    ]:
        group = nav.get_by_role("button", name=title, exact=True)
        first_item = nav.get_by_role("button", name=first, exact=True)
        group.click()
        expect(first_item).not_to_be_visible()
        expect(group).to_have_attribute("aria-expanded", "false")
        group.click()
        expect(first_item).to_be_visible()
    nav.get_by_role("button", name="Parameter verwalten").click()
    page.get_by_role("group", name="Bereich").get_by_role(
        "button", name="Parameter"
    ).click()
    page.get_by_role("button", name="Eintrag anlegen").click()
    key = "App" + uuid4().hex[:8]
    page.get_by_label("Kennung", exact=True).fill("Wert" + key)
    page.get_by_role("button", name="Quelle öffnen · Anwendung", exact=True).click()
    dialog = page.get_by_role("dialog")
    dialog.get_by_text("Eintrag anlegen").click()
    dialog.get_by_label("Kennung", exact=True).fill(key)
    dialog.get_by_label("Bezeichnung", exact=True).fill("Neue Anwendung")
    dialog.get_by_label("Anwendungsversion").fill("1.0")
    dialog.get_by_text("In Git speichern").click()
    expect(dialog.get_by_role("status")).to_contain_text("versioniert")
    dialog.get_by_text("Zurück zum Formular").click()
    expect(page.get_by_label("Kennung", exact=True)).to_have_value("Wert" + key)
    page.get_by_label("Anwendung", exact=True).select_option(key)
    page.get_by_label("Bezeichnung", exact=True).fill("Beispiel")
    page.get_by_label("Fester Wert").fill("Test")
    page.get_by_text("In Git speichern").click()
    expect(page.get_by_role("status")).to_contain_text("versioniert")
    page.get_by_label("Einträge suchen").fill("Wert" + key)
    expect(page.locator("article")).to_have_count(1)
    nav.get_by_role("button", name="Definitionen").click()
    page.get_by_role("button", name="Geheimnisreferenzen", exact=True).click()
    expect(dialog.get_by_text("Verfügbare Namen")).to_be_visible()
    page.keyboard.press("Escape")
    expect(dialog).to_have_count(0)
    with client() as c:
        login(c, "admin")
        current = c.get("parameters").json()
        name = "Zugang" + key
        response = c.post(
            "parameters/references",
            json={"parent": current["revision"], "key": name, "source": "sim-A"},
        )
        assert response.status_code == 201
        current = response.json()
        assert name not in c.get("ai").json()["references"]
        for site, expected in [("A", 200), ("B", 422)]:
            profile = next(
                row for row in current["rows"] if row["key"] == "Login-SAP-" + site
            )
            result = c.put(
                "parameters",
                json={
                    "parent": current["revision"],
                    "item": profile | {"reference": name},
                    "preview": True,
                },
            )
            assert result.status_code == expected
    page.route(
        "**/api/v1/parameters",
        lambda r: r.fulfill(status=403, json={"detail": "Keine Berechtigung"}),
        times=1,
    )
    nav.get_by_role("button", name="Parameter verwalten").click()
    expect(page.get_by_role("alert")).to_contain_text("Keine Berechtigung")
    expect(page.get_by_role("button", name="Eintrag anlegen")).to_have_count(0)
    page.get_by_role("button", name="Neu laden").click()
    expect(page.get_by_role("button", name="Eintrag anlegen")).to_be_visible()


def test_ACCESS_020_A01_ACCESS_015_A01_ACCESS_017_A01_model_settings(page):
    from playwright.sync_api import expect
    from test_T09 import page_login
    from test_T21 import config, save, trace, use, verify

    key = "Modell" + uuid4().hex[:8]
    base = "https://models.example.org/custom/v2"
    model = "team/modell:2026.12"
    with client() as c, client() as reader:
        login(c, "admin")
        login(reader, "team")
        revision = c.get("parameters").json()["revision"]
        ref = {"parent": revision, "key": key, "source": "model_key"}
        assert reader.post("parameters/references", json=ref).status_code == 403
        for change in ({"key": "../file"}, {"source": "admin"}, {"password": "dummy"}):
            assert c.post("parameters/references", json=ref | change).status_code == 422
        for invalid in (
            "https://user:pw@models.example.org",
            "https://models.example.org?key=x",
            "file:///tmp/a",
        ):
            assert (
                c.post("ai/access", json=config(key) | {"base": invalid}).status_code
                == 422
            )
        page_login(page, "admin")
        page.get_by_text("KI-Zugänge und Verbrauch", exact=True).click()
        page.get_by_label("Anzeigename").fill(key)
        page.get_by_label("API-Endpunkt").fill(base)
        page.get_by_label("Modellkennung").fill(model)
        page.get_by_role("button", name="Quelle öffnen · Geheimnisreferenz").click()
        dialog = page.get_by_role("dialog")
        dialog.get_by_label("Neuer Referenzname").fill(key)
        dialog.get_by_text("Referenz anlegen").click()
        expect(dialog.get_by_role("status")).to_contain_text("Referenz gespeichert")
        dialog.get_by_text("Zurück zum Formular").click()
        reference = page.get_by_role("combobox", name="Geheimnisreferenz", exact=True)
        reference.select_option(key)
        page.get_by_text("Zugang versionieren").click()
        expect(page.get_by_role("status")).to_contain_text("Neue Version gespeichert")
        assert c.post("parameters/references", json=ref).status_code == 409
        page.reload()
        page.get_by_text("KI-Zugänge und Verbrauch", exact=True).click()
        for label, value in [
            ("API-Endpunkt", base),
            ("Modellkennung", model),
        ]:
            expect(page.get_by_label(label, exact=True)).to_have_value(value)
        data = c.get("ai").json()
        expect(reference).to_have_value(key)
        saved = next(a for a in data["access"] if a["config"]["name"] == key)
        before = trace()
        assert verify(c, saved["revision"]).status_code == 409
        assert before == trace()
        assert use(c, "Bericht", saved["revision"]).status_code == 409
        rev = save(c, config(key, reference=key))
        verify(c, rev).raise_for_status()
        prior = next(
            (r["revision"] for r in data["assignments"] if r["skill"] == "Bericht"),
            None,
        )
        try:
            page.reload()
            page.get_by_text("KI-Zugänge und Verbrauch", exact=True).click()
            check = page.get_by_role("checkbox", name="Bericht · " + key, exact=True)
            with page.expect_response("**/ai/assignment") as response:
                check.click()
            assert response.value.status == 200
            expect(check).to_be_checked()
            expect(
                page.get_by_role("checkbox", name="Bildprüfung · " + key)
            ).to_be_disabled()
            check.click()
            expect(check).not_to_be_checked()
            expect(page.get_by_role("status")).to_contain_text("Zuordnung entfernt")
        finally:
            use(c, "Bericht", prior).raise_for_status()
