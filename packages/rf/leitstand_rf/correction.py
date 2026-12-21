"""Nur geprüfte Änderungen am Wartezustand oder an der Diagnose des lokalen Beispiels."""

from pathlib import Path

BASE = Path("/src/examples/managed")
PATCHES = {
    "Feld": (
        "    Click    id=open",
        "    Wait For Elements State    id=open    visible    2s    Einstieg in die Auftragsanzeige fehlt\n    Click    id=open",
    ),
    "Auskunft": (
        "    Should Be Equal    ${response.json()}[number]    ${ACTUAL}",
        "    Should Be Equal    ${response.json()}[number]    ${ACTUAL}    CPI liefert einen anderen Auftrag als die Auftragsanzeige",
    ),
}


def corrected(key):
    original = (BASE / "demo.robot").read_text()
    before, after = PATCHES[key]
    if original.count(before) != 1:
        raise ValueError
    return original.replace(before, after)


def verified(folder):
    if {p.name for p in folder.iterdir()} != {"demo.robot", "handoff.py"}:
        return False
    if (folder / "handoff.py").read_bytes() != (BASE / "handoff.py").read_bytes():
        return False
    return (folder / "demo.robot").read_text() in [corrected(k) for k in PATCHES]
