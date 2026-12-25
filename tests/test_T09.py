import json
import secrets
import subprocess
from uuid import uuid4

from leitstand_rf.plan import Plan
from playwright.sync_api import expect
from test_T02 import client, login
from test_T04 import wait

from apps.api.catalog import checkout
from apps.api.security import vault
from apps.api.storage import connect
from apps.worker.queue import ROOT, receive


def page_login(page, name):
    page.goto("http://api:8000")
    page.get_by_label("Benutzername").fill(name)
    page.get_by_label("Passwort").fill(vault.resolve(name).value)
    page.get_by_role("button", name="Anmelden").click()


def find(config, key):
    return next(r for r in config["rows"] if r["key"] == key)


def order(config, suffix="A"):
    row = find(config, "Auswahl-" + suffix)
    return {
        "request_id": str(uuid4()),
        "scenario": "normal",
        "settings_revision": config["revision"],
        "selection": {
            k: row[k]
            for k in ("environment", "company", "organization", "channel", "division")
        },
    }


def stored(key):
    with connect() as db:
        return Plan.model_validate(
            db.execute(
                "select plan from execution where execution_id=%s", (key,)
            ).fetchone()["plan"]
        )


def test_EXEC_017_A01_EXEC_018_A01_EXEC_033_A01():
    with client() as c:
        login(c, "admin")
        before = c.get("parameters").raise_for_status().json()
        first = order(before)
        ticket = c.post("runs", json=first).raise_for_status().json()
        key = ticket["execution_id"]
        path = "runs/" + key
        wait(c, path, "view")
        region = find(before, "Region")
        region["app"] = "Salesforce"
        change = {"parent": before["revision"], "item": region}
        after = c.put("parameters", json=change).raise_for_status().json()
        assert c.put("parameters", json=change).status_code == 409
        assert c.post("runs", json=first).json() == ticket
        assert (
            c.post(
                "runs", json={**first, "selection": order(after, "B")["selection"]}
            ).status_code
            == 409
        )
        assert c.post("runs", json=order(before)).status_code == 409
        result = wait(c, path)
        plan = stored(key)
        assert (
            plan.inputs.revision == before["revision"]
            and plan.inputs.parameters[0].app == "SAP"
        )
        assert (
            result["variant"]["number"] == "4711"
            and result["result"]["tests"][0]["status"] == "PASS"
        )
        xml = c.get(path + "/files/output.xml").raise_for_status().text
        assert "K-4711" in xml and "K-8123" not in xml
        second = c.post("runs", json=order(after, "B")).raise_for_status().json()
        new = wait(c, "runs/" + second["execution_id"])
        p2 = stored(second["execution_id"])
        assert (
            p2.inputs.revision == after["revision"]
            and p2.inputs.parameters[0].app == "Salesforce"
        )
        assert (
            new["variant"]["number"] == "8123"
            and new["result"]["tests"][0]["status"] == "PASS"
        )
        xml = (
            c.get("runs/" + second["execution_id"] + "/files/output.xml")
            .raise_for_status()
            .text
        )
        assert "K-8123" in xml and "K-4711" not in xml
        assert all(con.target == "http://qs-b:8000" for con in p2.inputs.connections)
        for run, snapshot in ((result, plan), (new, p2)):
            assert run["variant_id"].endswith("/00")
            assert all(
                run[k] == run["result"]["manifest"][k]
                for k in ("run_id", "execution_id", "suite_id", "variant_id")
            )
            with connect() as db:
                receive(db, snapshot, ROOT / run["execution_id"])
                assert (
                    db.execute(
                        "select count(*) as n from outcome where execution_id=%s",
                        (run["execution_id"],),
                    ).fetchone()["n"]
                    == 1
                )


def test_EXEC_017_A02_ACCESS_002_A02(page):
    page_login(page, "admin")
    page.get_by_text("Parameter verwalten").click()
    app = "Testapp" + secrets.token_hex(3)
    page.get_by_text("Eintrag anlegen").click()
    page.get_by_label("Kennung", exact=True).fill(app)
    page.get_by_label("Bezeichnung", exact=True).fill("Zusatzanwendung " + app)
    page.get_by_label("Anwendungsversion").fill("1.0")
    page.get_by_text("Zuordnung prüfen").click()
    expect(page.get_by_role("status")).to_contain_text("gültig")
    page.get_by_text("In Git speichern").click()
    expect(page.get_by_role("status")).to_contain_text("versioniert")
    row = page.locator("article").filter(has_text=app)
    row.get_by_text("Bearbeiten").click()
    page.get_by_label("Aktiv", exact=True).uncheck()
    page.get_by_text("In Git speichern").click()
    expect(row).to_contain_text("Deaktiviert")
    picker = page.get_by_role("group", name="Bereich", exact=True)
    for key in (
        "Umgebungen",
        "Zielverbindungen",
        "Loginprofile",
        "Vertriebsbereiche",
        "Parameter",
    ):
        category = picker.get_by_role("button", name=key)
        category.click()
        expect(category).to_have_attribute("aria-pressed", "true")
        expect(page.locator("article").first).to_be_visible()
    with client() as admin, client() as sap:
        login(admin, "admin")
        login(sap, "sap")
        cfg = admin.get("parameters").json()
        restricted = sap.get("parameters").json()
        assert "reference" not in str(restricted) and "signal" not in str(restricted)
        assert "Login-SAP-B" in cfg["dependencies"]["SAP-B"]
        item = find(cfg, "Login-SAP-A")
        for field, value in (
            ("reference", "sim-B"),
            ("connection", "SAP-B"),
            ("identity", "http://qs-b:8000"),
            ("signal", "Testkonto QS-B"),
        ):
            change = {"parent": cfg["revision"], "item": {**item, field: value}}
            assert admin.put("parameters", json=change).status_code == 422
            assert sap.put("parameters", json=change).status_code == 403
        with checkout(cfg["revision"]) as root:
            assert not find(json.loads((root / "settings.json").read_text()), app)[
                "enabled"
            ]


def test_EXEC_019_A01_EXEC_022_A01(page):
    page_login(page, "team")
    expect(page.get_by_text("Parameter verwalten")).to_have_count(0)
    page.get_by_label("Umgebung").select_option("QS-B")
    search = page.get_by_label("Kennung oder Bezeichnung")
    search.fill("fehlt")
    expect(page.get_by_text("Test starten")).to_be_disabled()
    search.fill("Vertrieb B")
    expect(page.get_by_label("Buchungskreis")).to_have_value("1000")
    expect(page.get_by_label("Vertriebsbereich")).to_have_value("Auswahl-B")
    expect(page.get_by_text("Test starten")).to_be_enabled()
    with client() as c:
        login(c, "admin")
        cfg = c.get("parameters").json()
        req = order(cfg)
        req["selection"]["division"] = "0"
        with connect() as db:
            initial = db.execute("select count(*) as n from execution").fetchone()
        response = c.post("runs", json=req)
        assert (
            response.status_code == 422
            and "1000/1100/01/0" in response.json()["detail"]
        )
        with checkout(cfg["revision"]) as tree:
            args = [
                "python",
                "-m",
                "leitstand_rf.variants",
                tree / "settings.json",
                cfg["revision"],
                json.dumps(req["selection"]),
                "SAP",
            ]
            result = subprocess.run(args, capture_output=True, text=True, check=False)
            assert (
                result.returncode == 1
                and result.stderr.strip() == response.json()["detail"]
            )
            args[-2] = json.dumps(order(cfg)["selection"])
            assert "DIVISION:00" in json.loads(subprocess.check_output(args))
        with connect() as db:
            assert (
                db.execute("select count(*) as n from execution").fetchone() == initial
            )


def test_EXEC_019_A01_single_area(page):
    with client() as c:
        login(c, "admin")
        cfg = c.get("parameters").json()
        env = "Lokal" + secrets.token_hex(3)
        for item in [
            {
                "kind": "environment",
                "key": env,
                "title": "Lokale Prüfung",
                "site": "QS-A",
            },
            {
                **find(cfg, "Auswahl-A"),
                "key": env + "Area",
                "environment": env,
                "organization": "100",
                "channel": "10",
                "division": "00",
            },
        ]:
            cfg = (
                c.put(
                    "parameters",
                    json={"parent": cfg["revision"], "item": item, "create": True},
                )
                .raise_for_status()
                .json()
            )
        page_login(page, "team")
        page.get_by_label("Umgebung").select_option(env)
        expect(page.get_by_label("Buchungskreis")).to_have_value("1000")
        expect(
            page.get_by_label("Vertriebsbereich").locator("option:checked")
        ).to_have_text("100 / 10 / 00")
        req = order(cfg)
        req["selection"].update(environment=env, organization="100", channel="10")
        assert c.post("runs", json=req).status_code == 422
