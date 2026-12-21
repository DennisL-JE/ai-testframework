"""Zugangsgrenze für den späteren internen Metabase-MCP-Client."""

from dataclasses import dataclass
from typing import Protocol

from apps.accounts import TECH


class ReadTransport(Protocol):
    @property
    def principal(self) -> str: ...
    def invoke(self, tool: str, arguments: dict) -> dict: ...


@dataclass(frozen=True)
class ReportSkill:
    transport: ReadTransport

    def query(self, tool: str, arguments: dict) -> dict:
        if self.transport.principal != TECH or tool not in {
            "get_card",
            "get_dashboard",
        }:
            raise PermissionError("Nur freigegebene Berichtswerkzeuge des Lesekontos")
        if (
            set(arguments) != {"id"}
            or type(arguments["id"]) is not int
            or arguments["id"] < 1
        ):
            raise ValueError("Ungültige Berichtskennung")
        return self.transport.invoke(tool, arguments)
