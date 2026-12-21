"""Isoliertes Jira-Labor. Getrennte Schlüssel für Suche und bestätigte Änderungen."""

import json
import sqlite3
from contextlib import closing
from hmac import compare_digest
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
FILE = "/tickets/simulator.sqlite"
with closing(sqlite3.connect(FILE)) as db, db:
    db.execute(
        "create table if not exists ticket(id integer primary key,title text,done integer,description text)"
    )
    db.execute(
        "create table if not exists change(id integer primary key,ticket integer,kind text,body text)"
    )
    for key, title, done in (
        (1, "Auftragsnummer im Auftrag stimmt nicht mit der CPI-Auskunft überein", 0),
        (2, "Auftragsnummer im Auftrag stimmt nicht mit der CPI-Auskunft überein", 1),
        (3, "Inventarliste drucken", 0),
    ):
        db.execute(
            "insert or ignore into ticket values(?,?,?,?)", (key, title, done, "")
        )


def check(req, name):
    secret = Path("/run/secrets/jira_" + name).read_text().strip()
    if not compare_digest(req.headers.get("authorization", ""), "Bearer " + secret):
        raise HTTPException(403)


def issue(row):
    key, title, done, description = row
    return {
        "key": "LAB-" + str(key),
        "fields": {
            "summary": title,
            "description": description,
            "status": {
                "name": "Erledigt" if done else "Offen",
                "statusCategory": {"key": "done" if done else "new"},
            },
        },
    }


@app.post("/rest/api/3/search/jql")
def search(request: Request, body: dict):
    check(request, "reader")
    if body.get("jql") != "project = LAB AND statusCategory != Done":
        raise HTTPException(400)
    with closing(sqlite3.connect(FILE)) as db:
        return {
            "issues": [
                issue(row)
                for row in db.execute(
                    "select * from ticket where done=0 order by id desc limit 100"
                )
            ],
            "isLast": db.execute("select count(*) from ticket where done=0").fetchone()[
                0
            ]
            <= 100,
        }


@app.get("/rest/api/3/issue/LAB-{key}")
def get(key: int, request: Request):
    check(request, "reader")
    with closing(sqlite3.connect(FILE)) as db:
        row = db.execute("select * from ticket where id=?", (key,)).fetchone()
        if not row:
            raise HTTPException(404)
        return issue(row) | {
            "localChanges": db.execute(
                "select kind from change where ticket=?", (key,)
            ).fetchall()
        }


@app.post("/rest/api/3/issue", status_code=201)
def create(request: Request, body: dict):
    check(request, "writer")
    fields = body["fields"]
    if fields["project"] != {"key": "LAB"} or fields["issuetype"] != {"name": "Bug"}:
        raise HTTPException(400)
    with closing(sqlite3.connect(FILE)) as db, db:
        key = db.execute(
            "insert into ticket(title,done,description) values(?,0,?)",
            (fields["summary"], json.dumps(fields["description"])),
        ).lastrowid
        return {"key": "LAB-" + str(key)}


@app.post("/rest/api/3/issue/LAB-{key}/{kind}", status_code=201)
def extend(key: int, kind: str, request: Request, body: dict):
    check(request, "writer")
    if kind not in ("comment", "remotelink"):
        raise HTTPException(400)
    if kind == "comment" and body.get("body", {}).get("type") != "doc":
        raise HTTPException(400)
    if kind == "remotelink" and not body.get("object", {}).get("url"):
        raise HTTPException(400)
    with closing(sqlite3.connect(FILE)) as db, db:
        if not db.execute(
            "select 1 from ticket where id=? and not done", (key,)
        ).fetchone():
            raise HTTPException(409)
        seq = db.execute(
            "insert into change(ticket,kind,body) values(?,?,?)",
            (key, kind, json.dumps(body)),
        ).lastrowid
        return {"id": seq}
