import secrets
import time
from pathlib import Path
from uuid import uuid4

import httpx
from playwright.sync_api import expect
from test_T02 import client, login
from test_T04 import live, start, wait
from test_T07 import open_editor

from apps.api.security import vault
from apps.api.storage import connect


def draft(c, value, suite="stock", previous=None):
    head = c.get("catalog").json()["commit"]
    data = {
        "parent": head,
        "suite": suite,
        "mode": "step",
        "value": value,
        "test": "stock-01",
        "step": "S01",
    }
    if previous:
        data.update(parent=previous["revision"], draft_id=previous["id"])
    row = c.post("drafts", json=data).raise_for_status().json()
    url = "drafts/" + row["id"]
    c.post(url + "/validate", json={"revision": row["revision"]}).raise_for_status()
    for _ in range(75):
        row = c.get(url).raise_for_status().json()
        if row["validation"]["status"] not in ("running", "queued"):
            break
        time.sleep(0.3)
    assert row["validation"]["status"] == "passed"
    return row


def decide(c, row, operation):
    return c.post(
        "releases/" + row["id"], json={"action": operation, "revision": row["revision"]}
    )


def submit(c, row):
    c.post(
        f"drafts/{row['id']}/submit", json={"revision": row["revision"]}
    ).raise_for_status()


def order(c, suite):
    return c.post(
        "runs",
        json={"suite_id": suite, "scenario": "normal", "request_id": str(uuid4())},
    )


def test_MANAGE_011_A01_ACCESS_002_A02(page):
    with client() as sap, client() as admin:
        login(sap, "sap")
        login(admin, "admin")
        item = draft(sap, "2000")
        submit(sap, item)
        assert decide(sap, item, "activate").status_code == 403
        assert decide(sap, item, "approve").status_code == 403
        assert decide(admin, item, "activate").status_code == 409
        assert (
            sap.put(
                "releases/labels", json={"code": "draft", "label": "Aktiv"}
            ).status_code
            == 403
        )
        open_editor(page, "admin")
        page.get_by_role(
            "button", name=f"stock · sap · {item['revision'][:10]} · Eingereicht"
        ).click()
        expect(page.get_by_text("Änderungen zur Basis")).to_be_visible()
        page.get_by_text("Freigeben", exact=True).click()
        expect(page.get_by_label("Entscheidungen")).to_contain_text("Freigegeben")
        page.get_by_text("Stand aktivieren", exact=True).click()
        expect(page.get_by_label("Entscheidungen")).to_contain_text("Aktiviert")
        page.get_by_role("navigation", name="Hauptmenü").get_by_role(
            "button", name="Testläufe", exact=True
        ).click()
        page.get_by_label("Aktive Suite").select_option("stock")
        page.get_by_text("Test starten").click()
        expect(page.get_by_text("FAIL · Zuordnung prüfen", exact=True)).to_be_visible(
            timeout=14000
        )
        expect(page.get_by_text("stock · Git " + item["revision"])).to_be_visible()
        assert order(sap, "customers").status_code == 409


def test_MANAGE_012_A01_MANAGE_015_A01():
    with client() as c:
        login(c, "admin")
        previous = c.get("catalog").json()["commit"]
        item = draft(c, "1000")
        running = start(c, "normal")
        old = wait(c, running, "view")
        accepted = order(c, "stock").raise_for_status().json()
        response = decide(c, item, "activate").raise_for_status().json()
        assert c.get(running).json()["revision"] == old["revision"]
        assert wait(c, running)["result"]["manifest"]["commit"] == old["revision"]
        first = wait(c, "runs/" + accepted["execution_id"])
        assert first["revision"] == first["result"]["manifest"]["commit"] == previous
        current = order(c, "stock").raise_for_status().json()
        new = wait(c, "runs/" + current["execution_id"])
        assert new["result"]["manifest"]["commit"] == item["revision"]
        assert new["result"]["tests"][0]["status"] == "PASS"
        switch = {"decision_id": response["seq"], "enabled": False}
        off = c.post("releases/switch", json=switch).raise_for_status().json()
        assert (
            order(c, "stock").status_code == 409
            and c.post("releases/switch", json=switch).status_code == 409
        )
        c.post(
            "releases/switch", json={"decision_id": off["seq"], "enabled": True}
        ).raise_for_status()


def test_MANAGE_014_A01_MANAGE_014_A02():
    with client() as sap, client() as admin:
        login(sap, "sap")
        login(admin, "admin")
        row = draft(sap, "1100")
        submit(sap, row)
        decide(admin, row, "approve").raise_for_status()
        later = draft(admin, "2100", previous=row)
        assert later["author"] == "sap" and [
            a["actor"] for a in later["contributors"]
        ] == ["sap", "admin"]
        assert decide(admin, row, "activate").status_code == 409
        submit(sap, later)
        admin.put(
            "releases/labels", json={"code": "approved", "label": "Vorgemerkt"}
        ).raise_for_status()
        assert decide(admin, later, "activate").status_code == 409
        decide(admin, later, "return").raise_for_status()
        assert decide(admin, later, "activate").status_code == 409
        submit(sap, later)
        decide(admin, later, "approve").raise_for_status()
        records = admin.get("releases/audit/" + row["id"]).json()
        assert [r["action"] for r in records] == ["approve", "return", "approve"]
        assert (
            records[0]["revision"] == row["revision"]
            and records[-1]["revision"] == later["revision"]
        )
        from leitstand_rf.catalog import inspect_tree

        from apps.api.catalog import checkout
        from apps.runner.validate import validate

        shared = "resources/basis.resource"
        expected = records[-1]["manifest"]["resources"][shared]
        with checkout(later["revision"]) as root:
            with (root / shared).open("a") as resource:
                resource.write("\n# Lokale Änderung nach Freigabe\n")
            affected = [
                suite
                for suite in inspect_tree(root)["suites"]
                if shared in suite["resources"]
            ]
            assert {s["id"] for s in affected} == {"stock", "sales-orders"}
            assert all(s["resources"][shared] != expected for s in affected)
            assert validate(root) == "policy"
        assert (
            sap.post(
                "catalog",
                json={
                    "operation": "resource",
                    "parent": row["base"],
                    "target": "stock",
                    "value": "v2",
                },
            ).status_code
            == 403
        )
        tree = admin.get("catalog").json()
        value = (
            "v1"
            if "resources/v2/auftrag.resource"
            in next(s for s in tree["suites"] if s["id"] == "stock")["resources"]
            else "v2"
        )
        admin.post(
            "catalog",
            json={
                "operation": "resource",
                "parent": row["base"],
                "target": "stock",
                "value": value,
            },
        ).raise_for_status()
        assert decide(admin, later, "activate").status_code == 409
        assert not any(
            v["revision"] == later["revision"]
            for v in admin.get("releases").json()["versions"]
        )


def test_ACCESS_003_A02_ACCESS_002_A03_EXEC_032_A02_EXEC_032_A05_EXEC_032_A12(page):
    with client() as owner, client() as sap, client() as admin:
        login(owner, "team")
        login(sap, "sap")
        login(admin, "admin")
        assert order(sap, "order-demo").status_code == 403
        url = start(owner, "normal")
        run = wait(owner, url, "view")
        conn = str(uuid4())
        assert live(owner, run, "take", conn).is_success
        assert live(sap, run, "frame", conn).status_code == 403
        assert live(admin, run, "take", str(uuid4())).status_code == 409
        assert sap.post(url + "/stop").status_code == 403
        who = owner.get("session").json()
        try:
            admin.put("users", json={**who, "apps": ["SAP"]}).raise_for_status()
            assert live(owner, run, "frame", conn).status_code == 403
            assert owner.post(url + "/stop").status_code == 403
            assert sap.get(url).is_success
            admin.post(url + "/stop").raise_for_status()
            assert wait(admin, url)["state"] == "Abgebrochen"
        finally:
            admin.put("users", json=who).raise_for_status()
        url = start(owner, "mfa")
        run = wait(owner, url, "login")
        assert live(admin, run, "login", conn).status_code == 403
        assert live(sap, run, "login", conn).status_code == 403
        assert live(owner, run, "login", conn).is_success
        assert owner.post(url + "/stop").is_success
        assert wait(admin, url)["state"] == "Abgebrochen"
        page.goto("http://api:8000")
        page.get_by_label("Benutzername").fill("team")
        page.get_by_label("Passwort").fill(vault.resolve("team").value)
        page.get_by_role("button", name="Anmelden").click()
        page.get_by_label("Szenario").select_option("mfa")
        page.get_by_text("Test starten").click()
        expect(page.get_by_text("Jetzt anmelden")).to_be_visible(timeout=13000)
        page.get_by_text("Abbrechen", exact=True).click()
        expect(page.get_by_text("Manueller Abbruch", exact=True)).to_be_visible(
            timeout=13000
        )


def connect_report(email, password):
    api = httpx.Client(
        base_url="http://metabase:3000/api/"
        if email.endswith("@service.invalid")
        else "http://reportproxy:3000/api/",
        timeout=20,
    )
    response = api.post("session", json={"username": email, "password": password})
    response.raise_for_status()
    api.headers["X-Metabase-Session"] = response.json()["id"]
    from contextlib import closing

    return closing(api)


def credentials(c, name):
    data = c.post("reports/" + name + "/password").raise_for_status().json()
    return connect_report(**data)


def check_report(api, card):
    identity = api.get("user/current").raise_for_status().json()
    assert not identity["is_superuser"]
    path = "card/" + str(card)
    meta = api.get(path).raise_for_status().json()
    assert meta["name"] == "Testläufe"
    assert api.post(path + "/query", json={}).raise_for_status().json()["data"]["rows"]
    db = meta["database_id"]
    table = meta["dataset_query"]["stages"][0]["source-table"]
    fields = (
        api.get(f"table/{table}/query_metadata").raise_for_status().json()["fields"]
    )
    state = next(f["id"] for f in fields if f["name"] == "zustand")
    query = {
        "type": "query",
        "database": db,
        "query": {
            "source-table": table,
            "filter": ["=", ["field", state, None], "Abgeschlossen"],
        },
    }
    result = api.post("dataset", json=query).raise_for_status().json()
    rows = result["data"]["rows"]
    assert rows and all("Abgeschlossen" in row for row in rows)
    assert (
        api.post(
            "dataset",
            json={"type": "native", "database": db, "native": {"query": "SELECT 1"}},
        ).status_code
        == 403
    )
    csv = api.post(path + "/query/csv").raise_for_status().text
    assert (
        "Abgeschlossen" in csv and "Passwort" not in csv and "password_hash" not in csv
    )
    return csv


def test_REPORT_004_A02(page):
    with client() as c:
        login(c, "admin")
        card = c.get("reports").json()["url"].split("/")[-1]
        name = "auswertung" + secrets.token_hex(3)
        c.put(
            "users",
            json={
                "name": name,
                "role": "Fachanwender",
                "apps": [],
                "password": secrets.token_urlsafe(26),
                "active": True,
            },
        ).raise_for_status()
        with credentials(c, "admin") as first, credentials(c, name) as second:
            assert check_report(first, card) == check_report(second, card)
            for account in (first, second):
                page.context.clear_cookies()
                page.context.add_cookies(
                    [
                        {
                            "name": "metabase.SESSION",
                            "value": account.headers["X-Metabase-Session"],
                            "url": "http://reportproxy:3000",
                            "httpOnly": True,
                        }
                    ]
                )
                page.goto("http://reportproxy:3000/question/" + card)
                expect(
                    page.get_by_text("Abgeschlossen", exact=True).first
                ).to_be_visible(timeout=30000)
            page.context.clear_cookies()
        assert httpx.get("http://reportproxy:3000/api/card/" + card).status_code == 401
        assert (
            httpx.post(
                "http://reportproxy:3000/api/card/" + card + "/query/csv"
            ).status_code
            == 401
        )
        page.goto("http://reportproxy:3000/question/" + card)
        page.wait_for_url("**/auth/login**", timeout=30000)
        expect(page.get_by_role("textbox").first).to_be_visible(timeout=10000)


def test_REPORT_004_A03():
    import pytest

    from apps.accounts import TECH
    from apps.api.report_skill import ReportSkill

    with client() as c, client() as viewer:
        login(c, "admin")
        login(viewer, "sap")
        assert viewer.post("reports/sap/password").status_code == 403
        who = {
            "name": "metatest" + secrets.token_hex(3),
            "role": "Fachanwender",
            "apps": [],
            "active": True,
        }
        c.put(
            "users", json={**who, "password": secrets.token_urlsafe(26)}
        ).raise_for_status()
        card = c.get("reports").json()["url"].split("/")[-1]
        with credentials(c, who["name"]) as api:
            assert api.get("card/" + card).status_code == 200
            c.put("users", json={**who, "active": False}).raise_for_status()
            assert api.get("card/" + card).status_code in (401, 403)
            assert c.post("reports/" + who["name"] + "/password").status_code == 404
        c.put("users", json=who).raise_for_status()
        with credentials(c, who["name"]) as api:
            assert api.get("card/" + card).status_code == 200
        with connect_report(TECH, Path("/run/secrets/mb_reader").read_text()) as reader:
            check_report(reader, card)

            class Probe:
                principal = reader.get("user/current").json()["email"]

                def invoke(self, tool, arguments):
                    raise AssertionError("Schreibwerkzeug würde aufgerufen")

            skill = ReportSkill(Probe())
            with pytest.raises(PermissionError):
                skill.query("create_card", {"id": int(card)})
        with connect() as db:
            for table in ("execution", "account", "audit", "portal_session", "outcome"):
                assert not db.execute(
                    "select has_table_privilege('reporting',%s,'select') as allowed",
                    (table,),
                ).fetchone()["allowed"]
