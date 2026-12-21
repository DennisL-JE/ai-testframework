"""Eine vollständige Suite je Prozess. SIGINT lässt Robot Teardowns ausführen."""

import asyncio
import signal
import time
from pathlib import Path

from leitstand_rf.plan import Limits
from robot.running import TestSuite


async def stop(process):
    for mode, seconds in ((signal.SIGINT, 4), (signal.SIGTERM, 2), (signal.SIGKILL, 2)):
        if process.returncode is not None:
            return
        try:
            process.send_signal(mode)
            await asyncio.wait_for(process.wait(), seconds)
            return
        except ProcessLookupError:
            return
        except TimeoutError:
            continue


async def execute(work: Path, suite: Path, arguments, limits: Limits):
    rf = await asyncio.create_subprocess_exec(
        "robot",
        "--exitonfailure",
        "--suite",
        TestSuite.name_from_source(suite),
        "--console",
        "none",
        "--outputdir",
        str(work),
        *arguments,
        str(suite),
        stdout=asyncio.subprocess.DEVNULL,
        stderr=asyncio.subprocess.DEVNULL,
    )
    last = time.monotonic()
    remaining = float(limits.duration_seconds)
    (work / "started").touch()
    phase = work / "phase"
    try:
        while rf.returncode is None:
            now = time.monotonic()
            if not phase.exists() or phase.read_text() != "login":
                remaining -= now - last
            last = now
            if (work / "cancel").exists() or remaining <= 0:
                if remaining <= 0 and not (work / "cancel").exists():
                    (work / "limit").touch()
                await stop(rf)
                break
            await asyncio.sleep(0.05)
        return await rf.wait()
    finally:
        if rf.returncode is None:
            await stop(rf)
