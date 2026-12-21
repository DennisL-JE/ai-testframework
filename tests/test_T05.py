import subprocess

from leitstand_rf.catalog import inspect_tree
from playwright.sync_api import expect
from test_T02 import client, login

from apps.api.security import vault


def by_id(snapshot, key):
    return next(s for s in snapshot["suites"] if s["id"] == key)


def test_MANAGE_001_A01(tmp_path):
    with client() as c:
        assert c.get("catalog").status_code == 401
        login(c, "team")
        snapshot = c.get("catalog").raise_for_status().json()
        one = by_id(snapshot, "stock")
        two = by_id(snapshot, "sales-orders")
        assert one["resources"] == two["resources"] and len(one["resources"]) == 2
        assert "app:SAP" in one["tests"][0]["tags"]
        assert "app:SAP" in two["tests"][0]["tags"]
        repo = tmp_path / "tree"
        subprocess.run(
            ["git", "clone", "-b", "catalog", "/remote/orders.git", repo], check=True
        )
        assert inspect_tree(repo)["suites"] == snapshot["suites"]
        assert c.get("catalog?commit=HEAD").status_code == 422


def test_MANAGE_002_A01():
    with client() as c, client() as user:
        login(c, "admin")
        login(user, "sap")
        before = c.get("catalog").json()
        assert not by_id(before, "customers")["tests"][0]["owner"]
        change = {
            "parent": before["commit"],
            "operation": "owner",
            "target": "customer-01",
            "value": "sap",
        }
        assert user.post("catalog", json=change).status_code == 403
        assert c.post("catalog", json=change | {"value": "unknown"}).status_code == 422
        after = c.post("catalog", json=change).raise_for_status().json()
        assert by_id(after, "customers")["tests"][0]["owner"] == "sap"
        assert user.get("session").json()["apps"] == ["SAP"]
        assert c.post("catalog", json=change).status_code == 409
        assert (
            by_id(c.get("catalog?commit=" + before["commit"]).json(), "customers")[
                "tests"
            ][0]["owner"]
            is None
        )


def test_MANAGE_008_A01(page):
    page.goto("http://api:8000")
    page.get_by_label("Benutzername").fill("admin")
    page.get_by_label("Passwort").fill(vault.resolve("admin").value)
    page.get_by_role("button", name="Anmelden").click()
    page.get_by_text("Testkatalog", exact=True).click()
    version = page.get_by_label("Version", exact=True)
    sales = page.get_by_label("Vertriebsbereich")
    old = version.input_value()
    sales.select_option("2000/02/00")
    expect(version).not_to_have_value(old)
    changed = version.input_value()
    page.get_by_role("checkbox", name="stock").check()
    page.get_by_text("Scope speichern").click()
    expect(version).not_to_have_value(changed)
    version.select_option(old)
    expect(sales).to_have_value("1100/01/00")
    expect(page.get_by_role("checkbox", name="stock")).not_to_be_checked()
    page.get_by_text("Als neue Version wiederherstellen").click()
    expect(page.get_by_text("Neuer Entwurfsstand gespeichert")).to_be_visible()
    expect(version).not_to_have_value(old)
    expect(sales).to_have_value("1100/01/00")
    with client() as c:
        login(c, "admin")
        assert (
            c.post(
                "catalog",
                json={
                    "parent": version.input_value(),
                    "operation": "sales",
                    "value": "token=unerlaubt",
                },
            ).status_code
            == 422
        )
        assert "unerlaubt" not in c.get("catalog").text


def test_MANAGE_009_A01(tmp_path):
    with client() as c:
        login(c, "admin")
        before = c.get("catalog").json()
        change = {
            "parent": before["commit"],
            "operation": "resource",
            "value": "v2",
            "target": "stock",
        }
        after = c.post("catalog", json=change).raise_for_status().json()
        assert by_id(after, "sales-orders") == by_id(before, "sales-orders")
        stock = by_id(after, "stock")
        assert set(stock["resources"]) == {
            "resources/v2/auftrag.resource",
            "resources/basis.resource",
        }
        assert stock["libraries"] == {"Browser": "21.1.0", "RequestsLibrary": "0.9.7"}
        subprocess.run(
            ["git", "clone", "-b", "catalog", "/remote/orders.git", tmp_path / "repo"],
            check=True,
        )
        subprocess.run(
            ["robot", "--dryrun", "-d", tmp_path / "out", tmp_path / "repo/suites"],
            check=True,
        )
