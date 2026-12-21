import subprocess
from pathlib import Path
from uuid import uuid4

import httpx
from leitstand_rf.recorded import Step, render
from playwright.sync_api import expect
from robot.api import ExecutionResult
from test_T02 import client, login
from test_T09 import page_login

from apps.api.storage import connect


def action(c, url, key, value=""):
    return c.post(url, json={"action": "step", "step": {"kind": key, "value": value}})


def test_CREATE_003_A01_CREATE_004_A01_EXEC_032_A09(tmp_path):
    with client() as a, client() as b, client() as third:
        assert a.post("recordings").status_code == 401
        assert a.get("recordings").status_code == 401
        login(a, "sap")
        login(b, "team")
        login(third, "sap")
        first = a.post("recordings").raise_for_status().json()
        second = b.post("recordings").raise_for_status().json()
        assert first["id"] != second["id"]
        assert (
            first["tab"] == "login" and first["frame"] is None and first["steps"] == []
        )
        url = "recordings/" + first["id"]
        other = "recordings/" + second["id"]
        assert (
            httpx.post(
                "http://recorder:8000/capture/" + first["id"] + "/read"
            ).status_code
            == 403
        )
        for outsider in (b, third):
            assert outsider.post(url, json={"action": "confirm"}).status_code == 403
            assert (
                outsider.put(url, json={"steps": [{"kind": "row"}]}).status_code == 403
            )
        marker = "Pruefwert" + uuid4().hex[:8]
        assert action(a, url, "ref", marker).status_code == 409
        assert (
            a.post(url, json={"action": "confirm", "password": marker}).status_code
            == 422
        )
        for c, path in ((a, url), (b, other)):
            data = c.post(path, json={"action": "confirm"}).raise_for_status().json()
            assert (
                data["tab"] == "order" and data["frame"] and len(data["targets"]) == 7
            )
        assert action(a, url, "ref", "$" + "{Befehl}").status_code == 422
        assert action(a, url, "ref", "4711\n    Run Process").status_code == 422
        assert (
            action(b, other, "ref", "FremdeSitzung")
            .raise_for_status()
            .json()["steps"][0]["value"]
            == "FremdeSitzung"
        )
        sequence = [
            ("ref", "Kunde 4711"),
            ("region", "AT"),
            ("row", ""),
            ("qty", "12"),
            ("open", ""),
            ("upload", ""),
            ("download", ""),
            ("back", ""),
            ("login", ""),
        ]
        for n, (kind, value) in enumerate(sequence, 1):
            result = action(a, url, kind, value).raise_for_status().json()
            assert len(result["steps"]) == n and result["steps"][-1] == {
                "kind": kind,
                "value": value,
            }
        assert result["frame"] is None and result["tab"] == "login"
        assert action(a, url, "qty", "12").status_code == 409
        assert a.put(url, json={"steps": result["steps"]}).status_code == 409
        a.post(url, json={"action": "confirm"}).raise_for_status()
        unknown = action(a, url, "unknown").raise_for_status().json()
        assert "Nicht reproduzierbare Aktion klären" in render(
            [Step(**x) for x in unknown["steps"]]
        )
        assert a.put(url, json={"steps": [{"kind": "download"}]}).status_code == 422
        result["steps"][0]["value"] = "Kunde 8123"
        saved = a.put(url, json={"steps": result["steps"]}).raise_for_status().json()
        assert a.post(url, json={"action": "read"}).status_code == 403
        assert b.post(other, json={"action": "read"}).json()["steps"] == [
            {"kind": "ref", "value": "FremdeSitzung"}
        ]
        b.post(other, json={"action": "close"}).raise_for_status()
        assert first["id"] not in b.get("recordings").text
        assert a.get("recordings").json()[0]["source"] == saved["source"]
        assert "FremdeSitzung" not in saved["source"] and marker not in saved["source"]
        with connect() as db:
            assert marker not in str(
                db.execute("select actions from recording").fetchall()
            )
            assert marker not in str(db.execute("select * from audit").fetchall())
        path = tmp_path / "Aufnahme.robot"
        path.write_text(saved["source"])
        (tmp_path / "Beleg.txt").write_bytes(
            Path("apps/web/dist/Beleg.txt").read_bytes()
        )
        subprocess.run(
            ["robot", "-d", str(tmp_path), str(path)], check=True, timeout=35
        )
        test = ExecutionResult(str(tmp_path / "output.xml")).suite.tests[0]
        assert test.passed
        assert [k.name for k in test.body if k.type != "MESSAGE"] == [
            "New Browser",
            "New Context",
            "New Page",
            "Testanmeldung bestätigen",
            "Fill Text",
            "Select Options By",
            "Click",
            "Get Text",
            "Fill Text",
            "Click",
            "Switch Page",
            "Get Text",
            "Upload File By Selector",
            "Promise To Wait For Download",
            "Click",
            "Wait For",
            "Switch Page",
            "Click",
            "Testanmeldung bestätigen",
        ]
        assert "Kunde 8123" in (tmp_path / "output.xml").read_text()


def test_CREATE_003_A01_browser(page):
    page_login(page, "sap")
    pane = page.locator("details").filter(
        has=page.get_by_text("Browserablauf aufzeichnen", exact=True)
    )
    pane.locator("summary").click()
    pane.get_by_role("button", name="Aufnahme beginnen").click()
    expect(pane.get_by_text("Aufzeichnung pausiert")).to_be_visible()
    expect(pane.locator("svg")).to_have_count(0)
    pane.get_by_role("button", name="Testanmeldung bestätigen").click()
    expect(pane.locator("svg rect")).to_have_count(7)
    pane.locator("svg rect").first.click()
    pane.get_by_label("Referenz", exact=True).fill("4711")
    pane.get_by_role("button", name="Wert übernehmen").click()
    expect(pane.get_by_text("1 Aktion")).to_be_visible()
    pane.get_by_role("button", name="Dokumente in neuem Tab öffnen").click()
    pane.get_by_role("button", name="Zum Auftrag zurück").click()
    pane.get_by_role("button", name="Zeichnung · Aktion klären").click()
    expect(pane.get_by_role("alert")).to_contain_text("Nicht reproduzierbar")
    pane.get_by_role("button", name="Entfernen").last.click()
    pane.get_by_label("Wert 1", exact=True).fill("8123")
    pane.get_by_role("button", name="RF-Entwurf speichern").click()
    expect(pane.locator("pre")).to_contain_text("Switch Page")
    expect(pane.locator("pre")).to_contain_text("8123")
