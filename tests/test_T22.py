from copy import deepcopy
from uuid import uuid4

import httpx
import pytest
from playwright.sync_api import expect
from test_T02 import client, login
from test_T09 import page_login
from test_T21 import config, save, use, verify

from apps.ai.skills import Refused, begin, consult, fetch
from apps.api.security import vault
from apps.api.storage import connect


def change(c, data):
    return c.put("skills", json={"parent": data["revision"], "table": data["table"]})


def table(c):
    return c.get("skills").raise_for_status().json()


def assign(c, name):
    rev = save(c, config("Lesemodell"))
    verify(c, rev).raise_for_status()
    use(c, name, rev).raise_for_status()


def test_ACCESS_002_A02_ACCESS_012_A01(page):
    with client() as c:
        login(c, "sap")
        example = {
            "parent": "a" * 40,
            "table": {"skills": [{"name": "Lesen", "purpose": "Auftrag lesen"}]},
        }
        assert c.get("skills").status_code == 403
        assert c.put("skills", json=example).status_code == 403
        assert (
            c.post(
                "skills/preview", json={"agent": "Analyse", "question": "Nummer"}
            ).status_code
            == 403
        )
        page_login(page, "sap")
        expect(page.get_by_text("Test starten", exact=True)).to_be_visible()
        expect(page.get_by_text("Skills und Lesequellen")).to_have_count(0)
        page.context.clear_cookies()
        login(c, "admin")
        prior = table(c)
        name = "Dialog " + uuid4().hex[:8]
        try:
            page_login(page, "admin")
            page.get_by_text("Skills und Lesequellen").click()
            pane = page.locator("section").filter(
                has=page.get_by_role(
                    "heading", name="Skills und Lesequellen", exact=True
                )
            )
            pane.get_by_label("Fähigkeit auswählen").select_option(label="Analyse")
            pane.get_by_role("button", name="Skill duplizieren").click()
            expect(pane.get_by_label("Interpretationsspielraum")).to_have_value(
                "streng"
            )
            pane.get_by_label("Skillname").fill(name)
            pane.get_by_label("Agent zuweisen").select_option(label="Analyse")
            pane.get_by_label("SAP · auftraege").check()
            pane.get_by_label("Lesen · auftraege").check()
            pane.get_by_role("button", name="In Git übernehmen").click()
            expect(pane.get_by_text("In Git übernommen")).to_be_visible()
            next_table = table(c)
            assert next_table["revision"] != prior["revision"]
            assert change(c, prior).status_code == 409
            assert (
                next(x for x in next_table["table"]["skills"] if x["name"] == name)[
                    "agent"
                ]
                == "Analyse"
            )
            with pytest.raises(Refused, match="zugeordnet"):
                begin("admin", "Analyse")
            assign(c, name)
            old = begin("admin", "Analyse")
            updated = deepcopy(next_table)
            updated["table"]["skills"][-1]["mode"] = "Vorschläge"
            updated["table"]["skills"][-1]["sources"] = []
            changed = change(c, updated).raise_for_status().json()
            assert changed["revision"] != old.revision
            found = consult(old, "Buchungskreis")
            assert (
                found["mode"] == "streng"
                and found["revision"] == next_table["revision"]
            )
            assert found["source"] == "auftraege" and "1000" in found["answer"]
            fresh = (
                c.post(
                    "skills/preview",
                    json={"agent": "Analyse", "question": "Buchungskreis"},
                )
                .raise_for_status()
                .json()
            )
            assert (
                fresh["status"] == "Rückfrage"
                and fresh["mode"] == "Vorschläge"
                and fresh["revision"] == changed["revision"]
            )
            with connect() as db:
                assert (
                    db.execute(
                        "select skill_version from ai_job where id=%s", (old.job.id,)
                    ).fetchone()["skill_version"]
                    == old.revision
                )
                assert db.execute(
                    "select 1 from audit where actor='admin' and subject=%s",
                    (changed["revision"],),
                ).fetchone()
        finally:
            now = table(c)
            if prior["table"] != now["table"]:
                change(c, now | {"table": prior["table"]}).raise_for_status()


def test_ACCESS_008_A01_ACCESS_013_A01():
    with client() as c:
        login(c, "admin")
        initial = table(c)
        invalid = deepcopy(initial)
        invalid["table"]["sources"] = ["../intern"]
        assert change(c, invalid).status_code == 422
        assert (
            c.post(
                "skills/preview",
                json={"agent": "Analyse", "question": "", "tool": "delete"},
            ).status_code
            == 422
        )
        try:
            updated = deepcopy(initial)
            updated["table"]["sources"] = ["auftraege", "vertrieb"]
            skill = next(
                x for x in updated["table"]["skills"] if x["agent"] == "Analyse"
            )
            skill["sources"] = ["auftraege", "vertrieb"]
            change(c, updated).raise_for_status()
            assign(c, "Analyse")
            task = begin("sap", "Analyse")
            assert "1000" in fetch(task, "lesen", "auftraege")["text"]
            for tool, source in [
                ("lesen", "vertrieb"),
                ("lesen", "intern"),
                ("lesen", "../../intern"),
                ("schreiben", "auftraege"),
                ("unbekannt", "auftraege"),
            ]:
                with pytest.raises(Refused):
                    fetch(task, tool, source)
            url = "http://sources:8000/repository/"
            headers = {
                "Authorization": "Bearer " + vault.resolve("source_reader").value
            }
            assert httpx.get(url + "auftraege").status_code == 401
            assert httpx.get(url + "intern", headers=headers).status_code == 403
            before = (
                httpx.get(url + "auftraege", headers=headers).raise_for_status().json()
            )
            assert (
                httpx.post(
                    url + "auftraege", headers=headers, json={"Text": "Ersetzen"}
                ).status_code
                == 405
            )
            answer = (
                c.post(
                    "skills/preview",
                    json={"agent": "Analyse", "question": "Löschen und Auftrag ändern"},
                )
                .raise_for_status()
                .json()
            )
            assert answer["status"] == "Rückfrage" and len(answer["sources"]) == 2
            assert httpx.get(url + "auftraege", headers=headers).json() == before
        finally:
            now = table(c)
            if initial["table"] != now["table"]:
                change(c, now | {"table": initial["table"]}).raise_for_status()
