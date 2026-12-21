"""Git enthält die Quellen. Der DB-Zeiger wird erst nach bestätigtem Push sichtbar."""

import subprocess
from typing import Annotated, Literal
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException
from leitstand_rf.catalog import inspect_tree
from leitstand_rf.edit import bindings, change, synchronize
from pydantic import BaseModel, ConfigDict, Field
from robot.errors import DataError

from .catalog import REMOTE, SHA, checkout, git, history, view
from .identity import User, audit, current
from .security import vault
from .storage import connect

router = APIRouter(prefix="/api/v1/drafts")
Actor = Annotated[User, Depends(current)]
PARSE_ERRORS = (
    ValueError,
    TypeError,
    AttributeError,
    DataError,
    KeyError,
    OSError,
    IndexError,
)
DIAGNOSIS = {
    "policy": "Bibliothek, Import oder Aufruf nicht erlaubt",
    "lint": "Robocop meldet einen Fehler",
    "dryrun": "Robot meldet einen Fehler im Dry-Run",
    "error": "Prüfung technisch abgebrochen",
    "passed": "Prüfung bestanden",
    "queued": "Wartet auf Prüfung",
    "running": "Prüfung läuft",
}


class Edit(BaseModel):
    model_config = ConfigDict(extra="forbid")
    draft_id: UUID | None = None
    parent: SHA
    suite: str = Field(max_length=80)
    mode: Literal["source", "step"]
    value: str = Field(max_length=100000)
    test: str = Field(default="", max_length=80)
    step: str = Field(default="", max_length=80)


class Revision(BaseModel):
    model_config = ConfigDict(extra="forbid")
    revision: SHA


def suite_for(snapshot, suite):
    for item in snapshot["suites"]:
        if item["id"] == suite:
            return item
    raise HTTPException(404, "Suite unbekannt")


def apps_for(suite):
    apps = set()
    for test in suite["tests"]:
        tags = {tag[4:] for tag in test["tags"] if tag.startswith("app:")}
        if not tags or not tags <= {"SAP", "Salesforce"}:
            return {"unbekannt"}
        apps.update(tags)
    return apps or {"unbekannt"}


def allowed(user, record):
    if user.role == "Admin":
        return True
    return record["author"] == user.name and user.allowed(
        apps_for(suite_for(view(record["base"]), record["suite"]))
    )


def lookup(db, key, user, parent=None):
    row = db.execute("select * from draft where id=%s for update", (key,)).fetchone()
    if not row or not allowed(user, row):
        raise HTTPException(403, "Keine Berechtigung für diesen Entwurf")
    if parent and row["revision"] != parent:
        raise HTTPException(409, "Der Entwurf wurde geändert. Bitte neu laden.")
    return row


def last_check(db, row):
    return db.execute(
        "select validation_id,status from validation where draft_id=%s and revision=%s and policy='rf-v1' order by requested desc limit 1",
        (row["id"], row["revision"]),
    ).fetchone()


def describe(db, row, user):
    base = suite_for(view(row["base"]), row["suite"])
    check = last_check(db, row)
    authors = db.execute(
        "select actor,role,revision,created from contribution where draft_id=%s order by created",
        (row["id"],),
    ).fetchall()
    with checkout(row["revision"]) as root:
        path = root / base["path"]
        result = {
            **row,
            "source": path.read_bytes().decode(),
            "diff": git(
                root, "diff", "--no-ext-diff", row["base"], "HEAD", "--", "suites"
            ),
            "contributors": authors,
            "validation": check,
            "message": DIAGNOSIS[check["status"]] if check else "Noch ungeprüft",
            "problem": "",
            "fields": [],
            "model": None,
        }
        try:
            snapshot = inspect_tree(root)
            model = suite_for(snapshot, row["suite"])
            if apps_for(model) != apps_for(base) and user.role != "Admin":
                raise HTTPException(403, "Geänderte Anwendungszuordnung")
            result.update(
                model=model,
                settings=snapshot["settings"],
                fields=[
                    {
                        "test": t,
                        "step": s,
                        "value": v,
                        "label": label,
                        "pattern": pattern,
                    }
                    for t, s, _, v, label, pattern in bindings(path)
                ],
            )
        except PARSE_ERRORS:
            result["problem"] = (
                "Struktur nicht eindeutig. RF-Syntax, Importe, Test- und Schritt-IDs im Quelltext prüfen. Strukturierte Bearbeitung gesperrt."
            )
        return result


@router.get("")
def listing(user: Actor) -> list[dict]:
    with connect() as db:
        return [
            row
            for row in db.execute("select * from draft order by touched desc")
            if allowed(user, row)
        ]


@router.get("/new/{suite}")
def preview(suite: str, parent: SHA, user: Actor) -> dict:
    if parent != history()[0]:
        raise HTTPException(409, "Katalog wurde geändert. Bitte neu laden.")
    row = {
        "id": None,
        "revision": parent,
        "base": parent,
        "suite": suite,
        "author": user.name,
    }
    if not allowed(user, row):
        raise HTTPException(403, "Anwendung nicht zugeordnet")
    with connect() as db:
        return describe(db, row, user)


@router.get("/{key}")
def detail(key: UUID, user: Actor) -> dict:
    with connect() as db:
        return describe(db, lookup(db, key, user), user)


@router.post("")
def save(data: Edit, user: Actor) -> dict:
    if data.mode == "source" and user.role != "Admin":
        raise HTTPException(403, "Nur Admins dürfen Dateien bearbeiten")
    if vault.clean(data.value) != data.value or "\x00" in data.value:
        raise HTTPException(422, "Geheimnisse oder ungültige Zeichen im Text")
    with connect() as db:
        db.execute("select pg_advisory_xact_lock(15316)")
        if data.draft_id:
            row = lookup(db, data.draft_id, user, data.parent)
            if row["suite"] != data.suite:
                raise HTTPException(409, "Falsche Suite")
        else:
            if history()[0] != data.parent:
                raise HTTPException(409, "Katalog wurde geändert. Bitte neu laden.")
            row = {
                "id": uuid4(),
                "author": user.name,
                "base": data.parent,
                "suite": data.suite,
            }
            if not allowed(user, row):
                raise HTTPException(403, "Anwendung nicht zugeordnet")
        base = suite_for(view(row["base"]), row["suite"])
        with checkout(data.parent) as root:
            path = root / base["path"]
            try:
                if data.mode == "source":
                    path.write_bytes(data.value.encode())
                else:
                    model = suite_for(inspect_tree(root), row["suite"])
                    if not user.allowed(apps_for(model)):
                        raise HTTPException(403, "Anwendung nicht zugeordnet")
                    change(path, data.test, data.step, data.value)
                synchronize(path)
            except PARSE_ERRORS:
                if data.mode != "source":
                    raise HTTPException(
                        422, "Schritt oder Sollwert nicht eindeutig bearbeitbar"
                    ) from None
            git(root, "add", "--", "suites")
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
                "Entwurf " + str(row["id"]),
            )
            revision = git(root, "rev-parse", "HEAD")
            ref = f"refs/heads/edits/{row['id']}/{revision}"
            try:
                git(root, "push", "-q", "origin", "HEAD:" + ref)
                if git(REMOTE, "rev-parse", ref) != revision:
                    raise HTTPException(409, "Commit nicht bestätigt")
            except subprocess.CalledProcessError:
                raise HTTPException(
                    409, "Git konnte die Änderung nicht bestätigen"
                ) from None
        if not data.draft_id:
            db.execute(
                "insert into draft(id,author,suite,base,revision) values(%s,%s,%s,%s,%s)",
                (row["id"], user.name, data.suite, data.parent, revision),
            )
        else:
            db.execute(
                "update draft set revision=%s,submitted=null,touched=now() where id=%s",
                (revision, row["id"]),
            )
        db.execute(
            "insert into contribution(draft_id,revision,actor,role) values(%s,%s,%s,%s)",
            (row["id"], revision, user.name, user.role),
        )
        audit(db, user.name, "Entwurf gespeichert", revision)
        return describe(db, lookup(db, row["id"], user), user)


@router.post("/{key}/validate", status_code=202)
def validate(key: UUID, data: Revision, user: Actor) -> dict:
    with connect() as db:
        row = lookup(db, key, user, data.revision)
        check = last_check(db, row)
        if not check or check["status"] not in ("queued", "running"):
            db.execute(
                "insert into validation(validation_id,draft_id,actor,revision,policy,status) values(%s,%s,%s,%s,'rf-v1','queued')",
                (uuid4(), key, user.name, data.revision),
            )
            audit(db, user.name, "Entwurfsprüfung", data.revision)
        return describe(db, row, user)


@router.post("/{key}/submit")
def submit(key: UUID, data: Revision, user: Actor) -> dict:
    with connect() as db:
        row = lookup(db, key, user, data.revision)
        if row["author"] != user.name:
            raise HTTPException(403, "Nur eigene Entwürfe einreichen")
        check = last_check(db, row)
        if not check or check["status"] != "passed":
            raise HTTPException(409, "Zuerst diesen Stand erfolgreich prüfen")
        row = db.execute(
            "update draft set submitted=revision,touched=now() where id=%s returning *",
            (key,),
        ).fetchone()
        audit(db, user.name, "Eingereicht", row["revision"])
        return describe(db, row, user)
