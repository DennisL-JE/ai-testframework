from leitstand_rf.scopes import Graph, Result, decide
from leitstand_rf.state import State

from apps.api.executions import move


def advance(db, run_id=None):
    for run in db.execute(
        "select * from scope_run s where (%s::uuid is null or s.run_id=%s) and exists(select 1 from execution e where e.run_id=s.run_id and state='Geplant') order by run_id for update of s",
        (run_id, run_id),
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
        from graphlib import TopologicalSorter

        order = tuple(
            TopologicalSorter(
                {n.suite: n.predecessors for n in graph.nodes}
            ).static_order()
        )
        for row in sorted(rows, key=lambda r: order.index(r["suite_id"])):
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
            dependencies = nodes[row["suite_id"]].predecessors
            ready = max(
                (
                    r["ended"]
                    for r in rows
                    if r["suite_id"] in dependencies
                    and r["ended"]
                    and r["variant_id"] == row["variant_id"]
                ),
                default=row["accepted"],
            )
            move(db, key, decision.state, decision.reason, ready)
            if decision.cause:
                previous = [
                    Result(
                        r.run,
                        r.variant,
                        r.suite,
                        r.execution,
                        State.BLOCKED,
                        cause=decision.cause,
                        reason=decision.reason,
                    )
                    if r.execution == key
                    else r
                    for r in previous
                ]


def expire(db, instant=None):
    """Prüft auch während ein anderer Prozess den einzigen Platz belegt."""
    advance(db)
    now = instant or db.execute("select clock_timestamp() t").fetchone()["t"]
    expired = db.execute(
        "select distinct run_id from execution where state='Wartend' and deadline<=%s order by run_id",
        (now,),
    )
    for item in expired:
        rows = list(
            db.execute(
                "select * from execution where run_id=%s order by execution_id for update",
                (item["run_id"],),
            )
        )
        empty = not any(
            r["started"]
            or r["state"] in ("Abgebrochen", "Blockiert")
            or (r["state"] == "Wartend" and r["deadline"] > now)
            for r in rows
        )
        for r in rows:
            if (r["state"] == "Wartend" and r["deadline"] <= now) or (
                empty and r["state"] == "Geplant"
            ):
                move(db, r["execution_id"], State.MISSED, "Startfenster abgelaufen")
        advance(db, item["run_id"])
