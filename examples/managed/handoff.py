import json
"""Nur ein lokaler Statuskanal. Keine Authentifizierungsdaten in RF."""
from pathlib import Path
import time

def warte_auf_anmeldung():
    while not Path("/tmp/ready").exists():
        if Path("/tmp/abort").exists():
            raise AssertionError("Anmeldung beendet")
        time.sleep(0.05)


def auftragsnummer_melden(value):
    if Path("/work").is_dir() and not Path("/work/omit").exists():
        Path("/work/outputs.json").write_text(json.dumps({"NUMBER":value}))

def kundenreferenz_melden(value):
    if Path("/work/outputs.json").exists():
        path=Path("/work/outputs.json")
        path.write_text(json.dumps({**json.loads(path.read_text()),"CUSTOMER":value}))
