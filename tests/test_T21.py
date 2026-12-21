from base64 import b64encode
from uuid import uuid4

import httpx
import pytest
from playwright.sync_api import expect
from test_T02 import client, login
from test_T04 import enter, live, start, wait
from test_T09 import page_login

from apps.ai.gateway import Refused, bind, perform
from apps.ai.guard import color_sample, execution_picture
from apps.ai.provider import BASES, Access
from apps.api.executions import ROOT
from apps.api.security import vault
from apps.api.storage import connect


def trace():
    return (
        httpx.get(
            "http://model:8000/trace",
            headers={"Authorization": "Bearer " + vault.resolve("model_key").value},
        )
        .raise_for_status()
        .json()
    )


def policy(c, enabled):
    c.put(
        "ai/policy", json={"send_images": enabled, "private_fields": ["Anschrift"]}
    ).raise_for_status()


def config(name, model="text-local", provider="OpenAI", **values):
    return Access(
        name=name, model=model, provider=provider, base=BASES[provider], **values
    ).model_dump()


def save(c, cfg):
    return c.post("ai/access", json=cfg).raise_for_status().json()["revision"]


def verify(c, revision):
    return c.post(f"ai/test/{revision}", timeout=15)


def use(c, skill, rev):
    return c.put("ai/assignment", json={"skill": skill, "revision": rev})


def vision(c):
    policy(c, True)
    rev = save(
        c,
        config(
            "Bilder", "vision-local", "Amber Search", images=True, input_bytes=2000000
        ),
    )
    assert verify(c, rev).raise_for_status().json()["verified"] == ["text", "images"]
    for name in ("Erstellen", "Analyse", "Bildprüfung"):
        use(c, name, rev).raise_for_status()
    return rev


def test_ACCESS_015_A01_ACCESS_017_A01(page):
    with client() as c:
        cfg = config(
            "Büro",
            "text-local",
            "Amber Search",
            input_bytes=25000,
            output_tokens=100,
            parallel=3,
            timeout=6,
            retries=2,
            price_in=1.2,
            price_out=2.5,
            limit=0.6,
        )
        assert c.get("ai").status_code == 401
        login(c, "sap")
        for method, path, body in [
            ("GET", "ai", None),
            ("POST", "ai/access", cfg),
            ("POST", "ai/test/1", None),
            ("PUT", "ai/policy", {"send_images": True, "private_fields": []}),
            ("PUT", "ai/assignment", {"revision": 1, "skill": "Analyse"}),
            ("PUT", "ai/simulation", {"online": False}),
        ]:
            assert c.request(method, path, json=body).status_code == 403
        page_login(page, "sap")
        expect(page.get_by_text("Test starten", exact=True)).to_be_visible()
        expect(page.get_by_text("KI-Zugänge und Verbrauch")).to_have_count(0)
        login(c, "admin")
        for invalid in [
            {"base": "https://example.invalid"},
            {"reference": "admin"},
            {"api_key": "x"},
            {"parallel": 0},
            {"price_in": None},
        ]:
            assert c.post("ai/access", json=cfg | invalid).status_code == 422
        assert c.put("ai/simulation", json={"online": "true"}).status_code == 422
        assert (
            c.put(
                "ai/policy", json={"send_images": True, "private_fields": ["*"]}
            ).status_code
            == 422
        )
        assert verify(c, 999999).status_code == 404
        assert use(c, "Unbekannt", None).status_code == 404
        use(c, "Suche", None).raise_for_status()
        before = trace()
        with pytest.raises(Refused, match="zugeordnet"):
            bind("admin", "Suche", "1")
        inactive = save(c, cfg | {"active": False})
        assert verify(c, inactive).status_code == 409
        rev = save(c, cfg)
        assert use(c, "Suche", rev).status_code == 409
        assert trace() == before
        data = c.get("ai").raise_for_status()
        assert vault.resolve("model_key").value not in data.text
        assert (
            next(a["config"] for a in data.json()["access"] if a["revision"] == rev)
            == cfg
        )
        page.context.clear_cookies()
        page_login(page, "admin")
        page.get_by_text("KI-Zugänge und Verbrauch").click()
        page.route(
            "**/ai/test/*",
            lambda route: (
                route.continue_()
                if page.get_by_text(
                    "KI-Einstellungen werden verarbeitet …"
                ).is_visible()
                else route.abort()
            ),
        )

        row = page.locator("div.row").filter(
            has=page.locator("strong").filter(has_text=f"Büro · V{rev} ·")
        )
        row.get_by_role("button", name="Verbindung prüfen").click()
        expect(row.get_by_text("Text geprüft")).to_be_visible()
        page.get_by_label("API-Endpunkt").fill("https://example.invalid")
        page.get_by_role("button", name="Zugang versionieren").click()
        expect(page.get_by_text("Ungültige Eingabe").last).to_be_visible()


def test_ACCESS_014_A01_ACCESS_016_A01_ACCESS_018_A01_ACCESS_019_A01():
    with client() as c:
        login(c, "admin")
        wrong = save(c, config("Nur Suche", "search-local"))
        assert verify(c, wrong).status_code == 409
        assert use(c, "Analyse", wrong).status_code == 409
        rev = save(c, config("Text", price_in=2.0, price_out=5.0))
        assert verify(c, rev).is_success
        before = trace()
        assert use(c, "Bildprüfung", rev).status_code == 409 and before == trace()
        first = use(c, "Bericht", rev).raise_for_status().json()["version"]
        old = bind("admin", "Bericht", "Stand-A")
        amber = save(c, config("Amber", "text-local", "Amber Search"))
        assert verify(c, amber).is_success
        assert use(c, "Bericht", amber).json()["version"] > first
        new = bind("admin", "Bericht", "Stand-B")
        assert old.revision == rev and new.revision == amber
        for job in (old, new):
            assert perform(job, {"Test": "gleich"}) == "BEREIT"
        with pytest.raises(Refused):
            perform(old, {})
        calls = trace()[-2:]
        assert [x["path"] for x in calls] == [
            "/v1/chat/completions",
            "/api/beta/openai/v1/chat/completions",
        ]
        assert calls[0]["body"] == calls[1]["body"] and "tools" not in calls[0]["body"]
        with connect() as db:
            assert db.execute(
                "select skill_version,binding from ai_job where id=%s", (old.id,)
            ).fetchone() == {"skill_version": "Stand-A", "binding": first}
            assert db.execute(
                "select 1 from audit where actor='admin' and action='KI-Zuordnung geändert' and subject like 'Bericht %%'"
            ).fetchone()
        rows = {
            r["provider"]: r
            for r in c.get("ai").json()["usage"]
            if r["skill"] == "Bericht"
        }
        assert rows["Amber Search"]["cost"] is None
        item = rows["OpenAI"]
        assert float(item["cost"]) == pytest.approx(item["requests"] * 63 / 1e6)
        assert (
            item["inputs"] == 24 * item["requests"]
            and item["outputs"] == 3 * item["requests"]
        )
        assert float(item["latency"]) > 0 and float(item["errors"]) == 0


def test_ACCESS_010_A01_ACCESS_011_A01_ACCESS_017_A02():
    with client() as c:
        login(c, "admin")
        rev = vision(c)
        key = vault.resolve("model_key").value
        data = {
            "Anschrift": "vertraulich",
            "Wert": "4711",
            "Liste": [{"aNschriFT": "vertraulich", "Passwort": "GEHEIM"}],
            "Dokument": "Kennwort: GEHEIM",
            "Test": "Token=" + key,
            "Rohdatei": b"GEHEIM",
            "Bild": "data:image/png;base64,1234",
        }
        try:
            for enabled in (False, True):
                policy(c, enabled)
                if not enabled:
                    with pytest.raises(Refused, match="Bildversand"):
                        perform(
                            bind("admin", "Bildprüfung", "1", True),
                            data,
                            color_sample(),
                        )
                    assert verify(c, rev).status_code == 409
                    assert len(trace()[-1]["body"]["messages"][0]["content"]) == 1
                    rev = vision(c)
                    policy(c, False)
                for site, name in (("SAP", "Analyse"), ("Salesforce", "Erstellen")):
                    for _ in range(2):
                        perform(
                            bind("admin", name, "1"),
                            dict(data, App=site),
                            color_sample(),
                        )
                    a, b = trace()[-2:]
                    assert a == b
                    parts = a["body"]["messages"][0]["content"]
                    assert (
                        len(parts) == 1 + enabled
                        and site in parts[0]["text"]
                        and "4711" in parts[0]["text"]
                    )
                    for value in ("GEHEIM", "vertraulich", key, "1234"):
                        assert value not in parts[0]["text"]
            ticket = uuid4().hex
            old = bind("admin", "Erstellen", "1")
            c.put("ai/simulation", json={"online": False}).raise_for_status()
            with pytest.raises(Refused, match="Technischer Fehler"):
                perform(old, dict(data, Versuch=ticket), color_sample())
            failed = [x for x in trace() if ticket in str(x)]
            assert (
                len(failed) == 2
                and failed[0] == failed[1]
                and "GEHEIM" not in str(failed)
            )
            assert all(
                x["body"]["model"] == "vision-local"
                and x["path"].startswith("/api/beta/")
                for x in failed
            )
            row = next(
                u for u in c.get("ai").json()["usage"] if u["skill"] == "Erstellen"
            )
            assert float(row["errors"]) > 0 and row["cost"] is None
        finally:
            c.put("ai/simulation", json={"online": True}).raise_for_status()
            policy(c, False)


@pytest.mark.parametrize("enabled", [False, True])
def test_EXEC_032_A06_EXEC_032_A03_EXEC_032_A09(enabled):
    with client() as c, client() as other:
        login(c, "admin")
        login(other, "sap")
        vision(c)
        policy(c, enabled)
        marker = "MFA" + uuid4().hex[:7]
        try:
            url = start(c, "mfa")
            key = url.split("/")[1]
            initial = c.get(url).json()
            assert initial["phase"] != "view"
            with pytest.raises(Refused):
                execution_picture("admin", key)
            run = wait(c, url, "login")
            conn = str(uuid4())
            assert live(other, run, "frame", conn).status_code == 403
            assert live(c, run, "login", conn).status_code == 200
            enter(c, run, conn, action="click", x=640, y=227).raise_for_status()
            for char in marker:
                enter(c, run, conn, action="type", text=char).raise_for_status()
            login_frame = live(c, run, "frame", conn).raise_for_status().content
            assert live(other, run, "frame", conn).status_code == 403
            with pytest.raises(Refused):
                execution_picture("admin", key)
            perform(
                bind("admin", "Analyse", "1"),
                {"Passwort": marker, "screenshot": login_frame},
                login_frame,
            )
            parts = trace()[-1]["body"]["messages"][0]["content"]
            assert len(parts) == 1 and marker not in str(parts)
            assert live(c, run, "release", conn).is_success
            conn = str(uuid4())
            live(c, run, "login", conn).raise_for_status()
            assert c.get(url).json()["login_deadline"] == run["login_deadline"]
            enter(c, run, conn, action="click", x=200, y=290).raise_for_status()
            resumed = wait(c, url, "view")
            assert resumed["session_id"] == run["session_id"]
            picture = execution_picture("admin", key)
            assert picture.data != login_frame
            perform(bind("admin", "Analyse", "1"), {"Status": "angemeldet"}, picture)
            assert len(trace()[-1]["body"]["messages"][0]["content"]) == 1 + enabled
            result = wait(c, url)
            assert result["result"]["tests"][0]["status"] == "PASS"
            assert marker not in str(result) and marker not in str(trace())
            assert b64encode(login_frame).decode() not in str(trace())
            for path in (ROOT / key).rglob("*"):
                if path.is_file():
                    contents = path.read_bytes()
                    assert (
                        marker.encode() not in contents
                        and login_frame not in contents
                        and b64encode(login_frame) not in contents
                    )
            with connect() as db:
                assert marker not in str(db.execute("select * from audit").fetchall())
        finally:
            policy(c, False)


def test_ACCESS_011_A01_ACCESS_017_A02_retry_policy(monkeypatch):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Event

    from apps.ai import gateway

    sent = Event()
    original = gateway.adapter.request

    def checked(*args):
        try:
            return original(*args)
        finally:
            sent.set()

    with client() as c, ThreadPoolExecutor(max_workers=1) as worker:
        login(c, "admin")
        vision(c)
        job = bind("admin", "Analyse", "1")
        token = uuid4().hex
        monkeypatch.setattr(gateway.adapter, "request", checked)
        c.put("ai/simulation", json={"online": False}).raise_for_status()
        try:
            pending = worker.submit(perform, job, {"Prüfung": token}, color_sample())
            assert sent.wait(5)
            policy(c, False)
            with pytest.raises(Refused, match="Technischer Fehler"):
                pending.result(timeout=8)
            parts = [
                x["body"]["messages"][0]["content"] for x in trace() if token in str(x)
            ]
            assert [len(x) for x in parts] == [2, 1]
            assert parts[0][0] == parts[1][0]
        finally:
            c.put("ai/simulation", json={"online": True}).raise_for_status()
            policy(c, False)


def test_NFR_004_A01_model_outage():
    from test_T09 import order

    with client() as c:
        login(c, "admin")
        cfg = config("Offline")
        rev = save(c, cfg)
        verify(c, rev).raise_for_status()
        use(c, "Korrektur", rev).raise_for_status()
        c.put("ai/simulation", json={"online": False}).raise_for_status()
        try:
            with pytest.raises(Refused):
                perform(bind("admin", "Korrektur", "1"), {"Vorgang": "Ausfall"})
            key = (
                c.post(
                    "runs",
                    json={**order(c.get("parameters").json()), "suite_id": "stock"},
                )
                .raise_for_status()
                .json()["execution_id"]
            )
            assert wait(c, "runs/" + key)["result"]["tests"][0]["status"] == "PASS"
        finally:
            c.put("ai/simulation", json={"online": True}).raise_for_status()


def test_ACCESS_015_A01_limits():
    with client() as c:
        login(c, "admin")
        before = trace()
        rev = save(c, config("Limit", price_in=1.0, price_out=1.0, limit=1e-8))
        assert verify(c, rev).status_code == 409 and trace() == before
        rev = save(c, config("Größe", input_bytes=256))
        verify(c, rev).raise_for_status()
        use(c, "Auswirkung", rev).raise_for_status()
        before = trace()
        with pytest.raises(Refused, match="zu groß"):
            perform(bind("admin", "Auswirkung", "1"), {"Text": "Satz. " * 1000})
        assert trace() == before
