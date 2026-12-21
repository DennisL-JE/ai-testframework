"""Reine Startentscheidung mit Datenherkunft je Lauf und Variante."""

from dataclasses import dataclass, field
from graphlib import CycleError, TopologicalSorter
from typing import Literal, Protocol
from uuid import UUID

from pydantic import Field, model_validator

from .state import State
from .variants import Key, Model

OUTPUTS = {"order-read": ("NUMBER",), "order-demo": ("NUMBER", "CUSTOMER")}
FieldName = Literal["NUMBER", "CUSTOMER"]


class Binding(Model):
    target: FieldName
    policy: Literal["own", "prefer", "require"] = "prefer"
    source: Key | None = None
    output: FieldName | None = None


class Node(Model):
    suite: Key
    predecessors: tuple[Key, ...] = ()
    inputs: tuple[Binding, ...] = ()


class Suggestions(Protocol):
    def suggest(self, node: Node, field: FieldName) -> list[tuple[str, str]]: ...


def bind(node, link):
    if link.policy == "own":
        if link.source or link.output:
            raise ValueError("Eigene Daten benötigen keine Quelle")
        return link
    choices = [
        (suite, output)
        for suite in node.predecessors
        for output in OUTPUTS.get(suite, ())
        if output == link.target
        and (not link.source or link.source == suite)
        and (not link.output or link.output == output)
    ]
    if len(choices) != 1:
        raise ValueError(
            "Quelle für "
            + node.suite
            + " · "
            + link.target
            + " nicht eindeutig. Suite und Feld auswählen."
        )
    source, output = choices[0]
    return link.model_copy(update={"source": source, "output": output})


class Graph(Model):
    key: Key
    title: str = Field(min_length=1, max_length=80)
    nodes: tuple[Node, ...] = Field(min_length=1, max_length=40)

    @model_validator(mode="after")
    def check(self):
        edges = {n.suite: n.predecessors for n in self.nodes}
        if len(edges) != len(self.nodes):
            raise ValueError("Suite mehrfach gewählt")
        for n in self.nodes:
            if not set(n.predecessors) <= edges.keys() or len(
                set(n.predecessors)
            ) != len(n.predecessors):
                raise ValueError("Unbekannte oder doppelte Abhängigkeit")
            if len({link.target for link in n.inputs}) != len(n.inputs):
                raise ValueError("Mehrere Quellen für dasselbe Zielfeld")
        try:
            TopologicalSorter(edges).prepare()
        except CycleError as error:
            raise ValueError("Zyklus · " + " → ".join(error.args[1])) from None
        for n in self.nodes:
            for link in n.inputs:
                bind(n, link)
        return self

    def normalized(self):
        return self.model_copy(
            update={
                "nodes": tuple(
                    n.model_copy(
                        update={"inputs": tuple(bind(n, link) for link in n.inputs)}
                    )
                    for n in self.nodes
                )
            }
        )


@dataclass(frozen=True)
class Result:
    run: UUID
    variant: str
    suite: str
    execution: UUID
    state: State
    verdict: str | None = None
    outputs: dict[str, str] = field(default_factory=dict)
    cause: UUID | None = None
    reason: str | None = None


@dataclass(frozen=True)
class Value:
    target: str
    value: str
    source: UUID | None = None
    output: str | None = None


@dataclass(frozen=True)
class Decision:
    state: State
    cause: UUID | None = None
    reason: str | None = None
    values: tuple[Value, ...] = ()


def decide(
    node: Node, run: UUID, variant: str, results: list[Result], own: dict[str, str]
) -> Decision:
    available = [
        r
        for r in results
        if r.run == run and r.variant == variant and r.suite in node.predecessors
    ]
    rows = {r.suite: r for r in available}
    if len(rows) != len(available):
        raise ValueError("Mehrfacher Vorgängerstand")
    waiting = False
    for suite in node.predecessors:
        row = rows.get(suite)
        if not row or row.state in {State.PLANNED, State.WAITING, State.RUNNING}:
            waiting = True
        elif row.state != State.FINISHED or row.verdict != "PASS":
            return Decision(
                State.BLOCKED,
                row.cause or row.execution,
                row.reason or f"{suite} · {row.verdict or row.state}",
            )
    inputs = []
    for raw in node.inputs:
        link = bind(node, raw)
        source = rows.get(link.source or "")
        name = link.output or ""
        if source and source.state == State.FINISHED and source.outputs.get(name):
            inputs.append(
                Value(link.target, source.outputs[name], source.execution, name)
            )
        elif source and source.state == State.FINISHED and link.policy == "require":
            return Decision(
                State.BLOCKED,
                source.execution,
                f"{source.suite} · Pflichtfeld {name} fehlt",
            )
        else:
            inputs.append(Value(link.target, own[link.target]))
    return (
        Decision(State.PLANNED)
        if waiting
        else Decision(State.WAITING, values=tuple(inputs))
    )
