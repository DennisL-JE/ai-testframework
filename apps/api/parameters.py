"""Separater Git-Zweig für zentrale Einstellungen, unabhängig vom Testcode."""

import subprocess
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from leitstand_rf.variants import Configuration, Key, Reference, Row, dependencies
from pydantic import BaseModel, ConfigDict

from .catalog import REMOTE, SHA, checkout, git
from .identity import User, admin, audit, current
from .storage import connect

router = APIRouter(prefix="/api/v1/parameters")


def read():
    revision = git(REMOTE, "rev-parse", "refs/heads/settings")
    return revision, Configuration.model_validate_json(
        git(REMOTE, "show", revision + ":settings.json")
    )


def expose(user, revision, data):
    if user.role == "Admin":
        return {
            "revision": revision,
            "rows": data.rows,
            "references": data.references,
            "dependencies": {
                row.key: [r.key for r in data.rows if row.key in dependencies(r)]
                for row in data.rows
            },
        }
    return {
        "revision": revision,
        "rows": [
            r for r in data.rows if r.enabled and r.kind in {"environment", "mapping"}
        ],
    }


class Edit(BaseModel):
    model_config = ConfigDict(extra="forbid")
    parent: SHA
    item: Row
    create: bool = False
    preview: bool = False


@router.get("")
def settings(user: Annotated[User, Depends(current)]) -> dict:
    return expose(user, *read())


@router.put("")
def save(change: Edit, user: Annotated[User, Depends(admin)]) -> dict:
    with connect() as db:
        db.execute("select pg_advisory_xact_lock(15320)")
        revision, data = read()
        if change.parent != revision:
            raise HTTPException(409, "Einstellungen wurden geändert. Bitte neu laden.")
        item = change.item
        index = {r.key: r for r in data.rows}
        old = index.get(item.key)
        if change.create != (old is None) or (old and item.kind != old.kind):
            raise HTTPException(409, "Kennung bereits vergeben oder Eintrag unbekannt")
        index[item.key] = item
        try:
            updated = Configuration(rows=tuple(index.values()), aliases=data.aliases)
        except ValueError as exc:
            from pydantic import ValidationError

            detail = (
                exc.errors()[0]["msg"].removeprefix("Value error, ")
                if isinstance(exc, ValidationError)
                else "Zuordnung prüfen"
            )
            raise HTTPException(422, detail) from None
        if change.preview:
            return expose(user, revision, updated)
        if old == item:
            raise HTTPException(409, "Keine Änderung")
        return commit_change(
            db,
            user,
            revision,
            updated,
            "Parameter " + item.key,
            "Parameter " + item.kind,
        )


class Alias(BaseModel):
    model_config = ConfigDict(extra="forbid")
    parent: SHA
    key: Key
    source: Reference


@router.post("/references", status_code=201)
def add_reference(change: Alias, user: Annotated[User, Depends(admin)]) -> dict:
    """Nur Namen für freigegebene Quellen, niemals Pfade oder Zugangsdaten."""
    with connect() as db:
        db.execute("select pg_advisory_xact_lock(15320)")
        revision, data = read()
        if change.parent != revision:
            raise HTTPException(409, "Einstellungen wurden geändert. Bitte neu laden.")
        if change.key in data.references:
            raise HTTPException(409, "Referenz bereits vorhanden")
        if len(data.aliases) >= 500:
            raise HTTPException(409, "Maximale Anzahl an Referenzen erreicht")
        updated = Configuration(
            rows=data.rows, aliases=data.aliases | {change.key: change.source}
        )
        return commit_change(
            db,
            user,
            revision,
            updated,
            "Referenz " + change.key,
            "Geheimnisreferenz angelegt",
        )


def commit_change(db, user, revision, updated, message, action):
    with checkout(revision) as root:
        (root / "settings.json").write_text(updated.model_dump_json(indent=2) + "\n")
        git(root, "add", "settings.json")
        git(
            root,
            "-c",
            "user.name=" + user.name,
            "-c",
            "user.email=portal@localhost",
            "commit",
            "-qm",
            message,
        )
        commit = git(root, "rev-parse", "HEAD")
        try:
            git(root, "push", "-q", "origin", "HEAD:refs/heads/settings")
        except subprocess.CalledProcessError:
            raise HTTPException(409, "Git-Konflikt") from None
        if read()[0] != commit:
            raise HTTPException(409, "Neue Fassung nicht bestätigt")
    audit(db, user.name, action, commit)
    return expose(user, commit, updated)
