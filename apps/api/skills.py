import subprocess
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from pydantic import ConfigDict, Field

from apps.ai.gateway import Refused
from apps.ai.skills import AGENTS, SOURCES, Registry, Strict, begin, consult, read

from .catalog import SHA, checkout, git
from .identity import User, admin, audit
from .storage import connect

router = APIRouter(prefix="/api/v1/skills")
Admin = Annotated[User, Depends(admin)]


class Save(Strict):
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "parent": "a" * 40,
                    "table": {
                        "skills": [{"name": "Analyse", "purpose": "Befunde lesen"}]
                    },
                }
            ]
        }
    )
    parent: SHA
    table: Registry


class Preview(Strict):
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [{"agent": "Analyse", "question": "Buchungskreis"}]
        }
    )
    agent: str = Field(min_length=1, max_length=50)
    question: str = Field(min_length=1, max_length=500)


def capabilities():
    try:
        return {x.name: x.images for x in read()[1].skills}
    except Refused:
        return {}


@router.get(
    "",
    responses={
        200: {
            "content": {
                "application/json": {
                    "example": {"revision": "a" * 40, "agents": ["Analyse"]}
                }
            }
        }
    },
)
def catalog(user: Admin) -> dict:
    try:
        sha, table = read()
        return {
            "revision": sha,
            "table": table.model_dump(),
            "agents": AGENTS,
            "sources": SOURCES,
        }
    except Refused as err:
        raise HTTPException(503, str(err)) from None


@router.put("")
def save(user: Admin, change: Save) -> dict:
    with connect() as db:
        db.execute("select pg_advisory_xact_lock(15332)")
        if catalog(user)["revision"] != change.parent:
            raise HTTPException(409, "Skill-Stand geändert. Bitte neu laden.")
        with checkout(change.parent) as root:
            path = root / "skills.json"
            path.write_text(change.table.model_dump_json(indent=2) + "\n")
            git(root, "add", "skills.json")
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
                "Fähigkeiten und Quellen",
            )
            revision = git(root, "rev-parse", "HEAD")
            try:
                git(root, "push", "-q", "origin", "HEAD:refs/heads/skills")
            except subprocess.CalledProcessError:
                raise HTTPException(409, "Übernahme fehlgeschlagen") from None
            audit(db, user.name, "Skills übernommen", revision)
        return catalog(user)


@router.post("/preview")
def preview(user: Admin, query: Preview) -> dict:
    try:
        task = begin(user.name, query.agent)
        return consult(task, query.question)
    except Refused as err:
        raise HTTPException(409, str(err)) from None
