"""Lokale Entwicklung und Prüfung ohne Python-Pakete auf dem Host."""

import argparse
import json
import os
import secrets
import shutil
import socket
import subprocess
import sys
from pathlib import Path
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
VAULT = Path.home() / ".aitf"
IMAGES = {
    "tools": "Dockerfile",
    "web": "Webfile",
    "app": "Appfile",
    "embedding": "Embeddingfile",
}
TASKS = [
    "T01",
    "T02",
    "T03",
    "T04",
    "T05",
    "T06",
    "T07",
    "T08",
    "T09",
    "T10",
    "T11",
    "T12",
    "T13",
    "T14",
    "T15",
    "T16",
    "T17",
    "T18",
    "T19",
    "T21",
    "T22",
    "T23",
    "T24",
    "T25",
    "T27",
    "T28",
    "T29",
    "T30",
    "T32",
]
DEMOS: list[str] = ["M01", "M02", "M03", "M04", "M05", "M06", "M07", "M08"]


def run(*args, capture=False, **kwargs):
    result = subprocess.run(
        args,
        check=True,
        text=True,
        cwd=ROOT,
        stdout=subprocess.PIPE if capture else None,
        **kwargs,
    )
    return (result.stdout or "").strip()


def free_port(preferred=8080):
    with socket.socket() as sock:
        try:
            sock.bind(("127.0.0.1", preferred))
        except OSError:
            sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def doctor():
    print(
        sys.version,
        "Freier Speicher (GiB)",
        shutil.disk_usage(ROOT).free // 2**30,
        "Port",
        free_port(),
    )
    if sys.version_info < (3, 9):  # noqa: UP036
        sys.exit("Python ab 3.9 erforderlich")
    run("git", "--version")
    run("docker", "compose", "version")
    print(
        "Docker-RAM (GiB)",
        int(run("docker", "info", "--format", "{{.MemTotal}}", capture=True)) / 2**30,
    )
    for image in [f"aitf-{k}:1" for k in IMAGES] + [
        line.split()[1]
        for line in (ROOT / "deploy/compose.yaml").read_text().splitlines()
        if "image:" in line and "sha256:" in line
    ]:
        try:
            run(
                "docker",
                "image",
                "inspect",
                image,
                "--format",
                "{{.Id}}",
                capture=True,
                stderr=subprocess.DEVNULL,
            )
            print(image, "vorhanden")
        except subprocess.CalledProcessError:
            print(image, "fehlt, mit setup bereitstellen")


def build():
    for name, file in IMAGES.items():
        run(
            "docker", "build", "-q", "-t", f"aitf-{name}:1", "-f", f"deploy/{file}", "."
        )


class Project:
    def __init__(self, name):
        self.name = "aitf-" + name.lower()
        self.vault = VAULT / self.name
        self.vault.mkdir(mode=0o700, parents=True, exist_ok=True)
        self.port = 8080
        self.mb_port = 3000
        self.pinned = False

    def compose(self, *args, **kwargs):
        return run(
            "docker",
            "compose",
            "--env-file",
            os.devnull,
            "-f",
            "deploy/compose.yaml",
            "-p",
            self.name,
            *args,
            env=dict(
                os.environ,
                PORT=str(self.port),
                MB_PORT=str(self.mb_port),
                VAULT=str(self.vault),
                CHECK_REQUESTS="1" if self.name.startswith("aitf-check-") else "0",
            ),
            **kwargs,
        )

    def start(self):
        for key in [
            "db",
            "mb",
            "model_key",
            "source_reader",
            "recorder_key",
            "vector_key",
            "jira_reader",
            "jira_writer",
            "mb_admin",
            "mb_reader",
            "reporting",
            "encryption",
            "session",
            "admin",
            "sap",
            "team",
        ]:
            path = self.vault / key
            if not path.exists():
                with os.fdopen(
                    os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w"
                ) as f:
                    f.write(
                        ("Aa2!" if key.startswith("mb_") else "")
                        + secrets.token_urlsafe(32)
                    )
        current = self.compose("ps", "-q", "proxy", capture=True)
        if current:
            self.port = int(
                self.compose("port", "proxy", "8000", capture=True).split(":")[-1]
            )
        else:
            self.port = free_port(0 if self.name.startswith("aitf-check-") else 8080)
        if self.compose("ps", "-q", "reportproxy", capture=True):
            self.mb_port = int(
                self.compose("port", "reportproxy", "3000", capture=True).split(":")[-1]
            )
        else:
            self.mb_port = free_port(0 if self.name.startswith("aitf-check-") else 3000)
            while self.mb_port == self.port:
                self.mb_port = free_port(0)
        if not self.pinned:
            run("docker", "tag", "aitf-app:1", self.name + ":runner")
            self.pinned = True
        self.compose("up", "-d", "--wait", "--wait-timeout", "240")
        self.compose("exec", "-T", "api", "python", "-m", "apps.api.reporting")
        self.compose("up", "-d", "--no-deps", "--wait", "reportproxy")
        self.compose(
            "exec",
            "-T",
            "reportproxy",
            "cp",
            "/data/caddy/pki/authorities/local/root.crt",
            "/trust/root.crt",
        )
        self.compose("exec", "-T", "reportproxy", "chmod", "644", "/trust/root.crt")
        self.compose("exec", "-T", "accounts", "python", "-m", "apps.accounts")
        worker = self.compose("ps", "-q", "worker", capture=True)
        image = run("docker", "inspect", worker, "--format", "{{.Image}}", capture=True)
        with (self.vault / "starter.log").open("a") as log:
            for mode in ("regular", "validation"):
                subprocess.Popen(
                    [
                        sys.executable,
                        str(ROOT / "tools/starter.py"),
                        self.name,
                        worker,
                        image,
                        mode,
                    ],
                    stdin=subprocess.DEVNULL,
                    stdout=log,
                    stderr=log,
                    start_new_session=True,
                )
        url = f"http://127.0.0.1:{self.port}"
        with urlopen(url + "/api/v1/health", timeout=5) as r:
            assert json.load(r)["ready"]
        print(
            url,
            "Zugang",
            self.vault,
            "Protokoll über Docker Desktop /",
            self.name,
            flush=True,
        )


def validate(tag):
    from uuid import uuid4

    from starter import sandbox

    image = run("docker", "image", "inspect", tag, "--format", "{{.Id}}", capture=True)
    args = sandbox("aitf-check-" + secrets.token_hex(4), image, str(uuid4()))
    for folder in ["catalog", "resources", "suites"]:
        src = ROOT / "examples" / folder
        if src.is_symlink():
            raise RuntimeError("Symbolische Quelle abgewiesen")
        args += ["--mount", f"type=bind,src={src},dst=/input/{folder},readonly"]
    run(*args, image, "python", "-m", "apps.runner.validate")


def probe_network(project):
    from uuid import uuid4

    from starter import sandbox

    image = run(
        "docker",
        "image",
        "inspect",
        project + ":runner",
        "--format",
        "{{.Id}}",
        capture=True,
    )
    args = sandbox(project, image, str(uuid4()))
    args[args.index("none")] = project + "_simulation"
    run(
        *args,
        image,
        "python",
        "-c",
        """import os, socket, urllib.request
assert os.getuid()==1000 and not os.path.exists('/run/secrets/db') and not os.path.exists('/var/run/docker.sock')
assert urllib.request.urlopen('http://qs-a:8000/orders/4711',timeout=3).status==200
for name in ('db','api','production.invalid'):
    try:
        socket.getaddrinfo(name,8000)
    except socket.gaierror:
        continue
    raise AssertionError(name)
print('CREATE-013-A01 QS-A erreichbar, keine Portal- oder Produktivverbindung')
""",
    )


def check_offline(root):
    """Eigenes Git-Repository ohne Portal, Compose-Netz oder Zugangsdaten."""
    from robot_cli import execute

    repo = root / "repo"
    results = root / "results"
    shutil.copytree(ROOT / "examples", repo)
    command = ["git", "-C", str(repo), "-c", "core.hooksPath=/dev/null"]
    run(*command, "init", "-q", "-b", "main")
    run(*command, "add", ".")
    run(
        *command,
        "-c",
        "user.name=Prüfung",
        "-c",
        "user.email=local@localhost",
        "commit",
        "-qm",
        "Lokale Referenz",
    )
    revision = run(*command, "rev-parse", "HEAD", capture=True)
    for suite in (
        "order-read",
        "order-demo",
        "stock",
        "sales-orders",
        "customers",
        "order-create",
    ):
        area = "Auswahl-B" if suite == "customers" else "Auswahl-A"
        if execute(repo, revision, suite, area, "aitf-app:1", results / suite):
            raise RuntimeError("CLI-Prüfung fehlgeschlagen · " + suite)
    try:
        execute(
            repo,
            revision,
            "unbekannt",
            "Auswahl-A",
            "aitf-app:1",
            results / "unbekannt",
        )
    except RuntimeError:
        pass
    else:
        raise RuntimeError("Unbekannte Suite angenommen")
    (results / "commit").write_text(revision)
    return ["-v", str(results) + ":/cli-check:ro"]


def check(task):
    project = Project("check-" + secrets.token_hex(4))
    cli = ROOT / ".local" / project.name
    try:
        volumes = check_offline(cli) if task >= "T12" else []
        project.start()

        def identity():
            return project.compose(
                "exec",
                "-T",
                "db",
                "psql",
                "-U",
                "portal",
                "-Atc",
                "SELECT id FROM installation",
                capture=True,
            )

        if task >= "T06":
            validate(project.name + ":runner")
            probe_network(project.name)
        before = identity()
        project.compose("stop", "worker", "api", "db")
        project.start()
        if not before or before != identity():
            raise RuntimeError("Installationskennung verändert")
        project.compose(
            "run",
            "--rm",
            "--no-deps",
            "tests",
            "sh",
            "-ec",
            "ruff format --check apps tests tools demo packages && ruff check apps tests tools demo packages && mypy --cache-dir=/tmp/types --ignore-missing-imports --explicit-package-bases apps demo packages tools && uv pip check --system",
        )
        if task >= "T23":
            run(
                "docker",
                "run",
                "--rm",
                "--init",
                "--network",
                "none",
                project.name + ":runner",
                "python",
                "tests/codegen_probe.py",
            )
        if task >= "T18":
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
        from faults import loss, restart

        with (
            loss(project.name, cli, task >= "T16") as control,
            restart(project.name, cli, task >= "T30") as probe,
        ):
            project.compose(
                "run",
                "--rm",
                "--no-deps",
                *volumes,
                *control,
                *probe,
                "tests",
                "python",
                "-m",
                "pytest",
                "-p",
                "no:cacheprovider",
                "-s",
                "-q",
                *[f"tests/test_{t}.py" for t in TASKS[: TASKS.index(task) + 1]],
            )
        if task >= "T15":
            remaining = run(
                "docker",
                "ps",
                "-a",
                "--filter",
                "name=" + project.name + "-rf-",
                "--format",
                "{{.Names}}",
                capture=True,
            )
            if remaining:
                raise RuntimeError("Runner nach Abschluss noch vorhanden")
        if task >= "T29":
            import tempfile

            from backup import save

            project.compose("--profile", "browser", "stop")
            with tempfile.TemporaryDirectory(dir=VAULT) as temp:
                save(project.name, Path(temp) / "snapshot")
    finally:
        if cli.is_dir():
            shutil.rmtree(cli)
        # Nur die isolierten Läufe des gerade erzeugten Testprojekts beenden.
        for name in run(
            "docker", "ps", "--format", "{{.Names}}", capture=True
        ).splitlines():
            if name.startswith(project.name + "-rf-"):
                run("docker", "stop", "-t", "2", name)
        project.compose("--profile", "browser", "down", "-v")
        shutil.rmtree(project.vault)
        if project.pinned:
            run("docker", "image", "rm", project.name + ":runner")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("doctor")
    commands.add_parser("setup")
    commands.add_parser("validate")
    for name in ["demo", "stop", "verify", "check", "authorize"]:
        commands.add_parser(name).add_argument(
            "target",
            choices=(
                [f"T{i:02}" for i in range(1, 33)]
                if name == "check"
                else [f"M{i:02}" for i in range(1, 9)]
                + (["all"] if name == "verify" else [])
            ),
        )
    args = parser.parse_args()
    action = args.command
    target = getattr(args, "target", "M01")
    if action == "doctor":
        return doctor()
    if action == "authorize":
        if target not in DEMOS:
            sys.exit("Unbekannte Demo")
        return Project(target).compose(
            "run",
            "-T",
            "--rm",
            "--no-deps",
            "-v",
            "aitf-" + target.lower() + "_report_secrets:/report-secrets",
            "tests",
            "python",
            "-m",
            "tools.mb_authorize",
        )
    if action == "stop":
        return Project(target).compose("--profile", "browser", "stop")
    if action == "verify":
        missing = [f"M{i:02}" for i in range(1, 9) if f"M{i:02}" not in DEMOS]
        print("Offen", *missing)
        if not DEMOS or target in missing:
            sys.exit("Vorführung noch nicht verfügbar")
    if action == "check" and target not in TASKS:
        sys.exit("Prüfung noch nicht verfügbar")
    if action == "demo" and target not in DEMOS:
        sys.exit("Vorführung noch nicht verfügbar")
    build()
    if action == "validate":
        validate("aitf-app:1")
    elif action == "check":
        check(target)
    elif action == "verify":
        for demo in DEMOS:
            check("T19" if demo == "M05" else f"T{4 * int(demo[1:]):02}")
            if demo == target:
                break
    else:
        Project(target).start()
        if target >= "M03":
            print(
                "Eigenständige Prüfung aus dem Projektverzeichnis · python3 tools/robot_cli.py order-demo"
            )


if __name__ == "__main__":
    try:
        main()
    except (subprocess.CalledProcessError, OSError, RuntimeError) as exc:
        sys.exit(
            f"Fehler – {exc}. Docker Desktop, Compose, Git, Speicher und Dienstprotokolle prüfen."
        )
