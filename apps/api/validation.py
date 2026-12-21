from typing import Annotated
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict

from .catalog import SHA, history
from .identity import User, admin, audit
from .storage import connect

router = APIRouter(prefix="/api/v1/validations")


class Check(BaseModel):
    model_config = ConfigDict(extra="forbid")
    revision: SHA


@router.post("", status_code=202)
def enqueue(data: Check, user: Annotated[User, Depends(admin)]) -> dict:
    if data.revision not in history():
        raise HTTPException(404, "Unbekannter Stand")
    key = uuid4()
    with connect() as db:
        db.execute(
            "insert into validation(validation_id,actor,revision,policy,status) values(%s,%s,%s,'rf-v1','queued')",
            (key, user.name, data.revision),
        )
        audit(db, user.name, "Entwurfsprüfung", str(key))
    return {"validation_id": key, "revision": data.revision}


@router.get("/{key}")
def status(key: UUID, user: Annotated[User, Depends(admin)]) -> dict:
    with connect() as db:
        row = db.execute(
            "select * from validation where validation_id=%s", (key,)
        ).fetchone()
        if not row:
            raise HTTPException(404, "Unbekannte Prüfung")
        return row
