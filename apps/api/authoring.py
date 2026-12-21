"""Quellenvorschlag, Git-Entwurf und bewusst getrennte Entscheidung pro Probe."""

import difflib
import subprocess
from typing import Annotated, Any, Literal
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException
from leitstand_rf.guided import Guide, verify
from leitstand_rf.plan import Entry, Plan
from leitstand_rf.variants import Choice, select
from psycopg.types.json import Jsonb
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from apps.ai.documents import confluence, extract
from apps.ai.gateway import Refused, perform
from apps.ai.skills import begin

from .catalog import SHA, checkout, git, view
from .drafts import DIAGNOSIS
from .executions import event
from .identity import User, audit, current
from .operations import register_guided
from .parameters import read
from .profiles import profile
from .security import vault
from .storage import connect

router = APIRouter(prefix="/api/v1/authoring")
Actor = Annotated[User, Depends(current)]
APPS = ["SAP", "Salesforce"]


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Material(Strict):
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [{"text": "Auftrag anzeigen und vergleichen", "page": "100"}]
        }
    )
    text: str = Field(default="", max_length=16000)
    filetype: Literal["png", "jpeg", "jpg", "pdf", "docx", "json"] | None = None
    content: str = Field(default="", max_length=4100000)
    recording: UUID | None = None
    page: Literal["100", "101"] | None = None


class Proposal(Guide):
    expected: str | None = Field(default=None, pattern=r"^[0-9]{1,8}$")


class Edit(Strict):
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "parent": None,
                    "guide": {
                        "description": "Auftrag bestätigen",
                        "expected": "4711",
                        "field": "id=number",
                        "response": "number",
                        "operation": "lesen",
                    },
                }
            ]
        }
    )
    parent: SHA | None
    guide: Guide


class Decision(Strict):
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "revision": "a" * 40,
                    "settings_revision": "b" * 40,
                    "selection": {
                        "environment": "Auswahl-A",
                        "company": "1000",
                        "organization": "1100",
                        "channel": "01",
                        "division": "00",
                    },
                    "operation": "anlegen",
                    "approved": False,
                }
            ]
        }
    )
    revision: SHA
    settings_revision: SHA
    selection: Choice
    operation: Literal["lesen", "anlegen", "löschen"]
    approved: bool = Field(strict=True)


class Start(Strict):
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "permission": "00000000-0000-4000-8000-000000000001",
                    "request_id": "00000000-0000-4000-8000-000000000002",
                }
            ]
        }
    )
    permission: UUID
    request_id: UUID


def owner(db, key, user):
    row = db.execute(
        "select * from authoring where id=%s and actor=%s for update", (key, user.name)
    ).fetchone()
    if not row or not user.allowed(["SAP"]):
        raise HTTPException(403, "Kein Zugriff auf diesen Entwurf")
    return row


def check_access(user):
    if not user.allowed(APPS):
        raise HTTPException(403, "Für die Probe sind SAP und Salesforce erforderlich")


def describe(db, row):
    data = {"id": row["id"], "revision": row["revision"], **row["proposal"]}
    if row["revision"]:
        verdict = db.execute(
            "select status from validation where validation_id=%s",
            (row["validation_id"],),
        ).fetchone()["status"]
        data.update(status=verdict, diagnosis=DIAGNOSIS[verdict])
    return data


@router.get("", responses={200: {"content": {"application/json": {"example": []}}}})
def documents(user: Actor) -> list[dict]:
    if not user.allowed(["SAP"]):
        raise HTTPException(403, "SAP fehlt")
    with connect() as db:
        return db.execute(
            "select id,created,revision,proposal->'guide'->>'description' title from authoring where actor=%s order by created desc limit 30",
            (user.name,),
        ).fetchall()


@router.post("", status_code=201)
def generate(user: Actor, source: Material) -> dict:
    if not user.allowed(["SAP"]):
        raise HTTPException(403, "SAP fehlt")
    if not any(
        [source.text.strip(), source.content, source.page, source.recording]
    ) or bool(source.content) != bool(source.filetype):
        raise HTTPException(422, "Quelle fehlt")
    info: dict[str, Any] = {}
    parts: dict[str, Any] = {"Eingabe": source.text}
    try:
        if source.page:
            text, version = confluence(source.page)
            parts["Confluence"] = text
            info["page"] = {"id": source.page, "version": version}
        if source.content:
            doc = extract(source.filetype, source.content)
            parts["Dokument"] = doc.pop("text")
            info["document"] = doc
        if source.recording:
            with connect() as db:
                saved = db.execute(
                    "select actions from recording where id=%s and owner_name=%s and saved and created+keep_for('details')>now()",
                    (source.recording, user.name),
                ).fetchone()
            if not saved:
                raise HTTPException(403, "Aufnahme nicht verfügbar")
            info["recording"] = str(source.recording)
            parts["Aufnahme"] = saved["actions"]
        catalog = view()
        known = [
            {"suite": s["id"], "tests": [t["name"] for t in s["tests"]]}
            for s in catalog["suites"]
        ]
        task = begin(user.name, "Erstellen")
        answer = perform(
            task.job,
            {
                "Auftrag": "Erstellung",
                "Regeln": task.definition.purpose,
                "Material": parts,
                "Katalog": known,
                "Antwort": "JSON mit description, expected oder null, field id=number, response number, operation und rest",
            },
        )
        suggestion = Proposal.model_validate_json(answer)
    except Refused as exc:
        raise HTTPException(409, str(exc)) from None
    except ValidationError:
        raise HTTPException(
            422, "Modellantwort passt zu keinem unterstützten Ablauf"
        ) from None
    questions = (
        []
        if suggestion.expected
        else ["Welche Auftragsnummer soll im Feld id=number stehen?"]
    )
    if source.recording and any(s["kind"] == "unknown" for s in parts["Aufnahme"]):
        questions.append("Nicht reproduzierbare Aktion in der Aufnahme klären.")
    if info.get("document", {}).get("pictures"):
        questions.append(
            "Welche Werte aus der Abbildung sind für die Prüfung relevant?"
        )
    proposal = {
        "guide": suggestion.model_dump(),
        "questions": questions,
        "sources": info,
        "skills": task.revision,
        "base": catalog["commit"],
        "similar": [t for t in known if t["suite"] == "sales-orders"],
        "fields": [
            "Auftragsnummer · id=number",
            "REST · number aus S01",
            "Exklusives Feld prüfen · Bestellreferenz",
        ],
        "keywords": ["Nummer prüfen", "Auskunft prüfen"],
    }
    with connect() as db:
        row = db.execute(
            "insert into authoring(actor,job,proposal) values(%s,%s,%s) returning *",
            (user.name, task.job.id, Jsonb(proposal)),
        ).fetchone()
        audit(db, user.name, "Erstellung vorgeschlagen", str(row["id"]))
        return describe(db, row)


@router.get(
    "/{key}",
    responses={
        200: {"content": {"application/json": {"example": {"status": "queued"}}}}
    },
)
def detail(key: UUID, user: Actor) -> dict:
    with connect() as db:
        return describe(db, owner(db, key, user))


@router.put("/{key}", status_code=202)
def save(key: UUID, user: Actor, change: Edit) -> dict:
    with connect() as db:
        row = owner(db, key, user)
        if row["revision"] != change.parent:
            raise HTTPException(409, "Entwurf zwischenzeitlich geändert")
        if vault.clean(change.guide.description) != change.guide.description:
            raise HTTPException(422, "Geschützter Inhalt")
        proposal = row["proposal"]
        base = change.parent or proposal["base"]
        try:
            files = change.guide.files()
        except ValueError:
            raise HTTPException(422, "Unzulässige Beschreibung") from None
        with checkout(base) as root:
            folder = root / "guide"
            folder.mkdir(exist_ok=True)
            for name, content in files.items():
                (folder / name).write_text(content)
            verify(folder)
            git(root, "add", "guide")
            if not git(root, "status", "--porcelain"):
                raise HTTPException(409, "Keine Änderung")
            git(
                root,
                "-c",
                "user.name=" + user.name,
                "-c",
                "user.email=portal@localhost",
                "commit",
                "-qm",
                "Geführter Entwurf " + str(key),
            )
            sha = git(root, "rev-parse", "HEAD")
            try:
                git(
                    root,
                    "push",
                    "-q",
                    "origin",
                    "HEAD:refs/heads/guides/" + str(key) + "/" + sha,
                )
            except subprocess.CalledProcessError:
                raise HTTPException(409, "Übernahme in Git fehlgeschlagen") from None
        validation = uuid4()
        proposal.update(
            guide=change.guide.model_dump(),
            source=files["guided.robot"],
            questions=[],
            diff="\n".join(
                difflib.unified_diff(
                    proposal.get("source", "").splitlines(),
                    files["guided.robot"].splitlines(),
                    fromfile="bisher",
                    tofile="Entwurf",
                    lineterm="",
                )
            ),
        )
        db.execute(
            "insert into validation(validation_id,actor,revision,policy,status) values(%s,%s,%s,'guided-v1','queued')",
            (validation, user.name, sha),
        )
        row = db.execute(
            "update authoring set proposal=%s,revision=%s,validation_id=%s where id=%s returning *",
            (Jsonb(proposal), sha, validation, key),
        ).fetchone()
        audit(db, user.name, "Erstellungsstand prüfen", sha)
        return describe(db, row)


def inputs_for(db, row, revision, settings, selection):
    if row["revision"] != revision or describe(db, row).get("status") != "passed":
        raise HTTPException(409, "Aktueller Dry-Run fehlt")
    if not db.execute(
        "select 1 from validation where validation_id=%s and revision=%s and policy='guided-v1'",
        (row["validation_id"], revision),
    ).fetchone():
        raise HTTPException(409, "Prüfstand unklar")
    db.execute("select pg_advisory_xact_lock(15320)")
    actual, config = read()
    if settings != actual:
        raise HTTPException(409, "Parameterstand geändert")
    try:
        return select(config, actual, selection, APPS)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from None


@router.post("/{key}/decisions", status_code=201)
def decide(key: UUID, user: Actor, data: Decision) -> dict:
    check_access(user)
    with connect() as db:
        row = owner(db, key, user)
        inputs_for(db, row, data.revision, data.settings_revision, data.selection)
        if row["proposal"]["guide"]["operation"] != data.operation:
            raise HTTPException(409, "Falsche Aktion")
        if data.operation == "löschen" and data.approved:
            raise HTTPException(403, "Kein berechtigter Löschskill")
        permission = db.execute(
            """insert into permission_probe(document,revision,settings_revision,selection,operation,approved,actor)
        values(%s,%s,%s,%s,%s,%s,%s) returning id""",
            (
                key,
                data.revision,
                data.settings_revision,
                Jsonb(data.selection.model_dump()),
                data.operation,
                data.approved,
                user.name,
            ),
        ).fetchone()
        audit(
            db,
            user.name,
            "Probe · "
            + data.operation
            + (" zugestimmt" if data.approved else " abgelehnt"),
            str(permission["id"]),
        )
        return permission


@router.post("/{key}/start", status_code=202)
def start(key: UUID, user: Actor, data: Start) -> dict:
    check_access(user)
    with connect() as db:
        db.execute("select pg_advisory_xact_lock(15314)")
        row = owner(db, key, user)
        decision = db.execute(
            """select * from permission_probe where id=%s and actor=%s and document=%s for update""",
            (data.permission, user.name, key),
        ).fetchone()
        if not decision:
            raise HTTPException(403, "Entscheidung fehlt")
        prior = db.execute(
            "select run_id,execution_id from execution where actor=%s and request_id=%s",
            (user.name, data.request_id),
        ).fetchone()
        if prior and prior["execution_id"] == decision["used_by"]:
            return prior
        if (
            prior
            or decision["used_by"]
            or db.execute(
                "select 1 from scope_run where actor=%s and request_id=%s",
                (user.name, data.request_id),
            ).fetchone()
        ):
            raise HTTPException(409, "Entscheidung oder Startkennung schon genutzt")
        choice = Choice(**decision["selection"])
        args = inputs_for(
            db, row, decision["revision"], decision["settings_revision"], choice
        )
        entry = Entry(suite_id="guided", variant_id=choice.identity)
        plan = Plan(
            entries=(entry,),
            commit=row["revision"],
            limits=profile(db, "probe"),
            inputs=args,
        )
        db.execute(
            """insert into execution(execution_id,run_id,suite_id,variant_id,actor,channel,scenario,request_id,plan,state,apps,selection,requested_revision)
        values(%s,%s,'guided',%s,%s,'probe','mfa',%s,%s,'Wartend',%s,%s,%s)""",
            (
                entry.execution_id,
                plan.run_id,
                entry.variant_id,
                user.name,
                data.request_id,
                Jsonb(plan.model_dump(mode="json")),
                APPS,
                Jsonb(decision["selection"]),
                decision["settings_revision"],
            ),
        )
        db.execute(
            "update permission_probe set used_by=%s where id=%s",
            (entry.execution_id, data.permission),
        )
        if decision["operation"] == "anlegen" and decision["approved"]:
            register_guided(db, entry.execution_id, args.site)
        audit(db, user.name, "Geführte Probe", str(entry.execution_id))
        event(db, entry.execution_id, "state", "Wartend")
        return {"run_id": plan.run_id, "execution_id": entry.execution_id}
