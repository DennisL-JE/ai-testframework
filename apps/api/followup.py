"""Keine Weitergabe beim Lesen einer Analyse oder beim Deployment."""

import difflib
import re
import subprocess
from typing import Annotated, Literal
from uuid import UUID, uuid4

import httpx
from fastapi import APIRouter, Depends, HTTPException
from leitstand_rf.correction import BASE, corrected
from psycopg.types.json import Jsonb
from pydantic import ConfigDict, Field

from apps.ai.diagnosis import Strict
from apps.ai.gateway import Refused
from apps.ai.guard import clean
from apps.ai.skills import read

from .catalog import checkout, git
from .identity import User, admin, audit, current
from .insights import interpret
from .jira import KEY, Jira
from .storage import connect

router = APIRouter(prefix="/api/v1/followup")
Actor = Annotated[User, Depends(current)]


class Toggle(Strict):
    enabled: bool = Field(strict=True, examples=[False])


class Plan(Strict):
    kind: Literal["Korrektur", "Übergabe", "Jira"] = Field(examples=["Jira"])


class Proposal(Strict):
    patch: Literal["Feld", "Auskunft"]
    description: str = Field(min_length=8, max_length=250)


class Decision(Strict):
    model_config = ConfigDict(json_schema_extra={"examples": [{"approved": False}]})
    approved: bool = Field(strict=True)
    operation: (
        Literal["Speichern", "Weitergeben", "Anlegen", "Verknüpfen", "Ergänzen"] | None
    ) = None
    key: str | None = Field(default=None, pattern=r"^LAB-[1-9][0-9]{0,9}$")
    title: str = Field(default="", max_length=200)
    body: str = Field(default="", max_length=4000)


@router.put("/write")
def enable(toggle: Toggle, user: Annotated[User, Depends(admin)]) -> dict:
    with connect() as db:
        db.execute("update installation set jira_write=%s", (toggle.enabled,))
        audit(db, user.name, "Jira-Schreibzugang", str(toggle.enabled))
    return toggle.model_dump()


@router.get("/tickets/{key}")
def ticket(key: str, user: Actor) -> dict:
    if not re.fullmatch(KEY, key):
        raise HTTPException(422, "Ticketkennung ungültig")
    try:
        return Jira().request("GET", "issue/" + key)
    except (httpx.HTTPError, ValueError, OSError):
        raise HTTPException(503, "Ticket nicht abrufbar") from None


def origin(db, cause, user):
    row = db.execute(
        """select f.*,e.suite_id,e.variant_id,e.apps,coalesce(d.revision,e.plan->>'commit') authoring_base
     from visible_finding f join execution e using(execution_id) left join decision d on d.seq=e.decision_id where cause_id=%s""",
        (cause,),
    ).fetchone()
    if not row or not row["details"]:
        raise HTTPException(404, "Kein verfügbarer Befund")
    if not user.allowed(row["apps"]):
        raise HTTPException(403, "Zuordnung zur Anwendung fehlt")
    return row


def owned(db, key, user):
    record = db.execute(
        "select * from followup where id=%s and owner_name=%s for update",
        (key, user.name),
    ).fetchone()
    if not record:
        raise HTTPException(404, "Entwurf fehlt")
    origin(db, record["cause_id"], user)
    if record["validation_id"]:
        record["validation"] = db.execute(
            "select status from validation where validation_id=%s",
            (record["validation_id"],),
        ).fetchone()["status"]
    return record


@router.get("/drafts/{key}")
def status(key: UUID, user: Actor) -> dict:
    with connect() as db:
        return owned(db, key, user)


@router.get("/inbox")
def inbox(user: Annotated[User, Depends(admin)]) -> list[dict]:
    with connect() as db:
        return db.execute("""select t.id,t.owner_name,t.action,t.cause_id,t.decided from followup t join visible_finding f using(cause_id)
          where f.details is not null and t.state='Übergeben' order by decided desc""").fetchall()


@router.post("/causes/{cause}")
def prepare(cause: UUID, plan: Plan, user: Actor) -> dict:
    with connect() as db:
        row = origin(db, cause, user)
        details = row["details"]
        body = f"{row['suite_id']} · {row['variant_id']}\n{row['category']} · {details['interpretation']}\nBeleg {cause}\nWiederholung: Gleiche Testversion und Variante auswählen. {details['recommendation']}"
        draft = {
            "body": body,
            "title": "Auftragsprüfung · " + row["category"],
            "base": row["authoring_base"],
            "matches": [],
        }
        if plan.kind == "Übergabe":
            draft["title"] = "Entwicklungsauftrag · " + row["suite_id"]
        else:
            if plan.kind == "Korrektur" and (
                row["suite_id"] != "order-demo" or row["decision"] == "Plattform"
            ):
                raise HTTPException(
                    422, "Für diese Ursache ist eine manuelle Übergabe erforderlich"
                )
            query = " ".join(details["facts"])[:1400]
            proposal = interpret(user, plan.kind, query, Proposal)
            draft["title"] = proposal.description
            if plan.kind == "Jira":
                try:
                    draft["skill"] = read()[0]
                    draft["query"] = query
                    draft["matches"] = Jira().similar(query)
                    draft["enabled"] = db.execute(
                        "select jira_write from installation"
                    ).fetchone()["jira_write"]
                except (
                    Refused,
                    httpx.HTTPError,
                    ValueError,
                    KeyError,
                    TypeError,
                    OSError,
                ):
                    raise HTTPException(
                        503,
                        "Suche nach offenen Tickets fehlgeschlagen. Anlage gesperrt.",
                    ) from None
            else:
                with checkout(draft["base"]) as root:
                    original = (root / "managed/demo.robot").read_text()
                    if original != (BASE / "demo.robot").read_text():
                        raise HTTPException(
                            409, "Ausführungsstand weicht von der Vorlage ab"
                        )
                draft["patch"] = proposal.patch
                draft["diff"] = "\n".join(
                    difflib.unified_diff(
                        original.splitlines(),
                        corrected(proposal.patch).splitlines(),
                        fromfile="Ausführung",
                        tofile="Vorschlag",
                        lineterm="",
                    )
                )
        key = db.execute(
            "insert into followup(owner_name,kind,cause_id,draft) values(%s,%s,%s,%s) returning id",
            (user.name, plan.kind, cause, Jsonb(draft)),
        ).fetchone()["id"]
        audit(db, user.name, "Entwurf vorbereitet", str(key))
        return owned(db, key, user)


def correction(db, key, user, draft):
    with checkout(draft["base"]) as root:
        file = root / "managed/demo.robot"
        file.write_text(corrected(draft["patch"]))
        git(root, "add", "managed/demo.robot")
        git(
            root,
            "-c",
            "user.name=" + user.name,
            "-c",
            "user.email=portal@localhost",
            "commit",
            "-qm",
            "Korrektur " + str(key),
        )
        sha = git(root, "rev-parse", "HEAD")
        git(root, "push", "-q", "origin", "HEAD:refs/heads/corrections/" + str(key))
    validation = uuid4()
    db.execute(
        "insert into validation(validation_id,actor,revision,policy,status) values(%s,%s,%s,'correction-v1','queued')",
        (validation, user.name, sha),
    )
    db.execute(
        "update followup set revision=%s,validation_id=%s where id=%s",
        (sha, validation, key),
    )


@router.post("/drafts/{key}")
def decide(key: UUID, data: Decision, user: Actor) -> dict:
    with connect() as db:
        row = owned(db, key, user)
        action = data.model_dump()
        if clean(action, set()) != action:
            raise HTTPException(422, "Schutzbedürftiger Inhalt")
        if row["state"] != "Entwurf":
            if action == row["action"]:
                return row
            raise HTTPException(409, "Entscheidung bereits erfolgt")
        draft = row["draft"]
        kind = row["kind"]
        state = "Abgelehnt"
        if data.approved:
            if kind == "Korrektur" and data.operation == "Speichern":
                try:
                    correction(db, key, user, draft)
                except (subprocess.CalledProcessError, OSError):
                    raise HTTPException(409, "Git-Übernahme fehlgeschlagen") from None
                state = "Gespeichert"
            elif kind == "Übergabe" and data.operation == "Weitergeben" and data.body:
                state = "Übergeben"
            elif (
                kind == "Jira"
                and data.operation in ("Verknüpfen", "Anlegen", "Ergänzen")
                and data.body
                and data.title
            ):
                if (
                    not draft["enabled"]
                    or not db.execute(
                        "select jira_write from installation for share"
                    ).fetchone()["jira_write"]
                ):
                    raise HTTPException(403, "Jira-Schreibzugang gesperrt")
                if (data.operation == "Anlegen" and data.key) or (
                    data.operation != "Anlegen"
                    and data.key not in {m["key"] for m in draft["matches"]}
                ):
                    raise HTTPException(
                        422, "Nur ermittelte offene Tickets sind zulässig"
                    )
                state = "Bestätigt"
            else:
                raise HTTPException(422, "Passende Einzelaktion bestätigen")
        db.execute(
            "update followup set state=%s,decided=clock_timestamp(),action=%s where id=%s",
            (state, Jsonb(action), key),
        )
        audit(db, user.name, kind + " · " + state, str(key))
        return owned(db, key, user)
