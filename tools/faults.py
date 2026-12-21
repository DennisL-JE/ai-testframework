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
