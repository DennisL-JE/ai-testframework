import json
import subprocess
from typing import Annotated, Literal
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException
from leitstand_rf.plan import Entry, Plan
from leitstand_rf.scopes import OUTPUTS, Graph, Node, Suggestions
from leitstand_rf.variants import Choice, Model, select
from psycopg.types.json import Jsonb
from pydantic import ValidationError

from . import operations
from .catalog import REMOTE, SHA, checkout, git
from .executions import event
from .identity import User, admin, audit, current
from .parameters import read
from .profiles import profile
from .releases import active
from .storage import connect

router = APIRouter(prefix="/api/v1/scopes")


class Save(Model):
    parent: SHA
    key: str
    title: str
    nodes: tuple[Node, ...]


class Start(Model):
    request_id: UUID
    revision: SHA
    settings_revision: SHA
    selection: Choice
    scenario: Literal["normal", "omit", "missing", "customer-missing", "mfa"] = "normal"


def load():
    revision = git(REMOTE, "rev-parse", "refs/heads/scopes")
    graphs = [
        Graph.model_validate(row).normalized()
        for row in json.loads(git(REMOTE, "show", revision + ":scopes.json"))
    ]
    return {"revision": revision, "graphs": graphs, "outputs": OUTPUTS}


@router.get("")
def scopes(user: Annotated[User, Depends(current)]) -> dict:
    return load()


@router.put("")
def save(data: Save, user: Annotated[User, Depends(admin)]) -> dict:
    try:
        graph = Graph.model_validate(data.model_dump(exclude={"parent"})).normalized()
    except ValidationError as exc:
        error = exc.errors()[0]["msg"]
        raise HTTPException(
            422,
            error.removeprefix("Value error, ")
            if error.startswith("Value error, ")
            else "Ungültiger Scope",
        ) from None
    with connect() as db:
        db.execute("select pg_advisory_xact_lock(15314)")
        old = load()
        if old["revision"] != data.parent:
            raise HTTPException(409, "Scope geändert. Bitte neu laden.")
        for node in graph.nodes:
            active(db, node.suite)
        graphs = {g.key: g for g in old["graphs"]}
        if graphs.get(graph.key) == graph:
            raise HTTPException(409, "Keine Änderung")
        graphs[graph.key] = graph
        with checkout(data.parent) as root:
            (root / "scopes.json").write_text(
                json.dumps(
                    [g.model_dump(mode="json") for g in graphs.values()],
                    ensure_ascii=False,
                    indent=2,
                )
                + "\n"
            )
            git(root, "add", "scopes.json")
            git(
                root,
                "-c",
                "user.name=" + user.name,
                "-c",
                "user.email=portal@localhost",
                "commit",
                "-qm",
                "Scope " + graph.key,
            )
            revision = git(root, "rev-parse", "HEAD")
            try:
                git(root, "push", "-q", "origin", "HEAD:refs/heads/scopes")
            except subprocess.CalledProcessError:
                raise HTTPException(409, "Git-Konflikt") from None
        snapshot = load()
        if snapshot["revision"] != revision:
            raise HTTPException(409, "Scope nicht bestätigt")
        audit(db, user.name, "Scope gespeichert", revision)
        return snapshot


def ticket(db, run):
    return {
        "run_id": run,
        "entries": list(
            db.execute(
                "select execution_id,suite_id,variant_id from execution where run_id=%s order by suite_id",
                (run,),
            )
        ),
    }


@router.post("/{key}/start", status_code=202)
def start(key: str, data: Start, user: Annotated[User, Depends(current)]) -> dict:
    return submit(key, data, user)


def submit(key, data, user, parent=None):
    with connect() as db:
        db.execute("select pg_advisory_xact_lock(15314)")
        body = {"key": key, **data.model_dump(mode="json")}
        if parent:
            body["previous"] = str(parent)
        existing = db.execute(
            "select run_id,body from scope_run where actor=%s and request_id=%s",
            (user.name, data.request_id),
        ).fetchone()
        if existing:
            if existing["body"] != body:
                raise HTTPException(409, "Startschlüssel bereits vergeben")
            return ticket(db, existing["run_id"])
        if db.execute(
            "select 1 from execution where actor=%s and request_id=%s",
            (user.name, data.request_id),
        ).fetchone():
            raise HTTPException(409, "Startschlüssel bereits vergeben")
        scope = load()
        graph = next((g for g in scope["graphs"] if g.key == key), None)
        if not graph or data.revision != scope["revision"]:
            raise HTTPException(409, "Scope geändert oder nicht verfügbar")
        db.execute("select pg_advisory_xact_lock(15320)")
        revision, config = read()
        if data.settings_revision != revision:
            raise HTTPException(409, "Parameterstand geändert")
        releases = {n.suite: active(db, n.suite) for n in graph.nodes}
        apps = sorted(
            {app for record in releases.values() for app in record["manifest"]["apps"]}
        )
        if not user.allowed(apps):
            raise HTTPException(403, "Nicht alle Anwendungen des Scopes zugeordnet")
        try:
            inputs = select(config, revision, data.selection, apps)
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from None
        entries = tuple(
            Entry(
                suite_id=suite, variant_id=data.selection.identity, commit=r["revision"]
            )
            for suite, r in releases.items()
        )
        plan = Plan(
            limits=profile(db), entries=entries, commit=data.revision, inputs=inputs
        )
        db.execute(
            "insert into scope_run values(%s,%s,%s,%s,%s,%s)",
            (
                plan.run_id,
                user.name,
                data.request_id,
                data.revision,
                Jsonb(graph.model_dump(mode="json")),
                Jsonb(body),
            ),
        )
        for entry in entries:
            first = entry.suite_id == "order-read"
            scenario = (
                data.scenario
                if first and data.scenario not in ("omit", "normal")
                else "normal"
            )
            db.execute(
                "insert into execution(execution_id,run_id,suite_id,variant_id,actor,scenario,request_id,plan,state,apps,decision_id,selection,requested_revision,omit_output) values(%s,%s,%s,%s,%s,%s,%s,%s,'Geplant',%s,%s,%s,%s,%s)",
                (
                    entry.execution_id,
                    plan.run_id,
                    entry.suite_id,
                    entry.variant_id,
                    user.name,
                    scenario,
                    uuid4(),
                    Jsonb(plan.model_dump(mode="json")),
                    apps,
                    releases[entry.suite_id]["seq"],
                    Jsonb(data.selection.model_dump()),
                    revision,
                    first and data.scenario == "omit",
                ),
            )
            operations.register(
                db, entry, inputs.site, releases[entry.suite_id]["manifest"], parent
            )
            event(db, entry.execution_id, "state", "Geplant")
        from apps.worker.scopes import advance

        advance(db, plan.run_id)
        audit(db, user.name, "Scope gestartet", str(plan.run_id))
        return ticket(db, plan.run_id)


class OfflineSuggestions:
    """Lokal deaktivierter Adapter. Keine Modellverbindung aus dem Startpfad."""

    def suggest(self, node, field):
        raise ConnectionError("KI-Dienst nicht verfügbar")


def suggestion_provider():
    return OfflineSuggestions()


@router.get("/{key}/{suite}/suggestions")
def suggestions(
    key: str,
    suite: str,
    field: Literal["NUMBER", "CUSTOMER"],
    user: Annotated[User, Depends(admin)],
    provider: Annotated[Suggestions, Depends(suggestion_provider)],
) -> list[tuple[str, str]]:
    for graph in load()["graphs"]:
        if graph.key != key:
            continue
        for node in graph.nodes:
            if node.suite == suite:
                try:
                    return provider.suggest(node, field)
                except (ConnectionError, TimeoutError):
                    raise HTTPException(
                        503, "KI-Vorschläge nicht verfügbar. Quellen manuell auswählen."
                    ) from None
    raise HTTPException(404, "Scope oder Suite nicht gefunden")
