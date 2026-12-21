"""Update eines bereits eingerichteten lokalen Projekts mit Startblockade und Sicherung."""

import argparse
import os
import re
import subprocess
import sys
import time
from importlib import import_module
from pathlib import Path

backup = (
    import_module(".backup", __package__) if __package__ else import_module("backup")
)
dev = backup.dev


def query(project, sql):
    return project.compose(
        "exec",
        "-T",
        "db",
        "psql",
        "-X",
        "-qAt",
        "-v",
        "ON_ERROR_STOP=1",
        "-U",
        "portal",
        "-c",
        sql,
        capture=True,
    )


def lock(project):
    # Ein T30-Bestand besitzt das Admission-Gate vor dem ersten Update noch nicht.
    bootstrap = (dev.ROOT / "deploy/migrations/021.sql").read_text()
    query(
        project,
        "BEGIN;"
        + bootstrap
        + "UPDATE maintenance SET enabled=true,changed=clock_timestamp();COMMIT;",
    )
    print("Neue Ausführungen und Probeaufträge gesperrt", flush=True)


def drain(project, seconds=300):
    until = time.monotonic() + seconds
    while True:
        pending = query(
            project,
            """select (select count(*) from execution where state in ('Geplant','Wartend','Laufend'))+
           (select count(*) from validation where status in ('queued','running'))+
           (select count(*) from followup where state in ('Bestätigt','Ausgang ungeklärt'))+
           (select count(*) from finding where finished is null)""",
        )
        if pending == "0":
            return
        if time.monotonic() > until:
            raise RuntimeError(
                "Offene Vorgänge prüfen. Dienste laufen weiter, Starts bleiben gesperrt."
            )
        time.sleep(0.5)


def unlock(project):
    query(project, "update maintenance set enabled=false,changed=clock_timestamp()")
    print("Wartungsfenster beendet", flush=True)


def verify_schema(project, source):
    files = sorted((source / "deploy/migrations").glob("*.sql"))
    applied = query(project, "select name,digest from migration order by name")
    if not files or applied.splitlines() != [
        f"{p.name}|{backup.sha(p)}" for p in files
    ]:
        raise RuntimeError(
            "Datenbank und angegebener Programmstand passen nicht zusammen"
        )
    print("Migrationen geprüft", ", ".join(p.name for p in files), flush=True)


def release(project, source):
    if not project.compose("ps", "-q", "api", capture=True):
        raise RuntimeError("Zuerst die wiederhergestellte Anwendung starten")
    verify_schema(project, source)
    drain(project, seconds=0)
    unlock(project)


def update(project, folder, image, source=dev.ROOT):
    backup.valid(project.name)
    if folder.exists():
        raise ValueError("Sicherungsname bereits verwendet")
    if not project.compose("ps", "-q", "db", capture=True):
        raise RuntimeError("Laufende Installation erforderlich")
    verify_schema(project, source)
    for file in backup.CONFIG:
        if not (source / file).is_file() or (source / file).is_symlink():
            raise ValueError("Bisherige Konfiguration unvollständig")
    lock(project)
    drain(project)
    installation = query(project, "select id from installation")
    baseline = query(project, "select count(*) from execution")
    project.compose("--profile", "browser", "stop")
    backup.save(project.name, folder, source)
    previous = backup.verify(folder)
    # Alten Digest gegen Entfernen beim Wechsel der Markierung schützen.
    backup.docker("tag", previous["image"], project.name + ":before-" + folder.name)
    backup.docker("tag", image, project.name + ":runner")
    project.pinned = True
    project.start()
    if (
        query(project, "select id from installation") != installation
        or query(project, "select count(*) from execution") != baseline
    ):
        raise RuntimeError("Identität oder Startanzahl verändert")
    verify_schema(project, dev.ROOT)
    unlock(project)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", choices=dev.DEMOS)
    parser.add_argument("archive", nargs="?")
    parser.add_argument(
        "--previous",
        required=True,
        type=Path,
        help="Verzeichnis des vorherigen Programmstands",
    )
    parser.add_argument(
        "--release",
        action="store_true",
        help="Nach manueller Prüfung die Startsperre der bisherigen Version lösen",
    )
    args = parser.parse_args()
    if args.release:
        if args.archive:
            parser.error("Freigabe ohne Archivnamen ausführen")
        return release(dev.Project(args.project), args.previous.resolve())
    if not args.archive or not re.fullmatch("[a-z0-9][a-z0-9_-]{0,62}", args.archive):
        parser.error("Einfachen Archivnamen angeben")
    os.umask(0o077)
    root = dev.VAULT / "backups"
    root.mkdir(mode=0o700, parents=True, exist_ok=True)
    dev.build()
    update(
        dev.Project(args.project),
        root / args.archive,
        "aitf-app:1",
        args.previous.resolve(),
    )


if __name__ == "__main__":
    try:
        main()
    except (ValueError, RuntimeError, OSError, subprocess.CalledProcessError) as exc:
        sys.exit(
            "Update abgebrochen. Sperre und letzten Sicherungsstand prüfen. " + str(exc)
        )
