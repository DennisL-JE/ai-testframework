"""Native Robot-Daten bleiben unangetastet. Ursachen werden je Ausführung gruppiert."""

from uuid import UUID, uuid5

from .state import EDGES, State


def facts(test):
    common = []
    parent = test.parent
    while parent:
        for role, fixture in (
            ("Suite-Setup", parent.setup),
            ("Suite-Teardown", parent.teardown),
        ):
            if fixture and fixture.status == "FAIL":
                common.append([role, parent.id])
        parent = parent.parent
    stopped = "robot:exit" in test.tags
    own = any(getattr(part, "status", None) == "FAIL" for part in test.body)
    own = own or any(
        item and item.status == "FAIL" for item in (test.setup, test.teardown)
    )
    return {
        "native_id": test.id,
        "fixtures": common,
        "exit": stopped,
        "own_failure": test.status == "FAIL"
        and not stopped
        and (bool(own) or not common),
        "interrupted": "Execution terminated by signal" in test.message,
    }


def summarize(rows):
    causes = {}
    counts = {
        "skipped": 0,
        "exit": 0,
        "blocked": 0,
        "missed": 0,
        "aborted": 0,
        "passed": 0,
        "native_fail": 0,
    }
    seen = set()
    pending = gap = attempted = False
    for row in rows:
        key = UUID(str(row["execution_id"]))
        if key in seen:
            raise ValueError("Ausführung mehrfach in der Auswertung")
        seen.add(key)
        state = State(row["state"])
        pending |= state in EDGES
        for name, code in (
            ("aborted", State.ABORTED),
            ("missed", State.MISSED),
            ("blocked", State.BLOCKED),
        ):
            counts[name] += int(code == state)
        tests = row.get("tests") or []
        gap |= state != State.FINISHED or not tests
        for item in tests:
            status = item["status"]
            counts["native_fail"] += int(status == "FAIL")
            counts["skipped"] += int(status == "SKIP")
            counts["passed"] += int(status == "PASS")
            gap |= status != "PASS"
            if item["exit"]:
                counts["exit"] += 1
                continue
            if status == "SKIP":
                continue
            interrupted = state == State.ABORTED and (
                item["interrupted"] or not item["steps"]
            )
            fixtures = [] if interrupted else list(item["fixtures"])
            if status == "PASS" or any(s["status"] == "PASS" for s in item["steps"]):
                attempted = True
            if item["own_failure"] and not interrupted:
                fixtures.append(["Test", item["native_id"]])
            for role, source in fixtures:
                uid = str(uuid5(key, role + "/" + source))
                causes.setdefault(
                    uid,
                    {
                        "cause_id": uid,
                        "execution_id": str(key),
                        "suite_id": row["suite_id"],
                        "source": source,
                        "kind": role,
                        "label": item["name"] if role == "Test" else row["suite_id"],
                    },
                )
    if not seen:
        raise ValueError("Leerer Lauf")
    result = (
        None
        if pending
        else "Fehlgeschlagen"
        if causes
        else "Nicht ausgeführt"
        if not attempted
        else "Unvollständig"
        if gap
        else "Erfolgreich"
    )
    return {"verdict": result, "counts": counts, "causes": list(causes.values())}
