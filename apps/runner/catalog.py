"""Führt exakt die freigegebene native Suite im lokalen QS-Netz aus."""

import subprocess
import sys
import time
from pathlib import Path

from leitstand_rf.variants import Inputs

from .validate import static


def run():
    root = Path("/input")
    work = Path("/work")
    inputs = Inputs.model_validate_json((work / "inputs.json").read_bytes())
    suite = (root / (root / "suite").read_text()).resolve()
    if (
        not suite.is_relative_to(root / "suites")
        or suite.suffix != ".robot"
        or not static(root)
    ):
        return 2
    with subprocess.Popen(
        ["robot", "--outputdir", work, "--console", "none", *inputs.arguments(), suite]
    ) as rf:
        (work / "started").touch()
        while rf.poll() is None:
            if (work / "cancel").exists():
                rf.terminate()
                return 2
            time.sleep(0.1)
        return 0 if (work / "output.xml").is_file() else 2


if __name__ == "__main__":
    sys.exit(run())
