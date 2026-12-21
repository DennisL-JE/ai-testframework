"""Einmaliger Ausfall ausschließlich im zufällig benannten Wegwerfprojekt."""

import re
import subprocess
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from threading import Event
from uuid import UUID


@contextmanager
def loss(project, root, enabled):
    if not enabled:
        yield []
        return
    if not re.fullmatch(r"aitf-check-[a-f0-9]{8}", project):
        raise ValueError("Ausfallprobe nur im Prüfprojekt")
    folder = root / "fault"
    folder.mkdir(parents=True)
    done = Event()

    def inject():
        marker = folder / "terminate"
        while not done.wait(0.1):
            if not marker.is_file() or marker.is_symlink():
                continue
            key = str(UUID(marker.read_text()))
            name = project + "-rf-" + key
            target = subprocess.check_output(
                [
                    "docker",
                    "inspect",
                    "--type",
                    "container",
                    "--format",
                    "{{.Id}} {{.Name}}",
                    name,
                ],
                text=True,
            ).split()
            if (
                len(target) != 2
                or target[1] != "/" + name
                or not re.fullmatch("[a-f0-9]{64}", target[0])
            ):
                raise RuntimeError("Prüfcontainer nicht identifiziert")
            subprocess.run(["docker", "kill", target[0]], check=True, timeout=10)
            print("Ausfallprobe", project, "RF-Prozess beendet", flush=True)
            return True
        return False

    with ThreadPoolExecutor(max_workers=1) as executor:
        future = executor.submit(inject)
        try:
            yield ["-v", str(folder) + ":/fault"]
        finally:
            done.set()
        if not future.result():
            raise RuntimeError("Ausfallprobe nicht ausgelöst")


@contextmanager
def restart(project, root, enabled):
    import time

    if not enabled:
        yield []
        return
    if not re.fullmatch(r"aitf-check-[a-f0-9]{8}", project):
        raise ValueError("Kein Testprojekt")
    directory = root / "recovery"
    directory.mkdir(parents=True)
    done = Event()

    def inspect():
        data = subprocess.check_output(
            [
                "docker",
                "inspect",
                "--type",
                "container",
                "--format",
                '{{.Id}} {{.Name}} {{index .Config.Labels "com.docker.compose.project"}} {{index .Config.Labels "com.docker.compose.service"}} {{.RestartCount}} {{.State.Health.Status}}',
                project + "-api-1",
            ],
            text=True,
        ).split()
        if (
            len(data) != 6
            or not re.fullmatch("[0-9a-f]{64}", data[0])
            or data[1:4] != ["/" + project + "-api-1", project, "api"]
        ):
            raise RuntimeError("Unbekannter Dienst")
        return data[0], int(data[4]), data[5]

    def interrupt():
        marker = directory / "check"
        while not done.wait(0.1):
            if not marker.is_file() or marker.is_symlink():
                continue
            identity, count, status = inspect()
            if status != "healthy":
                raise RuntimeError("Dienst war nicht bereit")
            subprocess.run(
                [
                    "docker",
                    "exec",
                    identity,
                    "python",
                    "-c",
                    "import os,signal;os.kill(1,signal.SIGTERM)",
                ],
                check=True,
                timeout=10,
            )
            until = time.monotonic() + 45
            while time.monotonic() < until:
                current, number, state = inspect()
                if current == identity and number > count and state == "healthy":
                    (directory / "verified").write_text(str(number - count))
                    print(
                        "NFR-009-A01",
                        project,
                        "Neustarts",
                        number - count,
                        "healthy",
                        flush=True,
                    )
                    return True
                time.sleep(0.3)
            raise RuntimeError("Neustart nicht beobachtet")
        return False

    with ThreadPoolExecutor(max_workers=1) as pool:
        future = pool.submit(interrupt)
        try:
            yield ["-v", str(directory) + ":/recovery"]
        finally:
            done.set()
        if not future.result():
            raise RuntimeError("Neustartprobe nicht ausgelöst")
