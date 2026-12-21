"""Führt exakt die freigegebene native Suite im lokalen QS-Netz aus."""

import subprocess
import sys
import time
from pathlib import Path

from .validate import static


def run():
    root = Path("/input")
    work = Path("/work")
    suite = (root / (root / "suite").read_text()).resolve()
    if (
        not suite.is_relative_to(root / "suites")
        or suite.suffix != ".robot"
        or not static(root)
    ):
        return 2
    with subprocess.Popen(
        ["robot", "--outputdir", work, "--console", "none", suite]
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
