import subprocess
from concurrent.futures import ThreadPoolExecutor

import pytest
from leitstand_rf.edit import change
from leitstand_rf.source import read_source
from playwright.sync_api import expect
from test_T02 import client, login

from apps.api.catalog import checkout
from apps.api.security import vault
from apps.worker.queue import native


def open_editor(page, name):
    page.goto("http://api:8000")
    page.get_by_label("Benutzername").fill(name)
    page.get_by_label("Passwort").fill(vault.resolve(name).value)
    page.get_by_role("button", name="Anmelden").click()
    page.get_by_role("button", name="Entwürfe").click()


def test_MANAGE_003_A01(page):
    open_editor(page, "admin")
    page.get_by_text("Neu · stock", exact=True).click()
    editor = page.get_by_label("RF-Datei")
    expect(editor).to_be_visible()
    with client() as c:
        login(c, "admin")
        head = c.get("catalog").json()["commit"]
        source = (
            c.get(f"drafts/new/stock?parent={head}").raise_for_status().json()["source"]
        )
        text = source.replace("    S01", "    S01    2000    # bleibt")
        editor.click()
        page.keyboard.press("Control+a")
        page.keyboard.insert_text(text)
        page.get_by_text("Datei speichern").click()
        expect(
            page.get_by_text(
                "S01 · Bestand prüfen · REST.Buchungskreis gleich 2000", exact=True
            )
        ).to_be_visible()
        row = c.get("drafts").json()[0]
        doc = c.get("drafts/" + row["id"]).raise_for_status().json()
        assert doc["source"] == text and "+    Bestand prüfen" in doc["diff"]
        with checkout(doc["revision"]) as root:
            assert (root / "suites/bestand.robot").read_text() == text
        page.get_by_text("Liste neu laden").click()
        page.get_by_text(row["revision"][:10], exact=False).first.click()
        expect(page.get_by_label("Sollwert S01")).to_have_value("2000")
        # Ein Syntaxfehler bleibt korrigierbar.
        bad = c.post(
            "drafts",
            json={
                "draft_id": row["id"],
                "parent": row["revision"],
                "suite": "stock",
                "mode": "source",
                "value": "*** Fehler ***\n",
            },
        )
        assert bad.raise_for_status().json()["problem"]
        assert c.get("catalog").json()["commit"] == head


def test_MANAGE_010_A01(page):
    open_editor(page, "sap")
    page.get_by_text("Neu · customers", exact=True).click()
    expect(page.get_by_role("alert")).to_contain_text("nicht zugeordnet")
    page.get_by_text("Neu · stock", exact=True).click()
    expect(page.get_by_label("RF-Datei")).to_have_count(0)
    page.get_by_label("Sollwert S01").fill("2000")
    page.get_by_text("Schritt speichern").click()
    page.get_by_role("button", name="Stand prüfen", exact=True).click()
    expect(page.get_by_role("button", name="Stand prüfen", exact=True)).to_be_disabled()
    expect(page.get_by_role("status")).to_contain_text(
        "Prüfung bestanden", timeout=20000
    )
    page.get_by_text("Beim Admin einreichen").click()
    expect(page.get_by_role("heading", name="stock · Eingereicht")).to_be_visible()
    with client() as c, client() as admin:
        login(c, "sap")
        login(admin, "admin")
        item = c.get("drafts").json()[0]
        assert item["submitted"] == item["revision"]
        path = "drafts/" + item["id"]
        assert admin.get(path).json()["validation"]["status"] == "passed"
        assert c.get("catalog").json()["commit"] == item["base"] != item["revision"]
        edit = {
            "draft_id": item["id"],
            "parent": item["revision"],
            "suite": "stock",
            "mode": "source",
            "value": "test",
        }
        assert c.post("drafts", json=edit).status_code == 403
        edit.update(mode="step", test="stock-01", step="S01")
        with ThreadPoolExecutor(2) as pool:
            results = list(
                pool.map(
                    lambda pair: (
                        pair[0]
                        .post("drafts", json={**edit, "value": pair[1]})
                        .status_code
                    ),
                    [(c, "1100"), (admin, "2100")],
                )
            )
        assert sorted(results) == [200, 409]
        current = c.get(path).json()
        assert (
            not current["submitted"]
            and not current["validation"]
            and len(current["contributors"]) == 2
        )
        assert (
            c.post(path + "/submit", json={"revision": current["revision"]}).status_code
            == 409
        )


def test_MANAGE_003_A02(tmp_path):
    with client() as c:
        login(c, "admin")
        base = c.get("catalog").json()["commit"]
        data = {
            "parent": base,
            "suite": "stock",
            "mode": "step",
            "value": "2000",
            "test": "stock-01",
            "step": "S01",
        }
        draft = c.post("drafts", json=data).raise_for_status().json()
        with checkout(draft["revision"]) as root:
            path = root / "suites/bestand.robot"
            meta, imports = read_source(path)
            step = meta.tests[0].steps[0]
            assert step.expect.endswith("2000") and imports
            status = subprocess.run(["robot", "-d", tmp_path, path], check=False)
            report = native(tmp_path / "output.xml")[0]["steps"][0]
            assert report["id"] == step.id and report["name"] == step.keyword
            assert (
                report["duration_ms"] > 0
                and report["status"] == "FAIL"
                and status.returncode == 1
            )
            path.write_text(
                path.read_text().replace("    2000", "    2000    # Kommentar")
            )
            old = path.read_bytes()
            change(path, "stock-01", "S01", "1000")
            assert path.read_bytes() == old.replace(b"2000", b"1000")
            path = root / "suites/vertrieb/auftrag.robot"
            for file in [path, path.with_suffix(".json")]:
                file.write_text(file.read_text().replace("S02", "S01"))
            with pytest.raises(ValueError, match="Schritt"):
                read_source(path)
