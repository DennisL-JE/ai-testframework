"""Getrennte Wiederherstellungsprobe im Archiv des gebauten lokalen Demo-Images."""

import json
import os
import secrets
import shutil
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools import backup, dev

docker = backup.docker


def unused():
    name = "aitf-check-" + secrets.token_hex(4)
    assert not (dev.VAULT / name).exists()
    assert not docker(
        "ps", "-aq", "--filter", "label=com.docker.compose.project=" + name
    )
    assert not docker("image", "ls", "-q", name + ":runner")
    assert not docker("volume", "ls", "-q", "--filter", "name=^" + name + "_")
    return name


def measure(project, stage):
    project.pinned = True
    project.start()
    project.compose(
        "run",
        "-T",
        "--rm",
        "--no-deps",
        "-v",
        project.name + "_report_secrets:/report-secrets",
        "tests",
        "python",
        "-m",
        "tools.mb_authorize",
    )
    result = project.compose(
        "run",
        "-T",
        "--rm",
        "--no-deps",
        "-v",
        str(Path(__file__).resolve().with_name("receipt.py")) + ":/probe.py:ro",
        "tests",
        "env",
        "PYTHONPATH=/src:/src/tests",
        "python",
        "/probe.py",
        stage,
        capture=True,
    )
    (line,) = [x for x in result.splitlines() if x.startswith("PROBE=")]
    print(stage, line, flush=True)
    return json.loads(line[6:])


def cleanup(project, image):
    assert (
        docker("image", "inspect", project.name + ":runner", "--format", "{{.Id}}")
        == image
    )
    project.compose("--profile", "browser", "down", "-v")
    assert not docker("volume", "ls", "-q", "--filter", "name=^" + project.name + "_")
    docker("image", "rm", project.name + ":runner")
    shutil.rmtree(project.vault)


def main():
    if not __debug__:
        raise SystemExit("Assertions erforderlich")
    os.umask(0o077)
    image = docker("image", "inspect", "aitf-app:1", "--format", "{{.Id}}")
    source = dev.Project(unused()[5:])
    target = unused()
    print("Projekte", source.name, target, image, flush=True)
    docker("tag", image, source.name + ":runner")
    before = measure(source, "before")
    source.compose("--profile", "browser", "stop")
    with tempfile.TemporaryDirectory(dir=dev.VAULT) as tmp:
        snapshot = Path(tmp) / "stand"
        backup.save(source.name, snapshot)
        source.compose("--profile", "browser", "down")
        backup.restore(target, snapshot)
        dest = dev.Project(target[5:])
        after = measure(dest, "after")
        assert before["deliveries"] == 1 and after == dict(before, deliveries=2)
        cleanup(dest, image)
        cleanup(source, image)
    print("Rücksicherung, Doppelzustellung und Berichtsabgleich bestanden")


if __name__ == "__main__":
    main()
