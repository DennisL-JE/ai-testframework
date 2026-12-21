"""Freigegebene Befunde und explizite Regelentscheidungen."""

from pathlib import Path
from typing import Annotated, get_args
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Response
from psycopg.types.json import Jsonb
from pydantic import ConfigDict, Field

from apps.ai.diagnosis import Category, Rule, Strict, classify

from .identity import User, admin, audit, current
from .storage import connect

router = APIRouter(prefix="/api/v1/analysis")
Actor = Annotated[User, Depends(current)]
Admin = Annotated[User, Depends(admin)]


class Consent(Strict):
    approved: bool = Field(strict=True, examples=[True])


class Draft(Strict):
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "parent": 1,
                    "entries": [
                        {
                            "scope": "Global",
                            "priority": 10,
                            "contains": "Nummer fehlt",
                            "category": "Testdatenfehler",
                        }
                    ],
                }
            ]
        }
    )
    parent: int = Field(ge=1)
    entries: list[Rule] = Field(max_length=100)


class Restore(Strict):
    parent: int = Field(ge=1, examples=[2])
    revision: int = Field(ge=1, examples=[1])


@router.get("/rules")
def rules(user: Admin) -> dict:
    with connect() as db:
        return {
            "categories": get_args(Category),
            "versions": db.execute(
                "select * from analysis_rules order by revision desc"
            ).fetchall(),
        }


def entries(db, change):
    db.execute("select pg_advisory_xact_lock(15347)")
    if (
        db.execute("select max(revision) r from analysis_rules").fetchone()["r"]
        != change.parent
    ):
        raise HTTPException(409, "Regeln haben sich geändert. Neu laden.")
    if isinstance(change, Restore):
        previous = db.execute(
            "select entries from analysis_rules where revision=%s", (change.revision,)
        ).fetchone()
        if not previous:
            raise HTTPException(404, "Regelfassung fehlt")
        return previous["entries"]
    return [r.model_dump() for r in change.entries]


@router.post("/preview")
def preview(change: Draft, user: Admin) -> dict:
    with connect() as db:
        candidate = entries(db, change)
        results = []
        for row in db.execute(
            "select * from visible_finding where details is not null and decision in ('Regel','Modell','Offen') order by created desc limit 100"
        ):
            label, matches = classify(candidate, row["details"])
            results.append(
                {
                    "cause": row["cause_id"],
                    "prior": row["category"],
                    "proposed": label or ("Konflikt" if matches else "Keine Zuordnung"),
                }
            )
        return {"results": results}


def save(change, user):
    with connect() as db:
        selected = entries(db, change)
        version = db.execute(
            "insert into analysis_rules(entries,author,restored_from) values(%s,%s,%s) returning revision",
            (Jsonb(selected), user.name, getattr(change, "revision", None)),
        ).fetchone()
        audit(db, user.name, "Analyseregeln bestätigt", str(version["revision"]))
        return version


@router.post("/rules")
def accept(change: Draft, user: Admin) -> dict:
    return save(change, user)


@router.post("/restore")
def restore(change: Restore, user: Admin) -> dict:
    return save(change, user)


@router.get("/runs/{key}")
def findings(key: UUID, user: Actor) -> dict:
    with connect() as db:
        row = db.execute(
            """select e.state,e.ended,x.overview_at<=now() or x.overview_removed as expired from execution e left join expiry x using(execution_id) where e.execution_id=%s and e.channel='web'""",
            (key,),
        ).fetchone()
        if not row:
            raise HTTPException(404, "Ausführung nicht gefunden")
        if row["expired"]:
            raise HTTPException(410, "Befund abgelaufen")
        items = db.execute(
            "select * from visible_finding where execution_id=%s order by created,cause_id",
            (key,),
        ).fetchall()
        return {
            "items": items,
            "complete": bool(row["ended"]) and all(item["finished"] for item in items),
        }


@router.post("/assistance/{cause}")
def assistance(cause: UUID, answer: Consent, user: Actor) -> dict:
    with connect() as db:
        found = db.execute(
            "select details from visible_finding where cause_id=%s", (cause,)
        ).fetchone()
        if not found or not found["details"] or not found["details"].get("missing"):
            raise HTTPException(404, "Keine offene Anfrage")
        audit(
            db,
            user.name,
            "Hilfe angenommen" if answer.approved else "Hilfe abgelehnt",
            str(cause),
        )
        if not answer.approved:
            return {"instructions": []}
        return {
            "instructions": [
                "Im Laufbericht Variante und Zeitpunkt ablesen.",
                "Den freigegebenen SAP- oder CPI-Monitor auf diesen Zeitraum und die Auftragsreferenz eingrenzen.",
                "Nur den bereinigten Belegausschnitt über den freigegebenen Supportkanal bereitstellen. Anmeldedaten und Token entfernen.",
            ]
        }


@router.get("/field/{key}")
def field(key: UUID, user: Actor):
    with connect() as db:
        ok = db.execute(
            """select 1 from visible_finding f join execution e using(execution_id) join expiry x using(execution_id)
             where f.execution_id=%s and not e.manual and not x.raw_removed and x.raw_at>now() and f.details is not null""",
            (key,),
        ).fetchone()
    image = Path("/jobs") / str(key) / "detail.png"
    if (
        not ok
        or image.is_symlink()
        or not image.is_file()
        or image.stat().st_size > 400000
    ):
        raise HTTPException(404, "Kein freigegebener Bildbeleg")
    data = image.read_bytes()
    if not data.startswith(b"\x89PNG"):
        raise HTTPException(404, "Bildbeleg nicht lesbar")
    return Response(data, media_type="image/png", headers={"Cache-Control": "no-store"})
