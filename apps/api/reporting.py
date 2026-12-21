import os
from pathlib import Path
from typing import Annotated, Literal

import httpx
from fastapi import APIRouter, Depends, HTTPException
from psycopg import sql
from pydantic import BaseModel, ConfigDict, Field, model_validator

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
            "boards": [
                {
                    "title": b["title"],
                    "url": f"http://localhost:{int(os.environ['MB_PORT'])}/dashboard/{b['dashboard']}",
                }
                for b in db.execute("select * from board order by name desc")
            ],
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
        db.execute(
            "grant select on reporting.laeufe,reporting.uebersicht,reporting.laufzeiten,reporting.stabilitaet,reporting.diagnose to reporting"
        )
        db.execute("alter role reporting set default_transaction_read_only=true")
    with connect() as db:
        result = call("provision")
        db.execute(
            "insert into report_link(card_id) values(%s) on conflict(singleton) do update set card_id=excluded.card_id",
            (result["card_id"],),
        )
        for board in result["boards"]:
            db.execute(
                "insert into board values(%s,%s,%s,%s) on conflict(name) do update set title=excluded.title,question=excluded.question,dashboard=excluded.dashboard",
                (board["name"], board["title"], board["question"], board["dashboard"]),
            )
        audit(db, None, "Metabase eingerichtet", str(result["card_id"]))
        for row in db.execute("select name,active from account"):
            sync(db, row["name"], row["active"])


if __name__ == "__main__":
    provision()


class Thresholds(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    samples: Literal[3, 5] = 5
    yellow: int = Field(default=20, ge=0, le=10000)
    red: int = Field(default=50, ge=1, le=10000)
    minimum_ms: int = Field(default=0, ge=0, le=86400000)

    @model_validator(mode="after")
    def limits(self):
        if self.yellow >= self.red:
            raise ValueError("Rot muss oberhalb von Gelb liegen")
        return self


@router.get("/thresholds")
def thresholds(user: Annotated[User, Depends(admin)]) -> Thresholds:
    with connect() as db:
        return Thresholds.model_validate(
            db.execute(
                "select samples,yellow,red,minimum_ms from report_settings"
            ).fetchone()
        )


@router.put("/thresholds")
def update(data: Thresholds, user: Annotated[User, Depends(admin)]) -> Thresholds:
    with connect() as db:
        db.execute(
            "update report_settings set samples=%s,yellow=%s,red=%s,minimum_ms=%s",
            (data.samples, data.yellow, data.red, data.minimum_ms),
        )
        audit(db, user.name, "Vergleichsgrenzen geändert", "Laufzeit und Stabilität")
        return data


class ReportFilter(BaseModel):
    model_config = ConfigDict(
        extra="forbid", json_schema_extra={"examples": [{"state": "Abgeschlossen"}]}
    )
    state: (
        Literal[
            "Geplant",
            "Wartend",
            "Laufend",
            "Blockiert",
            "Verpasst",
            "Abgebrochen",
            "Abgeschlossen",
        ]
        | None
    ) = None


@router.post("/saved/{report}")
def saved(
    report: Literal["uebersicht", "laufzeiten", "stabilitaet", "diagnose"],
    filters: ReportFilter,
    user: Annotated[User, Depends(current)],
) -> dict:
    from .metabase_mcp import Credentials, Reader, Unavailable, client
    from .report_skill import ReportSkill

    if filters.state and report not in ("uebersicht", "diagnose"):
        raise HTTPException(422, "Kein Zustandsfilter verfügbar")
    with connect() as db:
        entry = db.execute("select * from board where name=%s", (report,)).fetchone()
        if not entry:
            raise HTTPException(404, "Keine gespeicherte Frage")
        audit(db, user.name, "Gespeicherten Bericht angefordert", report)
    key = entry["question"]
    try:
        with connect() as db, client() as session:
            db.execute("select pg_advisory_xact_lock(15326)")
            skill = ReportSkill(Reader(session, Credentials(), [key]))
            if report == "uebersicht":
                matches = skill.query("search", {"term": entry["title"]})
                if not any(item.get("id") == key for item in matches["data"]):
                    raise Unavailable("Gespeicherte Frage nicht aufgelistet")
                skill.query("get_content", {"id": key})
            answer = skill.query(
                "run_saved_question", {"id": key, "state": filters.state}
            )
            return {
                "name": entry["title"],
                "url": f"http://localhost:{int(os.environ['MB_PORT'])}/question/{key}",
                "filters": filters.model_dump(exclude_none=True),
                "data": answer,
            }
    except (httpx.HTTPError, Unavailable, ValueError, KeyError, OSError, TypeError):
        detail = "Berichtsdienst nicht verfügbar"
        if user.role == "Admin":
            detail += (
                ". Metabase-Verbindung und Autorisierung des Berichtskontos prüfen."
            )
        raise HTTPException(503, detail) from None
