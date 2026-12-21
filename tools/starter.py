"""Docker-CLI-Brücke. Nur die festgelegte lokale Referenz ist startbar."""

import json
import re
import subprocess
import sys
from uuid import UUID


def command(project, image, job):
    if not re.fullmatch(
        r"aitf-(m0[1-8]|check-[a-f0-9]{8})", project
    ) or not re.fullmatch(r"sha256:[a-f0-9]{64}", image):
        raise ValueError("Unbekanntes Profil")
    key = str(UUID(job["execution"]))
    if job != {
        "execution": key,
        "profile": "demo",
        "scenario": job["scenario"],
        "image": image,
    } or job["scenario"] not in ("normal", "mfa", "missing"):
        raise ValueError("Auftrag abgewiesen")
    return [
        "docker",
        "run",
        "--rm",
        "--init",
        "--name",
        project + "-rf-" + key,
        "--network",
        "none",
        "--user",
        "1000:1000",
        "--read-only",
        "--tmpfs",
        "/tmp:rw,nosuid,nodev,size=512m",
        "--cap-drop",
        "ALL",
        "--security-opt",
        "no-new-privileges",
        "--pids-limit",
        "256",
        "--memory",
        "1400m",
        "--cpus",
        "2",
        "--shm-size",
        "512m",
        "--log-driver",
        "none",
        "--mount",
        f"type=volume,src={project}_jobs,dst=/work,volume-subpath={key}",
        "-e",
        "SITE=QS-A",
        "-e",
        "SCENARIO=" + job["scenario"],
        "-e",
        "LOGIN_SECONDS=20",
        image,
        "python",
        "-m",
        "apps.runner.gateway",
    ]


def main(project, worker, image):
    if not re.fullmatch("[a-f0-9]{64}", worker):
        raise ValueError("Worker unbekannt")
    with subprocess.Popen(
        ["docker", "exec", "-i", worker, "python", "-m", "apps.worker.queue", image],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        text=True,
    ) as channel:
        assert channel.stdout and channel.stdin
        for raw in channel.stdout:
            args = command(project, image, json.loads(raw))
            with subprocess.Popen(
                args, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL
            ) as runner:
                try:
                    result = runner.wait(timeout=100)
                except subprocess.TimeoutExpired:
                    subprocess.run(["docker", "stop", "-t", "2", args[5]], check=False)
                    result = 1
            channel.stdin.write("ok\n" if result == 0 else "failed\n")
            channel.stdin.flush()


if __name__ == "__main__":
    main(*sys.argv[1:])
