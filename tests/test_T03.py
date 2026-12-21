import json
import subprocess
from itertools import product
from pathlib import Path

import pytest
from leitstand_rf.plan import Entry, Manifest, Plan, Selection, manifest
from leitstand_rf.source import read_source
from leitstand_rf.state import State, replay
from robot.api import ExecutionResult


@pytest.fixture
def checkout(tmp_path):
    repo = tmp_path / "repo"
    subprocess.run(["git", "clone", "/remote/orders.git", repo], check=True)
    return repo


def execute(repo, name, args, expected=0):
    folder = repo.parent / name
    result = subprocess.run(
        ["robot", "-d", folder, *args, "suites"],
        cwd=repo,
        capture_output=True,
        check=False,
    )
    assert result.returncode == expected, result.stdout
    return [t.name for t in ExecutionResult(folder / "output.xml").suite.all_tests]


def compare(repo, selection, native, expected):
    assert (
        execute(repo, "wrapped", selection.arguments())
        == execute(repo, "native", native)
        == expected
    )


def test_EXEC_001_A01(checkout):
    compare(
        checkout,
        Selection(test=("Auftrag prüfen",)),
        ["--test", "Auftrag prüfen"],
        ["Auftrag prüfen"],
    )


def test_EXEC_002_A01(checkout):
    compare(
        checkout,
        Selection(suite=("Vertrieb",)),
        ["--suite", "Vertrieb"],
        ["Auftrag prüfen", "Buchungskreis prüfen"],
    )


def test_EXEC_008_A01(checkout):
    compare(
        checkout,
        Selection(include=("regressionANDapi",), exclude=("kunden",)),
        ["--include", "regressionANDapi", "--exclude", "kunden"],
        ["Buchungskreis prüfen"],
    )


def test_EXEC_033_A01(tmp_path):
    plan = Plan(
        commit="a" * 40,
        entries=tuple(
            Entry(suite_id=s, variant_id=v)
            for s, v in product(["A", "B"], ["1000/1100/01/00", "1000/2000/02/00"])
        ),
    )
    path = tmp_path / "plan.json"
    path.write_text(plan.model_dump_json())
    assert Plan.model_validate_json(path.read_bytes()) == plan
    assert len({e.execution_id for e in plan.entries}) == 4
    assert Entry(suite_id="A").variant_id == "standard"


def deliveries():
    return json.loads(Path("tests/fixtures/deliveries.json").read_text())


def test_EXEC_033_A02():
    first = Entry(suite_id="A")
    for second in [
        first,
        Entry(suite_id="A"),
        Entry(suite_id="A", selection=Selection(test=("B",))),
        Entry(suite_id="B", execution_id=first.execution_id),
    ]:
        with pytest.raises(ValueError):
            Plan(commit="a" * 40, entries=(first, second))
    calls = []
    case = deliveries()[0]
    assert replay(first, case["events"], calls.append)[1] == State.FINISHED
    assert calls == [first]


def test_EXEC_033_A03():
    first = Entry(suite_id="A")
    for case in deliveries()[1:]:
        identity, state, result = replay(
            first, case["events"], lambda _: pytest.fail("Unerwarteter Aufruf")
        )
        assert (
            identity == first.execution_id
            and result is None
            and state in {State.MISSED, State.BLOCKED}
        )


def test_MANAGE_003_A02(checkout):
    path = checkout / "suites/vertrieb/auftrag.robot"
    marker = checkout / "imported"
    (path.parent / "Unsafe.py").write_text(f"open('{marker}', 'w').close()")
    path.write_text(
        path.read_text().replace(
            "*** Settings ***", "*** Settings ***\nLibrary    Unsafe.py"
        )
    )
    data, resources = read_source(path)
    assert not marker.exists() and resources == ["../../resources/auftrag.resource"]
    assert (
        data.tests[0].testId == "order-01"
        and data.tests[0].steps[1].expect == "REST.Nummer gleich S01.Auftragsnummer"
    )
    for file in [path, path.with_suffix(".json")]:
        file.write_text(file.read_text().replace("S02", "S01"))
    with pytest.raises(ValueError, match="Schritt"):
        read_source(path)


def test_MANAGE_007_A01(checkout):
    path = checkout / "suites/kunden.robot"
    source = path.read_bytes()
    path.unlink()
    before = execute(checkout, "before", ["--test", "Buchungskreis prüfen"])
    path.write_bytes(source)
    assert execute(checkout, "after", ["--test", "Buchungskreis prüfen"]) == before
    assert execute(checkout, "customer", ["--include", "kunden"]) == ["Kunde prüfen"]


def test_REPORT_001_A01(checkout, tmp_path):
    args = ["--test", "Auftrag prüfen"]
    execute(checkout, "good", args)
    execute(checkout, "bad", [*args, "--variable", "SCENARIO:missing"], 1)
    subprocess.run(
        [
            "rebot",
            "--nostatusrc",
            "-d",
            tmp_path / "combined",
            "--output",
            "joined.xml",
            tmp_path / "good/output.xml",
            tmp_path / "bad/output.xml",
        ],
        check=True,
    )
    assert [
        t.status
        for t in ExecutionResult(tmp_path / "combined/joined.xml").suite.all_tests
    ] == ["PASS", "FAIL"]
    commit = subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=checkout, text=True
    ).strip()
    for name in ["good", "bad"]:
        entry = Entry(
            suite_id="sales-orders", selection=Selection(test=("Auftrag prüfen",))
        )
        plan = Plan(commit=commit, entries=(entry,))
        report = manifest(plan, entry, tmp_path / name, "Abgeschlossen")
        assert len(report.artifacts) == 3
        assert (
            Manifest.model_validate_json(report.model_dump_json()).checksum()
            == report.checksum()
        )
        assert (
            report.execution_id == entry.execution_id and report.run_id == plan.run_id
        )
    assert (tmp_path / "combined/report.html").is_file()
