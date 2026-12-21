"""Zustandsvertrag für die lokale Wiedergabe gespeicherter Folgen."""

from enum import StrEnum


class State(StrEnum):
    PLANNED = "Geplant"
    WAITING = "Wartend"
    RUNNING = "Laufend"
    FINISHED = "Abgeschlossen"
    ABORTED = "Abgebrochen"
    MISSED = "Verpasst"
    BLOCKED = "Blockiert"


PRESTART = {State.RUNNING, State.ABORTED, State.MISSED, State.BLOCKED}
EDGES = {
    State.PLANNED: PRESTART | {State.WAITING},
    State.WAITING: PRESTART,
    State.RUNNING: {State.FINISHED, State.ABORTED},
}


def transition(current: State, target: State) -> State:
    if target not in EDGES.get(current, set()):
        raise ValueError("Unzulässiger Zustandswechsel")
    return target


def aggregate(states):
    values = set(map(State, states))
    if not values:
        raise ValueError("Leerer Plan")
    if State.RUNNING in values:
        return State.RUNNING
    if values == {State.PLANNED}:
        return State.PLANNED
    if values & {State.PLANNED, State.WAITING}:
        return State.WAITING
    return next(
        s
        for s in (State.ABORTED, State.FINISHED, State.MISSED, State.BLOCKED)
        if s in values
    )


def replay(entry, events, start):
    current = State.PLANNED
    result = None
    for target in map(State, events):
        if target == current:
            continue
        current = transition(current, target)
        if current == State.RUNNING:
            result = start(entry)
    return entry.execution_id, current, result
