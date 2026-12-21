"""Gezielte Änderungen an nativen RF-Argumenten unter Erhalt des Originaltexts."""

import json
import re
from pathlib import Path

from robot.api.parsing import Token, get_model

from .source import read_source

FIELDS = {
    "Bestand prüfen": ("REST.Buchungskreis", "1000", r"[0-9]{4}"),
    "Kundenreferenz prüfen": ("REST.Kunde", "K-8123", r"K-[0-9]{4}"),
}


def bindings(path: Path):
    meta, _ = read_source(path)
    cases = [
        node
        for section in get_model(path).sections
        if type(section).__name__ == "TestCaseSection"
        for node in section.body
        if type(node).__name__ == "TestCase"
    ]
    for test, case in zip(meta.tests, cases, strict=True):
        calls = [part for part in case.body if type(part).__name__ == "KeywordCall"]
        for step, call in zip(test.steps, calls, strict=True):
            if step.keyword not in FIELDS:
                continue
            label, default, pattern = FIELDS[step.keyword]
            args = call.get_tokens(Token.ARGUMENT)
            if (
                len(args) not in (1, 2)
                or args[-1].lineno != call.lineno
                or call.assign
                or "|" in call.get_token(Token.SEPARATOR).value
            ):
                raise ValueError("Mehrdeutige Argumente")
            value = args[1].value if len(args) == 2 else default
            if not re.fullmatch(pattern, value):
                raise ValueError("Sollwert außerhalb des Datenformats")
            yield test.testId, step.id, args, value, label, pattern


def change(path, test_id, step_id, value):
    for test, step, args, old, _, pattern in bindings(path):
        if (test_id, step_id) != (test, step):
            continue
        if not re.fullmatch(pattern, value) or old == value:
            raise ValueError("Ungültiger oder unveränderter Sollwert")
        lines = path.read_bytes().decode().splitlines(keepends=True)
        last = args[-1]
        index = last.lineno - 1
        line = lines[index]
        end = last.end_col_offset
        prefix = line[: last.col_offset] if len(args) == 2 else line[:end] + "    "
        lines[index] = prefix + value + line[end:]
        path.write_bytes("".join(lines).encode())
        return
    raise ValueError("Kein bearbeitbarer Schritt")


def synchronize(path):
    sidecar = path.with_suffix(".json")
    data = json.loads(sidecar.read_text())
    previous = json.dumps(data)
    fields = {
        (test, step): f"{label} gleich {value}"
        for test, step, _, value, label, _ in bindings(path)
    }
    for case in data["tests"]:
        for step in case["steps"]:
            key = case["testId"], step["id"]
            if key in fields:
                step["expect"] = fields[key]
    if json.dumps(data) != previous:
        sidecar.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")
