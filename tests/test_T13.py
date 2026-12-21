import subprocess
from pathlib import Path

from leitstand_rf.edit import change, synchronize
from leitstand_rf.source import read_source
from playwright.sync_api import expect
from test_T02 import client, login
from test_T04 import start, wait
from test_T09 import order, page_login

from apps.api.catalog import checkout
from apps.worker.queue import native


def test_EXEC_011_A01_EXEC_014_A01():
    with client() as c:
        login(c, "admin")
        for scenario in ("no-detail", "empty", "warning"):
            path = start(c, scenario)
            run = wait(c, path)
            first, second = run["result"]["tests"][0]["steps"]
            assert first["status"] == "FAIL" and first["check"] == "UI"
            assert second["status"] == "NOT RUN" and second["reaction_ms"] is None
            assert first["reaction_ms"] is None
            assert not run["bindings"]
            xml = c.get(path + "/files/output.xml").raise_for_status().text
            assert "url=http://127.0.0.1:8090/cpi/" not in xml
            if scenario == "no-detail":
                assert "Auftragsfeld fehlt" in xml
            if scenario == "empty":
                assert "Auftragsnummer ist leer" in xml


def test_EXEC_012_A01_EXEC_014_A01_REPORT_010_A01(page):
    page_login(page, "team")
    page.get_by_label("Umgebung").select_option("QS-A")
    page.get_by_label("Szenario", exact=True).select_option("normal")
    page.get_by_text("Test starten", exact=True).click()
    expect(page.get_by_text("PASS · Auftrag prüfen")).to_be_visible(timeout=35000)
    expect(page.locator(".summary")).to_contain_text("Reaktion")
    expect(page.locator(".summary")).to_contain_text("UI.Auftragsnummer gleich NUMBER")
    with client() as c:
        login(c, "team")
        path = "runs/" + page.url.split("#")[-1]
        row = wait(c, path)
        ui, rest = row["result"]["tests"][0]["steps"]
        assert ui["invocation"] == rest["invocation"] == 1
        assert ui["source"] == "id=number" and ui["observed"] == "4711"
        assert ui["id"] == "S01" and rest["id"] == "S02" and rest["check"] == "REST"
        assert rest["status"] == "PASS" and rest["source"] == "S01.Auftragsnummer"
        assert 0 < ui["reaction_ms"] < ui["duration_ms"] - 5800
        assert 0 < rest["reaction_ms"] <= rest["duration_ms"]
        xml = c.get(path + "/files/output.xml").raise_for_status().text
        assert "/cpi/orders/4711" in xml and "/salesforce/customers/K-4711" in xml
        wrong = wait(c, start(c, "wrong-object"))
        first, second = wrong["result"]["tests"][0]["steps"]
        assert first["status"] == "PASS" and second["status"] == "FAIL"
        assert second["observed"] == "0000" and first["observed"] == "4711"
        assert second["reaction_ms"] is None
        # Isolierter REST-Schritt mit positiver Fachantwort ohne Browser.
        ticket = (
            c.post(
                "runs", json={**order(c.get("parameters").json()), "suite_id": "stock"}
            )
            .raise_for_status()
            .json()
        )
        stock = wait(c, "runs/" + ticket["execution_id"])
        check = stock["result"]["tests"][0]["steps"][0]
        assert (
            check["check"] == "REST"
            and check["status"] == "PASS"
            and check["reaction_ms"] > 0
        )


def test_MANAGE_003_A02_REPORT_010_A01(tmp_path: Path):
    with client() as c:
        login(c, "admin")
        head = c.get("catalog").json()["commit"]
        with checkout(head) as root:
            path = root / "suites/bestand.robot"
            # Zwei editierte Stände, derselbe fachliche Schritt.
            for value in ("9100", "1000"):
                change(path, "stock-01", "S01", value)
                synchronize(path)
                meta, _ = read_source(path)
                item = meta.tests[0].steps[0]
                code = subprocess.run(
                    ["robot", "--exitonfailure", "-d", tmp_path, path], check=False
                ).returncode
                actual = native(tmp_path / "output.xml", meta)[0]["steps"][0]
                assert item.keyword == actual["name"] and actual["id"] == item.id
                assert (
                    actual["expected"]
                    == item.expect
                    == "REST.Buchungskreis gleich " + value
                )
                if value == "1000":
                    assert (
                        code == 0
                        and actual["reaction_ms"] > 0
                        and actual["status"] == "PASS"
                    )
                else:
                    assert (
                        code == 1
                        and actual["reaction_ms"] is None
                        and actual["status"] == "FAIL"
                    )


def test_MANAGE_003_A02_signal_catalog():
    import pytest
    from leitstand_rf.measurements import signal

    assert signal("Auftrag lesen", "UI.Auftragsnummer gleich NUMBER") == "UI"
    assert signal("Bestand prüfen", "REST.Buchungskreis gleich 1100") == "REST"
    for keyword, expected in [
        ("Auftrag lesen", "REST.Buchungskreis gleich 1000"),
        ("Bestand prüfen", "REST.Buchungskreis gleich 1"),
        ("Anderes Keyword", "UI.Auftragsnummer gleich NUMBER"),
    ]:
        with pytest.raises(ValueError, match="Erfolgssignal"):
            signal(keyword, expected)
