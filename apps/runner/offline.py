"""Git-Export prüfen und eine lokale Robot-Suite ohne Portal ausführen."""

import asyncio
import base64
import io
import json
import os
import shutil
import stat
import subprocess
import sys
import zipfile
from pathlib import Path, PurePosixPath

from leitstand_rf.catalog import inspect_tree
from leitstand_rf.plan import Entry, Plan, manifest
from leitstand_rf.variants import Configuration, Mapping, select
from robot.api import ExecutionResult

from .gateway import WORK
from .gateway import main as browser
from .process import execute
from .validate import static

REFERENCES = {"order-demo": "demo.robot", "order-read": "read.robot"}


def extract(raw):
    root = WORK / "checkout"
    root.mkdir()
    if len(raw) > 8_000_000:
        raise ValueError("Export zu groß")
    total = 0
    with zipfile.ZipFile(io.BytesIO(raw)) as files:
        for info in files.infolist():
            path = PurePosixPath(info.filename)
            total += info.file_size
            if (
                info.file_size > 500000
                or total > 8000000
                or not path.parts
                or path.is_absolute()
                or ".." in path.parts
                or stat.S_ISLNK(info.external_attr >> 16)
            ):
                raise ValueError("Unsicherer Git-Export")
            if info.is_dir():
                continue
            if path.parts[0] not in {
                "suites",
                "resources",
                "catalog",
                "managed",
                "settings.json",
            }:
                continue
            target = root / path
            target.parent.mkdir(exist_ok=True, parents=True)
            with target.open("xb") as out:
                out.write(files.read(info))
    return root


async def local_catalog(suite, inputs, limits, extra=()):
    server = await asyncio.create_subprocess_exec(
        sys.executable,
        "-m",
        "uvicorn",
        "demo.target:app",
        "--host",
        "127.0.0.1",
        "--port",
        "8090",
        "--no-access-log",
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        async with asyncio.timeout(12):
            while True:
                try:
                    _, writer = await asyncio.open_connection("127.0.0.1", 8090)
                    writer.close()
                    await writer.wait_closed()
                    break
                except OSError:
                    await asyncio.sleep(0.05)
        args = [
            "TARGET:http://127.0.0.1:8090" if x.startswith("TARGET:") else x
            for x in inputs.arguments()
        ]
        await execute(WORK, suite, [*args, *extra], limits)
    finally:
        if server.returncode is None:
            server.terminate()
        await server.wait()


def definition(root, suite):
    if suite == "order-create":
        for name in ("booking.robot", "booking.json"):
            path = root / "managed" / name
            if path.read_bytes() != (Path("examples/managed") / name).read_bytes():
                raise ValueError("Buchungsreferenz abweichend")
        return root / "managed/booking.robot", ["SAP", "Salesforce"]

    if suite in REFERENCES:
        source = WORK / "source"
        source.mkdir()
        for filename in ("handoff.py", REFERENCES[suite]):
            origin = root / "managed" / filename
            if (
                origin.read_bytes()
                != (Path("/src/examples/managed") / filename).read_bytes()
            ):
                raise ValueError("Abweichende Referenz")
            shutil.copyfile(origin, source / filename)
        (source / "suite").write_text(REFERENCES[suite])
        return None, ["SAP", "Salesforce"] if suite == "order-demo" else ["SAP"]
    if not static(root):
        raise ValueError("Prüfprofil verletzt")
    item = next(
        (row for row in inspect_tree(root)["suites"] if row["id"] == suite), None
    )
    if not item:
        raise ValueError("Suite nicht gefunden")
    apps = sorted(
        {
            tag[4:]
            for test in item["tests"]
            for tag in test["tags"]
            if tag.startswith("app:")
        }
    )
    return root / item["path"], apps


async def run(suite, revision, area):
    root = extract(sys.stdin.buffer.read(8000001))
    file, apps = definition(root, suite)
    config = Configuration.model_validate_json((root / "settings.json").read_bytes())
    variant = next(
        r for r in config.rows if isinstance(r, Mapping) and r.key == area and r.enabled
    )
    inputs = select(config, revision, variant.choice(), apps)
    entry = Entry(suite_id=suite, variant_id=variant.choice().identity)
    plan = Plan(commit=revision, entries=(entry,), inputs=inputs)
    (WORK / "plan.json").write_text(plan.model_dump_json())
    (WORK / "limits.json").write_text(plan.limits.model_dump_json())
    (WORK / "inputs.json").write_text(inputs.model_dump_json())
    os.environ.update(SITE=inputs.site, SCENARIO="normal")
    if suite == "order-create":
        from uuid import uuid4

        from .booking import arguments

        os.environ["SIM_STORE"] = str(WORK)
        key = "REF-" + uuid4().hex.upper()
        (WORK / "intent.json").write_text(
            json.dumps(
                {
                    "business_key": key,
                    "checkRef": "AuftragNachReferenz",
                    "execution_id": str(entry.execution_id),
                }
            )
        )
        await local_catalog(
            file, inputs, plan.limits, arguments(key, str(entry.execution_id), "normal")
        )
    elif file is None:
        await browser()
    else:
        await local_catalog(file, inputs, plan.limits)
    result = ExecutionResult(WORK / "output.xml")
    package = manifest(plan, entry, WORK, "Robot beendet")
    (WORK / "manifest.json").write_text(package.model_dump_json())
    payload = {
        name: base64.b64encode((WORK / name).read_bytes()).decode("ascii")
        for name in (
            "plan.json",
            "manifest.json",
            "output.xml",
            "log.html",
            "report.html",
        )
    }
    print(json.dumps(payload))
    return 0 if result.suite.status == "PASS" else 1


if __name__ == "__main__":
    try:
        code = asyncio.run(run(*sys.argv[1:]))
    except Exception:  # noqa: BLE001 - keine Auszüge fremder Quelldateien
        sys.exit(2)
    sys.exit(code)
