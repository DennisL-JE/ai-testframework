"""Führt exakt die freigegebene native Suite im lokalen QS-Netz aus."""

import asyncio
import sys
from pathlib import Path

from leitstand_rf.plan import Limits
from leitstand_rf.variants import Inputs

from .process import execute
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
    limits = Limits.model_validate_json((work / "limits.json").read_bytes())
    asyncio.run(execute(work, suite, inputs.arguments(), limits))
    return 0 if (work / "output.xml").is_file() else 2


if __name__ == "__main__":
    sys.exit(run())
