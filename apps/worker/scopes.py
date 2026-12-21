from leitstand_rf.scopes import Graph, Result, decide
from leitstand_rf.state import State

from apps.api.executions import move


def advance(db):
    for run in db.execute(
        "select * from scope_run s where exists(select 1 from execution e where e.run_id=s.run_id and state='Geplant') order by run_id for update of s"
    ):
        graph = Graph.model_validate(run["graph"])
        nodes = {n.suite: n for n in graph.nodes}
        rows = list(
            db.execute(
                """select e.*,o.tests,
           (select jsonb_object_agg(field,value) from published p where p.execution_id=e.execution_id) as outputs
           from execution e left join outcome o using(execution_id)
           where e.run_id=%s order by e.suite_id for update of e""",
                (run["run_id"],),
            )
        )
        previous = []
        for row in rows:
            tests = row["tests"] or []
            status = (
                "PASS"
                if tests and all(t["status"] == "PASS" for t in tests)
                else next(
                    (t["status"] for t in tests if t["status"] != "PASS"),
                    "Kein Ergebnis",
                )
            )
            previous.append(
                Result(
                    row["run_id"],
                    row["variant_id"],
                    row["suite_id"],
                    row["execution_id"],
                    State(row["state"]),
                    status,
                    row["outputs"] or {},
                    row["blocked_by"],
                    row["reason"],
                )
            )
        for row in rows:
            if row["state"] != "Geplant":
                continue
            values = row["plan"]["inputs"]["mapping"]
            key = row["execution_id"]
            decision = decide(
                nodes[row["suite_id"]],
                row["run_id"],
                row["variant_id"],
                previous,
                {"NUMBER": values["number"], "CUSTOMER": values["customer"]},
            )
            if decision.state == State.PLANNED:
                continue
            if decision.cause:
                db.execute(
                    "update execution set blocked_by=%s where execution_id=%s",
                    (decision.cause, key),
                )
            for value in decision.values:
                db.execute(
                    "insert into binding values(%s,%s,%s,%s,%s)",
                    (key, value.target, value.source, value.output, value.value),
                )
            move(db, key, decision.state, decision.reason)
