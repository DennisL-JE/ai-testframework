"""Lokale kalte Sicherung. Nur in einen vollständig neuen Demo-Namensraum einspielen."""

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from importlib import import_module

dev = import_module(".dev", __package__) if __package__ else import_module("dev")
Project, ROOT, VAULT = dev.Project, dev.ROOT, dev.VAULT

VOLUMES = (
    "data",
    "metadata",
    "git",
    "jobs",
    "report_secrets",
    "trust",
    "simulation_data",
    "jira_data",
)
CONFIG = (
    "deploy/config.json",
    "deploy/compose.yaml",
    "deploy/approved.json",
    "deploy/skills.json",
    "deploy/search_rules.json",
    "deploy/mb.sh",
    "deploy/report.Caddyfile",
    "requirements.lock",
    "embedding.lock",
    "apps/web/pnpm-lock.yaml",
)
KEYS = (
    "admin",
    "team",
    "sap",
    "db",
    "mb",
    "mb_admin",
    "mb_reader",
    "reporting",
    "model_key",
    "encryption",
    "session",
    "source_reader",
    "recorder_key",
    "vector_key",
    "jira_reader",
    "jira_writer",
)
FILES = {
    *(v + ".tar.gz" for v in VOLUMES),
    *("keys/" + key for key in KEYS),
    *("config/" + name for name in CONFIG),
}


def sha(path):
    digest = hashlib.sha256()
    with path.open("rb") as data:
        while block := data.read(1024 * 1024):
            digest.update(block)
    return digest.hexdigest()


def docker(*args):
    return subprocess.check_output(["docker", *args], text=True).strip()


def valid(name):
    if not re.fullmatch(r"aitf-(m0[1-8]|check-[0-9a-f]{8})", name):
        raise ValueError("Ungültiger Projektname")


def stopped(name):
    valid(name)
    if docker(
        "ps", "-q", "--filter", "label=com.docker.compose.project=" + name
    ) or docker("ps", "-q", "--filter", "name=" + name + "-rf-"):
        raise ValueError(
            "Zuerst Aufträge beenden und ausschließlich die zu sichernde Demo stoppen"
        )
    for volume in VOLUMES:
        full = name + "_" + volume
        labels = json.loads(
            docker("volume", "inspect", full, "--format", "{{json .Labels}}")
        )
        if (
            labels.get("com.docker.compose.project") != name
            or labels.get("com.docker.compose.volume") != volume
            or docker("ps", "-q", "--filter", "volume=" + full)
        ):
            raise ValueError("Fremdes oder noch verwendetes Volume")


def transfer(image, name, volume, directory, restore=False):
    path = directory / (volume + ".tar.gz")
    args = [
        "docker",
        "run",
        "--rm",
        "--network",
        "none",
        "--read-only",
        "--user",
        "0",
        "--mount",
        "type=volume,src="
        + name
        + "_"
        + volume
        + ",dst=/snapshot"
        + ("" if restore else ",readonly"),
    ]
    if restore:
        with path.open("rb") as data:
            subprocess.run(
                [
                    *args,
                    "-i",
                    image,
                    "sh",
                    "-ec",
                    'test -z "$(ls -A /snapshot)" && tar -xzp --numeric-owner -C /snapshot',
                ],
                stdin=data,
                check=True,
            )
    else:
        with path.open("xb") as data:
            subprocess.run(
                [
                    *args,
                    image,
                    "tar",
                    # Das RF-Manifest berechnet das Ablaufdatum aus der
                    # Änderungszeit. PAX erhält auch Sekundenbruchteile.
                    "--format=pax",
                    "-czf",
                    "-",
                    "--numeric-owner",
                    "-C",
                    "/snapshot",
                    ".",
                ],
                stdout=data,
                check=True,
            )


def copy(source, target):
    if source.is_symlink() or not source.is_file():
        raise ValueError("Dateiquelle fehlt oder ist verknüpft")
    target.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    with source.open("rb") as src, target.open("xb") as dest:
        os.chmod(target, 0o600)
        shutil.copyfileobj(src, dest)


def verify(directory):
    if directory.is_symlink() or directory.stat().st_mode & 0o077:
        raise ValueError("Sicherung muss privat sein")
    manifest = json.loads((directory / "manifest.json").read_text())
    valid(manifest["source"])
    if (
        manifest["format"] != 1
        or set(manifest["files"]) != FILES
        or not re.fullmatch("sha256:[a-f0-9]{64}", manifest["image"])
    ):
        raise ValueError("Unvollständiges Sicherungsverzeichnis")
    for name, checksum in manifest["files"].items():
        file = directory / name
        if (
            file.is_symlink()
            or directory.resolve() not in file.resolve().parents
            or not file.is_file()
            or sha(file) != checksum
        ):
            raise ValueError("Prüfsumme stimmt nicht · " + name)
    return manifest


def save(name, directory, source=ROOT):
    stopped(name)
    image = docker("image", "inspect", name + ":runner", "--format", "{{.Id}}")
    directory.mkdir(mode=0o700)
    for key in KEYS:
        copy(VAULT / name / key, directory / "keys" / key)
    for file in CONFIG:
        copy(source / file, directory / "config" / file)
    for volume in VOLUMES:
        transfer(image, name, volume, directory)
    stopped(name)
    manifest = {
        "format": 1,
        "source": name,
        "image": image,
        "files": {n: sha(directory / n) for n in sorted(FILES)},
    }
    (directory / "manifest.json").write_text(json.dumps(manifest, indent=2))
    verify(directory)
    print("NFR-010-A01 · Acht Volumes, lokale Schlüssel und Konfiguration geprüft")


def restore(target, directory):
    valid(target)
    manifest = verify(directory)
    if any(sha(ROOT / file) != manifest["files"]["config/" + file] for file in CONFIG):
        raise ValueError(
            "Zuerst den gesicherten Konfigurations- und Lockstand bereitstellen"
        )
    if (
        (VAULT / target).exists()
        or docker("ps", "-aq", "--filter", "label=com.docker.compose.project=" + target)
        or docker("volume", "ls", "-q", "--filter", "name=^" + target + "_")
        or docker("image", "ls", "-q", target + ":runner")
    ):
        raise ValueError("Ziel existiert bereits. Keine Daten überschrieben")
    image = manifest["image"]
    if docker("image", "inspect", image, "--format", "{{.Id}}") != image:
        raise ValueError("Gesichertes Anwendungsimage fehlt")
    project = Project(target[5:])
    for key in KEYS:
        copy(directory / "keys" / key, project.vault / key)
    docker("tag", image, target + ":runner")
    for volume in VOLUMES:
        docker(
            "volume",
            "create",
            "--label",
            "com.docker.compose.project=" + target,
            "--label",
            "com.docker.compose.volume=" + volume,
            target + "_" + volume,
        )
        transfer(image, target, volume, directory, True)
    stopped(target)
    project.compose("up", "-d", "--no-deps", "--wait", "db", "mbdb")
    try:
        project.compose(
            "exec",
            "-T",
            "mbdb",
            "psql",
            "-U",
            "metabase",
            "-v",
            "ON_ERROR_STOP=1",
            "-c",
            "select count(*) from report_card",
        )
        project.compose(
            "run", "-T", "--rm", "--no-deps", "worker", "python", "-m", "tools.recover"
        )
    finally:
        project.compose("stop", "db", "mbdb")
    print(
        "Rücksicherung geprüft. Dienste gestoppt. Bindungen und Schreibvorgänge manuell abgleichen."
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=["save", "verify", "restore"])
    parser.add_argument("archive", type=str)
    parser.add_argument(
        "project", nargs="?", choices=["M0" + str(i) for i in range(1, 9)]
    )
    args = parser.parse_args()
    if not re.fullmatch("[a-z0-9][a-z0-9_-]{0,62}", args.archive):
        parser.error("Einfachen Sicherungsnamen verwenden")
    if args.operation != "verify" and not args.project:
        parser.error("Demokennung angeben")
    os.umask(0o077)
    base = VAULT / "backups"
    base.mkdir(parents=True, mode=0o700, exist_ok=True)
    path = base / args.archive
    if args.operation == "verify":
        verify(path)
        print("Sicherung vollständig und Prüfsummen gültig")
    else:
        name = "aitf-" + args.project.lower()
        (restore if args.operation == "restore" else save)(name, path)


if __name__ == "__main__":
    try:
        main()
    except (
        OSError,
        ValueError,
        TypeError,
        KeyError,
        subprocess.CalledProcessError,
    ) as exc:
        sys.exit("Sicherung oder Wiederherstellung abgebrochen · " + str(exc))
