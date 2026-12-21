from pathlib import Path
from uuid import uuid4

import pytest
from leitstand_rf.plan import Entry, Plan
from playwright.sync_api import expect
from pydantic import ValidationError
from test_T02 import client, login
from test_T04 import live, wait
from test_T09 import page_login, stored
from test_T10 import launch
from test_T11 import limits


def test_NFR_004_A01_NFR_006_A01_EXEC_032_A04_EXEC_032_A08_REPORT_011_A01_EXEC_033_A01_EXEC_033_A02_EXEC_033_A03(
    page,
):
    with client() as c:
        login(c, "admin")
        route = "scopes/auftrag/order-demo/suggestions?field=NUMBER"
        assert c.get(route).status_code == 503
        first = launch(c, "mfa")
        path = "runs/" + first["order-read"]
        login_run = wait(c, path, "login")
        page_login(page, "admin")
        expect(page.locator(".summary")).to_be_visible()
        conn = str(uuid4())
        assert live(c, login_run, "login", conn).is_success
        assert live(c, login_run, "frame", conn).is_success
        assert live(c, login_run, "release", conn).is_success
        conn = str(uuid4())
        assert live(c, login_run, "login", conn).is_success
        still = c.get(path).json()
        for name in ("execution_id", "session_id", "login_deadline"):
            assert still[name] == login_run[name]
        try:
            limits(c, window=2)
            second = launch(c, "normal", "B")
        finally:
            limits(c)
        plans = [stored(ids["order-read"]) for ids in (first, second)]
        for plan, ids in zip(plans, (first, second)):
            assert {
                item.suite_id: str(item.execution_id) for item in plan.entries
            } == ids
            assert stored(ids["order-demo"]) == plan
            with pytest.raises(ValidationError):
                Plan(
                    commit=plan.commit,
                    entries=(
                        *plan.entries,
                        Entry(
                            suite_id=plan.entries[0].suite_id,
                            variant_id=plan.entries[0].variant_id,
                        ),
                    ),
                )
        assert len({x.variant_id for p in plans for x in p.entries}) == 2
        assert len(set(first.values()) | set(second.values())) == 6
        missed = [wait(c, "runs/" + k) for k in second.values()]
        for row in missed:
            assert (
                row["state"] == "Verpasst"
                and row["execution_id"] == second[row["suite_id"]]
            )
            assert row["rf_calls"] == 0 and not row["result"]
        marker = Path("/fault/pending")
        marker.write_text(first["order-read"])
        marker.rename("/fault/terminate")
        failed = wait(c, path)
        assert failed["state"] == "Abgebrochen"
        assert failed["error_class"] == "Runner-Verbindung verloren"
        assert failed["rf_calls"] == 1 and not failed["result"]
        assert failed["controller"] is None
        assert live(c, login_run, "frame", conn).status_code == 403
        assert not [e for e in failed["events"] if e["kind"] == "step"]
        assert any(e["kind"] == "technical" for e in failed["events"])
        blocked = wait(c, "runs/" + first["order-demo"])
        assert (
            blocked["state"] == "Blockiert"
            and blocked["blocked_by"] == failed["execution_id"]
        )
        assert blocked["rf_calls"] == 0 and not blocked["result"]
        assert blocked["execution_id"] == first["order-demo"]
        independent = wait(c, "runs/" + first["stock"])
        assert independent["result"]["tests"][0]["status"] == "PASS"
        rows = [failed, blocked, independent, *missed]
        assert {
            e["detail"] for r in rows for e in r["events"] if e["kind"] == "state"
        } == {
            "Geplant",
            "Wartend",
            "Laufend",
            "Abgeschlossen",
            "Blockiert",
            "Abgebrochen",
            "Verpasst",
        }
        assert c.get(route).status_code == 503
        page.goto("http://api:8000/#" + failed["execution_id"])
        page.reload()
        expect(page.locator(".summary")).to_contain_text("Runner-Verbindung verloren")
        expect(page.get_by_text("Jetzt anmelden")).to_have_count(0)
        new = (
            c.post(path + "/restart", json={"request_id": str(uuid4())})
            .raise_for_status()
            .json()
        )
        new_path = "runs/" + next(
            row["execution_id"]
            for row in new["entries"]
            if row["suite_id"] == "order-read"
        )
        fresh = wait(c, new_path, "login")
        assert (
            fresh["execution_id"] != failed["execution_id"]
            and fresh["session_id"] != failed["session_id"]
        )
        assert live(c, login_run, "login", conn).status_code == 403
        c.post(new_path + "/stop-all").raise_for_status()
        assert wait(c, new_path)["state"] == "Abgebrochen"
        assert c.get(path).json()["rf_calls"] == 1
