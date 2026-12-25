"""Leseprüfung des Testframework-Plans. Keine Abhängigkeiten außer Python 3.9+."""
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
    require(len(criteria) == len(set(criteria)) == 206, "Register der Fachvorgaben prüfen")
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
    owners = {}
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
        require(state in {"offen","aktiv","lokal_ok","mvp_ok","blockiert"}, f"{key} Status")
        if state in {"lokal_ok","mvp_ok"}:
            require(evidence(entry["evidence"]), f"{key} Nachweisdatei fehlt")
        if state=="blockiert":
            require(entry["reason"].strip(), f"{key} Grund fehlt")
    require(set(owners)==expected and len(owners)==125, "Anforderungszuordnung")
    with (BASE / "05-nachweise/Kriterien.csv").open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    require(len(rows)==206 and {r["Kriterium"] for r in rows}==set(criteria), "CSV unvollständig")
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
    require(len(repeat)==306,"Anzahl der Wiederholungen prüfen")
    for name in ["Vertraege","Technische_Architektur"]:
        require("Vue 3, TypeScript, Vite" in (BASE / f"02-architektur/{name}.md").read_text(encoding="utf-8"),"Web-Stack prüfen")
    for case, target in {"REPORT-004-A02":"T08","REPORT-005-A02":"T18","REPORT-005-A03":"T25","REPORT-005-A04":"T25","REPORT-005-A05":"T25"}.items():
        require(first[case]==target and (case,"T29") in repeat and (case,"T32") in repeat, f"{case} Metabase-Prüfung fehlt")
    stufe = {r["Kriterium"]: r["Stufe"] for r in rows}
    require(set(stufe.values()) <= {"MVP","teilweise","später"}, "Stufe ungültig")
    mvp_text = (BASE / "01-soll/MVP.md").read_text(encoding="utf-8")
    def mvp_ids(title):
        m = re.search(r"^## " + re.escape(title) + r"\n(.*?)(?=^## |\Z)", mvp_text, re.S | re.M)
        require(m, f"MVP-Abschnitt fehlt: {title}")
        return set(re.findall(r"\b[A-Z]+-\d{3}-A\d{2}\b", m.group(1)))
    require(mvp_ids("Abnahmekriterien, die im MVP nicht verlangt werden") == {c for c,v in stufe.items() if v=="später"}, "MVP-Liste später weicht vom Register ab")
    require(mvp_ids("Kriterien mit eingeschränktem Umfang im MVP") == {c for c,v in stufe.items() if v=="teilweise"}, "MVP-Liste teilweise weicht vom Register ab")
    states = {k: tasks[k]["status"] for k in plan}
    due = {k: set(plan[k]["first"]) | {c for c,t in repeat if t==k} for k in plan}
    with (BASE / "05-nachweise/Wiederholungen.csv").open(encoding="utf-8-sig",newline="") as f:
        stufe_rep = {(r["Kriterium"],r["Teilziel"]): r["Stufe"] for r in csv.DictReader(f)}
    require(set(stufe_rep.values()) <= {"MVP","später"}, "Stufe der Wiederholung ungültig")
    require(all(v=="später" for (c,t),v in stufe_rep.items() if stufe[c]=="später"), "Wiederholung ohne MVP-Kriterium")
    mvp_due = {k: {c for c in plan[k]["first"] if stufe[c]!="später"} | {c for (c,t),v in stufe_rep.items() if t==k and v!="später"} for k in plan}
    skipped = {k for k in plan if not mvp_due[k]}
    done = {k for k in plan if states[k]=="lokal_ok"}
    mvp_done = done | {k for k in plan if states[k]=="mvp_ok"} | skipped
    for k in plan:
        deps = set(plan[k]["requires"])
        if states[k]=="lokal_ok":
            require(deps<=done, f"{k} Vorgänger nicht abgeschlossen")
        elif states[k] in {"aktiv","mvp_ok"}:
            require(deps<=mvp_done, f"{k} Vorgänger nicht abgeschlossen")
    blocked = [k for k in plan if states[k]=="blockiert"]
    active = [k for k in plan if states[k]=="aktiv"]
    ready_mvp = [k for k in plan if states[k]=="offen" and k not in mvp_done and set(plan[k]["requires"])<=mvp_done]
    ready_full = [k for k in plan if states[k] in {"offen","mvp_ok"} and k not in done and set(plan[k]["requires"])<=done]
    def proof(row):
        k,c=row["Teilziel"],row["Kriterium"]
        if not (k in done or (states[k]=="mvp_ok" and row["Stufe"]!="später")):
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
    print(f"Plan konsistent. 32 Teilziele, 8 Meilensteine, 125 Anforderungen, 206 Kriterien. Lokal abgeschlossen: {len(done)}.")
    mvp_tasks = [k for k in plan if k not in skipped]
    mvp_open = [k for k in mvp_tasks if k not in mvp_done]
    passed = sum(1 for r in rows if r["Stufe"]!="später" and r["Lokal"]=="bestanden") + sum(1 for r in checks if r["Stufe"]!="später" and r["Lokal"]=="bestanden")
    total = sum(1 for r in rows if r["Stufe"]!="später") + sum(1 for r in checks if r["Stufe"]!="später")
    print(f"MVP: {len(mvp_tasks)-len(mvp_open)} von {len(mvp_tasks)} Teilzielen abgeschlossen, {len(skipped)} entfallen vollständig ({', '.join(sorted(skipped)) or 'keine'}). MVP-Prüfungen bestanden: {passed} von {total}.")
    for m in sorted(milestones):
        require((BASE / f"04-meilensteine/{m}.md").is_file(),m)
        possible = all(k in mvp_done for k,v in plan.items() if v["milestone"]<=m)
        entry = milestones[m]
        if entry["demo"]=="bestanden":
            require(possible and evidence(entry["evidence"]), f"{m} Demo ohne Grundlage")
        elif possible:
            print("Vorführung prüfen (MVP-Umfang, Schritte mit später-Funktionen entfallen):",m)
    print("Blockiert:",", ".join(blocked) or "keine")
    mvp_next = active + [k for k in ready_mvp if k not in active]
    full_next = [k for k in ready_full if k not in active]
    print("Verfügbar:",", ".join(mvp_next if mvp_open else full_next) or "keine")
    if mvp_next:
        key = mvp_next[0]
        print("Weiter mit (MVP)", key, plan[key]["title"], f"(.AGENTS/03-teilziele/{key}.md)")
    elif mvp_open:
        print("Blockaden prüfen und unabhängige Arbeiten fortführen.")
    elif full_next:
        key = full_next[0]
        print("MVP vollständig. Weiter mit (Vollausbau)", key, plan[key]["title"], f"(.AGENTS/03-teilziele/{key}.md)")
    elif len(done)<len(plan):
        print("Blockaden prüfen und unabhängige Arbeiten fortführen.")
    else:
        print("Vorführungen, externe Nachweise und Abschlussbericht prüfen.")

if __name__=="__main__":
    try:
        check()
    except (ValueError, KeyError, TypeError, OSError) as exc:
        sys.exit(f"Planfehler: {exc}")
