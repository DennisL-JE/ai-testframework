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
    require(len(criteria) == len(set(criteria)) == 150, "Register der Fachvorgaben prüfen")
    expected = {c.rsplit("-",1)[0] for c in criteria}
    owners, done, blocked, ready, active = {}, set(), [], [], []
    for i, (key, node) in enumerate(plan.items()):
        deps = node["requires"]
        require(len(deps)==len(set(deps)) and all(d in plan and d < key for d in deps), f"{key} Abhängigkeit fehlerhaft")
        require(node["milestone"] == f"M{i//4+1:02}", f"{key} Meilenstein")
        doc = (BASE / f"03-teilziele/{key}.md").read_text(encoding="utf-8")
        require("**Voraussetzungen** · " + (", ".join(deps) or "Keine") in doc, f"{key} Voraussetzungen")
        wanted = {c for c in criteria if c.rsplit("-",1)[0] in node["requirements"]}
        listed = re.findall(r"^\| ([A-Z]+-\d{3}-A\d+) \|",doc,re.M)
        require(wanted and set(listed)==wanted and len(listed)==len(wanted), f"{key} Szenarien")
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
    require(set(owners)==expected and len(owners)==123, "Anforderungszuordnung")
    with (BASE / "05-nachweise/Kriterien.csv").open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    require(len(rows)==150 and {r["Kriterium"] for r in rows}==set(criteria), "CSV unvollständig")
    for row in rows:
        key = row["Teilziel"]
        req = row["Kriterium"].rsplit("-",1)[0]
        require(row["Anforderung"]==req and owners[req]==key and row["Meilenstein"]==plan[key]["milestone"],row["Kriterium"])
        if key in done:
            require(row["Lokal"]=="bestanden" and row["Testpfad"].strip() and row["Beleg"].strip(),f'{row["Kriterium"]} lokaler Test fehlt')
    print(f"Plan konsistent. 32 Teilziele, 8 Meilensteine, 123 Anforderungen, 150 Kriterien. Lokal abgeschlossen: {len(done)}.")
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
