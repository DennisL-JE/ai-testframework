"""Docker-CLI-Brücke. Nur die festgelegte lokale Referenz ist startbar."""

import json
import re
import subprocess
import sys
from uuid import UUID


def sandbox(project, image, key):
    if not re.fullmatch(
        r"aitf-(m0[1-8]|check-[a-f0-9]{8})", project
    ) or not re.fullmatch(r"sha256:[a-f0-9]{64}", image):
        raise ValueError("Unbekanntes Profil")
    key = str(UUID(key))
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
    ]


def validation_command(project, image, job):
    key = str(UUID(job["validation"]))
    if job != {"validation": key, "profile": "validation", "image": image}:
        raise ValueError("Prüfung abgewiesen")
    return sandbox(project, image, key) + [
        "--mount",
        f"type=volume,src={project}_jobs,dst=/input,volume-subpath={key},readonly",
        image,
        "python",
        "-m",
        "apps.runner.validate",
    ]


def command(project, image, job):
    key = str(UUID(job["execution"]))
    if job == {
        "execution": key,
        "profile": "guided",
        "scenario": "mfa",
        "image": image,
    }:
        args = sandbox(project, image, key)
        args[args.index("none")] = project + "_simulation"
        return args + [
            "--mount",
            f"type=volume,src={project}_jobs,dst=/work,volume-subpath={key}",
            "--mount",
            f"type=volume,src={project}_jobs,dst=/input,volume-subpath={key}/source,readonly",
            "-e",
            "SCENARIO=mfa",
            "-e",
            "GUIDED_ID=" + key,
            image,
            "python",
            "-m",
            "apps.runner.gateway",
        ]
    if job.get("profile") in ("catalog", "booking") and job == {
        "execution": key,
        "profile": job["profile"],
        "scenario": "normal",
        "image": image,
    }:
        args = sandbox(project, image, key)
        args[args.index("none")] = project + "_simulation"
        return args + [
            "--mount",
            f"type=volume,src={project}_jobs,dst=/work,volume-subpath={key}",
            "--mount",
            f"type=volume,src={project}_jobs,dst=/input,volume-subpath={key}/source,readonly",
            image,
            "python",
            "-m",
            "apps.runner." + job["profile"],
        ]
    if job != {
        "execution": key,
        "profile": "demo",
        "scenario": job["scenario"],
        "image": image,
    } or job["scenario"] not in (
        "normal",
        "mfa",
        "missing",
        "customer-missing",
        "no-detail",
        "empty",
        "warning",
        "wrong-object",
    ):
        raise ValueError("Auftrag abgewiesen")
    return sandbox(project, image, key) + [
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


def main(project, worker, image, mode):
    module = {"regular": "apps.worker.queue", "validation": "apps.worker.validation"}[
        mode
    ]
    if not re.fullmatch("[a-f0-9]{64}", worker):
        raise ValueError("Worker unbekannt")
    with subprocess.Popen(
        ["docker", "exec", "-i", worker, "python", "-m", module, image],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        text=True,
    ) as channel:
        assert channel.stdout and channel.stdin
        for raw in channel.stdout:
            job = json.loads(raw)
            if mode == "validation" and job.get("profile") == "validation":
                args = validation_command(project, image, json.loads(raw))
                try:
                    proc = subprocess.run(
                        args,
                        stdin=subprocess.DEVNULL,
                        timeout=75,
                        capture_output=True,
                        check=False,
                        text=True,
                    )
                    verdict = proc.stdout.strip()
                    if verdict not in {"dryrun", "policy", "lint", "passed"} or (
                        proc.returncode == 0
                    ) != (verdict == "passed"):
                        verdict = "error"
                except subprocess.TimeoutExpired:
                    subprocess.run(["docker", "stop", "-t", "2", args[5]], check=False)
                    verdict = "error"
                channel.stdin.write(verdict + "\n")
                channel.stdin.flush()
                continue
            if mode == "validation" and job.get("profile") not in ("catalog", "guided"):
                raise ValueError("Unbekanntes Probenprofil")
            budget = job.pop("budget")
            if type(budget) is not int or not 1 <= budget <= 691200:
                raise ValueError("Unzulässige Dauer")
            args = command(project, image, job)
            with subprocess.Popen(
                args, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL
            ) as runner:
                try:
                    result = runner.wait(timeout=budget + 45)
                except subprocess.TimeoutExpired:
                    subprocess.run(["docker", "stop", "-t", "2", args[5]], check=False)
                    result = 1
            channel.stdin.write("ok\n" if result == 0 else "failed\n")
            channel.stdin.flush()


if __name__ == "__main__":
    main(*sys.argv[1:])
