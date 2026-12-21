"""Reaktionszeit aus den Grenzen der nativen RF-Aufrufe."""

import re
from datetime import timedelta

# Nur diese Fachkeywords mit den freigegebenen Feldern besitzen Messgrenzen.
SIGNALS = {
    "Auftrag anlegen": r"REST\.Bestellreferenz gleich REFERENCE",
    "Buchung bestätigen": r"REST\.Wirkung bestätigt",
    "Nummer prüfen": r"UI\.Auftragsnummer gleich (?:NUMBER|4711)",
    "Auftragsfeld prüfen": r"UI\.Auftragsnummer gleich [0-9]{1,8}",
    "Löschung prüfen": r"REST\.Löschfreigabe vorhanden",
    "Auftrag lesen": r"UI\.Auftragsnummer gleich (?:NUMBER|4711)",
    "Auskunft prüfen": r"REST\.Nummer gleich S01\.Auftragsnummer",
    "Auftrag bestätigen": r"REST\.Nummer gleich S01\.Auftragsnummer",
    "Kunde im Auftrag prüfen": r"UI\.Kunde gleich CUSTOMER",
    "Kreis im Auftrag prüfen": r"UI\.Buchungskreis gleich COMPANY",
    "Bestand prüfen": r"REST\.Buchungskreis gleich [0-9]{4}",
    "Kundenreferenz prüfen": r"REST\.Kunde gleich K-[0-9]{4}",
}


def signal(keyword, expected):
    pattern = SIGNALS.get(keyword)
    if not pattern or not re.fullmatch(pattern, expected):
        raise ValueError("Unbekanntes Erfolgssignal")
    return expected.partition(".")[0]


def reaction(keyword, kind):
    if keyword.status != "PASS":
        return None
    calls = [step for step in keyword.body if step.type == "KEYWORD"]
    if kind == "REST":
        requests = [
            step
            for step in calls
            if step.name in {"GET", "POST", "PUT", "PATCH", "DELETE"}
        ]
        if not requests:
            return None
        span = sum((s.elapsed_time for s in requests), timedelta())
    elif kind == "UI":
        action = next(
            (
                i
                for i, s in enumerate(calls)
                if s.name in ("Click", "New Page", "Get Text")
            ),
            None,
        )
        if action is None:
            return None
        observed = next(
            (i for i, s in enumerate(calls) if i >= action and s.name == "Get Text"),
            None,
        )
        if observed is None:
            return None
        begin, end = calls[action].start_time, calls[observed].end_time
        if not begin or not end:
            return None
        span = (
            end
            - begin
            - sum(
                (s.elapsed_time for s in calls[action:observed] if s.name == "Sleep"),
                timedelta(),
            )
        )
    else:
        return None
    return round(span.total_seconds() * 1000, 3) if span >= timedelta() else None


def step_record(call, metadata, invocation=1):

    identity = (
        call.args[0] if call.args and re.fullmatch(r"S\d{1,5}", call.args[0]) else None
    )
    if metadata and (identity != metadata.id or call.name != metadata.keyword):
        raise ValueError("Widersprüchliche Schrittkennung")
    expected = metadata.expect if metadata else None
    kind = signal(call.name, expected) if expected else None
    return {
        "name": call.name,
        "status": call.status,
        "id": identity,
        "invocation": invocation,
        "duration_ms": round(call.elapsed_time.total_seconds() * 1000, 3),
        "reaction_ms": reaction(call, kind),
        "expected": expected,
        "check": kind,
    }
