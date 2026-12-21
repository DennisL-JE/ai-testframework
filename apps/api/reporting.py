import os
from pathlib import Path
from typing import Annotated

import httpx
from fastapi import APIRouter, Depends, HTTPException
from psycopg import sql

from .identity import User, admin, audit, current
from .storage import connect

router = APIRouter(prefix="/api/v1/reports")


def call(path, body=None):
    try:
        return (
            httpx.post("http://accounts:8000/" + path, json=body, timeout=100)
            .raise_for_status()
            .json()
        )
    except httpx.HTTPError:
        raise HTTPException(503, "Metabase-Kontodienst nicht erreichbar") from None


def sync(db, name, active, issue=False, actor=None):
    audit(
        db,
        actor,
        "Metabase-Zugang erzeugt" if issue else "Metabase-Konto abgeglichen",
        name,
    )
    return call("account", {"name": name, "active": active, "issue": issue})


@router.post("/{name}/password")
def issue(name: str, user: Annotated[User, Depends(admin)]) -> dict:
    with connect() as db:
        if not db.execute(
            "select 1 from account where name=%s and active for update", (name,)
        ).fetchone():
            raise HTTPException(404, "Kein aktives Konto")
        audit(db, user.name, "Erstzugang angefordert", name)
        return sync(db, name, True, True, user.name)


@router.get("")
def link(user: Annotated[User, Depends(current)]) -> dict:
    with connect() as db:
        card = db.execute("select card_id from report_link").fetchone()
        if not card:
            raise HTTPException(503, "Berichte noch nicht eingerichtet")
        return {
            "url": f"http://localhost:{int(os.environ['MB_PORT'])}/question/{card['card_id']}",
            "email": user.name + "@portal.invalid",
        }


def provision():
    with connect() as db:
        db.execute("select pg_advisory_xact_lock(15319)")
        if not db.execute(
            "select 1 from pg_roles where rolname='reporting'"
        ).fetchone():
            db.execute(
                sql.SQL("CREATE ROLE reporting LOGIN PASSWORD {}").format(
                    sql.Literal(Path("/run/secrets/reporting").read_text().strip())
                )
            )
        db.execute("grant usage on schema reporting to reporting")
        db.execute("grant select on reporting.laeufe to reporting")
        db.execute("alter role reporting set default_transaction_read_only=true")
    with connect() as db:
        result = call("provision")
        db.execute(
            "insert into report_link(card_id) values(%s) on conflict(singleton) do update set card_id=excluded.card_id",
            (result["card_id"],),
        )
        audit(db, None, "Metabase eingerichtet", str(result["card_id"]))
        for row in db.execute("select name,active from account"):
            sync(db, row["name"], row["active"])


if __name__ == "__main__":
    provision()
