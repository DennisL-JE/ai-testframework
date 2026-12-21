from pathlib import Path

ROBOT_LISTENER_API_VERSION = 3


def start_keyword(data, result):
    if data.name in {"Nummer prüfen", "Auskunft prüfen"}:
        with Path("/work/steps").open("a") as handle:
            handle.write(data.name + "\n")
