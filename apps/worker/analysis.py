"""Eigenständiger Leser für lokale Ursachen. Keine administrativen Modellschnittstellen."""

import json
import re
import subprocess
import time
from pathlib import Path

import httpx
from psycopg.types.json import Jsonb

from apps.ai.diagnosis import UNKNOWN, Proposal, classify
from apps.ai.gateway import Refused, perform
from apps.ai.guard import SafePicture
from apps.ai.skills import begin, fetch
from apps.api.catalog import REMOTE, git
from apps.api.security import vault
from apps.api.storage import connect
from apps.worker.readers import Readers


def metadata():
    try:
        response = httpx.get(
            "http://sources:8000/lab/salesforce/metadata/Customer",
            headers={"Authorization": "Bearer " + vault.resolve("source_reader").value},
            timeout=3,
            trust_env=False,
        )
        data = response.raise_for_status().json()
        if (
            data["object"] != "Customer"
            or data["version"] != "demo-1"
            or not isinstance(data["required"], bool)
        ):
            raise ValueError
        return (
            "Salesforce · "
            + data["version"]
            + " · "
            + data["field"]
            + (" ist Pflicht" if data["required"] else " ist optional")
        )
    except (httpx.HTTPError, OSError, ValueError, KeyError, TypeError):
        return None


def collect(db, row, readers: Readers | None = None):
    key = row["execution_id"]
    evidence = {
        "suite": row["suite_id"],
        "apps": row["apps"],
        "facts": [row["origin"], row["state"]],
        "sources": [],
        "missing": [],
        "links": [{"name": "Lauf", "url": "/#" + str(key)}],
    }
    facts = evidence["facts"]
    sources = evidence["sources"]
    missing = evidence["missing"]
    if row["reason"]:
        facts.append(row["reason"])
    if row["error_class"]:
        facts.append(row["error_class"])
    sources.append("Runner-Ereignisse")
    for event in db.execute(
        "select kind,detail from event where execution_id=%s and kind in ('technical','state','step') order by sequence limit 40",
        (key,),
    ):
        facts.append(event["kind"] + " · " + event["detail"][:140])
    if row["reason"] == "Anmeldefrist abgelaufen":
        return evidence
    if not row["tests"]:
        missing.append("Vollständiges RF-Ergebnis fehlt")
    else:
        sources.append("Native Robot-Ergebnisse")
        for test in row["tests"]:
            if test.get("exit"):
                continue
            if row["origin"].startswith("Test · ") and row["origin"].split(" · ")[
                -1
            ] != test.get("native_id"):
                continue
            facts.append(test["name"] + " · " + test["status"])
            for step in test["steps"]:
                facts.append(
                    f"{step['name']} · {step['status']} · Soll {step.get('expected') or 'offen'} · Ist {step.get('observed') or 'nicht erfasst'}"
                )
    if row["technical_only"]:
        return evidence
    revision = row["settings_revision"] or row["commit"]
    if revision and re.fullmatch("[a-f0-9]{40}", revision):
        try:
            source = git(REMOTE, "show", revision + ":settings.json")
            conf = json.loads(source)
            facts.append(
                "Git · Buchungskreis "
                + str(row["company"] or "nicht angegeben")
                + " · "
                + str(len(conf.get("rows", [])))
                + " Konfigurationseinträge"
            )
            sources.append("Git · " + revision)
        except (
            ValueError,
            OSError,
            RuntimeError,
            subprocess.CalledProcessError,
            AttributeError,
        ):
            missing.append("Git-Konfiguration")
    else:
        missing.append("Git-Konfiguration")
    folder = Path("/jobs") / str(key)
    if row["raw_ok"]:
        if (folder / "output.xml").is_file():
            evidence["links"].append(
                {
                    "name": "Robot-Bericht",
                    "url": f"/api/v1/runs/{key}/files/report.html",
                }
            )
        image = folder / "detail.png"
        if (
            not row["manual"]
            and image.is_file()
            and not image.is_symlink()
            and image.stat().st_size < 400000
            and image.read_bytes().startswith(b"\x89PNG")
        ):
            sources.append("Bild des Auftragsfelds")
            evidence["links"].append(
                {"name": "Auftragsfeld", "url": f"/api/v1/analysis/field/{key}"}
            )
        if readers is not None:
            readers.add(evidence, key)
            return vault.export(evidence)
        log = folder / "business.jsonl"
        try:
            if log.is_symlink() or log.stat().st_size > 32000:
                raise ValueError
            for line in log.read_text().splitlines():
                record = json.loads(line)
                area = record.get("source")
                if area not in {"SAP", "CPI", "Salesforce"}:
                    continue
                sources.append(area + " · Simulatorprotokoll")
                if area == "SAP":
                    facts.append(
                        f"SAP · Auftragsnummer {record['number'] or 'fehlt oder leer'} · Meldung {record['alert']}"
                    )
                if area == "CPI":
                    facts.append(
                        f"CPI · GET {record['path']} · HTTP {record['status']} · Antwortnummer {record['number']}"
                    )
                if area == "Salesforce":
                    facts.append("Salesforce · Kundenreferenz " + record["key"])
        except (ValueError, OSError, KeyError, TypeError, AttributeError):
            missing.append("Kein verwertbares Anwendungsprotokoll")
    if readers is not None:
        missing.append("Frist für die Ursachendaten abgelaufen")
        return vault.export(evidence)
    if "Salesforce" in row["apps"]:
        sf = metadata()
        if sf:
            sources.append("Salesforce-Metadaten")
            facts.append(sf)
        else:
            missing.append("Salesforce-Metadaten")
    for name in ["SAP", "CPI"]:
        if name + " · Simulatorprotokoll" not in sources:
            missing.append(name + "-Protokoll der betroffenen Anfrage")
    return vault.export(evidence)


def diagnose(db, row, readers: Readers | None = None):
    ev = collect(db, row, readers)
    ev.update(
        contrary=[],
        uncertainty="gering",
        recommendation="Prüfschritte und Sollwerte anhand des Berichts vergleichen.",
        proposal=None,
    )
    if row["technical_only"]:
        label = {
            "Anmeldefrist abgelaufen": "Authentifizierung",
            "Laufdauergrenze": "Zeitgrenze erreicht",
        }.get(
            row["reason"],
            "Infrastrukturfehler"
            if row["error_class"] == "Runner-Verbindung verloren"
            else "Technischer Fehler",
        )
        if row["error_class"] == "Zeitgrenze erreicht":
            label = row["error_class"]
        ev.update(
            interpretation=row["reason"] or label,
            recommendation="Technischen Auslöser prüfen und einen neuen Lauf bewusst starten.",
        )
        return label, "Plattform", ev, None, None
    category, matches = classify(row["entries"], ev)
    ev["rules"] = matches
    if category:
        ev.update(
            interpretation="Eindeutiger Treffer bei „" + matches[0]["contains"] + "“"
        )
        return category, "Regel", ev, None, None
    skill = revision = None
    try:
        task = begin(row["actor"], "Analyse")
        skill, revision = task.revision, task.job.revision
        docs = []
        for source in task.definition.sources:
            try:
                doc = fetch(task, "lesen", source)
                docs.append(doc)
                ev["sources"].append(source + " · " + doc["revision"])
            except Refused:
                ev["missing"].append("Freigabe für " + source)
        picture = None
        if task.definition.images and "Bild des Auftragsfelds" in ev["sources"]:
            crop = Path("/jobs") / str(row["execution_id"]) / "detail.png"
            if (
                not crop.is_symlink()
                and crop.is_file()
                and crop.stat().st_size < 400000
            ):
                picture = SafePicture(crop.read_bytes(), "image/png")
        response = perform(
            task.job,
            {
                "Auftrag": "Fehleranalyse",
                "Regeln": task.definition.purpose,
                "Fakten": ev["facts"],
                "Konflikte": matches,
                "Lücken": ev["missing"],
                "Quellen": docs,
                "Antwortformat": Proposal.model_json_schema(),
            },
            picture,
        )
        proposal = Proposal.model_validate_json(response)
        ev.update(
            interpretation=proposal.interpretation,
            uncertainty=proposal.uncertainty,
            contrary=proposal.contrary,
            recommendation=proposal.recommendation,
            proposal=proposal.rule.model_dump() if proposal.rule else None,
        )
        return proposal.category, "Modell", ev, skill, revision
    except (Refused, ValueError, TypeError):
        ev["missing"].append("Belastbare Zuordnung durch Modell oder Regel")
        ev.update(
            interpretation="Keine eindeutige Bewertung verfügbar", uncertainty="hoch"
        )
        return UNKNOWN, "Offen", ev, skill, revision


def process(db, readers: Readers | None = None):
    row = db.execute("""select f.*,a.entries,e.state,e.reason,e.manual,e.error_class,e.suite_id,e.actor,e.apps,
        coalesce(d.revision,e.plan->>'commit') as commit,e.plan#>>'{inputs,revision}' settings_revision,e.plan#>>'{inputs,mapping,company}' company,o.tests,
        (e.state='Abgebrochen' or e.error_class='Zeitgrenze erreicht') technical_only,
        (not x.raw_removed and x.raw_at>now()) raw_ok
        from finding f join execution e using(execution_id) join analysis_rules a on a.revision=f.revision
        join expiry x using(execution_id) left join outcome o using(execution_id) left join decision d on d.seq=e.decision_id
        where f.finished is null and f.report_until>now() and x.detail_at>now() and x.overview_at>now() and x.cause_at>now()
        order by f.created limit 1 for update of f skip locked""").fetchone()
    if not row:
        return False
    try:
        with db.transaction():
            label, method, details, skill, revision = diagnose(db, row, readers)
    except (
        ValueError,
        KeyError,
        TypeError,
        AttributeError,
        IndexError,
        Refused,
        OSError,
        subprocess.CalledProcessError,
    ):
        label, method, details, skill, revision = (
            UNKNOWN,
            "Technischer Analysefehler",
            {
                "facts": [],
                "sources": [],
                "missing": ["Prüfbare Quelldaten"],
                "interpretation": "Belege konnten nicht ausgewertet werden",
                "recommendation": "Quellen und Analysezugang prüfen",
                "uncertainty": "hoch",
                "contrary": [],
                "links": [],
            },
            None,
            None,
        )
    db.execute(
        """update finding set category=%s,decision=%s,details=%s,skill_revision=%s,model_revision=%s,finished=clock_timestamp() where cause_id=%s""",
        (label, method, Jsonb(details), skill, revision, row["cause_id"]),
    )
    return True


def main():
    while True:
        with connect() as db:
            done = process(db)
        if not done:
            time.sleep(0.45)


if __name__ == "__main__":
    main()
