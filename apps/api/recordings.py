from typing import Annotated, Literal
from uuid import UUID

import httpx
from fastapi import APIRouter, Depends, HTTPException, Request
from leitstand_rf.recorded import Step, render
from psycopg.types.json import Jsonb
from pydantic import BaseModel, ConfigDict, Field

from .identity import User, audit, current, digest
from .security import vault
from .storage import connect

router = APIRouter(prefix="/api/v1/recordings")


def permitted(user: Annotated[User, Depends(current)]):
    if not user.allowed(["SAP"]):
        raise HTTPException(403, "Berechtigung für SAP fehlt")
    return user


Viewer = Annotated[User, Depends(permitted)]


class Edit(BaseModel):
    model_config = ConfigDict(
        extra="forbid", json_schema_extra={"examples": [{"steps": [{"kind": "row"}]}]}
    )
    steps: list[Step] = Field(min_length=1, max_length=100)


class Action(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={
            "examples": [{"action": "step", "step": {"kind": "ref", "value": "4711"}}]
        },
    )
    action: Literal["confirm", "step", "close", "read"]
    step: Step | None = None


def session(req):
    return digest(req.cookies["session"])


def call(key, action, step=None):
    try:
        result = httpx.post(
            "http://recorder:8000/capture/" + str(key) + "/" + action,
            headers={"Authorization": "Bearer " + vault.resolve("recorder_key").value},
            json=step.model_dump() if step else None,
            timeout=8,
            trust_env=False,
        )
        if result.status_code == 410:
            raise HTTPException(410, "Aufnahmesitzung abgelaufen")
        if result.status_code in (403, 409, 422):
            raise HTTPException(409, "Aktion in dieser Ansicht gesperrt")
        result.raise_for_status()
        return result.json()
    except httpx.HTTPError:
        raise HTTPException(503, "Aufnahmedienst nicht erreichbar") from None


@router.post(
    "",
    status_code=201,
    responses={
        201: {
            "content": {"application/json": {"example": {"tab": "login", "steps": []}}}
        }
    },
)
def start(req: Request, user: Viewer) -> dict:
    with connect() as db:
        key = db.execute(
            "insert into recording(owner_name,session_digest) values(%s,%s) returning id",
            (user.name, session(req)),
        ).fetchone()["id"]
        audit(db, user.name, "Aufnahme begonnen", str(key))
        return {"id": key, **call(key, "open")}


def owned(db, key, user, req):
    row = db.execute(
        "select * from recording where id=%s and owner_name=%s and session_digest=%s and not saved and created>now()-interval '15 minutes' for update",
        (key, user.name, session(req)),
    ).fetchone()
    if not row:
        raise HTTPException(403, "Keine aktive Aufnahmesitzung")
    return row


def validate(steps):
    if any(x.value != vault.clean(x.value) for x in steps):
        raise HTTPException(422, "Geschützter Inhalt")


@router.post("/{key}")
def record(req: Request, key: UUID, user: Viewer, body: Action) -> dict:
    with connect() as db:
        owned(db, key, user, req)
        if (body.action == "step") != (body.step is not None):
            raise HTTPException(422, "Aktion unvollständig")
        if body.step:
            validate([body.step])
        out = call(key, body.action, body.step)
        if body.action == "close":
            db.execute("delete from recording where id=%s", (key,))
        elif body.action == "confirm":
            audit(db, user.name, "Testanmeldung bestätigt", str(key))
        return {"id": key, **out}


@router.put("/{key}")
def save(req: Request, key: UUID, user: Viewer, edit: Edit) -> dict:
    with connect() as db:
        owned(db, key, user, req)
        validate(edit.steps)
        try:
            source = render(edit.steps)
        except ValueError:
            raise HTTPException(422, "Tabfolge ungültig") from None
        state = call(key, "read")
        if not state["steps"] or state["tab"] == "login":
            raise HTTPException(409, "Aufnahme noch nicht bereit")
        db.execute(
            "update recording set actions=%s,saved=true where id=%s",
            (Jsonb([x.model_dump() for x in edit.steps]), key),
        )
        audit(db, user.name, "Aufnahme gespeichert", str(key))
        call(key, "close")
        return {"id": key, "source": source}


@router.get("", responses={200: {"content": {"application/json": {"example": []}}}})
def saved(user: Viewer) -> list[dict]:
    with connect() as db:
        return [
            {
                "id": r["id"],
                "created": r["created"],
                "steps": r["actions"],
                "source": render([Step(**x) for x in r["actions"]]),
            }
            for r in db.execute(
                "select id,created,actions from recording where owner_name=%s and saved and created+keep_for('details')>now() order by created desc limit 30",
                (user.name,),
            )
        ]
