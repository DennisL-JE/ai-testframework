"""Privater Kontodienst für die lokale Metabase-Instanz, ohne veröffentlichten Port."""

import os
import secrets
import threading
import time
from pathlib import Path

import httpx
from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel, Field

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
lock = threading.Lock()
ADMIN = "kontodienst@local.invalid"
TECH = "bericht@service.invalid"
GROUP = "Portal"
ROBOT = "Berichtsdienst"
NAME = "Testleitstand"
REPORT = "Testläufe"
BASE = "http://metabase:3000/api/"
state: dict = {}


def secret(name):
    return Path("/run/secrets", name).read_text().strip()


def password():
    return "Aa2!" + secrets.token_urlsafe(27)


class Metabase:
    def __init__(self):
        self.client = httpx.Client(base_url=BASE, timeout=30)

    def call(self, path, method="GET", body=None):
        response = self.client.request(method, path, json=body)
        if (
            response.status_code == 401
            and path != "session"
            and state.pop("session", None)
        ):
            self.login()
            response = self.client.request(method, path, json=body)
        if response.is_error:
            print(
                "Kontodienst",
                method,
                path.split("?")[0],
                response.status_code,
                flush=True,
            )
            raise HTTPException(503, "Metabase-Aufruf abgelehnt")
        return response.json() if response.content else None

    def login(self, setup=False):
        credentials = {"email": ADMIN, "password": secret("mb_admin")}
        if setup:
            token = self.call("session/properties").get("setup-token")
            if token:
                self.call(
                    "setup",
                    "POST",
                    {
                        "token": token,
                        "user": dict(
                            **credentials, first_name="Portal", last_name="Kontodienst"
                        ),
                        "prefs": {"site_name": NAME, "site_locale": "de"},
                    },
                )
        if state.get("session"):
            self.client.headers["X-Metabase-Session"] = state["session"]
            return
        session = self.call(
            "session", "POST", {"username": ADMIN, "password": credentials["password"]}
        )
        state["session"] = session["id"]
        self.client.headers["X-Metabase-Session"] = session["id"]

    def groups(self):
        groups = self.call("permissions/group")
        index = {row["name"]: row["id"] for row in groups}
        for name in (GROUP, ROBOT):
            if name not in index:
                index[name] = self.call("permissions/group", "POST", {"name": name})[
                    "id"
                ]
        state.update(
            public=next(
                g["id"]
                for g in groups
                if g.get("magic_group_type") == "all-internal-users"
            ),
            portal=index[GROUP],
            reader=index[ROBOT],
        )

    def account(self, name, active, technical=False):
        addr = TECH if technical else name + "@portal.invalid"
        users = self.call("user?status=all&query=" + addr)["data"]
        item = next((row for row in users if row["email"] == addr), None)
        groups = [
            {"id": state["public"]},
            {"id": state["reader" if technical else "portal"]},
        ]
        if not item:
            if not active:
                return None
            item = self.call(
                "user",
                "POST",
                {
                    "email": addr,
                    "first_name": name,
                    "last_name": "Testleitstand",
                    "password": secret("mb_reader") if technical else password(),
                    "user_group_memberships": groups,
                },
            )
        if item["is_superuser"]:
            raise HTTPException(409, "Unerwartetes Administratorkonto")
        path = "user/" + str(item["id"])
        if not active:
            if item["is_active"]:
                self.call(path, "DELETE")
            return None
        if not item["is_active"]:
            self.call(path + "/reactivate", "PUT")
        user = self.call(path)
        if sorted(g["id"] for g in user["user_group_memberships"]) != sorted(
            g["id"] for g in groups
        ):
            self.call(path, "PUT", {"user_group_memberships": groups})
        return item["id"]

    def source(self):
        databases = self.call("database")["data"]
        for db in databases:
            if db.get("is_sample"):
                self.call("database/" + str(db["id"]), "DELETE")
        entry = next((d for d in databases if d["name"] == NAME), None)
        if not entry:
            entry = self.call(
                "database",
                "POST",
                {
                    "name": NAME,
                    "engine": "postgres",
                    "details": dict(
                        host="db",
                        port=5432,
                        dbname="portal",
                        user="reporting",
                        password=secret("reporting"),
                        ssl=False,
                        **{
                            "schema-filters-type": "inclusion",
                            "schema-filters-patterns": "reporting",
                        },
                    ),
                },
            )
        return entry["id"]

    def permissions(self, dbid, folder):
        graph = self.call("permissions/graph")
        collections = self.call("collection/graph")
        for name in ("public", "portal", "reader"):
            key = str(state[name])
            graph["groups"][key] = {
                str(dbid): {
                    "view-data": "unrestricted",
                    "create-queries": "query-builder",
                    "download": {"schemas": "full"},
                }
            }
            collections["groups"][key] = {"root": "none", str(folder): "read"}
        self.call("permissions/graph", "PUT", graph)
        self.call("collection/graph", "PUT", collections)

    def dashboards(self):
        dbid = self.source()
        folder = next(
            row["id"] for row in self.call("collection") if row["name"] == NAME
        )
        charts = {
            "uebersicht": "Laufübersicht",
            "laufzeiten": "Schrittzeiten",
            "stabilitaet": "Teststabilität",
            "diagnose": "Ausführungsdiagnose",
        }
        tables = {}
        for n in range(45):
            tables = {
                t["name"]: t
                for t in self.call(f"database/{dbid}/metadata")["tables"]
                if t["schema"] == "reporting"
            }
            if charts.keys() <= tables.keys():
                break
            if n == 0:
                self.call(f"database/{dbid}/sync_schema", "POST")
            time.sleep(1)
        else:
            raise HTTPException(503, "Metadaten nicht bereit")
        questions = {
            row["name"]: row
            for row in self.call("card")
            if row["collection_id"] == folder
        }
        dashboards = {
            row["name"]: row
            for row in self.call("dashboard")
            if row["collection_id"] == folder
        }
        result = []
        for name, title in charts.items():
            table = tables[name]
            question = questions.get(title)
            if not question:
                settings = {}
                query = {"source-table": table["id"]}
                params = []
                for field in table["fields"]:
                    if field["name"] == "ausfuehrung":
                        settings["column_settings"] = {
                            '["name","ausfuehrung"]': {
                                "view_as": "link",
                                "link_text": "Ausführung öffnen",
                                "link_url": "http://127.0.0.1:"
                                + os.environ["PORTAL_PORT"]
                                + "/#{{ausfuehrung}}",
                            }
                        }
                    if field["name"] == "zeitpunkt":
                        query["order-by"] = [["desc", ["field", field["id"], None]]]
                    if field["name"] == "zustand":
                        params.append(
                            {
                                "id": "zustand",
                                "slug": "zustand",
                                "name": "Zustand",
                                "type": "string/=",
                                "target": ["dimension", ["field", field["id"], None]],
                            }
                        )
                question = self.call(
                    "card",
                    "POST",
                    {
                        "name": title,
                        "collection_id": folder,
                        "dataset_query": {
                            "type": "query",
                            "database": dbid,
                            "query": query,
                        },
                        "display": "table",
                        "parameters": params,
                        "visualization_settings": settings,
                    },
                )
            board = dashboards.get(title)
            if not board:
                board = self.call(
                    "dashboard", "POST", {"name": title, "collection_id": folder}
                )
            if not self.call("dashboard/" + str(board["id"]))["dashcards"]:
                self.call(
                    "dashboard/" + str(board["id"]),
                    "PUT",
                    {
                        "dashcards": [
                            {
                                "id": -1,
                                "card_id": question["id"],
                                "row": 0,
                                "col": 0,
                                "size_x": 24,
                                "size_y": 12,
                                "parameter_mappings": [],
                                "visualization_settings": {},
                            }
                        ]
                    },
                )
            result.append(
                {
                    "name": name,
                    "title": title,
                    "dashboard": board["id"],
                    "question": question["id"],
                }
            )
        return result

    def provision(self):
        self.groups()
        dbid = self.source()
        folder = next(
            (row for row in self.call("collection") if row["name"] == NAME), None
        )
        if not folder:
            folder = self.call("collection", "POST", {"name": NAME})
        self.permissions(dbid, folder["id"])
        self.account("Bericht", True, True)
        existing = next(
            (
                card
                for card in self.call("card")
                if card["name"] == REPORT and card["collection_id"] == folder["id"]
            ),
            None,
        )
        if existing:
            return existing["id"]
        for _ in range(60):
            tables = self.call(f"database/{dbid}/metadata")["tables"]
            table = next(
                (
                    t
                    for t in tables
                    if t["schema"] == "reporting" and t["name"] == "laeufe"
                ),
                None,
            )
            if table:
                card = self.call(
                    "card",
                    "POST",
                    {
                        "name": REPORT,
                        "collection_id": folder["id"],
                        "dataset_query": {
                            "type": "query",
                            "database": dbid,
                            "query": {"source-table": table["id"]},
                        },
                        "display": "table",
                        "visualization_settings": {},
                    },
                )
                return card["id"]
            time.sleep(1)
        raise HTTPException(503, "Lesesicht nicht verfügbar")


class Account(BaseModel):
    name: str = Field(pattern="^[a-z][a-z0-9_-]{1,39}$")
    active: bool
    issue: bool = False


@app.post("/provision")
def configure():
    with lock:
        api = Metabase()
        try:
            api.login(True)
            return {"card_id": api.provision(), "boards": api.dashboards()}
        finally:
            api.client.close()


@app.post("/account")
def sync(data: Account):
    with lock:
        api = Metabase()
        try:
            api.login()
            if "public" not in state:
                api.groups()
            key = api.account(data.name, data.active)
            if data.issue and key:
                value = password()
                api.call(f"user/{key}/password", "PUT", {"password": value})
                return {"email": data.name + "@portal.invalid", "password": value}
            return {"enabled": bool(key)}
        finally:
            api.client.close()


@app.get("/ready")
def ready():
    return {"ready": True}


@app.get("/access")
def access(request: Request):
    """Am Benutzerzugang sind ausschließlich persönliche Portal-Konten zugelassen."""
    if request.headers.get("X-API-Key") or request.headers.get("Authorization"):
        raise HTTPException(403, "Kein technischer Zugang")
    if not (request.headers.get("cookie") or request.headers.get("X-Metabase-Session")):
        return {"access": "anonymous"}
    headers = {
        key: request.headers[key]
        for key in ("cookie", "X-Metabase-Session")
        if key in request.headers
    }
    result = httpx.get(BASE + "user/current", headers=headers, timeout=10)
    if result.status_code == 401:
        # Metabase übernimmt die Anmeldung bei abgelaufenen Sitzungen.
        return {"access": "anonymous"}
    if result.status_code != 200:
        raise HTTPException(503, "Kontoprüfung nicht verfügbar")
    user = result.json()
    if user is None:
        return {"access": "anonymous"}
    if user.get("is_superuser") or not user.get("email", "").endswith(
        "@portal.invalid"
    ):
        raise HTTPException(
            403, "Am Benutzerzugang ist nur ein persönliches Konto zulässig"
        )
    return {"access": "personal"}


def check_gateway():
    """Der Schlüssel des Kontodiensts verlässt dessen Container auch im Test nicht."""
    api = Metabase()
    try:
        api.login()
        source = next(db for db in api.call("database")["data"] if db["name"] == NAME)
        result = httpx.post(
            "http://reportproxy:3000/api/dataset",
            headers={"X-Metabase-Session": api.client.headers["X-Metabase-Session"]},
            json={
                "database": source["id"],
                "type": "native",
                "native": {"query": "SELECT 1"},
            },
            timeout=15,
        )
        if result.status_code != 403 or "persönliches Konto" not in result.text:
            raise RuntimeError(
                "Administrativer Zugriff auf Berichtsportal nicht gesperrt"
            )
        print("REPORT-004-A03 Administrators am Berichtszugang gesperrt (403)")
        api.call("session", "DELETE")
    finally:
        api.client.close()


if __name__ == "__main__":
    check_gateway()
