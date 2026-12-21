"""Eingabedaten und RF-Abhängigkeiten eines konkreten Git-Stands."""

import json
import math
import re
from collections import defaultdict
from hashlib import sha256
from pathlib import Path
from typing import Any

import httpx
from leitstand_rf.catalog import inspect_tree
from psycopg.types.json import Jsonb
from robot.api import TestSuite
from robot.running import ResourceFile

from apps.api.catalog import checkout
from apps.api.security import vault

from .gateway import Refused

RULES = json.loads(Path("deploy/search_rules.json").read_text())
LEVELS = ("Sicher betroffen", "Wahrscheinlich betroffen", "Möglicherweise betroffen")
MODEL = "paraphrase-multilingual-MiniLM-L12-v2 · e8f8c211"


def encode(texts):
    result = []
    for n in range(0, len(texts), 16):
        try:
            rows = (
                httpx.post(
                    "http://embedding:8000/encode",
                    json={"texts": [vault.clean(t)[:2048] for t in texts[n : n + 16]]},
                    headers={
                        "Authorization": "Bearer " + vault.resolve("vector_key").value
                    },
                    timeout=20,
                    trust_env=False,
                )
                .raise_for_status()
                .json()
            )
            if not all(
                len(row) == 384 and all(math.isfinite(v) for v in row) for row in rows
            ):
                raise ValueError("Vektoren ungültig")
            result.extend(rows)
        except (ValueError, httpx.HTTPError, TypeError):
            raise Refused("Lokale Vektorsuche nicht verfügbar") from None
    if len(result) != len(texts):
        raise Refused("Unvollständige Vektoren")
    return result


def graph(root):
    data = inspect_tree(root)
    rows: list[dict[str, Any]] = []
    buckets: dict[tuple, list] = defaultdict(list)
    for suite in data["suites"]:
        path = root / suite["path"]
        imports = TestSuite.from_file_system(path).resource.imports
        direct = {
            str((path.parent / i.name).resolve().relative_to(root.resolve()))
            for i in imports
            if i.type == "RESOURCE"
        }
        definitions = {}
        for filename in suite["resources"]:
            for kw in ResourceFile.from_file_system(root / filename).keywords:
                definitions[kw.name] = (filename, kw)
        for test in suite["tests"]:
            facts: dict[str, Any] = {
                "test": test["id"],
                "name": test["name"],
                "suite": suite["id"],
                "goal": test["goal"],
                "steps": test["steps"],
                "keywords": [],
                "inputs": [],
                "rules": [],
                "hints": [],
            }
            todo = [(step["keyword"], 0) for step in test["steps"]]
            seen = set()
            keys = set()
            while todo:
                word, level = todo.pop(0)
                if word in seen or word not in definitions:
                    continue
                seen.add(word)
                file, kw = definitions[word]
                facts["keywords"].append(
                    {
                        "name": word,
                        "file": file,
                        "depth": level,
                        "nested": file not in direct,
                    }
                )
                for call in kw.body:
                    name = getattr(call, "name", None)
                    if name in definitions:
                        todo.append((name, level + 1))
                    for val in getattr(call, "args", ()):
                        keys.update(re.findall(r"\$\{([A-Z][A-Z0-9_]*)\}", str(val)))
            facts["inputs"] = sorted(keys)
            for rule, entry in RULES.items():
                for weight, kind in enumerate(("direct", "indirect", "uncertain")):
                    if link := sorted(seen.intersection(entry[kind])):
                        facts["inputs"] = sorted(
                            set(facts["inputs"]) | {entry["parameter"]}
                        )
                        facts["rules"].append(
                            {
                                "id": rule,
                                "level": weight,
                                "via": link[0],
                                "label": entry["label"],
                                "source": entry["source"],
                            }
                        )
                        break
            sig = tuple((s["keyword"], s["expect"]) for s in test["steps"])
            buckets[sig].append(facts)
            if any(tag in ("deprecated", "veraltet") for tag in test["tags"]):
                facts["hints"].append("Als veraltet gekennzeichnet")
            if not test["owner"]:
                facts["hints"].append("Verantwortung fehlt")
            rows.append(facts)
    for group in buckets.values():
        if len(group) > 1:
            for item in group:
                item["hints"].append(
                    "Gleiche Schritte und Sollwerte wie "
                    + ", ".join(x["test"] for x in group if x != item)
                )
    return rows


def index(db, revision):
    db.execute("select pg_advisory_xact_lock(15338)")
    context = sha256((MODEL + json.dumps(RULES, sort_keys=True)).encode()).hexdigest()
    if db.execute(
        "select 1 from search_index where revision=%s and facts->>'context'=%s",
        (revision, context),
    ).fetchone():
        return
    db.execute("delete from search_index")
    with checkout(revision) as root:
        records = graph(root)
    for item in records:
        item["context"] = context
    descriptions = [
        " ".join(
            [
                r["name"],
                r["goal"],
                *r["inputs"],
                *[k["name"] for k in r["keywords"]],
                *[s["expect"] for s in r["steps"]],
                *[q["label"] for q in r["rules"]],
            ]
        )
        for r in records
    ]
    for row, text, vector in zip(
        records, descriptions, encode(descriptions), strict=True
    ):
        db.execute(
            "insert into search_index(revision,suite,test_id,description,vector,facts) values(%s,%s,%s,%s,%s,%s)",
            (revision, row["suite"], row["test"], text, vector, Jsonb(row)),
        )


def find(db, revision, text):
    index(db, revision)
    query = encode([text])[0]
    rows = db.execute(
        """select facts,vector,ts_rank(terms,plainto_tsquery('german',%s)) rank
        from search_index where revision=%s order by test_id""",
        (text, revision),
    )
    out = []
    for row in rows:
        score = sum(x * y for x, y in zip(row["vector"], query, strict=True))
        facts = row["facts"]
        explicit = any(r["id"].casefold() in text.casefold() for r in facts["rules"])
        if explicit or score >= 0.24 or row["rank"] > 0:
            out.append(
                facts
                | {
                    "similarity": round(score, 4),
                    "rank": round(score + min(row["rank"], 0.3) + int(explicit), 4),
                }
            )
    return sorted(out, key=lambda row: -row["rank"])[:30]


def effects(db, revision, target):
    index(db, revision)
    results = []
    for record in db.execute(
        "select facts from search_index where revision=%s order by test_id", (revision,)
    ):
        facts = record["facts"]
        matches = []
        for rule in facts["rules"]:
            if rule["id"] == target:
                weight = rule["level"]
                reason = (
                    "Direkte Feldprüfung",
                    "Indirekter Bezug über Auftragsauskunft",
                    "Abhängigkeit vom verfügbaren Testbestand unbestätigt",
                )[weight]
                matches.append(
                    (weight, reason + " · " + rule["via"] + " · " + rule["source"])
                )
        for keyword in facts["keywords"]:
            if target in (keyword["file"], keyword["name"]):
                indirect = keyword["depth"] > 0 or (
                    target == keyword["file"] and keyword["nested"]
                )
                matches.append(
                    (
                        int(indirect),
                        (
                            "Über importierte Ressource"
                            if indirect
                            else "Direkter Aufruf"
                        )
                        + " · "
                        + keyword["name"]
                        + " · "
                        + keyword["file"],
                    )
                )
        if matches:
            level, reason = min(matches)
            results.append(
                facts
                | {
                    "level": LEVELS[level],
                    "reason": reason,
                    "recommendation": (
                        "Vollständig wiederholen",
                        "Mit verknüpften Daten prüfen",
                        "Erst den Bezug fachlich klären",
                    )[level],
                }
            )
    return results
