import re
from collections import Counter
from hashlib import sha256

"""Ein serieller Dispatcher. Die private Standardausgabe gehört dem Starter."""

import json
import shutil
import sys
import time
from datetime import UTC, datetime

from leitstand_rf.intervals import elapsed, export
from leitstand_rf.measurements import step_record
from leitstand_rf.plan import Plan, manifest
from leitstand_rf.results import facts
from leitstand_rf.source import read_source
from leitstand_rf.state import State
from psycopg.types.json import Jsonb
from robot.api import ExecutionResult
from robot.errors import DataError

from apps.api import operations
from apps.api.catalog import checkout
from apps.api.executions import ROOT, event, move, release
from apps.api.releases import MANAGED
from apps.api.storage import connect
from apps.runner.listener import STEPS

from .scopes import expire


def claim(db, channel="web"):
    expire(db)
    row = db.execute(
        "select *,deadline<=now() as expired from execution where channel=%s and state='Wartend' and earliest<=clock_timestamp() order by ready,suite_id,execution_id limit 1 for update skip locked",
        (channel,),
    ).fetchone()
    if not row:
        return None
    key = row["execution_id"]
    if row["expired"]:
        move(db, key, State.MISSED, "Startfenster abgelaufen")
        return None
    if not db.execute(
        "select 1 from account where active and (role='Admin' or apps @> %s) and name=%s",
        (row["apps"], row["actor"]),
    ).fetchone():
        move(db, key, State.ABORTED, "Rechte entzogen")
        return None
    plan = Plan.model_validate(row["plan"])
    entry = next((e for e in plan.entries if e.execution_id == key), None)
    if (
        not entry
        or entry.suite_id != row["suite_id"]
        or row["run_id"] != plan.run_id
        or entry.variant_id != row["variant_id"]
    ):
        move(db, key, State.ABORTED, "Ungültiger Planbezug")
        return None
    (ROOT / str(key)).mkdir(mode=0o700, exist_ok=True)
    if plan.inputs:
        inputs = plan.inputs.model_dump(mode="json")
        for binding in db.execute(
            "select target,value from binding where execution_id=%s", (key,)
        ):
            inputs["mapping"][binding["target"].lower()] = binding["value"]
        (ROOT / str(key) / "inputs.json").write_text(json.dumps(inputs))
        if row["omit_output"]:
            (ROOT / str(key) / "omit").touch()
    try:
        if channel == "probe" and row["suite_id"] == "guided":
            decision = db.execute(
                """select v.revision,'guided' as suite,p.approved,p.operation from permission_probe p
              join authoring a on a.id=p.document join validation v on v.revision=p.revision and v.actor=a.actor
              where p.used_by=%s and p.actor=%s and v.status='passed' and v.policy='guided-v1'
              and p.selection=%s and p.settings_revision=%s and a.revision=p.revision""",
                (key, row["actor"], Jsonb(row["selection"]), row["requested_revision"]),
            ).fetchone()
            from apps.api.parameters import read

            if read()[0] != row["requested_revision"]:
                raise ValueError("Parameterstand geändert")
        elif channel == "probe":
            decision = db.execute(
                """select p.document as manifest,v.revision,p.document->>'id' as suite
            from probe p join validation v using(validation_id)
            where p.execution_id=%s and v.draft_id=p.draft_id and v.status='passed'""",
                (key,),
            ).fetchone()
            if row["suite_id"] in MANAGED:
                raise ValueError("Schreibende Probe gesperrt")
        else:
            decision = db.execute(
                "select manifest,revision,suite from decision where seq=%s",
                (row["decision_id"],),
            ).fetchone()
        if (
            decision["revision"] != (entry.commit or plan.commit)
            or decision["suite"] != row["suite_id"]
        ):
            raise ValueError("Falscher Stand")
        if entry.suite_id == operations.CREATE:
            operations.validate(decision["manifest"].get("operation"))
            intent = operations.journal(db, key)
            if not intent or intent["target"] != plan.inputs.site:
                raise ValueError("Schreibjournal fehlt")
            (ROOT / str(key) / "intent.json").write_text(
                json.dumps(
                    {
                        "key": intent["business_key"],
                        "execution": str(key),
                        "mode": row["scenario"],
                        "restart": intent["previous_id"] is not None,
                    }
                )
            )
            db.execute(
                "update operation_journal set effect='unknown' where execution_id=%s",
                (key,),
            )
        with checkout(entry.commit or plan.commit) as tree:
            target = ROOT / str(key) / "source"
            if channel == "probe" and row["suite_id"] == "guided":
                from leitstand_rf.guided import verify

                spec = verify(tree / "guide")
                if spec.operation != decision["operation"]:
                    raise ValueError("Falsche Zustimmung")
                target.mkdir()
                for file in spec.files():
                    shutil.copyfile(tree / "guide" / file, target / file)
                (target / "suite").write_text("guided.robot")
                if decision["approved"] and spec.operation == "anlegen":
                    intent = operations.journal(db, key)
                    if not intent or intent["target"] != plan.inputs.site:
                        raise ValueError("Fehlende Absicht")
                    (target / "permission").write_text(intent["business_key"])
                    db.execute(
                        "update operation_journal set effect='unknown' where execution_id=%s",
                        (key,),
                    )
            elif row["suite_id"] in MANAGED:
                target.mkdir()
                (target / "suite").write_text(MANAGED[row["suite_id"]])
                for name, digest in decision["manifest"]["resources"].items():
                    file = tree / "managed" / name
                    if sha256(file.read_bytes()).hexdigest() != digest:
                        raise ValueError("Fassung geändert")
                    shutil.copyfile(file, target / name)
            else:
                for name in ("catalog", "resources", "suites"):
                    shutil.copytree(tree / name, target / name)
                (target / "suite").write_text(decision["manifest"]["path"])
    except Exception:  # noqa: BLE001
        move(db, key, State.ABORTED, "Git-Stand nicht verfügbar")
        return None
    (ROOT / str(key) / "limits.json").write_text(plan.limits.model_dump_json())
    if db.execute(
        "select clock_timestamp() >= deadline expired from execution where execution_id=%s",
        (key,),
    ).fetchone()["expired"]:
        shutil.rmtree(ROOT / str(key))
        expire(db)
        return None
    move(db, key, State.RUNNING)
    return row


def monitor(db, key, folder):
    row = db.execute(
        "select *,control_until<=now() as expired from execution where execution_id=%s for update",
        (key,),
    ).fetchone()
    if row["stop_requested"]:
        (folder / "cancel").touch()
    if row["controller"]:
        valid = db.execute(
            "select 1 from account join portal_session using(name) where account.name=%s and active and expires>now() and digest=%s and (role='Admin' or (apps @> %s and name=%s))",
            (row["controller"], row["control_session"], row["apps"], row["actor"]),
        ).fetchone()
        if not valid or row["expired"]:
            release(db, key)
    if (folder / "started").exists() and not row["rf_calls"]:
        db.execute(
            "update execution set rf_calls=1,process_at=to_timestamp(%s) where execution_id=%s",
            ((folder / "started").stat().st_mtime, key),
        )
    if (folder / "phase").exists():
        phase = (folder / "phase").read_text()
        if (
            phase == "login"
            and not db.execute(
                "select 1 from account where active and (role='Admin' or apps @> %s) and name=%s",
                (row["apps"], row["actor"]),
            ).fetchone()
        ):
            (folder / "cancel").touch()
        if row["phase"] != phase:
            release(db, key)
            if phase == "login":
                deadline = datetime.fromtimestamp(
                    float((folder / "deadline").read_text()), UTC
                )
                db.execute(
                    "update execution set login_at=now(),login_deadline=%s where execution_id=%s",
                    (deadline, key),
                )
            if row["phase"] == "login":
                db.execute(
                    "update execution set login_end=now() where execution_id=%s", (key,)
                )
            db.execute(
                "update execution set phase=%s where execution_id=%s", (phase, key)
            )
            event(db, key, "browser", phase)
    if (folder / "steps").exists():
        count = db.execute(
            "select count(*) as n from event where execution_id=%s and kind='step'",
            (key,),
        ).fetchone()["n"]
        steps = [s for s in (folder / "steps").read_text().splitlines() if s in STEPS]
        for step in steps[count:]:
            event(db, key, "step", step)


def native(path, metadata=None, waits=()):
    records = []
    cases = {case.testId: case for case in metadata.tests} if metadata else {}
    for test in ExecutionResult(path).suite.all_tests:
        key = next((tag[3:] for tag in test.tags if tag.startswith("id:")), None)
        case = cases.get(key)
        if metadata and not case:
            raise ValueError("Unbekannte Test-ID")
        calls = [item for item in test.body if item.type == "KEYWORD"]
        steps = []
        counts = Counter()
        for index, call in enumerate(calls):
            if case and index >= len(case.steps):
                raise ValueError("Schritt fehlt in der Definition")
            step_id = call.args[0] if call.args else None
            counts[step_id] += 1
            steps.append(
                step_record(call, case.steps[index] if case else None, counts[step_id])
            )
            if call.start_time and call.end_time:
                begin = call.start_time.replace(tzinfo=UTC)
                end = call.end_time.replace(tzinfo=UTC)
                _, delay, net = elapsed(begin, end, waits)
                steps[-1].update(
                    started_iso=export(begin, "Europe/Berlin"),
                    wait_ms=round(delay.total_seconds() * 1000, 3),
                    net_ms=round(net.total_seconds() * 1000, 3),
                )
        records.append(
            {
                "name": test.name,
                "test_id": key,
                **facts(test),
                "status": test.status,
                "tags": list(test.tags),
                "steps": steps,
            }
        )
    return records


def definition(folder, entry):
    source = folder / "source"
    if source.is_dir():
        path = source / (source / "suite").read_text()
        if not path.resolve().is_relative_to(source.resolve()):
            raise ValueError("Quelle außerhalb der Freigabe")
        if path.with_suffix(".json").is_file():
            data, _ = read_source(path)
            if data.suiteId != entry.suite_id:
                raise ValueError("Falsche Suite")
            return data
    return None


def response_number(folder, reference):
    path = folder / "business.jsonl"
    try:
        if path.is_symlink() or path.stat().st_size > 32000:
            return None
        for line in path.read_text().splitlines():
            entry = json.loads(line)
            if (
                entry.get("source") == "CPI"
                and entry.get("path") == "/cpi/orders/" + reference
                and re.fullmatch(r"[0-9]{1,8}", entry["number"])
            ):
                return entry["number"]
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return None
    return None


def receive(db, plan, folder):
    entry = next(e for e in plan.entries if str(e.execution_id) == folder.name)
    key = entry.execution_id
    channel = db.execute(
        "select channel from execution where execution_id=%s for update", (key,)
    ).fetchone()["channel"]
    if db.execute(
        "select 1 from expiry where execution_id=%s and (raw_removed or raw_at<=now() or detail_at<=now() or overview_at<=now())",
        (key,),
    ).fetchone():
        raise ValueError("Belegfrist abgelaufen")
    package = manifest(plan, entry, folder, "Robot beendet", channel)
    existing = db.execute(
        "select checksum from outcome where execution_id=%s", (key,)
    ).fetchone()
    if existing:
        if existing["checksum"] != package.checksum():
            raise ValueError("Widersprüchliches Ergebnis")
    else:
        intervals = db.execute(
            "select login_at,login_end from execution where execution_id=%s and login_at is not null and login_end is not null",
            (key,),
        ).fetchall()
        tests = native(
            folder / "output.xml",
            definition(folder, entry),
            [(x["login_at"], x["login_end"]) for x in intervals],
        )
        output = folder / "outputs.json"
        if (
            entry.suite_id in MANAGED
            and output.is_file()
            and not output.is_symlink()
            and output.stat().st_size <= 1024
        ):
            for name, value in json.loads(output.read_bytes()).items():
                if name in ("NUMBER", "CUSTOMER") and re.fullmatch(
                    "[0-9]{1,8}" if name == "NUMBER" else "K-[0-9]{1,8}", value
                ):
                    if name == "NUMBER":
                        for test in tests:
                            for step in test["steps"]:
                                if step["name"] == "Nummer prüfen":
                                    step.update(source="id=number", observed=value)
                                if step["name"] == "Auskunft prüfen":
                                    step.update(
                                        source="S01.Auftragsnummer",
                                        observed=response_number(folder, value),
                                    )
                    if tests and all(t["status"] == "PASS" for t in tests):
                        db.execute(
                            "insert into published values(%s,%s,%s)", (key, name, value)
                        )
        db.execute(
            "insert into outcome values(%s,%s,%s,%s)",
            (
                key,
                Jsonb(package.model_dump(mode="json")),
                package.checksum(),
                Jsonb(tests),
            ),
        )
        db.execute(
            "insert into receipt_history values(%s,now(),%s) on conflict do nothing",
            (key, package.checksum()),
        )
    db.execute(
        "insert into transfer(execution_id,attempt,status) select %s,count(*)+1,'bestätigt' from transfer where execution_id=%s",
        (key, key),
    )


def lost(db, key, reason):
    db.execute(
        "update execution set error_class='Runner-Verbindung verloren' where execution_id=%s",
        (key,),
    )
    event(db, key, "technical", reason)


def finish(db, row, folder, ok):
    key = row["execution_id"]
    monitor(db, key, folder)
    operations.reconcile(db, key)
    state = db.execute(
        "select phase,stop_requested from execution where execution_id=%s", (key,)
    ).fetchone()
    reason = {
        "timeout": "Anmeldefrist abgelaufen",
        "cancelled": "Anmeldung abgebrochen",
    }.get(state["phase"])
    if state["stop_requested"]:
        reason = "Manueller Abbruch"
    if (folder / "limit").is_file() and not state["stop_requested"]:
        reason = "Laufdauergrenze"
        db.execute(
            "update execution set error_class='Zeitgrenze erreicht' where execution_id=%s",
            (key,),
        )
        event(db, key, "technical", reason)
    if ok and (folder / "output.xml").is_file():
        try:
            # Eine abgebrochene Übertragung darf den technischen Grund nicht
            # zurückrollen oder einzelne Ausgaben für Nachfolger veröffentlichen.
            with db.transaction():
                receive(db, Plan.model_validate(row["plan"]), folder)
        except (OSError, ValueError, DataError):
            event(db, key, "technical", "Unvollständiges oder ungültiges RF-Ergebnis")
            reason = reason or "Ergebnis unlesbar"
    else:
        if not reason:
            reason = "Runner ohne Ergebnis"
            lost(db, key, reason)
    move(db, key, State.ABORTED if reason else State.FINISHED, reason)


def dispatch(db, row):
    key = row["execution_id"]
    folder = ROOT / str(key)
    print(
        json.dumps(
            {
                "execution": str(key),
                "budget": row["duration_seconds"] + row["login_seconds"],
                "scenario": "normal"
                if row["suite_id"] == operations.CREATE
                else row["scenario"],
                "profile": "guided"
                if row["suite_id"] == "guided" and row["channel"] == "probe"
                else "booking"
                if row["suite_id"] == operations.CREATE
                else "demo"
                if row["suite_id"] in MANAGED
                else "catalog",
                "image": sys.argv[1],
            }
        ),
        flush=True,
    )
    import select

    while not select.select([sys.stdin], [], [], 0.1)[0]:
        with db.transaction():
            expire(db)
            monitor(db, key, folder)
    status = sys.stdin.readline().strip()
    try:
        with db.transaction():
            finish(db, row, folder, status == "ok")
    except Exception:  # noqa: BLE001 - Fremdergebnisse isolieren
        with db.transaction():
            move(db, key, State.ABORTED, "Ergebnis unlesbar")
    return bool(status)


def main():
    with connect() as db:
        db.autocommit = True
        if not db.execute("select pg_try_advisory_lock(15315) as acquired").fetchone()[
            "acquired"
        ]:
            return
        with db.transaction():
            for row in db.execute(
                "select execution_id from execution where state='Laufend' and channel='web' for update"
            ):
                operations.reconcile(db, row["execution_id"])
                lost(db, row["execution_id"], "Runner-Verbindung verloren")
                move(
                    db, row["execution_id"], State.ABORTED, "Runner-Verbindung verloren"
                )
        next_collection = 0.0
        while True:
            with db.transaction():
                if time.monotonic() >= next_collection:
                    operations.collect(db)
                    next_collection = time.monotonic() + 10
                row = claim(db)
            if not row:
                time.sleep(0.25)
                continue
            if not dispatch(db, row):
                return


if __name__ == "__main__":
    main()
