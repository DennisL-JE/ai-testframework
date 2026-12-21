from pathlib import Path

ROBOT_LISTENER_API_VERSION = 3


STEPS = frozenset(
    {
        "Nummer prüfen",
        "Auskunft prüfen",
        "Auftragsfeld prüfen",
        "Auftrag anlegen",
        "Buchung bestätigen",
        "Löschung prüfen",
    }
)


def start_keyword(data, result):
    if data.name in STEPS:
        with Path("/work/steps").open("a") as handle:
            handle.write(data.name + "\n")
