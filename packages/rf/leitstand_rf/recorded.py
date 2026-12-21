"""Endliche Grammatik für reproduzierbare Aktionen. Nie Quelltext vom Client übernehmen."""

from typing import Literal, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

Kind = Literal[
    "ref",
    "region",
    "row",
    "qty",
    "open",
    "upload",
    "download",
    "back",
    "login",
    "unknown",
]


class Step(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)
    kind: Kind
    value: str = Field(default="", pattern=r"^[\p{L}0-9 ._-]{0,60}$")

    @model_validator(mode="after")
    def valid(self) -> Self:
        if self.kind == "qty":
            if (
                not self.value.isdigit()
                or not self.value.isascii()
                or len(self.value) > 5
            ):
                raise ValueError("Menge fehlt")
        elif self.kind == "region":
            if self.value not in ("DE", "AT"):
                raise ValueError("Region fehlt")
        elif self.kind == "ref":
            if not self.value or self.value != self.value.strip() or "  " in self.value:
                raise ValueError("Referenz fehlt")
        elif self.value:
            raise ValueError("Wert unzulässig")
        return self


def render(steps: list[Step]):
    actions: list[str] = []
    variables = []
    current = "order"
    for number, step in enumerate(steps, 1):
        key = step.kind
        if (key in ("back", "upload", "download")) != (current == "files"):
            raise ValueError("Tabfolge ungültig")
        var = "${WERT_" + str(number) + "}"
        if step.value:
            variables.append(var + "    " + step.value)
        lines = {
            "ref": ["Fill Text    id=ref    " + var],
            "region": ["Select Options By    id=region    value    " + var],
            "row": ["Click    id=row", "Get Text    id=row    ==    Gewählt"],
            "qty": ["Fill Text    id=items >>> id=qty    " + var],
            "open": [
                "Click    id=open",
                "${vorher} =    Switch Page    NEW",
                "Get Text    id=account    ==    Belege · QS-A",
            ],
            "back": ["Switch Page    ${vorher}"],
            "upload": ["Upload File By Selector    id=upload    ${CURDIR}/Beleg.txt"],
            "download": [
                "${promise} =    Promise To Wait For Download",
                "Click    id=download",
                "Wait For    ${promise}",
            ],
            "login": ["Click    id=login", "Testanmeldung bestätigen"],
            "unknown": ["Fail    Nicht reproduzierbare Aktion klären"],
        }[key]
        if key == "open":
            current = "files"
        if key == "back":
            current = "order"
        actions.extend("    " + line for line in lines)
    return "\n".join(
        [
            "*** Settings ***",
            "Library    Browser    timeout=5s    run_on_failure=NONE",
            "Suite Teardown    Close Browser",
            "",
            "*** Variables ***",
            *variables,
            "",
            "*** Test Cases ***",
            "Aufzeichnung wiedergeben",
            "    [Tags]    app:SAP    id:recording",
            "    New Browser    chromium    headless=True    executablePath=/usr/local/bin/aitf-chromium",
            "    New Context    acceptDownloads=True",
            "    New Page    http://recorder:8000/site/login",
            "    Testanmeldung bestätigen",
            *actions,
            "",
            "*** Keywords ***",
            "Testanmeldung bestätigen",
            "    Click    id=confirm",
            "    Get Text    id=account    ==    Auftrag · QS-A",
            "",
        ]
    )
