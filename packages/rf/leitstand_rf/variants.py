"""Versionierte lokale Zuordnungen und unveränderliche RF-Startwerte."""

import json
import re
from pathlib import Path
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

Key = Annotated[str, Field(pattern=r"^[a-zA-Z][a-zA-Z0-9_-]{0,39}$")]
Number = Annotated[str, Field(pattern=r"^[0-9]{1,8}$")]
Site = Literal["QS-A", "QS-B"]
Reference = Literal["sim-A", "sim-B", "model_key"]
BUILTIN_REFERENCES: dict[str, Reference] = {
    "model_key": "model_key",
    "sim-A": "sim-A",
    "sim-B": "sim-B",
}


class Model(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, str_strip_whitespace=True)


class Choice(Model):
    environment: Key
    company: Number
    organization: Number
    channel: Number
    division: Number

    @property
    def identity(self):
        return "/".join(self.model_dump().values())


class Item(Model):
    key: Key
    title: str = Field(min_length=1, max_length=80, pattern=r"^[\w .()/-]+$")
    enabled: bool = True


class Application(Item):
    kind: Literal["app"]
    version: str = Field(pattern=r"^[\w.()-]{1,30}$")


class Environment(Item):
    kind: Literal["environment"]
    site: Site


class Scoped(Item):
    environment: Key
    app: Key


class Connection(Scoped):
    kind: Literal["connection"]
    target: Literal["http://qs-a:8000", "http://qs-b:8000"]


class Login(Scoped):
    kind: Literal["login"]
    connection: Key
    reference: Key
    identity: Literal["http://qs-a:8000", "http://qs-b:8000"]
    method: Literal["manuell", "automatisch"]
    signal: Literal["Testkonto QS-A", "Testkonto QS-B"]
    seconds: int = Field(ge=10, le=3600, strict=True)
    challenge: Literal["Bestätigung simulieren"] = "Bestätigung simulieren"


class Parameter(Item):
    kind: Literal["parameter"]
    app: Key
    value: str = Field(pattern=r"^[a-zA-Z0-9äöüÄÖÜß ./_-]{1,64}$")


class Mapping(Item):
    kind: Literal["mapping"]
    environment: Key
    company: Number
    organization: Number
    channel: Number
    division: Number
    number: Number
    customer: str = Field(pattern=r"^K-[0-9]{1,8}$")
    product: str = Field(pattern=r"^P-[0-9]{1,8}$")

    def choice(self):
        return Choice(**self.model_dump(include=set(Choice.model_fields)))


Row = Annotated[
    Application | Environment | Connection | Login | Parameter | Mapping,
    Field(discriminator="kind"),
]


def dependencies(row):
    return {
        getattr(row, field)
        for field in ("app", "environment", "connection")
        if hasattr(row, field)
    }


class Configuration(Model):
    rows: tuple[Row, ...] = Field(max_length=1000)
    aliases: dict[Key, Reference] = Field(default_factory=dict, max_length=500)

    @property
    def references(self):
        return BUILTIN_REFERENCES | self.aliases

    @model_validator(mode="after")
    def valid(self):
        if self.aliases.keys() & BUILTIN_REFERENCES.keys():
            raise ValueError("Vorgegebene Referenzen dürfen nicht überschrieben werden")
        references = self.references
        index = {row.key: row for row in self.rows}
        if len(index) != len(self.rows):
            raise ValueError("Kennung mehrfach vergeben")
        seen = set()
        for row in self.rows:
            for field in ("app", "environment", "connection"):
                if hasattr(row, field):
                    parent = index.get(getattr(row, field))
                    if not parent or parent.kind != field:
                        raise ValueError("Unbekannter Bezug")
            if isinstance(row, Parameter) and re.search(
                r"password|passwort|token|secret|api.?key",
                row.key + row.title,
                re.IGNORECASE,
            ):
                raise ValueError("Geheimnisse sind keine Laufparameter")
            if isinstance(row, (Connection, Login, Mapping)):
                env = index[row.environment]
                assert isinstance(env, Environment)
                target = f"http://{env.site.lower()}:8000"
                if isinstance(row, Connection) and row.target != target:
                    raise ValueError("Ziel nicht zugelassen")
                if isinstance(row, Login):
                    con = index[row.connection]
                    if (
                        not isinstance(con, Connection)
                        or (row.environment, row.app) != (con.environment, con.app)
                        or row.identity != target
                        or references.get(row.reference) != "sim-" + env.site[-1]
                        or row.signal != "Testkonto " + env.site
                    ):
                        raise ValueError("Loginprofil gehört nicht zu dieser Umgebung")
                if row.enabled:
                    unique = (
                        (row.kind, row.choice().identity)
                        if isinstance(row, Mapping)
                        else (row.kind, row.environment, row.app)
                    )
                    if unique in seen:
                        raise ValueError("Mehrdeutige Zuordnung")
                    seen.add(unique)
        return self


class Inputs(Model):
    revision: str = Field(pattern=r"^[a-f0-9]{40}$")
    mapping: Mapping
    site: Site
    connections: tuple[Connection, ...]
    profiles: tuple[Login, ...]
    applications: tuple[Application, ...]
    parameters: tuple[Parameter, ...]

    def arguments(self):
        values = {
            "COMPANY": self.mapping.company,
            "ORGANIZATION": self.mapping.organization,
            "CHANNEL": self.mapping.channel,
            "DIVISION": self.mapping.division,
            "NUMBER": self.mapping.number,
            "CUSTOMER": self.mapping.customer,
            "PRODUCT": self.mapping.product,
            "TARGET": self.connections[0].target,
        }
        values.update({"PARAM_" + p.key: p.value for p in self.parameters})
        return [part for k, v in values.items() for part in ("--variable", k + ":" + v)]


def select(config: Configuration, revision: str, choice: Choice, apps: list[str]):
    rows = [r for r in config.rows if r.enabled]
    environments = {r.key: r for r in rows if isinstance(r, Environment)}
    env = environments.get(choice.environment)
    match = next(
        (r for r in rows if isinstance(r, Mapping) and r.choice() == choice), None
    )
    if not env or not match:
        raise ValueError("Keine gültige Zuordnung für " + choice.identity)
    applications = tuple(
        r for r in rows if isinstance(r, Application) and r.key in apps
    )
    cons = tuple(
        r
        for r in rows
        if isinstance(r, Connection) and r.app in apps and r.environment == env.key
    )
    profiles = tuple(
        r
        for r in rows
        if isinstance(r, Login)
        and r.app in apps
        and r.environment == env.key
        and r.connection in {c.key for c in cons}
    )
    if not apps or len(applications) != len(apps) or len(profiles) != len(apps):
        raise ValueError(
            "Anwendung, Verbindung oder Loginprofil fehlt oder ist deaktiviert"
        )
    return Inputs(
        revision=revision,
        mapping=match,
        site=env.site,
        applications=applications,
        connections=cons,
        profiles=tuple(
            r.model_copy(update={"reference": config.references[r.reference]})
            for r in profiles
        ),
        parameters=tuple(r for r in rows if isinstance(r, Parameter) and r.app in apps),
    )


if __name__ == "__main__":
    import sys

    config = Configuration.model_validate_json(Path(sys.argv[1]).read_bytes())
    try:
        selected = select(
            config, sys.argv[2], Choice.model_validate_json(sys.argv[3]), sys.argv[4:]
        )
        print(json.dumps(selected.arguments()))
    except ValueError as exc:
        sys.exit(str(exc))
