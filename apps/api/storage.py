from hashlib import sha256
from pathlib import Path
from typing import Literal
from zoneinfo import ZoneInfo

import psycopg
from psycopg.rows import dict_row
from pydantic import BaseModel, ConfigDict, Field


class Settings(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    title: str = Field(min_length=1, max_length=60)
    timezone: str
    profile: Literal["demo"]
    external: Literal[False]


def settings(path=Path("deploy/config.json")):
    cfg = Settings.model_validate_json(path.read_text())
    ZoneInfo(cfg.timezone)
    return cfg


def connect():
    return psycopg.connect(
        host="db",
        user="portal",
        dbname="portal",
        password=Path("/run/secrets/db").read_text().strip(),
        row_factory=dict_row,
        connect_timeout=3,
    )


def migrate(db):
    db.execute("SELECT pg_advisory_xact_lock(15312)")
    db.execute(
        "CREATE TABLE IF NOT EXISTS migration (name text primary key, digest text not null)"
    )
    applied = {r["name"]: r["digest"] for r in db.execute("SELECT * FROM migration")}
    for path in sorted(Path("deploy/migrations").glob("*.sql")):
        sql = path.read_bytes()
        digest = sha256(sql).hexdigest()
        if path.name in applied:
            if applied.pop(path.name) != digest:
                raise RuntimeError("Migration verändert")
            continue
        print("Migration starten", path.name, digest, flush=True)
        db.execute(sql.decode())
        db.execute("INSERT INTO migration VALUES (%s,%s)", (path.name, digest))
    if applied:
        raise RuntimeError("Datenbank ist neuer als der Programmstand")
