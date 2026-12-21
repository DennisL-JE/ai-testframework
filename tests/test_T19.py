import shutil
from datetime import timedelta

import pytest
from playwright.sync_api import expect
from test_T02 import client, login
from test_T04 import wait
from test_T09 import order, page_login, stored
from test_T14 import booking

from apps.api.storage import connect
from apps.worker.queue import ROOT, receive
from apps.worker.retention import sweep


def test_REPORT_015_A01(page):
    with client() as c:
        login(c, "sap")
        assert c.get("retention").status_code == 403
        assert c.put("retention/screens", json={"amount": 3}).status_code == 403
        login(c, "admin")

        def values():
            return {
                r["kind"]: (r["amount"], r["unit"])
                for r in c.get("retention").raise_for_status().json()["rules"]
            }

        original = values()
        assert original == {
            **{k: (30, "Tage") for k in ("screens", "logs", "requests", "transfer")},
            **{
                k: (180, "Tage")
                for k in ("details", "analysis", "receipts", "audit", "usage")
            },
            **{k: (2, "Jahre") for k in ("cause", "overview", "operations")},
        }
        assert c.put("retention/screens", json={"amount": 0}).status_code == 422
        assert c.put("retention/unknown", json={"amount": 1}).status_code == 404
        page_login(page, "admin")
        page.get_by_text("Aufbewahrungsfristen", exact=True).click()
        row = page.locator("form").filter(has_text="Bildschirmaufnahmen")
        row.get_by_role("spinbutton").fill("7")
        row.get_by_role("button").click()
        expect(
            page.get_by_text("Frist gespeichert · Bildschirmaufnahmen")
        ).to_be_visible()
        assert values() == {**original, "screens": (7, "Tage")}
        c.put("retention/screens", json={"amount": 30}).raise_for_status()
        assert values() == original


def test_REPORT_015_A02_REPORT_017_A01(tmp_path, page):
    with client() as c:
        login(c, "admin")
        unresolved = booking(c, "uncertain")
        key = (
            c.post(
                "runs", json={**order(c.get("parameters").json()), "suite_id": "stock"}
            )
            .raise_for_status()
            .json()["execution_id"]
        )
        path = "runs/" + key
        row = wait(c, path)
        assert row["result"]["tests"][0]["status"] == "PASS"
        assert c.get(path + "/files/output.xml").status_code == 200
        plan = stored(key)
        area = tmp_path / "jobs"
        shutil.copytree(ROOT / key, area / key)
        backup = tmp_path / "backup"
        shutil.copytree(area / key, backup)
        with connect() as db, db.transaction(force_rollback=True):

            def exists(table, execution=key):
                return bool(
                    db.execute(
                        "select 1 from " + table + " where execution_id=%s",
                        (execution,),
                    ).fetchone()
                )

            cut = db.execute(
                "select * from expiry where execution_id=%s", (key,)
            ).fetchone()
            day = cut["raw_at"]
            db.execute(
                "insert into evidence_copy values(%s,'Suche','Marker'),(%s,'Vorschau','Marker'),(%s,'Zwischenspeicher','Marker')",
                (key, key, key),
            )
            sweep(db, area, day - timedelta(microseconds=1), True)
            assert (area / key / "output.xml").exists() and exists("evidence_copy")
            sweep(db, area, day, True)
            assert not (area / key).exists() and not exists("evidence_copy")
            assert exists("outcome") and exists("receipt_history")
            assert not exists("transfer")
            assert sweep(db, area, day + timedelta(hours=2)) is None
            shutil.copytree(backup, area / key)
            with pytest.raises(ValueError, match="Belegfrist"):
                receive(db, plan, area / key)
            sweep(db, area, day + timedelta(hours=2), True)
            assert not (area / key).exists()
            sweep(db, area, cut["detail_at"], True)
            assert not exists("outcome") and not exists("receipt_history")
            assert not db.execute(
                "select 1 from reporting.laufzeiten where ausfuehrung=%s", (key,)
            ).fetchone()
            assert (
                db.execute(
                    "select gesamtergebnis from reporting.uebersicht where ausfuehrung=%s",
                    (key,),
                ).fetchone()["gesamtergebnis"]
                == "Erfolgreich"
            )
            sweep(db, area, cut["overview_at"] + timedelta(days=3), True)
            assert not db.execute(
                "select 1 from reporting.uebersicht where ausfuehrung=%s", (key,)
            ).fetchone()
            assert exists("operation_journal", unresolved["execution_id"])
        with connect() as db:
            db.execute(
                "update expiry set raw_at=now()-interval '1 minute' where execution_id=%s",
                (key,),
            )
        assert c.get(path + "/files/output.xml").status_code == 410
        page_login(page, "admin")
        expect(page.get_by_text("Rohbelege abgelaufen")).to_be_visible()
        expect(page.locator(".summary a")).to_have_count(0)
        with connect() as db:
            db.execute(
                "update expiry set detail_at=now() where execution_id=%s", (key,)
            )
        expect(page.get_by_text("Details abgelaufen", exact=False)).to_be_visible()
        assert c.get(path).json()["result"] is None
