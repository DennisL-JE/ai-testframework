"""Freigaben sind unveränderliche Entscheidungen über einen vollständigen Git-Stand."""

import subprocess
from hashlib import sha256
from pathlib import Path
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from leitstand_rf.catalog import inspect_tree
from leitstand_rf.measurements import signal
from leitstand_rf.source import read_source
from psycopg.types.json import Jsonb
from pydantic import BaseModel, ConfigDict, Field

from . import operations
from .catalog import REMOTE, SHA, checkout, git, history
from .drafts import apps_for, last_check, lookup, suite_for
from .identity import User, admin, audit, current
from .storage import connect

router = APIRouter(prefix="/api/v1/releases")
Admin = Annotated[User, Depends(admin)]
Viewer = Annotated[User, Depends(current)]
DEMO = "order-demo"
MANAGED = {
    operations.CREATE: "booking.robot",
    DEMO: "demo.robot",
    "order-read": "read.robot",
}


class Decision(BaseModel):
    model_config = ConfigDict(extra="forbid")
    revision: SHA
    action: Literal["approve", "return", "activate"]


class Switch(BaseModel):
    model_config = ConfigDict(extra="forbid")
    decision_id: int
    enabled: bool


class Label(BaseModel):
    model_config = ConfigDict(extra="forbid")
    code: str = Field(pattern="^[a-z][a-z0-9-]{1,30}$")
    label: str = Field(min_length=1, max_length=60, pattern=r"^\S(.*\S)?$")


def resolve(revision, suite):
    with checkout(revision) as root:
        if suite in MANAGED:
            operation = None
            if suite == operations.CREATE:
                metadata, _ = read_source(root / "managed/booking.robot")
                operation = metadata.tests[0].steps[0].model_dump()
                operations.validate(operation)
            files = {}
            for path in Path("examples/managed").iterdir():
                if path.is_file():
                    content = (root / "managed" / path.name).read_bytes()
                    if content != path.read_bytes():
                        raise HTTPException(409, "Webreferenz abweichend")
                    files[path.name] = sha256(content).hexdigest()
            return {
                "path": "managed/" + MANAGED[suite],
                "apps": ["SAP", "Salesforce"]
                if suite in (DEMO, operations.CREATE)
                else ["SAP"],
                "operation": operation,
                "resources": files,
            }
        snapshot = inspect_tree(root)
        model = suite_for(snapshot, suite)
        apps = apps_for(model)
        if "unbekannt" in apps:
            raise HTTPException(409, "Anwendungsbindung fehlt")
        for test in model["tests"]:
            for step in test["steps"]:
                try:
                    signal(step["keyword"], step["expect"])
                except ValueError as exc:
                    raise HTTPException(409, str(exc)) from None
            required = {
                "Salesforce" if step["keyword"] == "Kundenreferenz prüfen" else "SAP"
                for step in test["steps"]
            }
            if not all("app:" + app in test["tags"] for app in required):
                raise HTTPException(409, "Unvollständige Anwendungsbindung")
        return {
            **model,
            "apps": sorted(apps),
            "settings": snapshot["settings"],
            "lock": snapshot["lock"],
        }


def record(db, suite, revision, actor, action, manifest, author, draft=None):
    row = db.execute(
        "insert into decision(suite,revision,actor,action,manifest,author,draft_id) values(%s,%s,%s,%s,%s,%s,%s) returning seq",
        (suite, revision, actor, action, Jsonb(manifest), author, draft),
    ).fetchone()
    if action in ("activate", "deactivate"):
        db.execute(
            "insert into active_suite values(%s,%s,%s) on conflict(suite) do update set decision_id=excluded.decision_id,enabled=excluded.enabled",
            (suite, row["seq"], action == "activate"),
        )
    audit(db, actor, "Freigabe " + action, revision)
    return row


def seed_release(db):
    db.execute("select pg_advisory_xact_lock(15314)")
    for suite in [*MANAGED, "stock"]:
        if db.execute("select 1 from active_suite where suite=%s", (suite,)).fetchone():
            continue
        ref = git(REMOTE, "rev-parse", "refs/heads/main")
        if suite == "stock":
            with checkout(ref) as tree:
                if any(
                    not (tree / path.relative_to("examples")).is_file()
                    or (tree / path.relative_to("examples")).read_bytes()
                    != path.read_bytes()
                    for folder in ("catalog", "resources", "suites")
                    for path in Path("examples", folder).rglob("*")
                    if path.is_file()
                ):
                    continue
        record(db, suite, ref, "admin", "activate", resolve(ref, suite), "admin")


def active(db, suite):
    row = db.execute(
        "select d.*,a.enabled from active_suite a join decision d on d.seq=a.decision_id where a.suite=%s for share of a",
        (suite,),
    ).fetchone()
    if not row or not row["enabled"]:
        raise HTTPException(409, "Keine aktive Fassung")
    if suite == operations.CREATE:
        operations.validate(row["manifest"].get("operation"))
    return row


@router.get("")
def index(user: Viewer) -> dict:
    with connect() as db:
        versions = list(
            db.execute(
                "select d.suite,d.revision,d.seq,a.enabled,d.manifest->'apps' as apps from active_suite a join decision d on d.seq=a.decision_id order by d.suite"
            )
        )
        for row in versions:
            row["permitted"] = user.allowed(row["apps"])
        return {
            "versions": versions,
            "labels": {
                r["code"]: r["label"] for r in db.execute("select * from status_label")
            },
        }


@router.get("/audit/{key}")
def review(key: UUID, user: Admin) -> list[dict]:
    with connect() as db:
        return list(
            db.execute("select * from decision where draft_id=%s order by seq", (key,))
        )


@router.put("/labels")
def labels(data: Label, user: Admin) -> dict:
    with connect() as db:
        db.execute("select pg_advisory_xact_lock(15316)")
        if db.execute(
            "select 1 from status_label where code<>%s and label=%s",
            (data.code, data.label),
        ).fetchone():
            raise HTTPException(409, "Bezeichnung bereits vergeben")
        db.execute(
            "insert into status_label values(%s,%s) on conflict(code) do update set label=excluded.label",
            (data.code, data.label),
        )
        audit(db, user.name, "Statusbezeichnung", data.code)
        return data.model_dump()


@router.post("/switch")
def switch(data: Switch, user: Admin) -> dict:
    with connect() as db:
        db.execute("select pg_advisory_xact_lock(15314)")
        old = db.execute(
            "select d.*,a.enabled from active_suite a join decision d on d.seq=a.decision_id where d.seq=%s for update of a",
            (data.decision_id,),
        ).fetchone()
        if not old or old["enabled"] == data.enabled:
            raise HTTPException(409, "Aktiver Stand geändert")
        if data.enabled and resolve(old["revision"], old["suite"]) != old["manifest"]:
            raise HTTPException(409, "Quellstand geändert")
        return record(
            db,
            old["suite"],
            old["revision"],
            user.name,
            "activate" if data.enabled else "deactivate",
            old["manifest"],
            old["author"],
            old["draft_id"],
        )


@router.post("/{key}")
def decide(key: UUID, data: Decision, user: Admin) -> dict:
    with connect() as db:
        db.execute("select pg_advisory_xact_lock(15314)")
        db.execute("select pg_advisory_xact_lock(15316)")
        row = lookup(db, key, user, data.revision)
        check = last_check(db, row)
        if not check or check["status"] != "passed" or row["requested_reviewer"]:
            raise HTTPException(409, "Prüfung fehlt oder ist noch offen")
        mixed = db.execute(
            "select 1 from contribution where draft_id=%s and role='Fachanwender'",
            (key,),
        ).fetchone()
        if mixed and row["submitted"] != data.revision:
            raise HTTPException(409, "Fachentwurf zuerst einreichen")
        manifest = resolve(data.revision, row["suite"])
        if data.action == "return":
            db.execute("update draft set submitted=null where id=%s", (key,))
        if data.action == "activate":
            previous = db.execute(
                "select action,manifest from decision where draft_id=%s and revision=%s and action in ('approve','return') order by seq desc limit 1",
                (key, data.revision),
            ).fetchone()
            if (mixed or previous) and (
                not previous
                or previous["action"] != "approve"
                or previous["manifest"] != manifest
            ):
                raise HTTPException(
                    409, "Ausdrückliche Freigabe für diesen Stand erforderlich"
                )
            head = history()[0]
            if head != data.revision:
                with checkout(data.revision) as root:
                    if (
                        head != row["base"]
                        and not db.execute(
                            "select 1 from decision where draft_id=%s and revision=%s and action='activate'",
                            (key, head),
                        ).fetchone()
                    ):
                        raise HTTPException(
                            409, "Katalog geändert. Entwurf auf neuer Basis anlegen."
                        )
                    try:
                        git(root, "push", "-q", "origin", "HEAD:refs/heads/catalog")
                    except subprocess.CalledProcessError:
                        raise HTTPException(409, "Git-Konflikt") from None
                if history()[0] != data.revision:
                    raise HTTPException(409, "Fassung nicht bestätigt")
        return record(
            db,
            row["suite"],
            data.revision,
            user.name,
            data.action,
            manifest,
            row["author"],
            key,
        )
