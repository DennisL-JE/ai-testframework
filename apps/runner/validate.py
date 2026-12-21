"""Gemeinsames Prüfprofil für unvertrauenswürdige RF-Entwürfe."""

import json
import os
import re
import subprocess
import sys
from hashlib import sha256
from pathlib import Path

from leitstand_rf.catalog import inspect_tree
from robot.api.parsing import get_model
from robot.libraries.BuiltIn import BuiltIn

APPROVED = json.loads(Path("/src/deploy/approved.json").read_text())
BUILTINS = {n.replace("_", "").lower() for n in dir(BuiltIn) if not n.startswith("_")}
FILES = {
    "suites": {".robot", ".json"},
    "resources": {".resource"},
    "catalog": {".json"},
}
ALLOWED = {
    "Auftrag lesen",
    "Auftrag bestätigen",
    "Bestand prüfen",
    "Kundenreferenz prüfen",
}


def static(root: Path):
    """Alle Importe vor dem ersten Aufruf eines externen Werkzeugs begrenzen."""
    for directory, extensions in FILES.items():
        folder = root / directory
        if folder.is_symlink() or not folder.is_dir():
            raise ValueError("Quellordner fehlt")
        for path in folder.rglob("*"):
            if path.is_symlink() or not re.fullmatch(
                r"[a-zA-Z0-9_-]+(\.[a-z]+)?", path.name
            ):
                raise ValueError("Pfad nicht erlaubt")
            if path.is_dir():
                continue
            if (
                not path.is_file()
                or path.suffix not in extensions
                or path.stat().st_size > 500000
            ):
                raise ValueError("Erweiterung nicht erlaubt")
            if directory == "resources" or path.name == "libraries.json":
                approved = APPROVED.get(str(path.relative_to(root)))
                if sha256(path.read_bytes()).hexdigest() != approved:
                    raise ValueError("Unbekannte Bibliothek oder Ressource")
    candidates = list((root / "suites").rglob("*.robot"))
    if not candidates:
        raise ValueError("Keine Suite")
    known = True
    for source in candidates:
        text = source.read_text()
        if any(marker in text for marker in ("$", "@{", "%{", "&{", "\\", "robocop:")):
            raise ValueError("Dynamischer Inhalt")
        for section in get_model(source).sections:
            kind = type(section).__name__
            if kind not in {"SettingSection", "TestCaseSection"}:
                raise ValueError("Abschnitt unzulässig")
            for node in section.body:
                name = type(node).__name__
                if name in {"EmptyLine", "Comment"}:
                    continue
                if kind == "SettingSection":
                    if name != "ResourceImport" or not re.fullmatch(
                        r"(?:\.\./)+resources/(?:v2/)?[a-z]+\.resource", node.name
                    ):
                        raise ValueError("Import nicht erlaubt")
                    continue
                if name != "TestCase":
                    raise ValueError("Unerwartete Struktur")
                for part in node.body:
                    if type(part).__name__ in {
                        "Documentation",
                        "Tags",
                        "Comment",
                        "EmptyLine",
                    }:
                        continue
                    if (
                        type(part).__name__ != "KeywordCall"
                        or part.assign
                        or not re.fullmatch(r"[\wÄÖÜäöüß ]+", part.keyword)
                        or len(part.args) not in (1, 2)
                        or (
                            len(part.args) == 2
                            and not re.fullmatch(
                                {
                                    "Bestand prüfen": r"[0-9]{4}",
                                    "Kundenreferenz prüfen": r"K-[0-9]{4}",
                                }.get(part.keyword, r"(?!)"),
                                part.args[1],
                            )
                        )
                        or not re.fullmatch(r"S\d{1,5}", part.args[0])
                    ):
                        raise ValueError("Aufruf nicht zugelassen")
                    if part.keyword not in ALLOWED:
                        if re.sub(r"[ _]", "", part.keyword).lower() in BUILTINS:
                            raise ValueError("Direkter BuiltIn-Aufruf")
                        known = False
    inspect_tree(root)
    return known


def validate(root):
    try:
        if (root / "correction").is_file():
            from leitstand_rf.correction import verified

            if not verified(root / "suites"):
                return "policy"
            known = True
        elif (root / "guided").is_file():
            from leitstand_rf.guided import verify

            folder = root / "suites"
            if {x.name for x in folder.iterdir()} != {
                "guide.json",
                "guided.robot",
                "guided.json",
            }:
                return "policy"
            verify(folder)
            known = True
        else:
            known = static(root)
    except (ValueError, OSError, TypeError, AttributeError, KeyError):
        return "policy"
    lint = subprocess.run(
        [
            "robocop",
            "check",
            "--threshold",
            "E",
            "--no-cache",
            root / "suites",
            *(
                []
                if (root / "guided").is_file() or (root / "correction").is_file()
                else [root / "resources"]
            ),
        ],
        cwd="/tmp",
        timeout=20,
        capture_output=True,
        check=False,
    )
    result = subprocess.run(
        [
            "robot",
            "--dryrun",
            "--outputdir",
            "/tmp",
            "--report",
            "NONE",
            "--log",
            "NONE",
            root / "suites",
        ],
        cwd="/tmp",
        timeout=30,
        capture_output=True,
        check=False,
    )
    if result.returncode:
        return "dryrun"
    if not known:
        return "policy"
    return "lint" if lint.returncode else "passed"


if __name__ == "__main__":
    if (
        os.getuid() == 0
        or Path("/var/run/docker.sock").exists()
        or Path("/run/secrets/db").exists()
        or os.access("/input/suites", os.W_OK)
    ):
        sys.exit(2)
    status = validate(Path("/input"))
    print(status, flush=True)
    sys.exit(0 if status == "passed" else 1)
