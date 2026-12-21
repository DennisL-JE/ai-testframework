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
            "run_saved_question",
            "get_content",
            "search",
        }:
            raise PermissionError("Nur freigegebene Berichtswerkzeuge des Lesekontos")
        if tool == "search":
            if (
                set(arguments) != {"term"}
                or not isinstance(arguments["term"], str)
                or len(arguments["term"]) > 80
            ):
                raise ValueError("Ungültige Suche")
            return self.transport.invoke(tool, arguments)
        if (
            set(arguments)
            - ({"id", "state"} if tool == "run_saved_question" else {"id"})
            or "id" not in arguments
            or type(arguments["id"]) is not int
            or arguments["id"] < 1
        ):
            raise ValueError("Ungültige Berichtskennung")
        return self.transport.invoke(tool, arguments)
