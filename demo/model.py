"""Lokaler Protokollsimulator. Anfragen nur knapp im Arbeitsspeicher halten."""

import hmac
import os
import time
from collections import deque
from pathlib import Path

from fastapi import APIRouter, FastAPI, HTTPException, Request

app = FastAPI(docs_url=None, redoc_url=None)
router = APIRouter()
trace: deque = deque(maxlen=32)
available = True
models = ("text-local", "vision-local", "search-local", "slow-local")
key = Path("/run/secrets/model_key").read_text().strip()


def auth(req):
    if not hmac.compare_digest(req.headers.get("authorization", ""), "Bearer " + key):
        raise HTTPException(401)


@app.get("/status")
def status():
    return {"online": available}


@app.put("/status")
def switch(req: Request, online: bool):
    global available
    auth(req)
    available = online
    return status()


@app.get("/trace")
def requests(req: Request):
    auth(req)
    return [r for t, r in trace if t > time.monotonic() - 120]


@router.get("/models")
def listed(req: Request):
    auth(req)
    if not available:
        raise HTTPException(503)
    return {
        "object": "list",
        "data": [
            {"id": name, "object": "model", "created": 1, "owned_by": "demo"}
            for name in models
        ],
    }


@router.post("/chat/completions")
def chat(req: Request, body: dict):
    auth(req)
    if os.environ.get("CHECK_REQUESTS") == "1":
        trace.append((time.monotonic(), {"path": req.url.path, "body": body}))
    if not available:
        raise HTTPException(503)
    model = body["model"]
    if model not in models or model == "search-local" or "tools" in body:
        raise HTTPException(400)
    if model == "slow-local":
        time.sleep(0.65)
    parts = body["messages"][-1]["content"]
    image = any(x["type"] == "image_url" for x in parts)
    if image and model != "vision-local":
        raise HTTPException(400)
    import json
    import re

    content = "BLAU" if image else "BEREIT"
    data = json.loads(parts[0]["text"])
    if isinstance(data, dict) and data.get("Auftrag") == "Erstellung":
        material = json.dumps(data["Material"], ensure_ascii=False)
        numbers = set(
            re.findall(r"(?i)(?:Sollwert|Soll|Erwartet)[ :=]+([0-9]{1,8})\b", material)
        )
        content = json.dumps(
            {
                "description": "Auftragsnummer im Browser und in der Auskunft vergleichen",
                "expected": next(iter(numbers)) if len(numbers) == 1 else None,
                "field": "id=number",
                "response": "number",
                "operation": "anlegen" if "anlegen" in material.casefold() else "lesen",
                "rest": True,
            },
            ensure_ascii=False,
        )
    if isinstance(data, dict) and data.get("Antwortformat"):
        query = data.get("Frage", "")
        folded = query.casefold()
        if data["Auftrag"] in ("Korrektur", "Jira"):
            mismatch = "Antwortnummer 0000" in query
            content = json.dumps(
                {
                    "patch": "Auskunft" if mismatch else "Feld",
                    "description": "Die Auftragsnummer der CPI-Antwort weicht vom geöffneten Auftrag ab."
                    if mismatch
                    else "Das erwartete Auftragsfeld fehlt oder ist nicht lesbar.",
                }
            )
        elif data["Auftrag"] == "Fehleranalyse":
            if model == "slow-local":
                time.sleep(1.1)
            facts = " ".join(data["Fakten"])
            conflict = bool(data["Konflikte"])
            mismatch = "Antwortnummer 0000" in facts and not conflict
            content = json.dumps(
                {
                    "category": "Fachlicher Fehler"
                    if mismatch
                    else "Unbekannte Ursache",
                    "interpretation": "Die CPI-Auskunft liefert eine abweichende Auftragsnummer."
                    if mismatch
                    else "Die Belege erlauben keine sichere Unterscheidung zwischen Test- und Anwendungsfehler.",
                    "uncertainty": "mittel" if mismatch else "hoch",
                    "contrary": ["Gleichrangige Regeln widersprechen sich."]
                    if conflict
                    else [],
                    "recommendation": "Auftragsreferenz, CPI-Antwort und Sollwert vergleichen.",
                    "rule": {
                        "scope": "Global",
                        "priority": 50,
                        "contains": "Antwortnummer 0000",
                        "category": "Fachlicher Fehler",
                    }
                    if mismatch
                    else None,
                }
            )
        elif data["Auftrag"] == "Bericht":
            metric = None
            if "abdeckung" in folded:
                metric = "Abdeckung"
            elif "fehler" in folded or "fehlgeschlag" in folded:
                metric = "Fehler"
            elif "läufe" in folded or "anzahl" in folded:
                metric = "Läufe"
            match = re.search(r"(\d{1,4})\s*tag", folded)
            days = (
                int(match[1])
                if match
                else 1
                if "heute" in folded
                else 7
                if "woche" in folded
                else None
            )
            env = re.search(r"qs[- ]?([ab])\b", folded)
            suite = re.search(r"\bsuite\s+([\w-]+)", folded)
            item = (
                suite[1]
                if suite
                and suite[1]
                not in (
                    "im",
                    "in",
                    "der",
                    "für",
                    "von",
                    "aus",
                    "letzte",
                    "letzten",
                    "nach",
                    "auf",
                    "und",
                    "je",
                    "heute",
                    "pro",
                    "nur",
                )
                else None
            )
            if not metric and not (env or item or days or "alle" in folded):
                metric = "Rückfrage"
            content = json.dumps(
                {
                    "metric": metric,
                    "days": days,
                    "suite": item,
                    "environment": "QS-" + env[1].upper()
                    if env
                    else "alle"
                    if "alle umgebungen" in folded
                    else None,
                }
            )
        else:
            rule = bool(
                re.search(
                    r"salesforce|validier|kunden(ref|nummer)|sf-auftrag",
                    folded + " " + str(data["Bezug"]).casefold(),
                )
            )
            content = json.dumps(
                {
                    "focus": ("SF-Auftragsbezug · " if rule else "") + query[:365],
                    "advice": "Fehlende und ungültige Kundenreferenzen in der Auftragsauskunft prüfen."
                    if rule
                    else "Die Sollwerte aller Aufrufer mit dem Entwurf vergleichen. Auch verschachtelte Aufrufe prüfen.",
                }
            )
    return {
        "id": "chatcmpl-demo",
        "object": "chat.completion",
        "model": model,
        "created": int(time.time()),
        "choices": [
            {
                "index": 0,
                "message": {"role": "assistant", "content": content},
                "finish_reason": "stop",
            }
        ],
        "usage": {"prompt_tokens": 24, "completion_tokens": 3, "total_tokens": 27},
    }


for prefix in ("/v1", "/api/beta/openai/v1"):
    app.include_router(router, prefix=prefix)
