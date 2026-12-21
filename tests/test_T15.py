from hashlib import sha256
from uuid import uuid4

from playwright.sync_api import expect
from test_T02 import client, login
from test_T04 import wait
from test_T07 import open_editor
from test_T09 import page_login
from test_T14 import booking, check, restart

from apps.api.storage import connect


def test_EXEC_030_A02(page):
    with client() as c:
        login(c, "team")
        run = booking(c, "fail-after")
        assert run["result"]["tests"][0]["status"] == "FAIL"
        assert c.get("records").status_code == 403
        key = run["execution_id"]
        login(c, "admin")

        def records():
            return [
                item
                for item in c.get("records").raise_for_status().json()
                if item["execution_id"] == key
            ]

        before = records()
        assert len(before) == 2
        assert {r["application"] for r in before} == {"SAP", "Salesforce"}
        assert all(
            r["target"] == "QS-A"
            and r["run_id"] == run["run_id"]
            and not r["cleared_by"]
            and not r["cleared_at"]
            for r in before
        )
        first, second = before
        assert first["identifier"] != second["identifier"]
        url = f"records/{first['id']}/cleared"
        page_login(page, "admin")
        page.get_by_role("button", name="Erzeugte Daten").click()
        search = page.get_by_role(
            "searchbox", name="System, Kennung, Lauf oder Ausführung"
        )
        search.fill("kein-treffer")
        expect(page.get_by_text("Keine passenden Datensätze.")).to_be_visible()
        search.fill(key)
        expect(page.locator("article")).to_have_count(2)
        row = page.locator("article").filter(has_text=first["identifier"])
        expect(row).to_contain_text(run["run_id"])
        row.get_by_text("Als bereinigt markieren").click()
        row.get_by_text("Bereinigung bestätigen").click()
        expect(page.locator("article")).to_have_count(1)
        page.get_by_label("Nur offene Einträge").uncheck()
        expect(row).to_contain_text("Bereinigt · admin")
        current = records()
        assert second in current
        done = next(item for item in current if item["id"] == first["id"])
        assert done["cleared_by"] == "admin" and done["cleared_at"]
        assert c.put(url).raise_for_status().json() == done
        assert check(run)["confirmed"] == 1
        assert c.get("runs/" + key).json()["result"] == run["result"]
        assert c.put("records/-1/cleared").status_code == 404
        login(c, "team")
        assert c.put(url).status_code == 403
        assert restart(c, run)["operation"]["attempts"] == 1
        login(c, "admin")
        assert records() == current
        with connect() as db:
            assert (
                db.execute(
                    "select count(*) as n from produced_record where identifier=any(%s)",
                    ([r["identifier"] for r in before],),
                ).fetchone()["n"]
                == 2
            )


def test_CREATE_014_A01(page):
    with client() as c:
        login(c, "sap")
        draft = (
            c.post(
                "drafts",
                json={
                    "parent": c.get("catalog").json()["commit"],
                    "suite": "stock",
                    "mode": "step",
                    "value": "9701",
                    "test": "stock-01",
                    "step": "S01",
                },
            )
            .raise_for_status()
            .json()
        )
        open_editor(page, "sap")
        page.get_by_role("button").filter(has_text=draft["revision"][:10]).first.click()
        selection = page.get_by_label("Testumgebung für Probe")
        locked = []

        def inspect_refresh(route):
            locked.append(selection.is_disabled())
            route.continue_()

        page.route("**/api/v1/parameters", inspect_refresh, times=1)
        page.get_by_text("Stand prüfen", exact=True).click()
        expect(
            page.get_by_text("Die Probe reserviert keine Daten.", exact=False)
        ).to_be_visible(timeout=30000)
        button = page.get_by_role("button", name="Probe starten")
        expect(button).to_be_disabled()
        page.get_by_label("Testumgebung für Probe").select_option("Auswahl-A")
        assert locked == [True]
        expect(selection).to_have_value("Auswahl-A")
        expect(button).to_be_enabled()
        with page.expect_response(
            lambda r: r.url.endswith("/probes") and r.request.method == "POST"
        ) as response:
            button.click()
        ticket = response.value.json()
        path = "runs/" + ticket["execution_id"]
        run = wait(c, path)
        assert run["channel"] == "probe" and run["run_id"] == ticket["run_id"]
        assert run["revision"] == draft["revision"] and run["decision_id"] is None
        assert run["result"]["manifest"]["pool"] == "probe"
        assert run["result"]["tests"][0]["status"] == "FAIL"
        expect(page.locator(".summary")).to_contain_text("Probe · stock")
        assert (
            c.post(path + "/restart", json={"request_id": str(uuid4())}).status_code
            == 409
        )
        assert c.get("records").status_code == 403
        expect(page.get_by_text("Erzeugte Daten", exact=True)).to_have_count(0)
        for file in run["result"]["manifest"]["artifacts"]:
            payload = c.get(path + "/files/" + file["path"]).raise_for_status().content
            assert sha256(payload).hexdigest() == file["digest"]
        with connect() as db:
            assert not db.execute(
                "select 1 from reporting.laeufe where lauf=%s", (run["run_id"],)
            ).fetchone()


def test_EXEC_030_A02_cancel():
    import time

    from test_T09 import order

    with client() as c:
        login(c, "admin")
        body = {
            **order(c.get("parameters").json()),
            "suite_id": "order-create",
            "scenario": "delayed",
        }
        key = c.post("runs", json=body).raise_for_status().json()["execution_id"]
        path = "runs/" + key
        initial = c.get(path).json()
        until = time.monotonic() + 20
        while check(initial)["attempts"] == 0 and time.monotonic() < until:
            time.sleep(0.05)
        assert check(initial)["attempts"] == 1
        c.post(path + "/stop").raise_for_status()
        assert wait(c, path)["state"] == "Abgebrochen"
        records = [r for r in c.get("records").json() if r["execution_id"] == key]
        assert len(records) == 2 and not any(r["cleared_by"] for r in records)
