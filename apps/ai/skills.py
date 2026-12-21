"""Unveränderlicher Skill-Stand und begrenzter Lesezugang."""

import subprocess
from dataclasses import dataclass
from hashlib import sha256
from typing import Annotated, Literal, Self

import httpx
from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

from apps.api.catalog import REMOTE, git
from apps.api.security import vault
from apps.api.storage import connect

from .gateway import Job, Refused, bind, perform

SOURCES = {"auftraege": "SAP", "vertrieb": "Salesforce"}
AGENTS = (
    "Erstellen",
    "Analyse",
    "Bildprüfung",
    "Bericht",
    "Korrektur",
    "Suche",
    "Auswirkung",
    "Jira",
)
Name = Annotated[str, Field(pattern=r"^[\p{L}][\p{L}0-9 _-]{0,47}$")]
Document = Literal["auftraege", "vertrieb"]


class Strict(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid", str_strip_whitespace=True)


class Skill(Strict):
    name: Name
    agent: Name | None = None
    purpose: str = Field(min_length=3, max_length=600)
    mode: Literal["streng", "Vorschläge"] = "streng"
    images: bool = False
    sources: tuple[Document, ...] = ()


class Registry(Strict):
    skills: tuple[Skill, ...] = Field(min_length=1, max_length=80)
    sources: tuple[Document, ...] = ()

    @model_validator(mode="after")
    def valid(self) -> Self:
        names = set()
        agents = set()
        for item in self.skills:
            if item.name.casefold() in names or not set(item.sources) <= set(
                self.sources
            ):
                raise ValueError("Unzulässige Quelle oder doppelter Name")
            if item.agent:
                if (
                    item.agent not in AGENTS
                    or item.agent in agents
                    or (item.agent == "Bildprüfung" and not item.images)
                ):
                    raise ValueError("Ungültige Zuordnung")
                agents.add(item.agent)
            names.add(item.name.casefold())
        return self


def read():
    try:
        sha = git(REMOTE, "rev-parse", "refs/heads/skills")
        return sha, Registry.model_validate_json(
            git(REMOTE, "show", sha + ":skills.json")
        )
    except (ValidationError, subprocess.CalledProcessError):
        raise Refused("Skill-Stand nicht lesbar") from None


@dataclass(frozen=True)
class Task:
    job: Job
    definition: Skill
    revision: str
    actor: str


def begin(actor, agent):
    revision, table = read()
    skill = next((s for s in table.skills if s.agent == agent), None)
    if not skill:
        raise Refused("Dem Agenten ist kein Skill zugewiesen.")
    return Task(bind(actor, skill.name, revision, skill.images), skill, revision, actor)


def fetch(task: Task, operation, name):
    if operation != "lesen" or name not in task.definition.sources:
        raise Refused("Werkzeug oder Quelle nicht freigegeben.")
    with connect() as db:
        user = db.execute(
            "select role,apps from account where name=%s and active", (task.actor,)
        ).fetchone()
        if not user or (user["role"] != "Admin" and SOURCES[name] not in user["apps"]):
            raise Refused("Anwendungsrecht fehlt.")
    try:
        res = httpx.get(
            "http://sources:8000/repository/" + name,
            follow_redirects=False,
            timeout=3,
            trust_env=False,
            headers={"Authorization": "Bearer " + vault.resolve("source_reader").value},
        ).raise_for_status()
        doc = res.json()
        if (
            not isinstance(doc, dict)
            or not isinstance(doc.get("text"), str)
            or len(doc["text"]) > 32000
            or doc.get("name") != name
            or doc.get("revision") != sha256(doc["text"].encode()).hexdigest()
        ):
            raise Refused("Quellstand ungültig.")
        return {k: doc[k] for k in ("name", "revision", "text")}
    except (httpx.HTTPError, ValueError):
        raise Refused("Quelle nicht verfügbar.") from None


def consult(task, question):
    skill = task.definition
    docs = [fetch(task, "lesen", source) for source in skill.sources]
    result = perform(
        task.job,
        {
            "Zweck": skill.purpose,
            "Spielraum": skill.mode,
            "Frage": question,
            "Quellen": docs,
        },
    )
    # Antwort ist unprivilegierter Text. Kein Parser führt Werkzeuge aus dem Ergebnis aus.
    matches = [
        (d, line)
        for d in docs
        for line in d["text"].splitlines()
        if len(question.strip()) >= 4 and question.casefold() in line.casefold()
    ]
    output = {
        "revision": task.revision,
        "skill": skill.name,
        "mode": skill.mode,
        "sources": [{k: d[k] for k in ("name", "revision")} for d in docs],
    }
    if len(matches) == 1:
        doc, line = matches[0]
        return output | {
            "answer": line,
            "source": doc["name"],
            "status": "Quellenzitat",
        }
    return output | {
        "answer": "Welche Quelle und welches Soll sollen gelten?",
        "status": "Rückfrage",
        "suggestion": result
        if skill.mode == "Vorschläge" and result != "BEREIT"
        else None,
    }
