import time
from uuid import uuid4

import pytest
from playwright.sync_api import expect
from test_T02 import client, login
from test_T04 import start, wait
from test_T09 import page_login
from test_T21 import config, save, use, verify
from test_T27 import complete

from apps.api.catalog import REMOTE, git
from apps.api.storage import connect


@pytest.fixture(scope="module")
def cause():
    with client() as c, connect() as db:
        login(c, "admin")
        rev = save(c, config("Folgeaktion"))
        verify(c, rev).raise_for_status()
        for name in ["Analyse", "Jira", "Korrektur"]:
            use(c, name, rev).raise_for_status()
        count = db.execute("select count(*) n from followup").fetchone()
        path = start(c, "wrong-object")
        wait(c, path)
        (finding,) = complete(c, path)
        assert finding["category"] == "Fachlicher Fehler"
        assert db.execute("select count(*) n from followup").fetchone() == count
        return "followup/causes/" + finding["cause_id"]


def create(c, route, kind):
    row = c.post(route, json={"kind": kind}, timeout=15).raise_for_status().json()
    return "followup/drafts/" + row["id"], row["draft"]


def submitted(c, url, field, expected):
    limit = time.monotonic() + 28
    while time.monotonic() < limit:
        row = c.get(url).raise_for_status().json()
        if row[field] == expected:
            return row
        if row[field] in ["policy", "error", "lint", "dryrun", "Gesperrt"]:
            raise AssertionError(row[field])
        time.sleep(0.2)
    raise AssertionError("Folgeaktion blieb offen")


def test_CREATE_008_A01(cause):
    with client() as c, connect() as db:
        login(c, "admin")
        before = git(REMOTE, "show-ref")
        url, draft = create(c, cause, "Korrektur")
        assert "Should Be Equal" in draft["diff"] and "CPI" in draft["diff"]
        c.post(url, json={"approved": False}).raise_for_status()
        assert (
            c.post(url, json={"approved": True, "operation": "Speichern"}).status_code
            == 409
        )
        assert git(REMOTE, "show-ref") == before
        url, draft = create(c, cause, "Korrektur")
        payload = {"approved": True, "operation": "Speichern"}
        assert (
            c.post(url, json=payload).raise_for_status().json()["state"]
            == "Gespeichert"
        )
        row = submitted(c, url, "validation", "passed")
        assert (
            c.post(url, json=payload).raise_for_status().json()["revision"]
            == row["revision"]
        )
        assert row["revision"] != draft["base"]
        assert (
            git(REMOTE, "diff", "--name-only", draft["base"], row["revision"])
            == "managed/demo.robot"
        )
        parent = git(REMOTE, "show", draft["base"] + ":managed/demo.robot")
        changed = git(REMOTE, "show", row["revision"] + ":managed/demo.robot")
        assert (
            changed.replace(
                "    CPI liefert einen anderen Auftrag als die Auftragsanzeige", ""
            )
            == parent
        )
        assert not db.execute(
            "select 1 from decision where revision=%s", (row["revision"],)
        ).fetchone()


def test_ANALYSIS_008_A01(cause):
    with client() as c:
        login(c, "admin")
        before = c.get("followup/inbox").raise_for_status().json()
        url, draft = create(c, cause, "Übergabe")
        assert "Wiederholung" in draft["body"] and "Beleg" in draft["body"]
        c.post(url, json={"approved": False}).raise_for_status()
        assert c.get("followup/inbox").json() == before
        login(c, "team")
        url, draft = create(c, cause, "Übergabe")
        assert c.get("followup/inbox").status_code == 403
        data = {
            "approved": True,
            "operation": "Weitergeben",
            "title": draft["title"],
            "body": draft["body"],
        }
        for _ in range(2):
            assert (
                c.post(url, json=data).raise_for_status().json()["state"] == "Übergeben"
            )
        login(c, "admin")
        assert len(c.get("followup/inbox").json()) == len(before) + 1
        assert c.get(url).status_code == 404
        login(c, "sap")
        assert c.post(cause, json={"kind": "Jira"}).status_code == 403


def test_ANALYSIS_009_A01_ANALYSIS_009_A02(cause, page):
    with client() as c:
        assert c.post(cause, json={"kind": "Jira"}).status_code == 401
        login(c, "team")
        assert c.put("followup/write", json={"enabled": True}).status_code == 403
        login(c, "admin")
        c.put("followup/write", json={"enabled": False}).raise_for_status()
        url, draft = create(c, cause, "Jira")
        tickets = {hit["key"]: hit for hit in draft["matches"]}
        assert "LAB-1" in tickets and "LAB-2" not in tickets and "LAB-3" not in tickets
        hit = tickets["LAB-1"]
        assert (
            hit["status"] == "Offen"
            and 0 < hit["similarity"] <= 1
            and hit["url"].endswith("/LAB-1")
        )
        path = "followup/tickets/LAB-1"
        before = c.get(path).raise_for_status().json()["localChanges"]
        data = {
            "approved": True,
            "operation": "Ergänzen",
            "key": "LAB-1",
            "title": draft["title"],
            "body": draft["body"],
        }
        assert c.post(url, json=data).status_code == 403
        assert c.post(url, json={"approved": False}).json()["state"] == "Abgelehnt"
        assert c.get(path).json()["localChanges"] == before
        page_login(page, "admin")
        page.get_by_text("Folgeaktion vorbereiten").first.click()
        page.get_by_role("button", name="Offene Jira-Tickets suchen").first.click()
        expect(
            page.get_by_text("Jira-Schreibzugang gesperrt.", exact=False).first
        ).to_be_visible()
        expect(
            page.get_by_role("button", name="Anlegen bestätigen").first
        ).to_be_disabled()
        page.get_by_role("button", name="Entwurf ablehnen").first.click()
        expect(page.get_by_text("Jira · Abgelehnt").first).to_be_visible()
        c.put("followup/write", json={"enabled": True}).raise_for_status()
        try:
            for action in ["Verknüpfen", "Ergänzen", "Anlegen"]:
                url, draft = create(c, cause, "Jira")
                assert (
                    c.post(
                        url, json=dict(data, operation=action, key="LAB-2")
                    ).status_code
                    == 422
                )
                assert (
                    c.post(url, json=dict(data, body="passwort=ungueltig")).status_code
                    == 422
                )
                item = dict(
                    data, operation=action, key=None if action == "Anlegen" else "LAB-1"
                )
                for _ in range(2):
                    c.post(url, json=item).raise_for_status()
                result = submitted(c, url, "state", "Ausgeführt")
                if action == "Anlegen":
                    assert result["response"] not in tickets
                    assert (
                        c.get("followup/tickets/" + result["response"]).json()[
                            "fields"
                        ]["summary"]
                        == draft["title"]
                    )
                assert c.post(url, json={"approved": False}).status_code == 409
            assert c.get(path).json()["localChanges"][len(before) :] == [
                ["remotelink"],
                ["comment"],
            ]
        finally:
            c.put("followup/write", json={"enabled": False}).raise_for_status()


def test_wrong_ticket_permissions():
    from apps.api.jira import Jira

    with pytest.raises(PermissionError):
        Jira().request("POST", "issue", {})
    with pytest.raises(PermissionError):
        Jira(True).request("DELETE", "issue/LAB-1")
    with pytest.raises(PermissionError):
        Jira().request("GET", "../settings")
    with client() as c:
        login(c, "admin")
        assert (
            c.post("followup/causes/" + str(uuid4()), json={"kind": "Jira"}).status_code
            == 404
        )
