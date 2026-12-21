"""Manuelle Leseprobe im getrennten QS-Netz. Keine Datenänderung oder Modellanfrage."""

import argparse
from pathlib import Path
from uuid import UUID

from robot.api.types import Secret

from apps.worker.readers import Profile, Readers, document


class MountedKeys:
    def resolve(self, key: str) -> Secret:
        if key not in ("qs_cpi", "qs_salesforce"):
            raise KeyError("Unbekannte Lesereferenz")
        return Secret(document(Path("/run/secrets") / key).decode("ascii").strip())


def probe(readers: Readers, execution: UUID) -> int:
    evidence: dict = {
        "apps": ["SAP", "CPI", "Salesforce"],
        "facts": [],
        "sources": [],
        "missing": [],
    }
    readers.add(evidence, execution)
    for name in evidence["sources"]:
        print(name, "lesbar")
    for name in evidence["missing"]:
        print(name, "nicht bestätigt")
    return 1 if evidence["missing"] else 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("execution", type=UUID)
    args = parser.parse_args()
    try:
        root = Path("/run/qs")
        profile = Profile.model_validate_json(document(root / "profile.json"))
    except (OSError, ValueError):
        parser.error("Freigegebenes Leseprofil fehlt oder ist ungültig")
    return probe(Readers(profile, root, MountedKeys()), args.execution)


if __name__ == "__main__":
    raise SystemExit(main())
