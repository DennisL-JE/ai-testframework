import time
from uuid import uuid4

from test_T02 import client, login
from test_T04 import enter, live, wait
from test_T09 import order
from test_T21 import config, save, use, verify

from apps.api.storage import connect


def ready(c):
    access = save(c, config("Erstellung"))
    verify(c, access).raise_for_status()
    use(c, "Erstellen", access).raise_for_status()


def create(c, **data):
    row = c.post("authoring", json=data, timeout=10).raise_for_status().json()
    return "authoring/" + row["id"], row


def edit(c, url, row, **changes):
    response = c.put(
        url,
        json={"parent": row["revision"], "guide": row["guide"] | changes},
        timeout=10,
    )
    item = response.raise_for_status().json()
    assert item["revision"] != row["revision"]
    deadline = time.monotonic() + 35
    while time.monotonic() < deadline:
        data = c.get(url).raise_for_status().json()
        if data["status"] not in ("queued", "running"):
            assert data["status"] == "passed", data["diagnosis"]
            return data
        time.sleep(0.25)
    raise AssertionError("Dry-Run zu spät")


def permission(c, url, row, yes):
    selection = order(c.get("parameters").json())
    return c.post(
        url + "/decisions",
        json={
            "revision": row["revision"],
            "operation": row["guide"]["operation"],
            "approved": yes,
            "settings_revision": selection["settings_revision"],
            "selection": selection["selection"],
        },
    )


def launch(c, url, decision):
    ticket = {
        "permission": decision.raise_for_status().json()["id"],
        "request_id": str(uuid4()),
    }
    route = url + "/start"
    first = c.post(route, json=ticket).raise_for_status().json()
    assert first == c.post(route, json=ticket).raise_for_status().json()
    assert c.post(route, json=dict(ticket, request_id=str(uuid4()))).status_code == 409
    path = "runs/" + first["execution_id"]
    return path, first


def confirm(c, run):
    conn = str(uuid4())
    live(c, run, "login", conn).raise_for_status()
    enter(c, run, conn, action="click", x=200, y=290).raise_for_status()


def test_CREATE_010_A01_CREATE_010_A03_EXEC_032_A01_EXEC_032_A02_EXEC_032_A03_EXEC_032_A05_EXEC_032_A08_EXEC_032_A09_EXEC_033_A01_MANAGE_003_A02():
    with client() as c, client() as other:
        login(c, "admin")
        login(other, "team")
        ready(c)
        url, row = create(c, text="Auftrag anlegen")
        assert row["questions"] and row["guide"]["expected"] is None
        data = edit(c, url, row, expected="4711")
        assert "S01" in data["diff"]
        path, ticket = launch(c, url, permission(c, url, data, False))
        run = wait(c, path, "login")
        assert run["channel"] == "probe" and run["run_id"] == ticket["run_id"]
        assert run["revision"] == data["revision"]
        conn = str(uuid4())
        assert live(other, run, "frame", conn).status_code == 403
        assert live(c, run, "frame", conn).status_code == 403
        live(c, run, "login", conn).raise_for_status()
        assert live(c, run, "frame", conn).headers["Content-Type"] == "image/jpeg"
        live(c, run, "release", conn).raise_for_status()
        assert c.get(path).json()["login_deadline"] == run["login_deadline"]
        confirm(c, run)
        active = wait(c, path, "view")
        assert active["session_id"] == run["session_id"]
        assert live(other, active, "frame", conn).is_success
        assert enter(c, active, conn, action="click", x=1, y=1).status_code == 403
        final = wait(c, path)
        assert final["result"], (final["state"], final["reason"])
        steps = final["result"]["tests"][0]["steps"]
        assert [s["status"] for s in steps] == ["PASS", "PASS", "SKIP", "NOT RUN"]
        assert (
            steps[0]["id"] == "S01"
            and steps[0]["expected"] == "UI.Auftragsnummer gleich 4711"
            and steps[0]["reaction_ms"] is not None
        )
        assert final["result"]["manifest"]["pool"] == "probe"
        with connect() as db:
            assert not db.execute(
                "select * from operation_journal where execution_id=%s",
                (final["execution_id"],),
            ).fetchone()
            assert not db.execute(
                "select 1 from reporting.laeufe where lauf=%s", (ticket["run_id"],)
            ).fetchone()


def test_CREATE_001_A01_CREATE_002_A01_CREATE_005_A01_CREATE_006_A01_CREATE_007_A01(
    tmp_path,
):
    import json
    from base64 import b64encode
    from io import BytesIO

    from docx import Document
    from PIL import Image
    from test_T21 import trace

    from apps.ai.guard import color_sample

    picture = color_sample().data
    doc = Document()
    doc.add_paragraph("Auftragsnummer im Auftrag lesen")
    doc.add_paragraph("Kennwort: VERBORGEN0123")
    doc.add_picture(BytesIO(picture))
    doc.add_table(rows=1, cols=2).rows[0].cells[0].text = "Buchungskreis 1000"
    buffer = BytesIO()
    doc.save(buffer)
    with client() as c:
        login(c, "admin")
        ready(c)
        file = b64encode(buffer.getvalue()).decode()
        url, row = create(c, content=file, filetype="docx")
        assert row["sources"]["document"]["pictures"][0]["width"] == 32
        assert (
            row["guide"]["expected"] is None and "Auftragsnummer" in row["questions"][0]
        )
        assert row["similar"][0]["suite"] == "sales-orders"
        assert row["keywords"] == ["Nummer prüfen", "Auskunft prüfen"]
        actual = trace()[-1]["body"]["messages"][0]["content"]
        assert (
            len(actual) == 1
            and "VERBORGEN0123" not in str(actual)
            and "1000" in str(actual)
        )
        api = {
            "openapi": "3.1.0",
            "paths": {"/orders/{number}": {"get": {"summary": "Auftrag lesen"}}},
        }
        _second, proposal = create(
            c,
            text="Nummer lesen",
            page="101",
            filetype="json",
            content=b64encode(json.dumps(api).encode()).decode(),
        )
        assert (
            proposal["sources"]["page"]["version"] == 3
            and proposal["guide"]["expected"] == "4711"
        )
        assert "orders/{number}" in str(trace()[-1])
        assert (
            c.put(
                url,
                json={
                    "parent": None,
                    "guide": row["guide"]
                    | {"field": "id=password", "expected": "4711"},
                },
            ).status_code
            == 422
        )
        result = edit(
            c, url, row, description="Nummer im Auftrag lesen", expected="4711"
        )
        again = edit(
            c,
            url,
            result,
            description="Auftrag erneut vergleichen",
            expected="8123",
            rest=False,
        )
        assert (
            "Auftrag erneut vergleichen" in again["diff"]
            and "-    Auskunft prüfen" in again["diff"]
        )
        assert "8123" in again["source"]
        pdf = BytesIO()
        Image.open(BytesIO(picture)).convert("RGB").save(pdf, format="PDF")
        for kind, raw in (("png", picture), ("pdf", pdf.getvalue())):
            _, result = create(c, filetype=kind, content=b64encode(raw).decode())
            assert result["sources"]["document"]["pictures"] and result["questions"]
        for body in (
            {"page": "3456"},
            {"filetype": "docx", "content": "!"},
            {"filetype": "json", "content": "e30="},
            {},
        ):
            assert c.post("authoring", json=body).status_code in (422, 409)


def test_CREATE_010_A02_ACCESS_003_A01_ACCESS_002_A02_ACCESS_003_A02():
    with client() as c, client() as admin:
        login(admin, "admin")
        ready(admin)
        login(c, "sap")
        url, row = create(c, text="Auftrag anzeigen. Sollwert 4711")
        row = edit(c, url, row)
        assert permission(c, url, row, False).status_code == 403
        assert (
            c.post(
                url + "/start",
                json={"request_id": str(uuid4()), "permission": str(uuid4())},
            ).status_code
            == 403
        )
        assert c.post("runs", json=order(c.get("parameters").json())).status_code == 403
        assert admin.get(url).status_code == 403
        url, row = create(admin, text="Auftrag anzeigen. Sollwert 4711")
        row = edit(admin, url, row, operation="löschen")
        assert permission(admin, url, row, True).status_code == 403
        denied = permission(admin, url, row, False)
        assert denied.status_code == 201
        stale = denied.json()["id"]
        row = edit(admin, url, row, operation="anlegen")
        assert (
            admin.post(
                url + "/start", json={"request_id": str(uuid4()), "permission": stale}
            ).status_code
            == 409
        )
        granted = permission(admin, url, row, True)
        path, ticket = launch(admin, url, granted)
        run = wait(admin, path, "login")
        assert c.get(path).status_code == 200
        assert live(c, run, "login", str(uuid4())).status_code == 403
        confirm(admin, run)
        final = wait(admin, path)
        assert final["result"]["tests"][0]["status"] == "PASS"
        assert (
            final["operation"]["effect"] == "confirmed"
            and final["operation"]["attempts"] == 1
        )
        assert (
            len(
                [
                    r
                    for r in admin.get("records").json()
                    if r["execution_id"] == ticket["execution_id"]
                ]
            )
            == 2
        )


def test_CREATE_010_A01_ACCESS_003_A01_EXEC_032_A12_stale():
    from test_T09 import find

    with client() as c, client() as denied:
        login(c, "admin")
        login(denied, "sap")
        ready(c)
        url, row = create(c, text="Auftrag anlegen. Sollwert 4711")
        row = edit(c, url, row)
        old = permission(c, url, row, True).raise_for_status().json()
        initial = c.get("parameters").json()
        field = find(initial, "Region")
        try:
            changed = (
                c.put(
                    "parameters",
                    json={
                        "parent": initial["revision"],
                        "item": field | {"title": "Andere Region"},
                    },
                )
                .raise_for_status()
                .json()
            )
            assert (
                c.post(
                    url + "/start",
                    json={"permission": old["id"], "request_id": str(uuid4())},
                ).status_code
                == 409
            )
        finally:
            if c.get("parameters").json()["revision"] != initial["revision"]:
                c.put(
                    "parameters", json={"parent": changed["revision"], "item": field}
                ).raise_for_status()
        assert (
            c.post(
                url + "/start",
                json={"permission": old["id"], "request_id": str(uuid4())},
            ).status_code
            == 409
        )
        path, _ = launch(c, url, permission(c, url, row, False))
        confirm(c, wait(c, path, "login"))
        run = wait(c, path, "view")
        conn = str(uuid4())
        assert live(denied, run, "take", conn).status_code == 403
        assert live(c, run, "take", conn).is_success
        assert live(c, run, "take", str(uuid4())).status_code == 409
        assert enter(c, run, conn, action="click", x=480, y=257).is_success
        assert enter(c, run, conn, action="type", text="K").is_success
        live(c, run, "release", conn).raise_for_status()
        assert enter(c, run, conn, action="type", text="K").status_code == 403
        final = wait(c, path)
        assert final["manual"] and final["influence"][0]["ended"]
        assert final["result"]["tests"][0]["steps"][2]["status"] == "SKIP"


def test_EXEC_032_A04_EXEC_032_A06_EXEC_032_A09():
    import pytest
    from test_T21 import policy, trace, vision

    from apps.ai.gateway import Refused, bind, perform
    from apps.ai.guard import execution_picture

    with client() as c, client() as other:
        login(c, "admin")
        login(other, "team")
        ready(c)
        url, row = create(c, text="Sollwert 4711")
        row = edit(c, url, row)
        vision(c)
        try:
            path, _ = launch(c, url, permission(c, url, row, False))
            run = wait(c, path, "login")
            conn = str(uuid4())
            live(c, run, "login", conn).raise_for_status()
            secret = "Probe" + uuid4().hex[:7]
            enter(c, run, conn, action="click", x=640, y=220).raise_for_status()
            for letter in secret:
                enter(c, run, conn, action="type", text=letter).raise_for_status()
            for enabled in (False, True):
                policy(c, enabled)
                assert live(other, run, "frame", conn).status_code == 403
                with pytest.raises(Refused):
                    execution_picture("admin", run["execution_id"])
                image = live(c, run, "frame", conn).raise_for_status().content
                perform(bind("admin", "Analyse", "1"), {"Kennwort": secret}, image)
                sent = trace()[-1]["body"]["messages"][0]["content"]
                assert len(sent) == 1 and secret not in str(sent)
            end = wait(c, path, seconds=50)
            assert end["state"] == "Abgebrochen" and "Anmeldefrist" in end["reason"]
            assert secret not in str(end)
            assert not [e for e in end["events"] if e["kind"] == "step"]
        finally:
            policy(c, False)


def test_CREATE_001_A01_CREATE_010_A01_EXEC_032_A03_browser(page):
    from playwright.sync_api import expect
    from test_T09 import page_login

    with client() as c:
        login(c, "admin")
        ready(c)
    page_login(page, "admin")
    pane = page.locator("details").filter(
        has=page.get_by_text("Test mit KI entwerfen", exact=True)
    )
    pane.locator("summary").first.click()
    pane.get_by_label("Fachlicher Ablauf").fill("Auftrag anlegen")
    pane.get_by_role("button", name="Vorschlag erstellen").click()
    expect(pane.get_by_text("Welche Auftragsnummer", exact=False)).to_be_visible()
    pane.get_by_label("Erwartete Auftragsnummer").fill("4711")
    pane.get_by_role("button", name="Speichern und Dry-Run starten").click()
    expect(pane.get_by_text("Prüfung bestanden", exact=False)).to_be_visible(
        timeout=30000
    )
    expect(
        pane.get_by_text("Es werden keine Daten reserviert.", exact=False)
    ).to_be_visible()
    pane.get_by_text("Änderungen anzeigen").click()
    expect(pane.locator("pre").first).to_contain_text("Auftrag anlegen")
    pane.get_by_role("button", name="Ablehnen und ohne Schreiben prüfen").click()
    page.get_by_text("Jetzt anmelden").click(timeout=18000)
    screen = page.get_by_alt_text("Live-Browser")
    expect(screen).to_be_visible()
    screen.scroll_into_view_if_needed()
    box = screen.bounding_box()
    page.mouse.click(box["x"] + box["width"] * 0.2, box["y"] + box["height"] * 0.54)
    expect(page.get_by_text("Schritt · Auftragsfeld prüfen")).to_be_visible(
        timeout=10000
    )
    expect(page.get_by_text("SKIP · Auftrag geführt prüfen")).to_be_visible(
        timeout=15000
    )
