"""Nur synthetische Buchungen im internen Docker-Netz."""

from uuid import uuid4

import httpx
import pytest
from playwright.sync_api import expect
from test_T02 import client, login
from test_T04 import wait
from test_T09 import order, page_login

from apps.api.storage import connect


def booking(c, scenario):
    req = {
        **order(c.get("parameters").json()),
        "scenario": scenario,
        "suite_id": "order-create",
    }
    result = c.post("runs", json=req).raise_for_status().json()
    assert c.post("runs", json=req).json() == result
    return wait(c, "runs/" + result["execution_id"])


def restart(c, original):
    url = "runs/" + original["execution_id"] + "/restart"
    request = {"request_id": str(uuid4())}
    ticket = c.post(url, json=request).raise_for_status().json()
    assert c.post(url, json=request).json() == ticket
    assert ticket["run_id"] != original["run_id"]
    key = ticket["entries"][0]["execution_id"]
    assert key != original["execution_id"]
    return wait(c, "runs/" + key)


def check(original):
    return (
        httpx.get(
            "http://qs-a:8000/simulation/receipts/"
            + original["operation"]["business_key"]
        )
        .raise_for_status()
        .json()
    )


def test_EXEC_027_A01_EXEC_027_A02():
    with client() as c:
        login(c, "team")
        keys = set()
        for scenario, state, writes in [
            ("delayed", "unknown", 1),
            ("lost", "confirmed", 1),
            ("uncertain", "unknown", 1),
            ("rejected", "rejected", 1),
            ("not-sent", "absent", 2),
        ]:
            first = booking(c, scenario)
            assert first["result"]["tests"][0]["status"] == "FAIL"
            assert first["operation"]["effect"] == state
            initial = check(first)
            assert initial["attempts"] == 1 and initial["effect"] == state
            key = first["operation"]["business_key"]
            keys.add(key)
            second = restart(c, first)
            assert second["operation"]["business_key"] == key
            current = check(first)
            assert current["attempts"] == writes
            assert current["confirmed"] <= 1
            assert second["result"]["tests"][0]["status"] == (
                "PASS" if writes == 2 else "FAIL"
            )
            assert (
                first["operation"]["execution_id"]
                != second["operation"]["execution_id"]
            )
            assert second["operation"]["previous_id"] == first["execution_id"]
            if scenario == "delayed":
                delayed = first
            if scenario == "lost":
                assert current["confirmed"] == 1
                assert (
                    "Bereits bestätigt"
                    in c.get(
                        "runs/" + second["execution_id"] + "/files/output.xml"
                    ).text
                )
        assert len(keys) == 5
        import time

        until = time.monotonic() + 32
        while check(delayed)["effect"] == "unknown" and time.monotonic() < until:
            time.sleep(0.3)
        assert check(delayed)["confirmed"] == 1
        assert restart(c, delayed)["operation"]["attempts"] == 1


def test_EXEC_027_A03():
    import copy

    from fastapi import HTTPException
    from psycopg.types.json import Jsonb

    from apps.api.operations import validate
    from apps.api.releases import active

    with connect() as db, db.transaction(force_rollback=True):
        release = active(db, "order-create")
        for field in ("checkRef", "operationKeyRef"):
            manifest = copy.deepcopy(release["manifest"])
            metadata = manifest["operation"]
            del metadata[field]
            with pytest.raises(HTTPException, match="Prüfquelle|Schlüsselquelle"):
                validate(metadata)
            db.execute(
                "update decision set manifest=%s where seq=%s",
                (Jsonb(manifest), release["seq"]),
            )
            with pytest.raises(HTTPException, match="Prüfquelle|Schlüsselquelle"):
                active(db, "order-create")
    with client() as c:
        login(c, "sap")
        req = {
            **order(c.get("parameters").json()),
            "scenario": "lost",
            "suite_id": "order-create",
        }
        assert c.post("runs", json=req).status_code == 403
        login(c, "team")
        assert c.post("runs", json={**req, "business_key": "frei"}).status_code == 422
        ok = booking(c, "normal")
        assert ok["result"]["tests"][0]["status"] == "PASS"
        with connect() as db:
            proof = db.execute(
                "select * from operation_journal where execution_id=%s",
                (ok["execution_id"],),
            ).fetchone()
            assert proof["recorded"].isoformat() <= ok["started"].replace("Z", "+00:00")
            assert proof["business_key"] == ok["operation"]["business_key"]
            assert (
                proof["check_ref"] == "AuftragNachReferenz"
                and proof["target"] == "QS-A"
            )
        assert check(ok)["confirmed"] == 1


def test_EXEC_027_A02_browser(page):
    page_login(page, "team")
    page.get_by_label("Umgebung").select_option("QS-A")
    page.get_by_label("Aktive Suite").select_option("order-create")
    page.get_by_label("Buchungssimulation").select_option("lost")
    with page.expect_response(
        lambda r: r.url.endswith("/runs") and r.request.method == "POST"
    ) as started:
        page.get_by_role("button", name="Test starten", exact=True).click()
    expect(page).to_have_url("http://api:8000/#" + started.value.json()["execution_id"])
    expect(page.locator(".operation")).to_contain_text("Bestätigt", timeout=30000)
    key = page.locator(".operation code").inner_text()
    original = page.url
    page.get_by_role("button", name="Suite neu starten", exact=True).click()
    expect(page).not_to_have_url(original)
    expect(page.locator(".operation")).to_contain_text("Bestätigt", timeout=30000)
    expect(page.locator(".operation code")).to_have_text(key)
    expect(page.locator(".operation")).to_contain_text("1 Versand")


def test_EXEC_027_A01_unknown_reference(tmp_path):
    from robot import run

    from apps.runner.booking import arguments

    key = "REF-" + uuid4().hex.upper()
    ref = "http://qs-a:8000/simulation/receipts/" + key
    assert httpx.get(ref).json()["effect"] == "unregistered"
    args = arguments(key, str(uuid4()), "normal", restart=True)
    assert (
        run(
            "examples/managed/booking.robot",
            outputdir=str(tmp_path),
            variable=["TARGET:http://qs-a:8000", *args[1::2]],
        )
        == 1
    )
    assert "Wirkung unklar" in (tmp_path / "output.xml").read_text()
    assert httpx.get(ref).json()["attempts"] == 0
