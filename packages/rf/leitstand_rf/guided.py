"""Exakt reproduzierbare RF-Dateien aus geprüften lokalen Bausteinen."""

import json
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from .source import read_source

BASE = Path("/src/examples/managed")


class Guide(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)
    description: str = Field(pattern=r"^[\p{L}0-9][\p{L}0-9 /.,!?_-]{2,180}$")
    expected: str = Field(pattern=r"^[0-9]{1,8}$")
    field: Literal["id=number"]
    response: Literal["number"]
    operation: Literal["lesen", "anlegen", "löschen"]
    rest: bool = True

    def files(self):
        if "  " in self.description:
            raise ValueError("Doppeltes Leerzeichen")
        demo = (BASE / "demo.robot").read_text()
        booking = (BASE / "booking.robot").read_text()
        keywords = demo.split("*** Keywords ***\n", 1)[1].replace(
            "Should Be Equal    ${value}    ${NUMBER}",
            "Should Be Equal    ${value}    ${SOLL}",
        )
        steps = []

        def add(name, expected, **values):
            steps.append(
                {
                    "id": f"S{len(steps) + 1:02}",
                    "keyword": name,
                    "expect": expected,
                    "exclusive": [],
                    **values,
                }
            )

        keywords = keywords.replace("Nummer prüfen", "Auftragsfeld prüfen")
        add("Auftragsfeld prüfen", "UI.Auftragsnummer gleich " + self.expected)
        if self.rest:
            add("Auskunft prüfen", "REST.Nummer gleich S01.Auftragsnummer")
        if self.operation == "anlegen":
            add(
                "Auftrag anlegen",
                "REST.Bestellreferenz gleich REFERENCE",
                operationKeyRef="Bestellreferenz",
                checkRef="AuftragNachReferenz",
            )
            add("Buchung bestätigen", "REST.Wirkung bestätigt")
            body = booking.split("*** Keywords ***\n", 1)[1].replace(
                "    [Timeout]    6 seconds",
                "    [Timeout]    6 seconds\n    Skip If    $FREIGABE != 'ja'    Keine Zustimmung. Folgeschritte ungeprüft.",
            )
            keywords += "\n" + body
        if self.operation == "löschen":
            add("Löschung prüfen", "REST.Löschfreigabe vorhanden")
            keywords += "\nLöschung prüfen\n    [Arguments]    ${step}\n    Skip    Kein berechtigter Löschskill. Löschung gesperrt.\n"
        source = "\n".join(
            [
                "*** Settings ***",
                "Library    Browser    timeout=2s    run_on_failure=NONE",
                "Library    RequestsLibrary",
                "Library    /src/examples/managed/handoff.py",
                "Suite Setup    Sitzung verbinden",
                "Test Timeout    30 seconds",
                "",
                "*** Variables ***",
                "\u0024{SOLL}    " + self.expected,
                "\u0024{FREIGABE}    nein",
                "",
                "*** Test Cases ***",
                "Auftrag geführt prüfen",
                "    [Documentation]    " + self.description,
                "    [Tags]    id:guided-order    app:SAP    app:Salesforce",
                *["    " + s["keyword"] + "    " + s["id"] for s in steps],
                "",
                "*** Keywords ***",
                keywords,
            ]
        )
        return {
            "guided.robot": source,
            "guided.json": json.dumps(
                {
                    "suiteId": "guided",
                    "tests": [{"testId": "guided-order", "steps": steps}],
                },
                ensure_ascii=False,
            ),
            "guide.json": self.model_dump_json(),
        }


def verify(folder):
    data = Guide.model_validate_json((folder / "guide.json").read_bytes())
    for name, value in data.files().items():
        path = folder / name
        if path.is_symlink() or path.read_bytes() != value.encode():
            raise ValueError("Abweichende Probe")
    read_source(folder / "guided.robot")
    return data
