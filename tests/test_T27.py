import time
from uuid import uuid4

from playwright.sync_api import expect
from test_T02 import client, login
from test_T04 import start, wait
from test_T09 import page_login
from test_T10 import launch
from test_T21 import config, save, trace, use, verify

from apps.ai.diagnosis import classify, enqueue
from apps.api.storage import connect


def bind(c):
    rev = save(c, config("Ermittlung"))
    verify(c, rev).raise_for_status()
    use(c, "Analyse", rev).raise_for_status()


def complete(c, path):
    url = "analysis/" + path
    end = time.monotonic() + 15
    while time.monotonic() < end:
        result = c.get(url).raise_for_status().json()
        if result["complete"]:
            return result["items"]
        time.sleep(0.18)
    raise AssertionError("Analyse blieb offen")


def rule(scope, target, priority, category, contains="FAIL"):
    return {
        "scope": scope,
        "target": target,
        "priority": priority,
        "category": category,
        "contains": contains,
    }


def version(c):
    return c.get("analysis/rules").raise_for_status().json()["versions"][0]["revision"]


def test_ANALYSIS_002_A01():
    ev = {"facts": ["FAIL"], "suite": "order-demo", "apps": ["SAP"]}
    glob = rule("Global", "", 1, "Testdatenfehler")
    sap = rule("Anwendung", "SAP", 20, "Anwendungsfehler")
    suite = rule("Suite", "order-demo", 50, "Fachlicher Fehler")
    for entries, label in [
        ([glob], "Testdatenfehler"),
        ([glob, sap], "Anwendungsfehler"),
        ([sap, glob, suite], "Fachlicher Fehler"),
        (
            [suite, dict(suite, priority=10, category="Technischer Fehler")],
            "Technischer Fehler",
        ),
    ]:
        assert classify(entries, ev)[0] == label
        assert classify(entries[::-1], ev)[0] == label
    assert classify([glob, dict(glob, category="Technischer Fehler")], ev)[0] is None


def test_ANALYSIS_001_A01_REPORT_011_A02():
    with client() as c:
        login(c, "admin")
        bind(c)
        ids = launch(c, "missing")
        path = "runs/" + ids["order-read"]
        first = wait(c, path)
        assert first["result"]["tests"][0]["status"] == "FAIL"
        findings = complete(c, path)
        assert len(findings) == 1 and findings[0]["category"] == "Unbekannte Ursache"
        assert complete(c, "runs/" + ids["order-demo"]) == []
        wait(c, "runs/" + ids["stock"])
        with connect() as db:
            times = db.execute(
                """select f.created<=e.ended early from finding f join execution e on e.execution_id=%s where f.execution_id=%s""",
                (ids["stock"], ids["order-read"]),
            ).fetchone()
            assert times["early"]
            enqueue(
                db,
                ids["order-read"],
                first["state"],
                first["reason"],
                "web",
                first["summary"]["causes"],
            )
        assert complete(c, path) == findings


def test_ANALYSIS_001_A02():
    from apps.worker.analysis import diagnose

    with connect() as db:
        row = db.execute(
            "select * from execution where error_class='Runner-Verbindung verloren' and channel='web' order by ended desc limit 1"
        ).fetchone()
        if row:
            assert (
                db.execute(
                    "select category from finding where execution_id=%s",
                    (row["execution_id"],),
                ).fetchone()["category"]
                == "Infrastrukturfehler"
            )
        case = {
            "execution_id": uuid4(),
            "suite_id": "order-demo",
            "origin": "Technischer Abbruch",
            "state": "Abgebrochen",
            "reason": "Runner ohne Ergebnis",
            "apps": ["SAP"],
            "tests": None,
            "error_class": "Runner-Verbindung verloren",
            "technical_only": True,
        }
        label, method, body, _, _ = diagnose(db, case)
        assert label == "Infrastrukturfehler" and method == "Plattform"
        assert (
            body["missing"] == ["Vollständiges RF-Ergebnis fehlt"]
            and "Runner ohne Ergebnis" in body["facts"]
        )
        assert "FAIL" not in str(body)
        label, method, *_ = diagnose(db, dict(case, error_class="Zeitgrenze erreicht"))
        assert label == "Zeitgrenze erreicht" and method == "Plattform"


def test_ANALYSIS_001_A03():
    with client() as c:
        login(c, "admin")
        failure = start(c, "mfa")
        wait(c, failure, "login")
        assert wait(c, failure)["reason"] == "Anmeldefrist abgelaufen"
        findings = complete(c, failure)
        assert len(findings) == 1 and findings[0]["category"] == "Authentifizierung"
        assert (
            not findings[0]["model_revision"]
            and not findings[0]["details"]["links"][1:]
        )
        path = start(c, "mfa")
        wait(c, path, "login")
        c.post(path + "/stop").raise_for_status()
        wait(c, path)
        assert complete(c, path) == []
        with connect() as db:
            assert db.execute(
                "select 1 from audit where subject=%s and action='Bewusster Abbruch ohne Analyse'",
                (path.split("/")[1],),
            ).fetchone()


def test_ANALYSIS_003_A01_ANALYSIS_005_A01_ANALYSIS_007_A01_ACCESS_002_A01_ACCESS_003_A01(
    page,
):
    with client() as c:
        assert c.get("analysis/rules").status_code == 401
        login(c, "admin")
        bind(c)
        prior = version(c)
        draft = {
            "parent": prior,
            "entries": [
                rule("Global", "", 1, label)
                for label in ("Testdatenfehler", "Fachlicher Fehler")
            ],
        }
        version_id = (
            c.post("analysis/rules", json=draft).raise_for_status().json()["revision"]
        )
        try:
            path = start(c, "missing")
            end = wait(c, path)
            (item,) = complete(c, path)
            assert (
                item["category"] == "Unbekannte Ursache"
                and item["decision"] == "Modell"
            )
            assert (
                item["details"]["contrary"]
                and item["details"]["missing"]
                and len(item["details"]["rules"]) == 2
            )
            assert item["details"]["uncertainty"] == "hoch"
            assert item["model_revision"] and item["skill_revision"]
            assert c.get(path).json()["result"] == end["result"]
            assert "tools" not in trace()[-1]["body"]
        finally:
            c.post(
                "analysis/restore", json={"parent": version_id, "revision": prior}
            ).raise_for_status()
        login(c, "sap")
        assert complete(c, path) == [item]
        assert c.get("analysis/rules").status_code == 403
        assert c.post("analysis/rules", json=draft).status_code == 403
        assert c.post("analysis/preview", json=draft).status_code == 403
        assert (
            c.post(
                "analysis/restore", json={"parent": version_id, "revision": prior}
            ).status_code
            == 403
        )
        assert start_forbidden(c)
        assert c.post("analysis/" + path, json={"action": "ändern"}).status_code == 405
        consent = "analysis/assistance/" + item["cause_id"]
        assert c.post(consent, json={"approved": False}).json()["instructions"] == []
        assert (
            "CPI" in c.post(consent, json={"approved": True}).json()["instructions"][1]
        )
    page_login(page, "sap")
    expect(
        page.get_by_text("Unbekannte Ursache · Test", exact=False).first
    ).to_be_visible(timeout=10000)
    page.get_by_text("Belege und Quellen").click()
    expect(page.get_by_text("Runner-Ereignisse", exact=False)).to_be_visible()
    expect(page.get_by_role("button", name="Analyseregeln verwalten")).to_have_count(0)
    page.get_by_role("button", name="Anleitung anfordern").click()
    expect(page.get_by_text("Den freigegebenen SAP-", exact=False)).to_be_visible()


def start_forbidden(c):
    return (
        c.post(
            "runs", json={"request_id": str(uuid4()), "scenario": "missing"}
        ).status_code
        == 403
    )


def test_ANALYSIS_004_A01_ANALYSIS_006_A01(page):
    with client() as c:
        login(c, "admin")
        bind(c)
        path = start(c, "wrong-object")
        wait(c, path)
        (item,) = complete(c, path)
        assert item["decision"] == "Modell" and item["category"] == "Fachlicher Fehler"
        details = item["details"]
        for text in (
            "Soll",
            "Ist",
            "SAP ·",
            "CPI · GET",
            "Antwortnummer 0000",
            "Salesforce",
            "Git ·",
        ):
            assert text in str(details["facts"])
        assert details["links"] and details["proposal"] and details["recommendation"]
        assert "Bild des Auftragsfelds" in details["sources"]
        picture = c.get("analysis/field/" + path.split("/")[1]).raise_for_status()
        assert (
            picture.content.startswith(b"\x89PNG")
            and picture.headers["cache-control"] == "no-store"
        )
        assert "Ist 0000" in str(details["facts"])
        assert all(
            x["type"] == "text" for x in trace()[-1]["body"]["messages"][-1]["content"]
        )
        prior = version(c)
        draft = {"parent": prior, "entries": [details["proposal"]]}
        comparison = (
            c.post("analysis/preview", json=draft).raise_for_status().json()["results"]
        )
        assert any(
            r["cause"] == item["cause_id"] and r["proposed"] == "Fachlicher Fehler"
            for r in comparison
        )
        assert version(c) == prior
        page_login(page, "admin")
        page.get_by_role("button", name="Regelvorschlag prüfen").click()
        page.get_by_role("button", name="Historisch prüfen").click()
        page.get_by_role("button", name="Regelfassung bestätigen").click()
        expect(
            page.get_by_text("Regelfassung " + str(prior + 1) + " · admin", exact=True)
        ).to_be_visible()
        try:
            assert c.post("analysis/rules", json=draft).status_code == 409
            path2 = start(c, "wrong-object")
            wait(c, path2)
            (again,) = complete(c, path2)
            assert again["decision"] == "Regel" and not again["model_revision"]
        finally:
            c.post(
                "analysis/restore", json={"parent": prior + 1, "revision": prior}
            ).raise_for_status()
        assert version(c) == prior + 2
        assert complete(c, path) == [item]


def test_ANALYSIS_003_A01_slow_provider_and_source_error(monkeypatch):
    import httpx

    from apps.worker import analysis

    def failure(*args, **kwargs):
        raise httpx.ConnectError("Keine Verbindung")

    with monkeypatch.context() as temporary:
        temporary.setattr(analysis.httpx, "get", failure)
        assert analysis.metadata() is None
    with client() as c:
        login(c, "admin")
        revision = save(
            c, config("Langsame Auswertung", "slow-local", timeout=1, retries=0)
        )
        verify(c, revision).raise_for_status()
        use(c, "Analyse", revision).raise_for_status()
        try:
            path = start(c, "missing")
            row = wait(c, path)
            (item,) = complete(c, path)
            assert (
                item["category"] == "Unbekannte Ursache" and item["decision"] == "Offen"
            )
            assert item["model_revision"] == revision
            assert row["result"] == c.get(path).json()["result"]
            assert "Belastbare Zuordnung" in str(item["details"]["missing"])
        finally:
            bind(c)


def test_ANALYSIS_004_A01_qs_readers(tmp_path, capsys):
    import json

    import httpx
    import pytest
    from robot.api.types import Secret

    from apps.worker.analysis import collect
    from apps.worker.readers import Profile, Readers

    class Keys:
        def resolve(self, key):
            assert key in {"qs_cpi", "qs_salesforce"}
            return Secret("local-" + key)

    class Events:
        def execute(self, sql, params):
            assert "from event" in sql
            return []

    key = uuid4()
    row = {
        "execution_id": key,
        "suite_id": "stock",
        "apps": ["SAP", "Salesforce"],
        "origin": "Test",
        "state": "Abgeschlossen",
        "reason": "",
        "error_class": "",
        "tests": None,
        "technical_only": False,
        "settings_revision": None,
        "commit": None,
        "manual": False,
        "raw_ok": True,
    }
    settings = {
        "cpi_host": "cpi.example.invalid",
        "salesforce_host": "sf.example.invalid",
        "salesforce_version": "v60.0",
        "object_name": "Account",
        "field_name": "Name",
        "log_object": "SD",
        "log_subobject": "ORDER",
    }
    for values in (
        {"cpi_host": "http://cpi.example.invalid"},
        {"field_name": "../Name"},
        {"salesforce_host": settings["cpi_host"]},
    ):
        with pytest.raises(ValueError):
            Profile(**(settings | values))
    calls = []

    def handle(req):
        assert req.method == "GET" and req.url.scheme == "https"
        calls.append(req.url.host)
        if req.url.host == settings["cpi_host"]:
            assert req.headers["Authorization"] == "Bearer local-qs_cpi"
            assert req.url.path == "/api/v1/MessageProcessingLogs('TEST-01')"
            assert req.url.params["$select"] == "MessageGuid,Status"
            return httpx.Response(
                200,
                json={
                    "d": {
                        "MessageGuid": "TEST-01",
                        "Status": "FAILED",
                        "body": "intern-nicht-zeigen",
                    }
                },
            )
        assert req.url.host == settings["salesforce_host"]
        assert req.headers["Authorization"] == "Bearer local-qs_salesforce"
        assert req.url.path == "/services/data/v60.0/sobjects/Account/describe/"
        return httpx.Response(
            200,
            json={
                "name": "Account",
                "fields": [
                    {"name": "Name", "nillable": False, "help": "intern-nicht-zeigen"}
                ],
            },
        )

    link = tmp_path / (str(key) + ".json")
    sap = tmp_path / (str(key) + ".bal.json")
    values = {
        "execution_id": str(key),
        "external_id": "REF-1",
        "message_guid": "TEST-01",
    }
    log = {
        "OBJECT": "SD",
        "SUBOBJECT": "ORDER",
        "EXTNUMBER": "REF-1",
        "messages": [{"MSGTY": "E", "MSGID": "V1", "MSGNO": "012"}],
    }
    link.write_text(json.dumps(values))
    sap.write_text(json.dumps(log))
    readers = Readers(
        Profile(**settings), tmp_path, Keys(), transport=httpx.MockTransport(handle)
    )
    report = collect(Events(), row, readers)
    assert calls == [settings["cpi_host"], settings["salesforce_host"]]
    assert report["facts"][-3:] == [
        "SAP · E V1 012",
        "CPI · Verarbeitungsstatus FAILED",
        "Salesforce · Account.Name · Nullwert zulässig nein",
    ]
    for secret in (
        "REF-1",
        "TEST-01",
        "local-qs_",
        "intern-nicht-zeigen",
        "Simulatorprotokoll",
    ):
        assert secret not in str(report)
    calls.clear()
    for change in (
        {"raw_ok": False},
        {"technical_only": True},
        {"reason": "Anmeldefrist abgelaufen"},
    ):
        collect(Events(), row | change, readers)
    assert not calls
    for change in (
        {"execution_id": str(uuid4())},
        {"message_guid": "1')?$expand=txt"},
        {"host": "x.invalid"},
    ):
        link.write_text(json.dumps(values | change))
        assert "Salesforce-Metadaten" in collect(Events(), row, readers)["missing"]
    assert not calls
    link.write_text(json.dumps(values))
    sap.write_text(json.dumps(log | {"EXTNUMBER": "REF-2"}))

    def mismatch(req):
        calls.append(req.url.host)
        if req.url.host == settings["cpi_host"]:
            return httpx.Response(
                302, headers={"location": "https://untrusted.invalid"}
            )
        return httpx.Response(200, json={"name": "Other", "fields": []})

    readers = Readers(
        Profile(**settings), tmp_path, Keys(), transport=httpx.MockTransport(mismatch)
    )
    report = collect(Events(), row, readers)
    assert calls == [settings["cpi_host"], settings["salesforce_host"]]
    assert report["missing"][-3:] == [
        "SAP-Anwendungsprotokoll",
        "CPI-Verarbeitungsprotokoll",
        "Salesforce-Metadaten",
    ]
    assert report["sources"] == ["Runner-Ereignisse"]

    from tools.probe_sources import probe

    assert probe(readers, key) == 1
    assert "nicht bestätigt" in capsys.readouterr().out
    sap.write_text(json.dumps(log))
    readers = Readers(
        Profile(**settings), tmp_path, Keys(), transport=httpx.MockTransport(handle)
    )
    assert probe(readers, key) == 0
    output = capsys.readouterr().out
    assert (
        output.count("lesbar") == 3
        and "FAILED" not in output
        and "local-qs_" not in output
    )

    def wrong_id(req):
        if req.url.host == settings["cpi_host"]:
            return httpx.Response(
                200, json={"d": {"MessageGuid": "OTHER", "Status": "COMPLETED"}}
            )
        return httpx.Response(
            200,
            json={"name": "Account", "fields": [{"name": "Name", "nillable": "false"}]},
        )

    readers = Readers(
        Profile(**settings), tmp_path, Keys(), transport=httpx.MockTransport(wrong_id)
    )
    report = collect(Events(), row, readers)
    assert report["missing"][-2:] == [
        "CPI-Verarbeitungsprotokoll",
        "Salesforce-Metadaten",
    ]
    assert "SAP-Anwendungsprotokoll" in report["sources"]
