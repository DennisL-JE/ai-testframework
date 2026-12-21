"""Einzelne Suite aus einem lokalen Git-Commit im isolierten Simulator prüfen."""

import argparse
import base64
import json
import re
import secrets
import subprocess
import sys
from pathlib import Path
from uuid import uuid4

from starter import sandbox

ROOT = Path(__file__).resolve().parents[1]
FILES = {"plan.json", "manifest.json", "output.xml", "log.html", "report.html"}


def execute(repository, ref, suite, area, image, output):
    if not re.fullmatch("[a-zA-Z][a-zA-Z0-9_-]{0,39}", suite):
        raise ValueError("Ungültige Suite-ID")
    git = ["git", "-C", str(repository)]
    if (
        subprocess.check_output(
            [*git, "rev-parse", "--is-bare-repository"], text=True
        ).strip()
        == "false"
    ):
        git = [
            "git",
            "-C",
            subprocess.check_output(
                [*git, "rev-parse", "--show-toplevel"], text=True
            ).strip(),
        ]
    revision = subprocess.check_output(
        [*git, "rev-parse", "--verify", "--end-of-options", ref + "^{commit}"],
        text=True,
    ).strip()
    if not re.fullmatch("[a-f0-9]{40}", revision):
        raise ValueError("Ungültiger Git-Stand")
    prefix = (
        ":examples"
        if subprocess.run(
            [*git, "cat-file", "-e", revision + ":examples"],
            stderr=subprocess.DEVNULL,
            check=False,
        ).returncode
        == 0
        else ""
    )
    source = subprocess.check_output(
        [
            *git,
            "archive",
            "--format=zip",
            revision + prefix,
            "--",
            "catalog",
            "suites",
            "resources",
            "managed",
            "settings.json",
        ]
    )
    identity = subprocess.check_output(
        ["docker", "image", "inspect", image, "--format", "{{.Id}}"], text=True
    ).strip()
    name = "aitf-check-" + secrets.token_hex(4)
    task = str(uuid4())
    args = sandbox(name, identity, task)
    args.insert(2, "-i")
    args += [
        "--tmpfs",
        "/work:rw,uid=1000,gid=1000,mode=0700,nosuid,nodev,size=160m",
        identity,
        "python",
        "-m",
        "apps.runner.offline",
        suite,
        revision,
        area,
    ]
    try:
        response = subprocess.run(
            args, input=source, timeout=150, capture_output=True, check=False
        )
    except subprocess.TimeoutExpired:
        subprocess.run(["docker", "stop", "-t", "2", name + "-rf-" + task], check=False)
        raise RuntimeError("Zeitgrenze des lokalen Simulators erreicht") from None
    if response.returncode not in (0, 1) or not response.stdout:
        raise RuntimeError(
            "Kein vollständiges Ergebnis. Git-Stand, Startwerte, Prüfprofil und lokales Image prüfen."
        )
    payload = json.loads(response.stdout)
    if set(payload) != FILES:
        raise ValueError("Unvollständiges Paket")
    content = {
        key: base64.b64decode(value, validate=True) for key, value in payload.items()
    }
    package = json.loads(content["manifest.json"])
    if (
        package["commit"] != revision
        or package["suite_id"] != suite
        or package["pool"] != "cli"
    ):
        raise ValueError("Abweichender Beleg")
    output.mkdir(mode=0o700, parents=True, exist_ok=False)
    for key, value in content.items():
        (output / key).write_bytes(value)
    return response.returncode


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("suite")
    parser.add_argument("--repository", type=Path, default=ROOT)
    parser.add_argument("--ref", default="HEAD")
    parser.add_argument("--area", help="Kennung der Zuordnung in settings.json")
    args = parser.parse_args()
    folder = ROOT / ".local" / "robot-cli" / str(uuid4())
    area = args.area or ("Auswahl-B" if args.suite == "customers" else "Auswahl-A")
    try:
        code = execute(
            args.repository, args.ref, args.suite, area, "aitf-app:1", folder
        )
    except (ValueError, RuntimeError, OSError, subprocess.CalledProcessError) as exc:
        print("Abbruch –", exc, file=sys.stderr)
        return 2
    print("Bestanden" if not code else "Robot meldet einen Fehler", folder)
    return code


if __name__ == "__main__":
    sys.exit(main())
