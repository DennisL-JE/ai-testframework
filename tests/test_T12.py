from hashlib import sha256
from pathlib import Path

from leitstand_rf.plan import Manifest, Plan
from robot.api import ExecutionResult
from test_T02 import client, login
from test_T04 import wait
from test_T09 import order


def test_ACCESS_004_A01():
    root = Path("/cli-check")
    expected = (root / "commit").read_text()
    assert not (root / "unbekannt").exists()
    seen = set()
    for suite in (
        "stock",
        "sales-orders",
        "customers",
        "order-read",
        "order-demo",
        "order-create",
    ):
        folder = root / suite
        plan = Plan.model_validate_json((folder / "plan.json").read_bytes())
        (entry,) = plan.entries
        manifest = Manifest.model_validate_json((folder / "manifest.json").read_bytes())
        assert plan.commit == manifest.commit == expected
        assert manifest.suite_id == entry.suite_id == suite and manifest.pool == "cli"
        assert manifest.variant_id == entry.variant_id
        assert plan.inputs.site == ("QS-B" if suite == "customers" else "QS-A")
        assert (
            manifest.execution_id == entry.execution_id
            and manifest.run_id == plan.run_id
        )
        seen.update([manifest.execution_id, manifest.run_id])
        assert {a.path for a in manifest.artifacts} == {
            "report.html",
            "log.html",
            "output.xml",
        }
        for a in manifest.artifacts:
            raw = (folder / a.path).read_bytes()
            assert sha256(raw).hexdigest() == a.digest and len(raw) == a.size
        native = ExecutionResult(folder / "output.xml").suite
        assert native.tests and all(t.status == "PASS" for t in native.all_tests)
    assert len(seen) == 12


def test_EXEC_009_A01():
    with client() as c:
        login(c, "team")
        selections = c.get("parameters").json()
        ticket = order(selections)
        result = c.post("runs", json=ticket).raise_for_status().json()
        assert c.post("runs", json=ticket).json() == result
        key = result["execution_id"]
        actual = wait(c, "runs/" + key)
        manifest = actual["result"]["manifest"]
        assert manifest["pool"] == "web" and manifest["run_id"] == result["run_id"]
        assert actual["rf_calls"] == 1
        assert (
            c.post(
                "runs", json={**order(selections), "channel": "deployment"}
            ).status_code
            == 422
        )
        next_ticket = {**order(selections), "suite_id": "stock"}
        another = c.post("runs", json=next_ticket).raise_for_status().json()
        assert another["run_id"] != result["run_id"] and another["execution_id"] != key
        assert (
            wait(c, "runs/" + another["execution_id"])["result"]["tests"][0]["status"]
            == "PASS"
        )
