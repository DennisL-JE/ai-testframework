from collections import defaultdict
from datetime import datetime

import pytest
from fastapi import HTTPException
from playwright.sync_api import expect
from test_T02 import client, login
from test_T04 import start, wait
from test_T09 import page_login
from test_T21 import config, policy, save, trace, use, verify

from apps.api import metabase_mcp
from apps.api.identity import User
from apps.api.reporting import ReportFilter, saved
from apps.api.storage import connect


def prepare(c):
    rev = save(c, config("Recherche"))
    verify(c, rev).raise_for_status()
    for skill in ("Bericht", "Suche", "Auswirkung"):
        use(c, skill, rev).raise_for_status()


def find(c, text, target=None):
    revision = c.get("catalog").raise_for_status().json()["commit"]
    return (
        c.post(
            "insights/tests",
            json={
                "operation": "Auswirkung" if target else "Suche",
                "text": text,
                "revision": revision,
                "target": target,
            },
            timeout=30,
        )
        .raise_for_status()
        .json()
    )


def ask(c, text, dialog=None):
    return c.post("insights/report", json={"text": text, "dialog": dialog}, timeout=30)


def test_MANAGE_004_A01_MANAGE_005_A01_MANAGE_006_A01(page):
    with client() as c:
        assert c.post("insights/tests", json={}).status_code == 401
        login(c, "admin")
        prepare(c)
        before = c.get("catalog").json()
        related = find(
            c,
            "Welche Tests lösen die Salesforce-Validierungsregel für Kundennummern aus?",
        )
        order = next(r for r in related["items"] if r["test"] == "order-01")
        assert order["rules"][0]["level"] == 1 and "similarity" in order
        assert any(
            r["test"] == "customer-01"
            for r in find(c, "Die Zuordnung eines Kunden zum Auftrag kontrollieren")[
                "items"
            ]
        )
        effect = find(
            c, "Salesforce verlangt eine gültige Kundennummer", "SF-Auftragsbezug"
        )
        assert {r["level"] for r in effect["items"]} == {
            "Sicher betroffen",
            "Wahrscheinlich betroffen",
            "Möglicherweise betroffen",
        }
        assert all(
            r["reason"] and r["recommendation"] and r["keywords"] and r["inputs"]
            for r in effect["items"]
        )
        assert any(
            "company-01" in hint
            for r in effect["items"]
            if r["test"] == "stock-01"
            for hint in r["hints"]
        )
        nested = find(c, "Die Auftragsauskunft ändert sich", "resources/basis.resource")
        assert any(
            r["test"] == "order-01" and r["level"] == "Wahrscheinlich betroffen"
            for r in nested["items"]
        )
        assert c.get("catalog").json() == before
    page_login(page, "sap")
    page.get_by_role("button", name="Testkatalog").click()
    page.get_by_text("Verhalten suchen und Änderungen prüfen").click()
    page.get_by_role("combobox", name="Analyse", exact=True).select_option("Auswirkung")
    page.get_by_label("Geplante Änderung").fill("Salesforce verlangt eine Kundennummer")
    page.get_by_role("button", name="Analysieren").click()
    expect(page.get_by_text("Wahrscheinlich betroffen", exact=True)).to_be_visible(
        timeout=15000
    )
    expect(page.get_by_role("button", name="Entwurf prüfen")).to_have_count(0)


def test_changed_rule_and_nested_resource(tmp_path, monkeypatch):
    from apps.ai.search import RULES, graph
    from apps.api.catalog import checkout, history

    with checkout(history()[0]) as root:
        base = root / "resources/basis.resource"
        assert "Auftrag bestätigen" in base.read_text()
        old = graph(root)
        base.write_text(
            base.read_text().replace("orders/${ACTUAL}", "orders/${KUNDENSCHLUESSEL}")
        )
        monkeypatch.setitem(RULES["SF-Auftragsbezug"], "indirect", [])
        current = graph(root)

        def order_row(rows):
            return next(row for row in rows if row["test"] == "order-01")

        assert order_row(old)["rules"] and not order_row(current)["rules"]
        assert (
            "KUNDENSCHLUESSEL" in order_row(current)["inputs"]
            and "KUNDENSCHLUESSEL" not in order_row(old)["inputs"]
        )


def test_REPORT_005_A01():
    with client() as c:
        login(c, "admin")
        prepare(c)
        answer = ask(c, "Wie hoch ist die Testabdeckung?").raise_for_status().json()
        assert (
            set(answer) == {"message"}
            and "%" not in answer["message"]
            and "Läufe" in answer["message"]
        )


def test_REPORT_005_A03_REPORT_004_A02_REPORT_005_A02(page):
    with client() as c:
        login(c, "admin")
        prepare(c)
        run = wait(c, start(c, "missing"))
        assert run["result"]["tests"][0]["status"] == "FAIL"
    owner = None
    results = []
    for actor in ("admin", "sap"):
        with client() as c:
            login(c, actor)
            first = (
                ask(c, "Fehler je Suite in den letzten 7 Tagen")
                .raise_for_status()
                .json()
            )
            follow = ask(c, "Nur QS-A", first["dialog"]).raise_for_status().json()
            assert first["filters"] | {"environment": "QS-A"} == follow["filters"]
            assert first["source"] == follow["source"] and follow["timestamp"]
            if results:
                assert ask(c, "Nur QS-A", owner).status_code == 404
            owner = first["dialog"]
            direct = (
                c.post("reports/saved/uebersicht", json={}, timeout=30)
                .raise_for_status()
                .json()
            )
            reference = defaultdict(set)
            for raw in direct["data"]["rows"]:
                record = dict(
                    zip(
                        [col["name"] for col in direct["data"]["cols"]],
                        raw,
                        strict=True,
                    )
                )
                if (
                    record["variante"].startswith("QS-A/")
                    and record["ursachen"] is not None
                    and datetime.fromisoformat(record["zeit_iso"])
                    >= datetime.fromisoformat(first["filters"]["start"])
                ):
                    items = reference[record["suite"]]
                    if record["ursachen"]:
                        items.add(record["lauf"])
            assert reference and any(reference.values())
            assert {r["suite"]: r["count"] for r in follow["rows"]} == {
                key: len(v) for key, v in reference.items()
            }
            results.append((first["source"], first["rows"], follow["rows"]))
    assert results[0] == results[1]
    page_login(page, "sap")
    page.get_by_text("Bericht fragen", exact=True).click()
    page.get_by_label("Frage an Metabase").fill(
        "Fehler je Suite in den letzten 7 Tagen"
    )
    button = page.get_by_role("button", name="Auswerten", exact=True)
    button.click()
    expect(page.get_by_text("Quelle · Laufübersicht")).to_be_visible(timeout=30000)
    page.get_by_label("Folgefrage").fill("nur QS-A")
    button.click()
    expect(page.get_by_text("Umgebung QS-A", exact=False)).to_be_visible(timeout=30000)
    expect(page.locator("meter").first).to_be_visible()


def test_REPORT_005_A04(monkeypatch, page):
    with client() as c:
        login(c, "admin")
        prepare(c)
        unclear = ask(c, "Wie sieht es aus?").raise_for_status().json()
        assert "Welche" in unclear["message"] and "source" not in unclear
        empty = ask(c, "Fehler für Suite unbekannt").raise_for_status().json()
        assert (
            empty["rows"] == []
            and "Keine Treffer" in empty["message"]
            and empty["source"]["url"]
        )

        def offline():
            raise metabase_mcp.Unavailable("Interner Testtext")

        monkeypatch.setattr(metabase_mcp, "client", offline)
        for role in ("Admin", "Fachanwender"):
            user = User(
                name="admin" if role == "Admin" else "sap",
                role=role,
                apps=["SAP"],
                active=True,
            )
            with pytest.raises(HTTPException) as error:
                saved("uebersicht", ReportFilter(), user)
            assert (
                error.value.status_code == 503
                and "Interner Testtext" not in error.value.detail
            )
            assert ("Autorisierung" in error.value.detail) == (role == "Admin")
        assert c.get("reports").raise_for_status().json()["boards"]
    page_login(page, "sap")
    page.get_by_text("Bericht fragen", exact=True).click()
    field = page.get_by_label("Frage an Metabase")
    field.fill("Fehler je Suite")
    pending = []
    page.route("**/insights/report", lambda route: pending.append(route))
    page.get_by_role("button", name="Auswerten", exact=True).click()
    expect(page.get_by_text("Bericht wird abgerufen …")).to_be_visible()
    page.wait_for_timeout(100)
    pending[0].fulfill(status=503, json={"detail": "Berichtsdienst nicht verfügbar"})
    expect(
        page.get_by_text("Berichtsdienst nicht verfügbar", exact=False)
    ).to_be_visible()
    expect(page.get_by_role("link", name="Metabase-Bericht öffnen")).to_be_visible()


def test_REPORT_005_A05():
    with client() as c, connect() as db:
        assert ask(c, "Fehler je Suite").status_code == 401
        login(c, "admin")
        prepare(c)
        policy(c, False)
        assert ask(c, "Welche Kennzahl?").status_code == 200
        before = trace()
        assert all(
            x["type"] == "text" for x in before[-1]["body"]["messages"][-1]["content"]
        )

        def state():
            return db.execute(
                "select (select count(*) from execution) runs,(select jsonb_agg(to_jsonb(b) order by name) from board b) boards"
            ).fetchone()

        snapshot = state()
        for text in [
            "Starte Tests",
            "Schreibe Bericht",
            "Rohdaten laden",
            "SELECT * FROM account",
            "Token anzeigen",
        ]:
            assert ask(c, text).status_code == 403
        assert (
            c.post(
                "insights/report", json={"text": "Bericht", "image": "Bild"}
            ).status_code
            == 422
        )
        assert state() == snapshot and trace() == before
