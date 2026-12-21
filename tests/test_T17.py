import subprocess
from uuid import uuid4

from leitstand_rf.results import summarize
from playwright.sync_api import expect
from test_T02 import client, login
from test_T04 import wait
from test_T09 import page_login, stored
from test_T10 import launch
from test_T11 import limits

from apps.api.storage import connect
from apps.worker.queue import ROOT, native, receive


def fixture(
    tmp_path, body="No Operation", setup="No Operation", teardown="No Operation"
):
    file = tmp_path / "ursachen.robot"
    file.write_text(f"""*** Settings ***
Suite Setup    {setup}
Suite Teardown    {teardown}
*** Test Cases ***
A
    {body}
B
    No Operation
C
    No Operation
""")
    result = subprocess.run(
        ["robot", "--exitonfailure", "--outputdir", tmp_path, file], check=False
    )
    tests = native(tmp_path / "output.xml")
    assert result.returncode == sum(t["status"] == "FAIL" for t in tests)
    return {
        "execution_id": uuid4(),
        "suite_id": "beispiel",
        "state": "Abgeschlossen",
        "tests": tests,
    }


def test_REPORT_007_A02_REPORT_007_A03(tmp_path):
    setup = fixture(tmp_path, setup="Fail    Einrichtung")
    assert [t["status"] for t in setup["tests"]] == ["FAIL"] * 3
    assert [c["kind"] for c in summarize([setup])["causes"]] == ["Suite-Setup"]
    teardown = fixture(tmp_path, teardown="Fail    Aufräumen")
    assert [c["kind"] for c in summarize([teardown])["causes"]] == ["Suite-Teardown"]
    both = fixture(
        tmp_path, body="Fail    Falscher Auftrag", teardown="Fail    Aufräumen"
    )
    assert sorted(c["kind"] for c in summarize([both])["causes"]) == [
        "Suite-Teardown",
        "Test",
    ]
    assert len(summarize([both, setup])["causes"]) == 3


def test_REPORT_012_A01_REPORT_012_A02_REPORT_012_A03(tmp_path):
    good = fixture(tmp_path)
    bad = fixture(tmp_path, body="Fail    Falscher Kunde")
    partial = fixture(tmp_path, body="Skip    Wartung")
    assert partial["tests"][0]["status"] == "SKIP"
    skipped = {**partial, "tests": partial["tests"][:1]}
    missing = {"execution_id": uuid4(), "state": "Verpasst", "tests": None}
    cancelled = {"execution_id": uuid4(), "state": "Abgebrochen", "tests": None}
    for rows, expected in [
        ([good], "Erfolgreich"),
        ([skipped], "Nicht ausgeführt"),
        ([partial], "Unvollständig"),
        ([good, missing], "Unvollständig"),
        ([good, cancelled], "Unvollständig"),
        ([missing], "Nicht ausgeführt"),
        ([bad, missing, partial], "Fehlgeschlagen"),
        ([cancelled], "Nicht ausgeführt"),
        ([{**missing, "state": "Wartend"}], None),
    ]:
        assert summarize(rows)["verdict"] == expected


def test_REPORT_007_A01_EXEC_033_A02_EXEC_033_A03(page):
    with client() as c:
        login(c, "admin")
        ids = launch(c, "missing")
        path = "runs/" + ids["order-read"]
        original = wait(c, path)
        assert len(original["result"]["tests"]) == 3
        blocked = wait(c, "runs/" + ids["order-demo"])
        assert (
            blocked["blocked_by"] == ids["order-read"]
            and blocked["result"] is None
            and not blocked["rf_calls"]
        )
        wait(c, "runs/" + ids["stock"])
        report = c.get(path).json()["summary"]
        assert (
            len(report["causes"]) == 1
            and report["causes"][0]["execution_id"] == ids["order-read"]
        )
        assert report["counts"]["exit"] == 2 and report["counts"]["blocked"] == 1
        assert report["verdict"] == "Fehlgeschlagen"
        key = ids["order-read"]
        with connect() as db:
            receive(db, stored(key), ROOT / key)
        after = c.get(path).json()
        assert after["summary"] == report and after["rf_calls"] == 1
        page_login(page, "team")
        page.get_by_text("Auftrag prüfen", exact=True).first.wait_for()
        expect(page.locator(".summary")).to_be_visible()
        assert "#" not in page.url
        page.goto("http://api:8000/#" + key)
        page.reload()
        view = page.get_by_role("region", name="Prozessbericht")
        expect(view).to_contain_text("Ursachen 1 · Abbruchfolgen 2 · Übersprungen 0")
        expect(view).to_contain_text("Blockiert 1")
        expect(page.get_by_text("Abbruchbedingt nicht ausgeführt")).to_have_count(2)
        expect(page.get_by_text("Ausführung " + key, exact=True)).to_be_visible()

        # Während der nächsten Hintergrundabfrage zur ursächlichen Suite wechseln.
        sibling = ids["stock"]
        page.evaluate("id => { location.hash = id }", sibling)
        expect(page.get_by_text("Ausführung " + sibling, exact=True)).to_be_visible()
        requested = []

        def switch_during_poll(route):
            requested.append(route.request.url)
            page.evaluate("id => { location.hash = id }", key)
            route.continue_()

        page.route("**/api/v1/runs/" + sibling, switch_during_poll, times=1)
        expect(page.get_by_text("Ausführung " + key, exact=True)).to_be_visible()
        assert len(requested) == 1
        assert page.url.endswith("#" + key)
        expect(page.get_by_text("Abbruchbedingt nicht ausgeführt")).to_have_count(2)


def test_REPORT_011_A02_REPORT_012_A02_EXEC_033_A03():
    with client() as c:
        login(c, "admin")
        ids = launch(c, "mfa")
        path = "runs/" + ids["order-read"]
        wait(c, path, "login")
        try:
            limits(c, window=2)
            other = launch(c, "normal", "B")
        finally:
            limits(c)
        for execution in other.values():
            missed = wait(c, "runs/" + execution)
            assert missed["state"] == "Verpasst" and not missed["rf_calls"]
            assert missed["summary"]["verdict"] == "Nicht ausgeführt"
        c.post(path + "/stop").raise_for_status()
        assert wait(c, path)["state"] == "Abgebrochen"
        assert wait(c, "runs/" + ids["order-demo"])["state"] == "Blockiert"
        wait(c, "runs/" + ids["stock"])
        summary = c.get(path).json()["summary"]
        assert summary["verdict"] == "Unvollständig" and not summary["causes"]
        assert summary["counts"]["aborted"] == summary["counts"]["blocked"] == 1
