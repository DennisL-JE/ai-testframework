"""Nur registrierte Referenzen, keine benutzergesteuerten Dateipfade."""

import logging
import re
from pathlib import Path
from typing import Protocol

from robot.api.types import Secret


class Vault(Protocol):
    def resolve(self, key: str) -> Secret: ...


class LocalVault:
    def __init__(self, root=Path("/run/secrets")):
        self.root = root
        self.values: set[str] = set()

    def resolve(self, key: str) -> Secret:
        if key not in {
            "db",
            "admin",
            "sap",
            "team",
            "model_key",
            "source_reader",
            "recorder_key",
            "vector_key",
            "jira_reader",
            "jira_writer",
        }:
            raise KeyError("Unbekannte Referenz")
        value = (self.root / key).read_text().strip()
        if not value:
            raise ValueError("Leere Referenz")
        self.values.add(value)
        return Secret(value)

    def clean(self, text: str) -> str:
        for value in sorted(self.values, key=len, reverse=True):
            text = text.replace(value, "[geschützt]")
        return re.sub(
            r"(?i)(password|passwort|authorization|token|api[_-]?key)\s*[:=].*",
            r"\1=[geschützt]",
            text,
        )

    def export(self, value):
        if isinstance(value, dict):
            return {
                self.clean(str(k)): (
                    "[geschützt]"
                    if re.search(
                        "password|passwort|authorization|secret|token|api.?key",
                        str(k),
                        re.IGNORECASE,
                    )
                    else self.export(v)
                )
                for k, v in value.items()
            }
        if isinstance(value, (tuple, list)):
            return [self.export(item) for item in value]
        if isinstance(value, (bytes, Secret)):
            return "[geschützt]"
        return self.clean(value) if isinstance(value, str) else value


class SafeLog(logging.Filter):
    def filter(self, record):
        record.msg = vault.clean(record.getMessage())
        record.args = ()
        record.exc_info = None
        record.exc_text = None
        return True


vault = LocalVault()
