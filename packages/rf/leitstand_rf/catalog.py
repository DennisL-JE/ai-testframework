"""Statische Git-Ansicht, ohne Import von Python-Bibliotheken aus dem Checkout."""

import json
from hashlib import sha256
from pathlib import Path

from robot.api import TestSuite
from robot.running import ResourceFile

from .source import read_source


def inspect_tree(root: Path):
    root = root.resolve()
    lock = json.loads((root / "catalog/libraries.json").read_text())
    seen = set()
    suites: list[dict] = []
    for path in sorted((root / "suites").rglob("*.robot")):
        meta, _ = read_source(path)
        suite = TestSuite.from_file_system(path)
        resources: dict[str, str] = {}
        libraries: dict[str, str] = {}

        def walk(source, imports, stack, resources=resources, libraries=libraries):
            for dep in imports:
                if dep.type == "LIBRARY":
                    if dep.name not in lock:
                        raise ValueError("Bibliothek nicht fixiert")
                    libraries[dep.name] = lock[dep.name]
                    continue
                if dep.type != "RESOURCE":
                    raise ValueError("Unbekannter Import")
                target = (source.parent / dep.name).resolve()
                if (
                    not target.is_relative_to(root / "resources")
                    or target.suffix != ".resource"
                    or target in stack
                ):
                    raise ValueError("Unsichere oder zyklische Ressource")
                name = str(target.relative_to(root))
                if name not in resources:
                    resources[name] = sha256(target.read_bytes()).hexdigest()
                    walk(
                        target,
                        ResourceFile.from_file_system(target).imports,
                        stack | {target},
                    )

        walk(path, suite.resource.imports, set())
        tests = []
        for model, test in zip(meta.tests, suite.tests, strict=True):
            if model.testId in seen:
                raise ValueError("Doppelte Test-ID")
            seen.add(model.testId)
            owners = [t[6:] for t in test.tags if t.startswith("owner:")]
            if len(owners) > 1:
                raise ValueError("Mehrere Verantwortliche")
            tests.append(
                {
                    "id": model.testId,
                    "name": test.name,
                    "goal": test.doc,
                    "owner": owners[0] if owners else None,
                    "tags": list(test.tags),
                    "steps": model.model_dump(mode="json", exclude_none=True)["steps"],
                }
            )
        if any(s["id"] == meta.suiteId for s in suites):
            raise ValueError("Doppelte Suite-ID")
        suites.append(
            {
                "id": meta.suiteId,
                "path": str(path.relative_to(root)),
                "libraries": libraries,
                "resources": resources,
                "tests": tests,
            }
        )
    return {
        "suites": suites,
        "lock": lock,
        "settings": json.loads((root / "catalog/settings.json").read_text()),
    }
