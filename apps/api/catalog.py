import json
import subprocess
import tempfile
from contextlib import contextmanager
from pathlib import Path
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException
from leitstand_rf.catalog import inspect_tree
from pydantic import BaseModel, ConfigDict, Field
from robot.api.parsing import Token, get_tokens

from .identity import User, admin, audit, current
from .storage import connect

router = APIRouter(prefix="/api/v1/catalog")
REMOTE = Path("/remote/orders.git")
SHA = Annotated[str, Field(pattern="^[a-f0-9]{40}$")]


class Change(BaseModel):
    model_config = ConfigDict(extra="forbid")
    parent: SHA
    operation: Literal["owner", "sales", "scope", "restore", "resource"]
    target: str = Field(default="", max_length=80)
    value: str = Field(max_length=100)


def git(directory, *args):
    return subprocess.check_output(
        ["git", "-C", directory, "-c", "core.hooksPath=/dev/null", *args],
        text=True,
        stderr=subprocess.PIPE,
    ).strip()


def history():
    return git(REMOTE, "rev-list", "refs/heads/catalog").splitlines()


@contextmanager
def checkout(commit):
    with tempfile.TemporaryDirectory() as temp:
        path = Path(temp) / "tree"
        git(temp, "clone", "-q", "--no-local", "--no-checkout", str(REMOTE), "tree")
        git(path, "checkout", "-q", "--detach", commit)
        if any(file.is_symlink() for file in path.rglob("*")):
            raise HTTPException(422, "Unzulässige Verknüpfung")
        yield path


def view(commit=None):
    commits = history()
    commit = commit or commits[0]
    if commit not in commits:
        raise HTTPException(404, "Stand unbekannt")
    with checkout(commit) as root:
        return {**inspect_tree(root), "commit": commit, "history": commits}


@router.get("")
def catalog(user: Annotated[User, Depends(current)], commit: SHA | None = None) -> dict:
    return view(commit)


def change_owner(path, target, value):
    tokens = list(get_tokens(path))
    lines = path.read_text().splitlines(keepends=True)
    for token in tokens:
        if token.type == Token.TAGS:
            args = [
                t.value
                for t in tokens
                if t.type == Token.ARGUMENT and t.lineno == token.lineno
            ]
            if "id:" + target in args:
                tags = [tag for tag in args if not tag.startswith("owner:")]
                if value:
                    tags.append("owner:" + value)
                lines[token.lineno - 1] = "    [Tags]    " + "    ".join(tags) + "\n"
                path.write_text("".join(lines))
                return
    raise HTTPException(422, "Keine eindeutige Tag-Zeile")


def modify(root, data, db):
    tree = inspect_tree(root)
    suites = {s["id"]: s for s in tree["suites"]}
    if data.operation == "restore":
        if data.value not in history():
            raise HTTPException(404, "Stand unbekannt")
        git(
            root,
            "restore",
            "--source",
            data.value,
            "--staged",
            "--worktree",
            "--",
            "catalog",
            "resources",
            "suites",
        )
    elif data.operation == "owner":
        if (
            data.value
            and not db.execute(
                "select 1 from account where name=%s and active", (data.value,)
            ).fetchone()
        ):
            raise HTTPException(422, "Unbekanntes Konto")
        for suite in suites.values():
            if any(t["id"] == data.target for t in suite["tests"]):
                change_owner(root / suite["path"], data.target, data.value)
                return
        raise HTTPException(404, "Unbekannter Test")
    elif data.operation == "resource":
        if data.target not in ("stock", "sales-orders") or data.value not in (
            "v1",
            "v2",
        ):
            raise HTTPException(422, "Unbekannte Bindung")
        source = root / suites[data.target]["path"]
        text = source.read_text().replace(
            "resources/v2/auftrag.resource", "resources/auftrag.resource"
        )
        if data.value == "v2":
            text = text.replace(
                "resources/auftrag.resource", "resources/v2/auftrag.resource"
            )
        source.write_text(text)
    else:
        config = tree["settings"]
        if data.operation == "sales":
            from leitstand_rf.variants import Mapping

            from .parameters import read

            available = {
                f"{r.organization}/{r.channel}/{r.division}"
                for r in read()[1].rows
                if isinstance(r, Mapping)
                and r.enabled
                and r.company == config["company"]
            }
            if data.value not in available:
                raise HTTPException(422, "Vertriebsbereich unbekannt")
            config["sales"] = data.value
        else:
            scope = data.value.split(",")
            if len(scope) != len(set(scope)) or not set(scope) <= suites.keys():
                raise HTTPException(422, "Ungültige Suite-Auswahl")
            config["scope"] = scope
        (root / "catalog/settings.json").write_text(
            json.dumps(config, ensure_ascii=False, sort_keys=True) + "\n"
        )


@router.post("")
def save(data: Change, user: Annotated[User, Depends(admin)]) -> dict:
    with connect() as db:
        db.execute("select pg_advisory_xact_lock(15316)")
        if data.parent != history()[0]:
            raise HTTPException(409, "Stand wurde geändert. Bitte neu laden.")
        with checkout(data.parent) as root:
            modify(root, data, db)
            inspect_tree(root)
            git(root, "add", "catalog", "suites", "resources")
            if not git(root, "status", "--porcelain"):
                raise HTTPException(409, "Keine Änderung")
            git(
                root,
                "-c",
                "user.name=" + user.name,
                "-c",
                "user.email=portal@localhost",
                "commit",
                "-qm",
                data.operation,
            )
            commit = git(root, "rev-parse", "HEAD")
            try:
                git(root, "push", "-q", "origin", "HEAD:refs/heads/catalog")
            except subprocess.CalledProcessError:
                raise HTTPException(
                    409, "Git konnte den Stand nicht übernehmen"
                ) from None
            audit(db, user.name, "Katalog " + data.operation, commit)
        return view(commit)
