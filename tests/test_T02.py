import json
import logging
import secrets
import subprocess

import httpx
from playwright.sync_api import expect
from robot.api.types import Secret

from apps.api.security import SafeLog, vault
from apps.api.storage import connect


def client():
    return httpx.Client(base_url="http://api:8000/api/v1/", headers={"X-Portal": "1"})


def login(c, name, password=None):
    return c.post(
        "session",
        json={"name": name, "password": password or vault.resolve(name).value},
    )


def test_ACCESS_001_A01():
    with client() as c:
        assert c.get("session").status_code == 401
        assert login(c, "team", secrets.token_urlsafe()).status_code == 401
        assert not c.cookies
        assert login(c, "team").json()["apps"] == ["SAP", "Salesforce"]
        token = c.cookies["session"]
        assert c.delete("session").status_code == 204
        c.cookies.set("session", token)
        assert c.get("session").status_code == 401
        assert httpx.put(str(c.base_url) + "users").status_code == 403


def test_ACCESS_001_A02(page):
    page.goto("http://api:8000")
    page.get_by_label("Benutzername").fill("admin")
    page.get_by_label("Passwort").fill(vault.resolve("admin").value)
    page.get_by_role("button", name="Anmelden").click()
    page.get_by_text("Benutzer verwalten").click()
    page.get_by_text("Konto anlegen").click()
    password = secrets.token_urlsafe(18)
    page.get_by_label("Benutzername").fill("probe")
    page.get_by_label("Passwort").fill(password)
    page.get_by_label("SAP").check()

    def save():
        page.get_by_text("Speichern", exact=True).click()
        expect(page.get_by_text("Konto gespeichert")).to_be_visible()

    def edit():
        page.locator(".account").filter(has_text="probe").get_by_text(
            "Bearbeiten"
        ).click()

    save()
    with client() as c:
        assert login(c, "probe", password).json()["apps"] == ["SAP"]
        data = c.get("session").json()
        data["role"] = "Admin"
        assert c.put("users", json=data).status_code == 403
        assert c.get("users").status_code == 403
        edit()
        page.get_by_label("SAP").uncheck()
        save()
        assert c.get("session").json()["apps"] == []
        edit()
        page.get_by_label("Rolle").select_option("Admin")
        save()
        assert c.get("users").status_code == 200
        edit()
        page.get_by_label("Aktiv").uncheck()
        save()
        assert c.get("users").status_code == 401
        assert login(c, "probe", password).status_code == 401
    page.get_by_role("button", name="Profilmenü").click()
    page.get_by_text("Abmelden").click()
    expect(page.get_by_label("Passwort")).to_be_visible()


def test_ACCESS_009_A01(tmp_path):
    protected = vault.resolve("sap")
    assert isinstance(protected, Secret)
    marker = protected.value
    record = logging.makeLogRecord({"msg": "Fehler %s", "args": (marker,)})
    SafeLog().filter(record)
    assert marker not in record.getMessage()
    payload = vault.export(
        {"log": [marker, protected], "image": marker.encode(), "token": marker}
    )
    assert marker not in json.dumps(payload)
    with client() as c:
        response = c.post(
            "session", json={"name": marker, "password": marker, "extra": marker}
        )
        assert response.status_code == 422 and marker not in response.text
    with connect() as db:
        assert marker not in repr(db.execute("select * from audit").fetchall())
    (tmp_path / "Guard.py").write_text("""from robot.api.types import Secret
from pathlib import Path
def read_secret():
    return Secret(Path('/run/secrets/sap').read_text())
def accept(value:Secret):
    assert isinstance(value,Secret)
""")
    suite = tmp_path / "guard.robot"
    suite.write_text("""*** Settings ***
Library    Guard.py
*** Test Cases ***
Prüfung
    ${value}=    Read Secret
    Accept    ${value}
    Log    ${value}
""")
    result = subprocess.run(
        ["robot", "--outputdir", tmp_path, suite], check=False, capture_output=True
    )
    assert result.returncode == 0
    assert marker.encode() not in result.stdout + result.stderr
    for path in ("output.xml", "log.html", "report.html"):
        assert marker not in (tmp_path / path).read_text()
