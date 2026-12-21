"""Versionierte Zeitgrenzen für manuelle Starts und Proben."""

from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException
from leitstand_rf.plan import Limits

from .identity import User, admin, audit
from .storage import connect

router = APIRouter(prefix="/api/v1/profiles")
Admin = Annotated[User, Depends(admin)]
Kind = Literal["web", "probe"]


def profile(db, name="web") -> Limits:
    row = db.execute(
        "select version,window_seconds,duration_seconds,login_seconds from start_profile where name=%s for share",
        (name,),
    ).fetchone()
    return Limits.model_validate(row)


@router.get("/{name}")
def read(name: Kind, user: Admin) -> Limits:
    with connect() as db:
        return profile(db, name)


@router.put("/{name}")
def update(name: Kind, data: Limits, user: Admin) -> Limits:
    with connect() as db:
        changed = db.execute(
            """update start_profile set version=version+1,window_seconds=%s,duration_seconds=%s,login_seconds=%s
        where name=%s and version=%s""",
            (
                data.window_seconds,
                data.duration_seconds,
                data.login_seconds,
                name,
                data.version,
            ),
        )
        if not changed.rowcount:
            raise HTTPException(409, "Startprofil geändert. Bitte neu laden.")
        audit(db, user.name, "Startprofil geändert", name)
        return profile(db, name)
