"""Konfigurierbare Fristen und Zugriffssperre unabhängig vom Löschlauf."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from .identity import User, admin, audit
from .storage import connect

router = APIRouter(prefix="/api/v1/retention")
Admin = Annotated[User, Depends(admin)]


class Change(BaseModel):
    model_config = ConfigDict(
        strict=True, extra="forbid", json_schema_extra={"examples": [{"amount": 30}]}
    )
    amount: int = Field(ge=1, le=36500)


def policy(db):
    return db.execute("select * from retention order by label").fetchall()


@router.get("")
def read(user: Admin) -> dict:
    with connect() as db:
        return {
            "rules": policy(db),
            "last": db.execute("select finished,removed from sweep_log").fetchone(),
        }


@router.put("/{kind}")
def edit(kind: str, change: Change, user: Admin) -> list[dict]:
    with connect() as db:
        db.execute("select pg_advisory_xact_lock(15329)")
        rule = db.execute(
            "select * from retention where kind=%s for update", (kind,)
        ).fetchone()
        if not rule:
            raise HTTPException(404, "Unbekannte Datenart")
        if rule["unit"] == "Jahre" and change.amount > 100:
            raise HTTPException(422, "Höchstens 100 Jahre")
        db.execute(
            "update retention set amount=%s where kind=%s", (change.amount, kind)
        )
        db.execute("""update expiry x set
          raw_at=case when not raw_removed and raw_at>now() then e.ended+raw_window() else raw_at end,
          detail_at=case when not details_removed and detail_at>now() then e.ended+keep_for('details') else detail_at end,
          overview_at=case when not overview_removed and overview_at>now() then e.ended+keep_for('overview') else overview_at end,
          cause_at=case when not cause_removed and cause_at>now() then e.ended+keep_for('cause') else cause_at end
          from execution e where e.execution_id=x.execution_id""")
        if kind == "analysis":
            db.execute(
                "update finding set report_until=created+keep_for('analysis') where report_until>now() and details is not null"
            )
        audit(db, user.name, "Aufbewahrung geändert", f"{kind} {change.amount}")
        return policy(db)


def expiration(db, key: UUID):
    return db.execute(
        """select raw_at,detail_at,overview_at,
    raw_removed or raw_at<=now() as raw_expired,details_removed or detail_at<=now() as details_expired,
    overview_removed or overview_at<=now() as expired,cause_removed or cause_at<=now() as cause_expired
    from expiry where execution_id=%s""",
        (key,),
    ).fetchone()
