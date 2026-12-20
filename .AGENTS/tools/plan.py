"""Leseprüfung des Testframework-Plans. Keine Abhängigkeiten außer Python 3.10+."""
from pathlib import Path
import csv, json, re, sys

BASE = Path(__file__).resolve().parents[1]
ROOT = BASE.parent

def require(test, message):
    if not test:
        raise ValueError(message)

def load(name):
    return json.loads((BASE / name).read_text(encoding="utf-8"))

def evidence(name):
    path = (ROOT / name).resolve()
    return bool(name) and path.is_relative_to(ROOT) and path.is_file()

def check():
    plan = load("plan.json")
    status = load("05-nachweise/status.json")
    tasks = status["tasks"]
    milestones = status["milestones"]
    require(list(plan) == [f"T{i:02}" for i in range(1,33)], "Teilziele oder Reihenfolge")
    require(set(tasks) == set(plan), "Statusliste unvollständig")
    require(set(milestones) == {f"M{i:02}" for i in range(1,9)}, "Meilensteine")
    spec = (BASE / "01-soll/Anforderungen.md").read_text(encoding="utf-8")
    criteria = re.findall(r"^\| (?:[A-Z]+-\d{3}|↳) \| [^|]+ \| ([A-Z]+-\d{3}-A\d+) \|", spec, re.M)
    require(len(criteria) == len(set(criteria)) == 199, "Register der Fachvorgaben prüfen")
    expected = {c.rsplit("-",1)[0] for c in criteria}
    scenarios = {}
    definitions = set()
    for line in spec.splitlines():
        if not re.match(r"^\| (?:[A-Z]+-\d{3}|↳) \|",line):
            continue
        req, _, case, given, action, result = [cell.strip() for cell in line.strip("|").split("|")]
        if req != "↳":
            require(req not in definitions, f"Doppelte Anforderung {req}")
            definitions.add(req)
            current = req
        require(case.rsplit("-",1)[0] == current, f"Zuordnung {case}")
        scenarios[case] = [given, action, result]
    require(definitions == expected,"Anforderungsregister")
    owners, done, blocked, ready, active = {}, set(), [], [], []
    first, repeat, ancestors = {}, set(), {}
    for i, (key, node) in enumerate(plan.items()):
        deps = node["requires"]
        require(len(deps)==len(set(deps)) and all(d in plan and d < key for d in deps), f"{key} Abhängigkeit fehlerhaft")
        require(node["milestone"] == f"M{i//4+1:02}", f"{key} Meilenstein")
        doc = (BASE / f"03-teilziele/{key}.md").read_text(encoding="utf-8")
        require("**Voraussetzungen** · " + (", ".join(deps) or "Keine") in doc, f"{key} Voraussetzungen")
        ancestors[key] = set(deps).union(*(ancestors[x] for x in deps))
        wanted = set(node["first"])
        require(len(wanted)==len(node["first"]) and wanted <= set(criteria),f"{key} Erstprüfungen")
        for c in wanted:
            require(c not in first, f"{c} doppelte Erstprüfung")
            first[c] = key
        for c in node["repeat"]:
            require(first.get(c) in ancestors[key] and (c,key) not in repeat, f"{key} ungültige Wiederholung {c}")
            repeat.add((c,key))
        if key != "T32":
            require(re.findall(r"^- [*][*]([A-Z]+-\d{3}-A\d+)[*][*]",doc,re.M)==node["repeat"], f"{key} Wiederholungen im Arbeitsblatt")
        listed = re.findall(r"^\| ([A-Z]+-\d{3}-A\d+) \|",doc,re.M)
        require(wanted and set(listed)==wanted and len(listed)==len(wanted), f"{key} Szenarien")
        for case in wanted:
            row = "| " + " | ".join([case, *scenarios[case]]) + " |"
            require(row in doc.splitlines(), f"{key} abweichender Prüftext {case}")
        for r in node["requirements"]:
            require(r not in owners, f"{r} doppelt")
            owners[r] = key
        entry = tasks[key]
        state = entry["status"]
        require(state in {"offen","aktiv","lokal_ok","blockiert"}, f"{key} Status")
        if state in {"aktiv","lokal_ok"}:
            require(set(deps)<=done, f"{key} Vorgänger nicht abgeschlossen")
        if state=="lokal_ok":
            require(evidence(entry["evidence"]), f"{key} Nachweisdatei fehlt")
            done.add(key)
        elif state=="blockiert":
            require(entry["reason"].strip(), f"{key} Grund fehlt")
            blocked.append(key)
        elif state=="aktiv":
            active.append(key)
        elif set(deps)<=done:
            ready.append(key)
    require(set(owners)==expected and len(owners)==124, "Anforderungszuordnung")
    with (BASE / "05-nachweise/Kriterien.csv").open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    require(len(rows)==199 and {r["Kriterium"] for r in rows}==set(criteria), "CSV unvollständig")
    require(set(first)==set(criteria),"Erstprüfungen unvollständig")
    require(set(plan["T32"]["repeat"])==set(criteria)-set(plan["T32"]["first"]), "Gesamtprüfung unvollständig")
    require(first["EXEC-032-A06"]=="T21" and first["EXEC-032-A07"]=="T12","EXEC-032 zu früh")
    for case, target in {"ACCESS-002-A01":"T27","ACCESS-003-A01":"T24","ACCESS-007-A01":"T27","REPORT-012-A01":"T17","REPORT-012-A02":"T17","REPORT-011-A02":"T11","ACCESS-002-A02":"T08","ACCESS-003-A02":"T08","ACCESS-007-A02":"T26"}.items():
        require(first[case]==target, f"{case} Erstprüfung in {target} erforderlich")
    for target, sources in {"T17":{"T12","T15"},"T26":{"T18"},"T27":{"T24","T26"}}.items():
        require(sources <= set(plan[target]["requires"]),f"{target} technische Voraussetzung fehlt")
    require({"T09","T22","T24","T26"} <= ancestors["T27"],"Rollenmatrix unvollständig")
    require(all(("REPORT-011-A02",t) in repeat for t in ("T17","T20","T27")), "Blockierung nicht integriert")
    require("| Blockiert | Eine endgültig" in spec and "Alle sieben Zustandsfälle" in spec,"Zustandsmodell unvollständig")
    for file in [ROOT/"AGENTS.md",*BASE.rglob("*.md")]:
        body=file.read_text(encoding="utf-8")
        require(not re.search(r"Ausführungsversuch|Variante(?:,| und) Versuch|neuem Versuch|Ausführung und Versuch|alle sechs Zuständ",body,re.I),f"Veraltete Regel in {file.name}")
    require("alleiniger Idempotenzschlüssel" in spec and "Übertragungsversuch" in spec,"Importidentität prüfen")
    require("T04" in plan["T06"]["requires"],"T06 braucht T04")
    for group, indexes, targets in [("EXEC-033",range(1,4),["T11","T12"]),("NFR-005",range(4,8),["T19","T20","T27","T29"])]:
        for i in indexes:
            for t in targets:
                require((f"{group}-A{i:02}",t) in repeat,f"{group} Wiederholung fehlt in {t}")
    require(len(repeat)==297,"Anzahl der Wiederholungen prüfen")
    for name in ["Vertraege","Technische_Architektur"]:
        require("Vue 3, TypeScript, Vite" in (BASE / f"02-architektur/{name}.md").read_text(encoding="utf-8"),"Web-Stack prüfen")
    for case, target in {"REPORT-004-A02":"T08","REPORT-005-A02":"T18","REPORT-005-A03":"T25","REPORT-005-A04":"T25","REPORT-005-A05":"T25"}.items():
        require(first[case]==target and (case,"T29") in repeat and (case,"T32") in repeat, f"{case} Metabase-Prüfung fehlt")
    def proof(row):
        k,c=row["Teilziel"],row["Kriterium"]
        if k not in done:
            return
        msg=f"{k} {c} lokaler Nachweis fehlt"
        require(row["Lokal"]=="bestanden" and evidence(row["Testpfad"]) and evidence(row["Beleg"]),msg)
        body=(ROOT / row["Beleg"]).read_text(encoding="utf-8")
        require(any(k in line.split() and c in line.split() for line in body.splitlines()),msg)
    for row in rows:
        k,c=row["Teilziel"],row["Kriterium"]
        require(first[c]==k and row["Anforderung"]==c.rsplit("-",1)[0] and row["Meilenstein"]==plan[k]["milestone"],c)
        require(row["Wiederholt in"].split()==sorted(t for x,t in repeat if x==c),f"{c} Wiederholt in")
        proof(row)
    with (BASE / "05-nachweise/Wiederholungen.csv").open(encoding="utf-8-sig",newline="") as f:
        checks=list(csv.DictReader(f))
    require(len(checks)==len(repeat) and {(r["Kriterium"],r["Teilziel"]) for r in checks}==repeat,"Wiederholungsregister unvollständig")
    for row in checks:
        require(row["Prüfkontext"].strip(),"Prüfkontext fehlt")
        proof(row)
    print(f"{len(repeat)} Pflichtwiederholungen zugeordnet.")
    print(f"Plan konsistent. 32 Teilziele, 8 Meilensteine, 124 Anforderungen, 199 Kriterien. Lokal abgeschlossen: {len(done)}.")
    for m in sorted(milestones):
        require((BASE / f"04-meilensteine/{m}.md").is_file(),m)
        possible = all(k in done for k,v in plan.items() if v["milestone"]<=m)
        entry = milestones[m]
        if entry["demo"]=="bestanden":
            require(possible and evidence(entry["evidence"]), f"{m} Demo ohne Grundlage")
        elif possible:
            print("Vorführung prüfen:",m)
    print("Blockiert:",", ".join(blocked) or "keine")
    print("Verfügbar:",", ".join(active+ready) or "keine")
    if active or ready:
        key=(active+ready)[0]
        print("Weiter mit", key, plan[key]["title"], f"(.AGENTS/03-teilziele/{key}.md)")
    elif len(done)<len(plan):
        print("Blockaden prüfen und unabhängige Arbeiten fortführen.")
    else:
        print("Vorführungen, externe Nachweise und Abschlussbericht prüfen.")

if __name__=="__main__":
    try:
        check()
    except (ValueError, KeyError, TypeError, OSError) as exc:
        sys.exit(f"Planfehler: {exc}")
