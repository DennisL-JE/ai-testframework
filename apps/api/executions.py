import time
from datetime import UTC, datetime
from hashlib import sha256
from pathlib import Path
from typing import Annotated, Literal
from uuid import UUID, uuid4

import httpx
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.responses import FileResponse
from leitstand_rf.plan import Entry, Manifest, Plan
from leitstand_rf.results import summarize
from leitstand_rf.state import State, aggregate, transition
from leitstand_rf.variants import Choice, select
from psycopg.types.json import Jsonb
from pydantic import BaseModel, ConfigDict

from apps.runner.gateway import Input

from . import operations
from .catalog import SHA
from .identity import User, admin, audit, current, digest
from .parameters import read
from .profiles import profile
from .releases import DEMO, active
from .retention import expiration
from .storage import connect

router = APIRouter(prefix="/api/v1/runs")
Viewer = Annotated[User, Depends(current)]
Operator = Annotated[User, Depends(admin)]
ROOT = Path("/jobs")
PUBLIC = """channel,accepted,earliest,deadline,duration_seconds,window_seconds,process_at,error_class,execution_id,run_id,suite_id,variant_id,actor,scenario,state,ready,started,ended,reason,phase,session_id,login_deadline,manual,controller,rf_calls,stop_requested,apps,decision_id,blocked_by,coalesce((select revision from decision where seq=execution.decision_id),plan->>'commit') as revision,plan->'inputs'->'mapping' as variant,plan->'inputs'->>'revision' as settings_revision"""


class Order(BaseModel):
    model_config = ConfigDict(extra="forbid")
    request_id: UUID
    suite_id: str = DEMO
    selection: Choice | None = None
    settings_revision: SHA | None = None
    scenario: Literal[
        "normal",
        "mfa",
        "missing",
        "no-detail",
        "empty",
        "warning",
        "wrong-object",
        "lost",
        "uncertain",
        "not-sent",
        "delayed",
        "rejected",
        "fail-after",
    ]


def event(db, key, kind, detail):
    db.execute(
        "insert into event(execution_id,sequence,kind,detail) select %s,coalesce(max(sequence),0)+1,%s,%s from event where execution_id=%s",
        (key, kind, detail, key),
    )


def release(db, key):
    db.execute(
        "update intervention set ended=clock_timestamp() where execution_id=%s and ended is null",
        (key,),
    )
    db.execute(
        "update execution set controller=null,connection=null,control_session=null,control_until=null where execution_id=%s",
        (key,),
    )


def move(db, key, target, reason=None, ready=None):
    row = db.execute(
        "select state,actor,apps,channel from execution where execution_id=%s for update",
        (key,),
    ).fetchone()
    state = transition(State(row["state"]), target)
    db.execute(
        "update execution set state=%s,reason=%s where execution_id=%s",
        (state.value, reason, key),
    )
    if state == State.WAITING:
        db.execute(
            "update execution set ready=coalesce(%s,accepted), earliest=coalesce(%s,accepted), deadline=coalesce(%s,accepted)+make_interval(secs=>window_seconds) where execution_id=%s",
            (ready, ready, ready, key),
        )
    elif state == State.RUNNING:
        db.execute(
            "update execution set started=clock_timestamp(),session_id=%s,phase='starting' where execution_id=%s",
            (uuid4(), key),
        )
    else:
        release(db, key)
        db.execute(
            "update execution set ended=clock_timestamp(),phase='ended' where execution_id=%s",
            (key,),
        )
    event(db, key, "state", state.value)
    if state not in (State.PLANNED, State.WAITING, State.RUNNING):
        rows = db.execute(
            """select e.execution_id,e.suite_id,e.run_id,e.state,o.tests from execution e
            left join outcome o using(execution_id) where e.run_id=(select run_id from execution where execution_id=%s)""",
            (key,),
        ).fetchall()
        if all("native_id" in test for row in rows for test in row["tests"] or []):
            from apps.ai.diagnosis import enqueue

            report = summarize(rows)
            enqueue(db, key, state.value, reason, row["channel"], report["causes"])
            if report["verdict"]:
                db.execute(
                    "insert into run_verdict values(%s,%s,%s) on conflict do nothing",
                    (rows[0]["run_id"], report["verdict"], len(report["causes"])),
                )


@router.post("", status_code=202)
def start(order: Order, user: Viewer) -> dict:
    return submit(order, user)


def submit(order, user, parent=None):
    with connect() as db:
        db.execute("select pg_advisory_xact_lock(15314)")
        if db.execute(
            "select 1 from scope_run where actor=%s and request_id=%s",
            (user.name, order.request_id),
        ).fetchone():
            raise HTTPException(409, "Startschlüssel bereits vergeben")
        requested = order.selection.model_dump(mode="json") if order.selection else None
        existing = db.execute(
            "select execution_id,run_id,scenario,suite_id,selection,requested_revision,channel from execution where actor=%s and request_id=%s",
            (user.name, order.request_id),
        ).fetchone()
        if existing:
            if (
                existing.pop("channel") != "web"
                or existing["suite_id"] != order.suite_id
            ):
                raise HTTPException(409, "Startschlüssel bereits vergeben")
            if order.suite_id == operations.CREATE:
                intent = operations.journal(db, existing["execution_id"])
                if not intent:
                    raise HTTPException(410, "Schreibjournal abgelaufen")
                prior = db.execute(
                    "select run_id from execution where execution_id=%s",
                    (intent["previous_id"],),
                ).fetchone()
                if (prior["run_id"] if prior else None) != parent:
                    raise HTTPException(409, "Abweichende Schreibabsicht")
            if (
                existing.pop("selection") != requested
                or existing.pop("requested_revision") != order.settings_revision
                or existing["scenario"] != order.scenario
                or existing.pop("suite_id") != order.suite_id
            ):
                raise HTTPException(409, "Startschlüssel bereits vergeben")
            return existing
        release = active(db, order.suite_id)
        apps = release["manifest"]["apps"]
        if not user.allowed(apps):
            raise HTTPException(403, "Nicht alle Anwendungen zugeordnet")
        if order.suite_id == operations.CREATE:
            if order.scenario not in operations.MODES:
                raise HTTPException(422, "Keine Buchungssimulation")
        elif order.scenario in operations.MODES and order.scenario != "normal":
            raise HTTPException(422, "Nur für lokale Buchungen")
        elif order.suite_id != DEMO and order.scenario != "normal":
            raise HTTPException(422, "Szenario nur für Auftragsprüfung verfügbar")
        db.execute("select pg_advisory_xact_lock(15320)")
        revision, config = read()
        if order.settings_revision and revision != order.settings_revision:
            raise HTTPException(409, "Parameterstand geändert. Bitte neu laden.")
        choice = order.selection or Choice(
            environment="QS-B" if order.suite_id == "customers" else "QS-A",
            company="1000",
            organization="2000" if order.suite_id == "customers" else "1100",
            channel="02" if order.suite_id == "customers" else "01",
            division="00",
        )
        try:
            inputs = select(config, revision, choice, apps)
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from None
        entry = Entry(suite_id=order.suite_id, variant_id=choice.identity)
        plan = Plan(
            limits=profile(db),
            entries=(entry,),
            commit=release["revision"],
            inputs=inputs,
        )
        db.execute(
            "insert into execution(execution_id,run_id,suite_id,variant_id,actor,scenario,request_id,plan,state,apps,decision_id,selection,requested_revision) values(%s,%s,%s,%s,%s,%s,%s,%s,'Wartend',%s,%s,%s,%s)",
            (
                entry.execution_id,
                plan.run_id,
                entry.suite_id,
                entry.variant_id,
                user.name,
                order.scenario,
                order.request_id,
                Jsonb(plan.model_dump(mode="json")),
                apps,
                release["seq"],
                Jsonb(requested) if requested else None,
                order.settings_revision,
            ),
        )
        operations.register(db, entry, inputs.site, release["manifest"], parent)
        event(db, entry.execution_id, "state", "Wartend")
        audit(db, user.name, "Start", str(entry.execution_id))
        return {
            "execution_id": entry.execution_id,
            "run_id": plan.run_id,
            "scenario": order.scenario,
        }


@router.get("")
def runs(user: Viewer) -> list[dict]:
    with connect() as db:
        return list(
            db.execute(
                "select "
                + PUBLIC
                + " from execution where not exists(select 1 from expiry x where x.execution_id=execution.execution_id and (x.overview_removed or x.overview_at<=now())) order by accepted desc,execution_id limit 50"
            )
        )


@router.get("/{key}")
def details(key: UUID, user: Viewer, after: int = 0) -> dict:
    with connect() as db:
        row = db.execute(
            "select " + PUBLIC + " from execution where execution_id=%s", (key,)
        ).fetchone()
        if not row:
            raise HTTPException(404, "Unbekannte Ausführung")
        expiry = expiration(db, key)
        if expiry and expiry["expired"]:
            raise HTTPException(410, "Übersicht abgelaufen")
        row["expiry"] = expiry
        row["operation"] = (
            operations.journal(db, key) if user.allowed(row["apps"]) else None
        )
        row["siblings"] = list(
            db.execute(
                "select execution_id,suite_id,state,blocked_by,reason,rf_calls from execution where run_id=%s order by ready,suite_id",
                (row["run_id"],),
            )
        )
        row["run_state"] = aggregate(s["state"] for s in row["siblings"])
        records = db.execute(
            """select e.execution_id,e.suite_id,e.state,o.tests from execution e
             left join outcome o using(execution_id) where e.run_id=%s order by e.suite_id,e.variant_id""",
            (row["run_id"],),
        ).fetchall()
        if all(
            "native_id" in test for record in records for test in record["tests"] or []
        ):
            row["summary"] = summarize(records)
        else:
            row["summary"] = None
        row["bindings"] = (
            list(
                db.execute(
                    "select target,source_id,field,value from binding where execution_id=%s",
                    (key,),
                )
            )
            if user.allowed(row["apps"])
            else []
        )
        row["events"] = list(
            db.execute(
                "select sequence,at,kind,detail from event where execution_id=%s and sequence>%s order by sequence",
                (key, after),
            )
        )
        row["result"] = db.execute(
            "select tests,manifest from outcome where execution_id=%s", (key,)
        ).fetchone()
        row["influence"] = list(
            db.execute(
                "select actor,started,ended from intervention where execution_id=%s",
                (key,),
            )
        )
        if expiry and expiry["cause_expired"]:
            row["reason"] = row["error_class"] = None
        if expiry and expiry["details_expired"]:
            row.update(
                bindings=[],
                events=[],
                variant=None,
                result=None,
                influence=[],
                session_id=None,
            )
            row["summary"] = None
            row["retained"] = db.execute(
                "select verdict,causes from run_verdict where run_id=%s",
                (row["run_id"],),
            ).fetchone()
        return row


@router.post("/{key}/stop")
def stop(key: UUID, user: Viewer) -> dict:
    with connect() as db:
        row = db.execute(
            "select state,actor,apps,channel from execution where execution_id=%s for update",
            (key,),
        ).fetchone()
        if (
            row
            and user.role != "Admin"
            and (
                row["actor"] != user.name
                or row["channel"] not in ("web", "probe")
                or not user.allowed(row["apps"])
            )
        ):
            raise HTTPException(403, "Kein Abbruchrecht")
        if not row or row["state"] not in ("Geplant", "Wartend", "Laufend"):
            raise HTTPException(409, "Lauf beendet")
        if row["state"] in ("Geplant", "Wartend"):
            move(db, key, State.ABORTED, "Manueller Abbruch")
        else:
            db.execute(
                "update execution set stop_requested=true where execution_id=%s", (key,)
            )
            release(db, key)
        audit(db, user.name, "Abbruch", str(key))
    return {"accepted": True}


@router.get("/{key}/files/{name}")
def artifact(
    key: UUID, name: Literal["report.html", "log.html", "output.xml"], user: Viewer
):
    with connect() as db:
        policy = expiration(db, key)
        if policy and (
            policy["expired"] or policy["raw_expired"] or policy["details_expired"]
        ):
            raise HTTPException(410, "Beleg abgelaufen")
        row = db.execute(
            "select manifest from outcome where execution_id=%s", (key,)
        ).fetchone()
        if not row:
            raise HTTPException(404, "Kein Ergebnis")
        file = next(
            (
                a
                for a in Manifest.model_validate(row["manifest"]).artifacts
                if a.path == name
            ),
            None,
        )
        if not file or (not policy and file.expires <= datetime.now(UTC)):
            raise HTTPException(410, "Frist abgelaufen")
        path = ROOT / str(key) / name
        if (
            path.is_symlink()
            or not path.is_file()
            or sha256(path.read_bytes()).hexdigest() != file.digest
        ):
            raise HTTPException(409, "Beleg beschädigt")
        audit(db, user.name, "Belegabruf", str(key))
    return FileResponse(ROOT / str(key) / name, filename=name)


class Control(BaseModel):
    model_config = ConfigDict(extra="forbid")
    action: Literal["login", "take", "release", "frame", "input"]
    connection: UUID
    command: Input | None = None


@router.post("/{key}/live/{session}")
def live(key: UUID, session: UUID, body: Control, request: Request, user: Viewer):
    with connect() as db:
        row = db.execute(
            "select *,control_until>clock_timestamp() as valid from execution where execution_id=%s and session_id=%s and state='Laufend' and not stop_requested for update",
            (key, session),
        ).fetchone()
        if not row or not user.allowed(row["apps"]):
            raise HTTPException(403, "Kein Livezugriff")
        phase = row["phase"]
        auth = digest(request.cookies["session"])
        mine = (
            row["connection"] == body.connection
            and row["control_session"] == auth
            and row["controller"] == user.name
            and row["valid"]
        )
        if body.action == "release" and mine:
            release(db, key)
            audit(db, user.name, "Rückgabe", str(key))
            return {"accepted": True}
        if phase not in ("login", "view"):
            raise HTTPException(409, "Browser nicht bereit")
        if body.action in ("login", "take"):
            login = body.action == "login"
            if login != (phase == "login") or (
                row["actor"] != user.name and (login or user.role != "Admin")
            ):
                raise HTTPException(403, "Keine Steuerberechtigung")
            if login and row["login_deadline"] <= datetime.now(UTC):
                raise HTTPException(409, "Anmeldefrist abgelaufen")
            if row["valid"]:
                raise HTTPException(409, "Steuerung bereits vergeben")
            release(db, key)
            db.execute(
                "update execution set controller=%s,connection=%s,control_session=%s,control_until=case when phase='login' then login_deadline else clock_timestamp()+interval '15 minutes' end,manual=manual or phase='view' where execution_id=%s",
                (user.name, body.connection, auth, key),
            )
            if not login:
                db.execute(
                    "insert into intervention(execution_id,actor) values(%s,%s)",
                    (key, user.name),
                )
            audit(db, user.name, body.action, str(key))
            return {"accepted": True}
        if (phase == "login" or body.action != "frame") and not mine:
            raise HTTPException(403, "Geschützte Sitzung")
        try:
            with httpx.Client(
                transport=httpx.HTTPTransport(uds=str(ROOT / str(key) / "live.sock")),
                base_url="http://localhost",
                timeout=1.5,
            ) as client:
                if body.action == "frame":
                    answer = client.get("/frame/" + phase)
                    answer.raise_for_status()
                    return Response(
                        answer.content,
                        media_type="image/jpeg",
                        headers={
                            "X-Captured": answer.headers["X-Captured"],
                            "X-Tabs": answer.headers["X-Tabs"],
                            "X-Mode": "control" if mine else "view",
                        },
                    )
                if (
                    not body.command
                    or body.command.phase != phase
                    or body.action != "input"
                ):
                    raise HTTPException(422, "Ungültige Eingabe")
                command = body.command.model_dump()
                command["expires"] = min(
                    row["control_until"].timestamp(), time.time() + 0.5
                )
                answer = client.post("/input", json=command)
                answer.raise_for_status()
                return {"accepted": True}
        except httpx.HTTPError:
            raise HTTPException(409, "Sitzung wechselt") from None


class Restart(BaseModel):
    model_config = ConfigDict(extra="forbid")
    request_id: UUID


@router.post("/{key}/restart", status_code=202)
def restart(key: UUID, data: Restart, user: Viewer) -> dict:
    from . import scopes

    with connect() as db:
        row = db.execute(
            "select * from execution where execution_id=%s", (key,)
        ).fetchone()
        if not row:
            raise HTTPException(404, "Ausführung nicht gefunden")
        policy = expiration(db, key)
        if policy and (policy["expired"] or policy["details_expired"]):
            raise HTTPException(410, "Neustart nach Ablauf der Details gesperrt")
        if row["channel"] == "probe":
            raise HTTPException(409, "Probe erneut im Entwurf prüfen und starten")
        if not user.allowed(row["apps"]) or (
            row["actor"] != user.name and user.role != "Admin"
        ):
            raise HTTPException(403, "Keine Neustartberechtigung")
        if db.execute(
            "select 1 from execution where run_id=%s and state in ('Geplant','Wartend','Laufend')",
            (row["run_id"],),
        ).fetchone():
            raise HTTPException(409, "Lauf noch aktiv")
        original = db.execute(
            "select * from scope_run where run_id=%s", (row["run_id"],)
        ).fetchone()
        if original:
            if data.request_id == original["request_id"]:
                raise HTTPException(409, "Neuer Startschlüssel erforderlich")
            body = dict(original["body"])
            name = body.pop("key")
            body.pop("previous", None)
            body["request_id"] = data.request_id
            return scopes.submit(
                name, scopes.Start.model_validate(body), user, row["run_id"]
            )
        if data.request_id == row["request_id"]:
            raise HTTPException(409, "Neuer Startschlüssel erforderlich")
        selection = row["plan"]["inputs"]["mapping"]
        request = Order(
            request_id=data.request_id,
            suite_id=row["suite_id"],
            scenario=row["scenario"],
            selection=Choice.model_validate(
                {k: selection[k] for k in Choice.model_fields}
            ),
            settings_revision=row["plan"]["inputs"]["revision"],
        )
        return scopes.ticket(db, submit(request, user, row["run_id"])["run_id"])


@router.post("/{key}/stop-all")
def stop_all(key: UUID, user: Viewer) -> dict:
    with connect() as db:
        rows = list(
            db.execute(
                "select * from execution where run_id=(select run_id from execution where execution_id=%s) order by suite_id for update",
                (key,),
            )
        )
        if not rows:
            raise HTTPException(404, "Lauf nicht gefunden")
        for row in rows:
            if user.role != "Admin" and (
                row["actor"] != user.name
                or row["channel"] not in ("web", "probe")
                or not user.allowed(row["apps"])
            ):
                raise HTTPException(403, "Kein Abbruchrecht")
            current_key = row["execution_id"]
            if row["state"] == "Laufend":
                db.execute(
                    "update execution set stop_requested=true where execution_id=%s",
                    (current_key,),
                )
                release(db, current_key)
            elif row["state"] in ("Wartend", "Geplant"):
                move(db, current_key, State.ABORTED, "Manueller Abbruch")
        audit(db, user.name, "Gesamtabbruch", str(rows[0]["run_id"]))
        return {"accepted": True}
