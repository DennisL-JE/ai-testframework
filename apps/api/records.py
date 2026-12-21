"""Die Bestätigung dokumentiert eine manuelle Aktion außerhalb des Portals."""

from datetime import datetime
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from .identity import User, admin, audit
from .storage import connect

router = APIRouter(prefix="/api/v1/records")
Admin = Annotated[User, Depends(admin)]


class Record(BaseModel):
    id: int
    execution_id: UUID
    run_id: UUID
    target: str
    application: Literal["SAP", "Salesforce"]
    identifier: str
    created: datetime
    cleared_by: str | None
    cleared_at: datetime | None


QUERY = (
    "select r.*,e.run_id from produced_record r join execution e using(execution_id)"
)


@router.get("")
def records(user: Admin) -> list[Record]:
    with connect() as db:
        return [
            Record.model_validate(row)
            for row in db.execute(
                QUERY + " order by r.cleared_at nulls first,r.created desc,r.id"
            )
        ]


@router.put("/{key}/cleared")
def acknowledge(key: int, user: Admin) -> Record:
    with connect() as db:
        if db.execute(
            "update produced_record set cleared_at=clock_timestamp(),cleared_by=%s where id=%s and cleared_at is null returning id",
            (user.name, key),
        ).fetchone():
            audit(db, user.name, "Manuelle Bereinigung bestätigt", str(key))
        row = db.execute(QUERY + " where r.id=%s", (key,)).fetchone()
        if not row:
            raise HTTPException(404, "Datensatz nicht gefunden")
        db.execute(
            """update operation_intent i set resolved=clock_timestamp() where resolved is null
              and business_key=(select business_key from operation_journal where execution_id=%s)
              and not exists(select 1 from operation_journal j left join produced_record p using(execution_id)
               where j.business_key=i.business_key and (j.effect in ('unknown','planned') or p.id is not null and p.cleared_at is null))""",
            (row["execution_id"],),
        )
        return Record.model_validate(row)
