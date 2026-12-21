"""Nur explizit gebundene QS-Lesequellen. Keine Konfiguration aus Test- oder Modelltext."""

import json
import re
from pathlib import Path
from typing import Annotated, Literal
from uuid import UUID

import httpx
from pydantic import BaseModel, ConfigDict, Field, model_validator

from apps.api.security import Vault

Name = Annotated[str, Field(pattern=r"^[A-Za-z][A-Za-z0-9_]{0,79}$")]
Host = Annotated[
    str,
    Field(
        max_length=253, pattern=r"^([a-z0-9][a-z0-9-]{0,61}[a-z0-9]?\.)+[a-z]{2,63}$"
    ),
]
LIMIT = 2_000_000


class Strict(BaseModel):
    model_config = ConfigDict(
        extra="forbid", strict=True, frozen=True, hide_input_in_errors=True
    )


class Profile(Strict):
    cpi_host: Host
    salesforce_host: Host
    salesforce_version: str = Field(pattern=r"^v[1-9][0-9]{1,2}\.0$")
    object_name: Name
    field_name: Name
    log_object: str = Field(pattern=r"^[A-Z0-9_/]{1,20}$")
    log_subobject: str = Field(pattern=r"^[A-Z0-9_/]{0,20}$")

    @model_validator(mode="after")
    def independent_hosts(self):
        if self.cpi_host == self.salesforce_host:
            raise ValueError("Getrennte Dienste erforderlich")
        return self


class Link(Strict):
    execution_id: UUID
    message_guid: str | None = Field(default=None, pattern=r"^[A-Za-z0-9_-]{1,100}$")
    external_id: str | None = Field(default=None, pattern=r"^[A-Za-z0-9_./:-]{1,100}$")


class Message(Strict):
    MSGTY: Literal["A", "E", "I", "S", "W", "X"]
    MSGID: str = Field(pattern=r"^[A-Z0-9_/]{1,20}$")
    MSGNO: str = Field(pattern=r"^[0-9]{3}$")


class Export(Strict):
    OBJECT: str
    SUBOBJECT: str
    EXTNUMBER: str
    messages: list[Message] = Field(min_length=1, max_length=40)


def document(path: Path) -> bytes:
    if path.is_symlink() or not path.is_file():
        raise ValueError("Quelldatei nicht verfügbar")
    with path.open("rb") as stream:
        data = stream.read(LIMIT + 1)
    if len(data) > LIMIT:
        raise ValueError("Dateigrenze überschritten")
    return data


class Readers:
    def __init__(
        self,
        profile: Profile,
        root: Path,
        vault: Vault,
        *,
        transport: httpx.BaseTransport | None = None,
    ):
        self.profile = profile
        self.root = root
        self.vault = vault
        self.transport = transport

    def _get(self, service: Literal["cpi", "salesforce"], path: str):
        host = (
            self.profile.cpi_host if service == "cpi" else self.profile.salesforce_host
        )
        token = self.vault.resolve("qs_" + service).value
        if not isinstance(token, str) or not re.fullmatch(
            r"[\x21-\x7e]{1,8192}", token
        ):
            raise ValueError("Lesekonto nicht verfügbar")
        with (
            httpx.Client(
                transport=self.transport,
                timeout=4,
                follow_redirects=False,
                trust_env=False,
            ) as client,
            client.stream(
                "GET",
                "https://" + host + path,
                headers={
                    "Authorization": "Bearer " + token,
                    "Accept": "application/json",
                    "Accept-Encoding": "identity",
                },
            ) as response,
        ):
            if (
                response.status_code != 200
                or response.headers.get("content-type", "")
                .split(";")[0]
                .strip()
                .lower()
                != "application/json"
                or response.headers.get("content-encoding", "identity") != "identity"
            ):
                raise ValueError("Keine nutzbare Antwort")
            data = bytearray()
            for piece in response.iter_bytes():
                if len(data) + len(piece) > LIMIT:
                    raise ValueError("Antwortgrenze überschritten")
                data.extend(piece)
        body = json.loads(data)
        if not isinstance(body, dict):
            raise TypeError("Ungültige Antwort")
        return body

    def _sap(self, link: Link):
        if not link.external_id:
            raise ValueError("Zuordnung fehlt")
        item = Export.model_validate_json(
            document(self.root / (str(link.execution_id) + ".bal.json"))
        )
        p = self.profile
        if (item.OBJECT, item.SUBOBJECT, item.EXTNUMBER) != (
            p.log_object,
            p.log_subobject,
            link.external_id,
        ):
            raise ValueError("Abweichendes Protokoll")
        return [f"SAP · {m.MSGTY} {m.MSGID} {m.MSGNO}" for m in item.messages]

    def _cpi(self, link: Link):
        if not link.message_guid:
            raise ValueError("Nachrichtenkennung fehlt")
        body = self._get(
            "cpi",
            f"/api/v1/MessageProcessingLogs('{link.message_guid}')?$select=MessageGuid,Status",
        )
        item = body["d"]
        if (
            not isinstance(item, dict)
            or item.get("MessageGuid") != link.message_guid
            or item.get("Status")
            not in (
                "COMPLETED",
                "PROCESSING",
                "RETRY",
                "FAILED",
                "ESCALATED",
                "CANCELLED",
                "DISCARDED",
                "ABANDONED",
            )
        ):
            raise ValueError("Keine eindeutige Nachricht")
        return ["CPI · Verarbeitungsstatus " + item["Status"]]

    def _salesforce(self, link: Link):
        p = self.profile
        body = self._get(
            "salesforce",
            f"/services/data/{p.salesforce_version}/sobjects/{p.object_name}/describe/",
        )
        if body.get("name") != p.object_name or not isinstance(
            body.get("fields"), list
        ):
            raise ValueError("Abweichendes Objekt")
        match = [
            field
            for field in body["fields"]
            if isinstance(field, dict) and field.get("name") == p.field_name
        ]
        if len(match) != 1 or not isinstance(match[0].get("nillable"), bool):
            raise ValueError("Feld nicht eindeutig")
        nullable = "ja" if match[0]["nillable"] else "nein"
        return [
            f"Salesforce · {p.object_name}.{p.field_name} · Nullwert zulässig {nullable}"
        ]

    def add(self, evidence: dict, execution: UUID):
        sources = []
        if "SAP" in evidence["apps"]:
            sources.append(("SAP-Anwendungsprotokoll", self._sap))
        if "CPI" in evidence["apps"] or {"SAP", "Salesforce"}.issubset(
            evidence["apps"]
        ):
            sources.append(("CPI-Verarbeitungsprotokoll", self._cpi))
        if "Salesforce" in evidence["apps"]:
            sources.append(("Salesforce-Metadaten", self._salesforce))
        try:
            link = Link.model_validate_json(
                document(self.root / (str(execution) + ".json"))
            )
            if link.execution_id != execution:
                raise ValueError("Abweichende Ausführung")
        except (OSError, ValueError):
            evidence["missing"].extend(name for name, _ in sources)
            return
        for name, read in sources:
            try:
                facts = read(link)
            except (
                OSError,
                ValueError,
                KeyError,
                TypeError,
                httpx.HTTPError,
                RecursionError,
            ):
                evidence["missing"].append(name)
                continue
            evidence["sources"].append(name)
            evidence["facts"].extend(facts)
