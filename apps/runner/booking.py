"""Vertrauenswürdige RF-Referenz im abgeschotteten Simulationsnetz."""

import asyncio
import json
import re
from pathlib import Path
from uuid import UUID

from leitstand_rf.plan import Limits
from leitstand_rf.variants import Inputs

from .process import execute


def arguments(key, execution, mode, restart=False):
    if not re.fullmatch("REF-[A-F0-9]{32}", key):
        raise ValueError("Ungültige Bestellreferenz")
    return [
        "--variable",
        "REFERENCE:" + key,
        "--variable",
        "EXECUTION_ID:" + str(UUID(execution)),
        "--variable",
        "MODE:" + mode,
        "--variable",
        "RESTART:" + ("yes" if restart else "no"),
    ]


if __name__ == "__main__":
    work = Path("/work")
    data = json.loads((work / "intent.json").read_bytes())
    inputs = Inputs.model_validate_json((work / "inputs.json").read_bytes())
    limits = Limits.model_validate_json((work / "limits.json").read_bytes())
    suite = Path("/input/booking.robot")
    if suite.read_bytes() != Path("examples/managed/booking.robot").read_bytes():
        raise ValueError("Unbekannte Buchungssuite")
    asyncio.run(execute(work, suite, inputs.arguments() + arguments(**data), limits))
