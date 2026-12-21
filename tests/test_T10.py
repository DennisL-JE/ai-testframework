from dataclasses import replace
from uuid import uuid4

import pytest
from leitstand_rf.scopes import Binding, Graph, Node, Result, bind, decide
from leitstand_rf.state import State as S
from playwright.sync_api import expect
from test_T02 import client, login
from test_T04 import wait
from test_T09 import order, page_login, stored

from apps.api.storage import connect
from apps.worker.queue import ROOT, receive


def test_EXEC_004_A01_EXEC_007_A01(page):
    page_login(page, "admin")
    page.get_by_text("Scopes und Datenübergabe").click()
    source = page.locator(".scope article").filter(has_text="Auftragsnummer lesen")
    source.get_by_role("checkbox", name="order-demo").check()
    page.get_by_text("Scope in Git speichern").click()
    expect(page.locator(".scope [role=alert]")).to_contain_text("Zyklus")
    page.get_by_text("Scopes neu laden").click()
    expect(source.get_by_role("checkbox", name="order-demo")).not_to_be_checked()
    page.get_by_label("Scope-Name").fill("Referenzauftrag")
    page.get_by_text("Scope in Git speichern").click()
    expect(page.get_by_text("Scope in Git gespeichert")).to_be_visible()
    with client() as c:
        login(c, "admin")
        snapshot = c.get("scopes").json()
        graph = snapshot["graphs"][0]
        assert graph["title"] == "Referenzauftrag"
        graph["nodes"][-1].update(
            predecessors=["order-read", "order-demo"], inputs=[{"target": "NUMBER"}]
        )
        body = {"parent": snapshot["revision"], **graph}
        assert c.put("scopes", json=body).status_code == 422
        graph["nodes"][-1]["inputs"][0].update(source="order-read", output="NUMBER")
        body["key"] = "zweiquellen"
        c.put("scopes", json=body).raise_for_status()
        assert c.put("scopes", json=body).status_code == 409
        login(c, "sap")
        assert c.put("scopes", json=body).status_code == 403
    auto = Node(
        suite="B", predecessors=("order-read",), inputs=(Binding(target="NUMBER"),)
    )
    assert bind(auto, auto.inputs[0]).source == "order-read"
    with pytest.raises(ValueError, match="Zyklus"):
        Graph(
            key="Kette",
            title="Kette",
            nodes=(
                Node(suite="A", predecessors=("C",)),
                Node(suite="B", predecessors=("A",)),
                Node(suite="C", predecessors=("B",)),
            ),
        )


def test_EXEC_005_A02_EXEC_005_A03_EXEC_005_A04_EXEC_005_A05_EXEC_016_A01_EXEC_016_A02_EXEC_033_A03():
    run = uuid4()
    own = {"NUMBER": "1000"}
    source = Result(
        run, "V1", "order-read", uuid4(), S.FINISHED, "PASS", {"NUMBER": "4711"}
    )
    waiting = Result(run, "V1", "C", uuid4(), S.RUNNING)
    other = replace(source, variant="V2", execution=uuid4(), outputs={"NUMBER": "8123"})
    another_run = replace(source, run=uuid4(), outputs={"NUMBER": "5555"})
    missing = replace(source, outputs={})
    for policy in ("own", "prefer", "require"):
        node = Node(
            suite="B",
            predecessors=("order-read",),
            inputs=(Binding(target="NUMBER", policy=policy),),
        )
        one = decide(node, run, "V1", [source, other, another_run], own)
        two = decide(node, run, "V2", [source, other, another_run], own)
        assert one.values[0].value == ("1000" if policy == "own" else "4711")
        assert two.values[0].value == ("1000" if policy == "own" else "8123")
        absent = decide(node, run, "V1", [missing, other, another_run], own)
        if policy == "require":
            assert absent.cause == source.execution and "NUMBER" in absent.reason
        else:
            assert absent.values[0].source is None and absent.values[0].value == "1000"
        for state in (S.RUNNING, S.WAITING, S.PLANNED):
            assert (
                decide(node, run, "V1", [replace(source, state=state)], own).state
                == S.PLANNED
            )
        for state, verdict in [
            (S.FINISHED, "FAIL"),
            (S.FINISHED, "SKIP"),
            (S.MISSED, None),
            (S.ABORTED, None),
            (S.BLOCKED, None),
        ]:
            failure = replace(source, state=state, verdict=verdict)
            both = node.model_copy(update={"predecessors": ("C", "order-read")})
            blocked = decide(both, run, "V1", [waiting, failure], own)
            assert blocked.state == S.BLOCKED and blocked.cause == source.execution
            assert decide(Node(suite="C"), run, "V1", [failure], own).state == S.WAITING
            cause = uuid4()
            assert (
                decide(node, run, "V1", [replace(failure, cause=cause)], own).cause
                == cause
            )
        if policy == "require":
            assert decide(both, run, "V1", [waiting, missing], own).state == S.BLOCKED


def launch(c, scenario="normal", suffix="A"):
    data = order(c.get("parameters").json(), suffix)
    data.update(revision=c.get("scopes").json()["revision"], scenario=scenario)
    url = "scopes/auftrag/start"
    ticket = c.post(url, json=data).raise_for_status().json()
    assert c.post(url, json=data).json() == ticket
    conflict = c.post(
        url, json={**data, "scenario": "normal" if scenario != "normal" else "omit"}
    )
    assert conflict.status_code == 409
    return {e["suite_id"]: e["execution_id"] for e in ticket["entries"]}


@pytest.mark.parametrize(("suffix", "number"), [("A", "4711"), ("B", "8123")])
def test_EXEC_005_A01_EXEC_005_A05_EXEC_015_A01_EXEC_033_A01(suffix, number):
    with client() as c:
        login(c, "team")
        ids = launch(c, suffix=suffix)
        assert len(set(ids.values())) == 3
        b = wait(c, "runs/" + ids["order-demo"], seconds=65)
        assert b["bindings"] == [
            {
                "target": "NUMBER",
                "field": "NUMBER",
                "source_id": ids["order-read"],
                "value": number,
            }
        ]
        assert b["result"]["tests"][0]["status"] == "PASS"
        plan = stored(b["execution_id"])
        assert {str(e.execution_id) for e in plan.entries} == set(ids.values())
        for suite, key in ids.items():
            row = wait(c, "runs/" + key)
            assert (
                row["suite_id"] == suite
                and row["run_id"] == b["run_id"]
                and row["rf_calls"] == 1
            )
            assert row["result"]["manifest"]["execution_id"] == key
            assert row["result"]["manifest"]["commit"] == row["revision"]
            assert row["result"]["tests"][0]["status"] == "PASS"
            with connect() as db:
                receive(db, plan, ROOT / key)
                assert (
                    db.execute(
                        "select count(*) as n from outcome where execution_id=%s",
                        (key,),
                    ).fetchone()["n"]
                    == 1
                )
        if suffix == "A":
            plain = order(c.get("parameters").json())
            new = c.post("runs", json=plain).raise_for_status().json()
            url = "runs/" + new["execution_id"]
            assert c.get(url).json()["bindings"] == [] and new["run_id"] != b["run_id"]
            c.post(url + "/stop").raise_for_status()
            wait(c, url)


@pytest.mark.parametrize("scenario", ["omit", "missing"])
def test_EXEC_005_A03_EXEC_005_A04_EXEC_033_A03(scenario):
    with client() as c:
        login(c, "team")
        ids = launch(c, scenario)
        b = wait(c, "runs/" + ids["order-demo"])
        assert b["state"] == "Blockiert" and not b["rf_calls"] and b["result"] is None
        assert (
            b["blocked_by"] == ids["order-read"]
            and not (ROOT / ids["order-demo"]).exists()
        )
        assert ("NUMBER" if scenario == "omit" else "FAIL") in b["reason"]
        assert wait(c, "runs/" + ids["stock"])["result"]["tests"][0]["status"] == "PASS"
        login(c, "sap")
        data = order(c.get("parameters").json())
        data.update(revision=c.get("scopes").json()["revision"], scenario="normal")
        assert c.post("scopes/auftrag/start", json=data).status_code == 403


def test_EXEC_016_A02_EXEC_033_A03_deadline():
    from psycopg.types.json import Jsonb

    from apps.api.scopes import load
    from apps.worker.scopes import advance

    run = uuid4()
    graph = next(g for g in load()["graphs"] if g.key == "auftrag")
    ids = {node.suite: uuid4() for node in graph.nodes}
    with connect() as db, db.transaction(force_rollback=True):
        db.execute(
            "insert into scope_run values(%s,'admin',%s,%s,%s,%s)",
            (
                run,
                uuid4(),
                load()["revision"],
                Jsonb(graph.model_dump(mode="json")),
                Jsonb({}),
            ),
        )
        for name, key in ids.items():
            db.execute(
                "insert into execution(execution_id,run_id,suite_id,variant_id,actor,scenario,request_id,plan,state) values(%s,%s,%s,'V1','admin','normal',%s,%s,%s)",
                (
                    key,
                    run,
                    name,
                    uuid4(),
                    Jsonb(
                        {
                            "inputs": {
                                "mapping": {"number": "4711", "customer": "K-4711"}
                            }
                        }
                    ),
                    "Verpasst" if name == "order-read" else "Geplant",
                ),
            )
        advance(db)
        advance(db)
        results = {
            row["suite_id"]: row
            for row in db.execute("select * from execution where run_id=%s", (run,))
        }
        assert results["order-demo"]["state"] == "Blockiert"
        assert results["order-demo"]["blocked_by"] == ids["order-read"]
        assert results["stock"]["state"] == "Wartend"
        assert not any(row["rf_calls"] for row in results.values())
        assert not db.execute(
            "select 1 from outcome join execution using(execution_id) where run_id=%s",
            (run,),
        ).fetchone()


def test_EXEC_005_A03_scope_browser(page):
    b = page.context.browser
    for user in ("sap", "admin", "team"):
        p = b.new_page(locale="de-DE")
        page_login(p, user)
        p.get_by_text("Scopes und Datenübergabe").click()
        p.get_by_label("Umgebung").select_option("QS-A")
        go = p.get_by_role("button", name="Scope starten")
        expect(go).to_be_visible()
        if user == "sap":
            expect(go).to_be_disabled()
            expect(p.get_by_text("Scope in Git speichern")).not_to_be_visible()
        if user == "admin":
            p.get_by_role("button", name="Neuer Scope").click()
            expect(go).to_be_disabled()
            expect(p.locator(".scope article")).to_have_count(0)
            pending = []
            p.route("**/api/v1/scopes", pending.append)
            with p.expect_request("**/api/v1/scopes"):
                p.get_by_text("Scopes neu laden").click()
            expect(p.locator(".scope")).to_contain_text("Bitte warten")
            expect(p.get_by_text("Scopes neu laden")).to_be_disabled()
            pending[0].fulfill(status=409, json={"detail": "Scope geändert"})
            expect(p.locator(".scope [role=alert]")).to_contain_text("Scope geändert")
        if user == "team":
            expect(go).to_be_enabled()
            p.get_by_label("Scope-Simulation").select_option("omit")
            with p.expect_response("**/api/v1/scopes/auftrag/start") as accepted:
                go.click()
            run = accepted.value.json()["run_id"]
            expect(p.get_by_text("Scope angenommen · " + run)).to_be_visible()
            expect(p.locator(".summary")).to_contain_text(run)
            expect(p.locator(".summary")).to_contain_text(
                "order-demo · Blockiert", timeout=40000
            )
            expect(p.locator(".summary")).to_contain_text(
                "stock · Abgeschlossen", timeout=40000
            )
            p.locator(".summary").get_by_text(
                "order-demo · Blockiert", exact=False
            ).click()
            expect(p.locator(".summary")).to_contain_text("Pflichtfeld NUMBER fehlt")
        print(user, "OK", flush=True)
        p.close()
