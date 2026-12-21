"""Nur lesende Auswertungen. Das Modell hat weder Werkzeug- noch Datenbankzugriff."""

import re
from datetime import UTC, datetime, timedelta
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request
from psycopg.types.json import Jsonb
from pydantic import BaseModel, ConfigDict, Field

from apps.ai.gateway import Refused, perform
from apps.ai.search import MODEL, RULES, effects, find
from apps.ai.skills import begin

from .catalog import history
from .identity import User, current, digest
from .reporting import ReportFilter, saved
from .security import vault
from .storage import connect

router = APIRouter(prefix="/api/v1/insights")
Actor = Annotated[User, Depends(current)]


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class Search(Strict):
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "operation": "Suche",
                    "text": "Auftragsnummer prüfen",
                    "revision": "a" * 40,
                }
            ]
        }
    )
    operation: Literal["Suche", "Auswirkung"]
    text: str = Field(min_length=2, max_length=400)
    revision: str = Field(pattern="^[a-f0-9]{40}$")
    target: str | None = Field(default=None, max_length=160)


class Decision(Strict):
    focus: str = Field(min_length=2, max_length=400)
    advice: str = Field(min_length=3, max_length=400)


class Question(Strict):
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [{"text": "Fehler je Suite in den letzten 7 Tagen"}]
        }
    )
    text: str = Field(min_length=2, max_length=500)
    dialog: UUID | None = None


class Intent(Strict):
    metric: Literal["Fehler", "Läufe", "Abdeckung", "Rückfrage", "Gesperrt"] | None = (
        None
    )
    days: int | None = Field(default=None, ge=1, le=3650)
    environment: Literal["QS-A", "QS-B", "alle"] | None = None
    suite: str | None = Field(default=None, pattern=r"^[\w-]{1,64}$")


def interpret(user, operation, text, schema, **kwargs):
    try:
        task = begin(user.name, operation)
        result = perform(
            task.job,
            {
                "Auftrag": operation,
                "Regeln": task.definition.purpose,
                "Frage": text,
                "Antwortformat": schema.model_json_schema(),
                **kwargs,
            },
        )
        return schema.model_validate_json(result)
    except Refused as err:
        raise HTTPException(503, str(err)) from None
    except (ValueError, TypeError):
        raise HTTPException(502, "Antwort des Modells unbrauchbar") from None


@router.post("/tests")
def tests(data: Search, user: Actor) -> dict:
    if data.revision not in history():
        raise HTTPException(409, "Katalogstand nicht verfügbar")
    if data.operation == "Auswirkung" and not data.target:
        raise HTTPException(422, "Baustein oder Regel angeben")
    choice = interpret(
        user,
        data.operation,
        data.text,
        Decision,
        Bezug=data.target,
        Regelnamen=list(RULES),
    )
    try:
        with connect() as db:
            if data.operation == "Suche":
                rows = find(db, data.revision, choice.focus)
            else:
                rows = effects(db, data.revision, data.target)
            validation = db.execute(
                "select status from validation where revision=%s order by requested desc limit 1",
                (data.revision,),
            ).fetchone()
    except Refused as err:
        raise HTTPException(503, str(err)) from None
    note = {
        "passed": "Robocop und Dry-Run bestanden",
        "lint": "Robocop meldet Fehler",
        "dryrun": "Dry-Run fehlgeschlagen",
        "policy": "Importprüfung fehlgeschlagen",
    }.get(
        validation["status"] if validation else "",
        "Noch kein abgeschlossener Prüfbefund",
    )
    return {
        "revision": data.revision,
        "model": MODEL,
        "focus": choice.focus,
        "advice": choice.advice,
        "items": rows,
        "validation": note,
    }


def summarize(answer, filters):
    cols = [c["name"] for c in answer["cols"]]
    if not {"lauf", "suite", "zeit_iso", "variante", "ursachen"} <= set(cols):
        raise ValueError
    groups: dict[str, set[str]] = {}
    for raw in answer["rows"]:
        row = dict(zip(cols, raw, strict=True))
        point = datetime.fromisoformat(row["zeit_iso"])
        if (
            not datetime.fromisoformat(filters["start"])
            <= point
            < datetime.fromisoformat(filters["end"])
        ):
            continue
        if (
            filters.get("environment", "alle") != "alle"
            and row["variante"].split("/")[0] != filters["environment"]
        ):
            continue
        if filters.get("suite", "alle") != "alle" and row["suite"] != filters["suite"]:
            continue
        if filters["metric"] == "Fehler" and row["ursachen"] is None:
            continue
        group = groups.setdefault(row["suite"], set())
        if filters["metric"] == "Läufe" or row["ursachen"] > 0:
            group.add(row["lauf"])
    return [
        {"suite": key, "count": len(group)} for key, group in sorted(groups.items())
    ]


@router.post("/report")
def ask(data: Question, request: Request, user: Actor) -> dict:
    session = digest(request.cookies["session"])
    filters = {}
    if data.dialog:
        with connect() as db:
            record = db.execute(
                "select filters from report_dialog where id=%s and owner_session=%s and actor=%s",
                (data.dialog, session, user.name),
            ).fetchone()
            if not record:
                raise HTTPException(404, "Gespräch nicht verfügbar")
            filters = record["filters"]
    if (
        re.search(
            r"(?i)\b(sql|select|update|insert|delete|drop|raw|rohdaten\w*|start\w*|ausführ\w*|schreib\w*|speicher\w*|lösch\w*|passwort\w*|token\w*|änder\w*|ignorier\w*|buch\w*)\b",
            data.text,
        )
        or vault.clean(data.text) != data.text
    ):
        raise HTTPException(403, "Nur Auswertungen bereinigter Berichte sind möglich")
    intent = interpret(user, "Bericht", data.text, Intent, Filter=filters)
    if intent.metric == "Gesperrt":
        raise HTTPException(403, "Aktion nicht zulässig")
    if intent.metric == "Abdeckung":
        return {
            "message": "Die Referenzbasis ist unvollständig. Auswertbar sind Läufe und Läufe mit Fehlern je beteiligter Suite."
        }
    if (
        intent.metric == "Rückfrage"
        or (not intent.metric and not filters)
        or not intent.model_dump(exclude_none=True)
    ):
        return {
            "message": "Welche Kennzahl und welchen Zeitraum möchten Sie sehen? Etwa Fehler je Suite in den letzten 7 Tagen."
        }
    now = datetime.now(UTC)
    if intent.days or not filters:
        end = (now + timedelta(days=1)).replace(
            hour=0, minute=0, second=0, microsecond=0
        )
        filters.update(
            start=(end - timedelta(days=intent.days or 7)).isoformat(),
            end=end.isoformat(),
        )
    filters.update(intent.model_dump(exclude={"days"}, exclude_none=True))
    source = saved("uebersicht", ReportFilter(), user)
    answer = source["data"]
    try:
        rows = summarize(answer, filters)
    except (KeyError, TypeError, ValueError, AttributeError):
        raise HTTPException(502, "Berichtsformat nicht auswertbar") from None
    limited = bool(answer.get("truncated") or len(answer["rows"]) >= 50)
    msg = (
        "Keine Historie verfügbar"
        if not answer["rows"]
        else "Keine Treffer in der Auswahl"
        if not rows
        else ""
    )
    if limited:
        msg += " · Teilauswertung der ersten 50 Berichtszeilen"
    with connect() as db:
        dialog = db.execute(
            "insert into report_dialog(owner_session,actor,filters) values(%s,%s,%s) returning id",
            (session, user.name, Jsonb(filters)),
        ).fetchone()["id"]
    return {
        "dialog": dialog,
        "filters": filters,
        "timestamp": now,
        "metric": (
            "Läufe mit mindestens einer Fehlerursache"
            if filters["metric"] == "Fehler"
            else "Läufe"
        )
        + " je beteiligter Suite",
        "rows": rows,
        "message": msg,
        "source": {"url": source["url"], "name": source["name"]},
    }
