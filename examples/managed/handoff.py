"""Nur ein lokaler Statuskanal. Keine Authentifizierungsdaten in RF."""
from pathlib import Path
import time

def warte_auf_anmeldung():
    while not Path("/tmp/ready").exists():
        if Path("/tmp/abort").exists():
            raise AssertionError("Anmeldung beendet")
        time.sleep(0.05)
