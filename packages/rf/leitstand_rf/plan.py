import json
from datetime import UTC, datetime, timedelta
from hashlib import sha256
from importlib.metadata import version
from pathlib import Path
from typing import Literal, Self
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field, model_validator

from .variants import Inputs


class Contract(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, str_min_length=1)


class Selection(Contract):
    test: tuple[str, ...] = ()
    suite: tuple[str, ...] = ()
    include: tuple[str, ...] = ()
    exclude: tuple[str, ...] = ()

    def arguments(self):
        return [
            item
            for key, values in self.model_dump().items()
            for value in values
            for item in ("--" + key, value)
        ]


class Entry(Contract):
    commit: str | None = Field(default=None, pattern="^[0-9a-f]{40}$")
    execution_id: UUID = Field(default_factory=uuid4)
    suite_id: str
    variant_id: str = "standard"
    selection: Selection = Selection()


class Limits(Contract):
    version: int = Field(default=1, gt=0, strict=True)
    window_seconds: int = Field(default=1800, gt=0, le=604800, strict=True)
    duration_seconds: int = Field(default=7200, gt=0, le=604800, strict=True)
    login_seconds: int = Field(default=900, gt=0, le=86400, strict=True)


class Plan(Contract):
    limits: Limits = Limits()
    schema_version: Literal[1] = 1
    run_id: UUID = Field(default_factory=uuid4)
    commit: str = Field(pattern="^[0-9a-f]{40}$")
    inputs: Inputs | None = None
    entries: tuple[Entry, ...] = Field(min_length=1)

    @model_validator(mode="after")
    def unique(self) -> Self:
        if self.inputs and any(
            e.variant_id != self.inputs.mapping.choice().identity for e in self.entries
        ):
            raise ValueError("Abweichende Variantenkennung")
        if len({e.execution_id for e in self.entries}) != len(self.entries) or len(
            {(e.suite_id, e.variant_id) for e in self.entries}
        ) != len(self.entries):
            raise ValueError("Mehrfachplanung")
        return self


class Artifact(Contract):
    path: Literal["output.xml", "log.html", "report.html"]
    size: int = Field(gt=0)
    digest: str = Field(pattern="^[0-9a-f]{64}$")
    data_class: Literal["Rohdaten"] = "Rohdaten"
    expires: datetime


class Manifest(Contract):
    schema_version: Literal[1] = 1
    run_id: UUID
    execution_id: UUID
    suite_id: str
    variant_id: str
    pool: Literal["web", "cli", "probe"]
    rf_version: str
    commit: str = Field(pattern="^[0-9a-f]{40}$")
    artifacts: tuple[Artifact, ...] = Field(min_length=1)
    reason: str

    @model_validator(mode="after")
    def paths(self) -> Self:
        names = [a.path for a in self.artifacts]
        if (
            len(names) != len(set(names))
            or "output.xml" not in names
            or any(a.expires.tzinfo is None for a in self.artifacts)
        ):
            raise ValueError("Ungültige Artefaktliste")
        return self

    def checksum(self):
        data = self.model_dump(mode="json")
        data["artifacts"].sort(key=lambda item: item["path"])
        return sha256(
            json.dumps(data, sort_keys=True, separators=(",", ":")).encode()
        ).hexdigest()


def manifest(
    plan: Plan, entry: Entry, folder: Path, reason: str, pool="cli"
) -> Manifest:
    if entry not in plan.entries:
        raise ValueError("Unbekannte Ausführung")
    artifacts = []
    for name in ("log.html", "output.xml", "report.html"):
        path = folder / name
        if path.is_symlink() or not path.is_file():
            raise ValueError("Fehlendes oder ungültiges Artefakt")
        data = path.read_bytes()
        artifacts.append(
            Artifact(
                path=name,
                size=len(data),
                digest=sha256(data).hexdigest(),
                expires=datetime.fromtimestamp(path.stat().st_mtime, UTC)
                + timedelta(days=30),
            )
        )
    return Manifest(
        run_id=plan.run_id,
        commit=entry.commit or plan.commit,
        execution_id=entry.execution_id,
        suite_id=entry.suite_id,
        variant_id=entry.variant_id,
        pool=pool,
        rf_version=version("robotframework"),
        artifacts=tuple(artifacts),
        reason=reason,
    )
