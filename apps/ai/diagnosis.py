"""Unveränderliche Regelfassungen und nachvollziehbare Ursachen je Ausführung."""

from typing import Literal
from uuid import UUID, uuid5

from pydantic import BaseModel, ConfigDict, Field, model_validator

from apps.api.identity import audit

Category = Literal[
    "Technischer Fehler",
    "Anwendungsfehler",
    "Fachlicher Fehler",
    "Testdatenfehler",
    "Testautomatisierungsfehler",
    "Berechtigungsfehler",
    "Konfigurationsfehler",
    "Authentifizierung",
    "Infrastrukturfehler",
    "Unbekannte Ursache",
]
UNKNOWN = "Unbekannte Ursache"
SCOPE = ("Suite", "Anwendung", "Global")


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class Rule(Strict):
    scope: Literal["Suite", "Anwendung", "Global"]
    target: str = Field(default="", max_length=70, pattern=r"^[\w-]*$")
    priority: int = Field(ge=1, le=9999)
    contains: str = Field(min_length=2, max_length=100)
    category: Category

    @model_validator(mode="after")
    def matches_scope(self):
        if (self.scope == "Global") != (not self.target):
            raise ValueError("Genaues Ziel angeben")
        if self.scope == "Anwendung" and self.target not in (
            "SAP",
            "Salesforce",
            "CPI",
        ):
            raise ValueError("Unbekannte Anwendung")
        return self


class Proposal(Strict):
    category: Category
    interpretation: str = Field(min_length=5, max_length=400)
    uncertainty: Literal["gering", "mittel", "hoch"]
    contrary: list[str] = Field(max_length=6)
    recommendation: str = Field(min_length=3, max_length=400)
    rule: Rule | None = None


def enqueue(db, key, state, reason, channel, causes):
    if channel != "web" or state not in ("Abgeschlossen", "Abgebrochen"):
        return
    if reason in {"Manueller Abbruch", "Anmeldung abgebrochen"}:
        audit(db, None, "Bewusster Abbruch ohne Analyse", str(key))
        return
    jobs = [
        (c["cause_id"], c["kind"] + " · " + c["source"])
        for c in causes
        if c["execution_id"] == str(key)
    ]
    if state == "Abgebrochen" and not jobs:
        jobs = [(uuid5(UUID(str(key)), "Abbruch"), "Technischer Abbruch")]
    for cause, origin in jobs:
        db.execute(
            """insert into finding(cause_id,execution_id,origin,revision)
            values(%s,%s,%s,(select max(revision) from analysis_rules))
            on conflict(cause_id) do nothing""",
            (cause, key, origin),
        )


def classify(entries, evidence):
    hits = []
    text = " ".join(evidence["facts"]).casefold()
    for data in entries:
        rule = Rule.model_validate(data)
        applies = (
            rule.scope == "Global"
            or rule.scope == "Suite"
            and rule.target == evidence["suite"]
            or rule.scope == "Anwendung"
            and rule.target in evidence["apps"]
        )
        if applies and rule.contains.casefold() in text:
            hits.append(((SCOPE.index(rule.scope), rule.priority), rule))
    if not hits:
        return None, []
    best = min(k for k, _ in hits)
    matches = [rule for k, rule in hits if k == best]
    labels = {r.category for r in matches}
    return (next(iter(labels)) if len(labels) == 1 else None), [
        r.model_dump() for r in matches
    ]
