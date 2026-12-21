"""Aus einem Prüfprotokoll ausschließlich pytest-Namen, Ergebnis und Dauer übernehmen."""

import argparse
import json
import re
from pathlib import Path


def extract(log: str):
    records = []
    for line in log.splitlines():
        start = line.find('{"test": "tests/test_T')
        if start < 0:
            continue
        item = json.loads(line[start:])
        if (
            not re.fullmatch(
                r"tests/test_T[0-9]{2}\.py::test_[a-zA-Z_0-9]+(?:\[(?:A-4711|B-8123|omit|missing|True|False)\])?",
                item["test"],
            )
            or item["result"] not in {"passed", "failed", "skipped"}
            or not isinstance(item["seconds"], (int, float))
        ):
            raise ValueError("Unbekanntes Format im Testprotokoll")
        records.append({field: item[field] for field in ("test", "result", "seconds")})
    if not records:
        raise ValueError("Keine Testereignisse im Protokoll")
    return records


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("log", type=Path)
    parser.add_argument("snapshot")
    args = parser.parse_args()
    if not re.fullmatch(r"[a-f0-9]{7,40}", args.snapshot):
        parser.error("Commit-ID erwartet")
    records = extract(args.log.read_text())
    print(
        json.dumps(
            {"snapshot": args.snapshot, "tests": records}, indent=2, allow_nan=False
        )
    )


if __name__ == "__main__":
    main()
