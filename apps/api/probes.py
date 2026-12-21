"""Nur lesende, geprüfte Katalogentwürfe. Getrennte Prüfwarteschlange."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from leitstand_rf.plan import Entry, Plan
from leitstand_rf.variants import Choice, select
from psycopg.types.json import Jsonb
from pydantic import BaseModel, ConfigDict

from .catalog import SHA
from .drafts import last_check, lookup
from .executions import event
from .identity import User, audit, current
from .parameters import read
from .profiles import profile
from .releases import MANAGED, resolve
from .storage import connect

router = APIRouter(prefix="/api/v1/probes")


class Probe(BaseModel):
    model_config = ConfigDict(extra="forbid")
    request_id: UUID
    revision: SHA
    draft_id: UUID
    selection: Choice
    settings_revision: SHA


class Ticket(BaseModel):
    run_id: UUID
    execution_id: UUID


@router.post("", status_code=202)
def start(data: Probe, user: Annotated[User, Depends(current)]) -> Ticket:
    with connect() as db:
        db.execute("select pg_advisory_xact_lock(15314)")
        draft = lookup(db, data.draft_id, user, data.revision)
        check = last_check(db, draft)
        if not check or check["status"] != "passed" or draft["suite"] in MANAGED:
            raise HTTPException(
                409, "Nur geprüfte, lesende Katalogentwürfe sind zulässig"
            )
        doc = resolve(data.revision, draft["suite"])
        if not user.allowed(doc["apps"]):
            raise HTTPException(403, "Anwendungszuordnung fehlt")
        requested = data.selection.model_dump(mode="json")
        existing = db.execute(
            """select e.*,p.draft_id from execution e left join probe p using(execution_id)
            where e.actor=%s and e.request_id=%s""",
            (user.name, data.request_id),
        ).fetchone()
        if existing:
            if (
                existing["draft_id"] != data.draft_id
                or existing["plan"]["commit"] != data.revision
                or existing["selection"] != requested
                or existing["requested_revision"] != data.settings_revision
            ):
                raise HTTPException(409, "Abweichende Probe")
            return Ticket.model_validate(existing)
        if db.execute(
            "select 1 from scope_run where actor=%s and request_id=%s",
            (user.name, data.request_id),
        ).fetchone():
            raise HTTPException(409, "Startschlüssel bereits vergeben")
        db.execute("select pg_advisory_xact_lock(15320)")
        revision, config = read()
        if data.settings_revision != revision:
            raise HTTPException(409, "Parameter wurden geändert")
        try:
            inputs = select(config, revision, data.selection, doc["apps"])
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from None
        entry = Entry(suite_id=draft["suite"], variant_id=data.selection.identity)
        plan = Plan(
            limits=profile(db, "probe"),
            entries=(entry,),
            commit=data.revision,
            inputs=inputs,
        )
        db.execute(
            """insert into execution(execution_id,run_id,suite_id,variant_id,actor,channel,scenario,request_id,plan,state,apps,selection,requested_revision)
        values(%s,%s,%s,%s,%s,'probe','normal',%s,%s,'Wartend',%s,%s,%s)""",
            (
                entry.execution_id,
                plan.run_id,
                entry.suite_id,
                entry.variant_id,
                user.name,
                data.request_id,
                Jsonb(plan.model_dump(mode="json")),
                doc["apps"],
                Jsonb(requested),
                revision,
            ),
        )
        db.execute(
            "insert into probe values(%s,%s,%s,%s)",
            (entry.execution_id, data.draft_id, check["validation_id"], Jsonb(doc)),
        )
        event(db, entry.execution_id, "state", "Wartend")
        audit(db, user.name, "Lesende Probe", str(entry.execution_id))
        return Ticket(run_id=plan.run_id, execution_id=entry.execution_id)
