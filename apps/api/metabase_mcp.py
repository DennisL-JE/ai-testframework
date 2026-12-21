"""Streamable HTTP zur internen Metabase. Nur gespeicherte Portalfragen."""

import json
import os
import re
import ssl
from pathlib import Path
from uuid import uuid4

import httpx

from apps.accounts import TECH

GATEWAY = "https://reportproxy:8443"
RESOURCE = "http://metabase:3000/api/metabase-mcp"
PATH = "/api/metabase-mcp"
EXPECTED = {"search", "get_content", "run_saved_question"}


class Unavailable(RuntimeError):
    pass


class Credentials:
    def __init__(self, directory=Path("/report-secrets")):
        self.directory = directory

    def save(self, client_id, refresh):
        if not client_id or not refresh:
            raise Unavailable("Autorisierung unvollständig")
        tmp = self.directory / str(uuid4())
        with os.fdopen(
            os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w"
        ) as f:
            json.dump([client_id, refresh], f)
            f.flush()
            os.fsync(f.fileno())
        tmp.replace(self.directory / "reader")

    def renew(self, client):
        try:
            cid, previous = json.loads((self.directory / "reader").read_bytes())
            data = (
                client.post(
                    "/oauth/token",
                    data={
                        "grant_type": "refresh_token",
                        "client_id": cid,
                        "refresh_token": previous,
                        "resource": RESOURCE,
                    },
                )
                .raise_for_status()
                .json()
            )
            self.save(cid, data.get("refresh_token", previous))
            if not set(data.get("scope", "").split()) <= {
                "agent:content:read",
                "agent:query:run",
            }:
                raise Unavailable("Erweiterte Rechte abgelehnt")
            return data["access_token"]
        except (httpx.HTTPError, KeyError, ValueError, OSError):
            raise Unavailable("Metabase durch Admin neu autorisieren") from None


def client():
    return httpx.Client(
        base_url=GATEWAY,
        verify=ssl.create_default_context(cafile="/trust/root.crt"),
        timeout=20,
        trust_env=False,
        follow_redirects=False,
    )


class Reader:
    principal = TECH

    def __init__(self, session, credentials, questions):
        self.session = session
        self.questions = frozenset(questions)
        self.session.headers.update(
            {
                "Authorization": "Bearer " + credentials.renew(session),
                "Accept": "application/json, text/event-stream",
            }
        )
        info = self._rpc(
            "initialize",
            {
                "protocolVersion": "2025-03-26",
                "capabilities": {},
                "clientInfo": {"name": "Testleitstand", "version": "1"},
            },
        )
        if info["protocolVersion"] != "2025-03-26":
            raise Unavailable("Unbekannte MCP-Version")
        self.session.headers["MCP-Protocol-Version"] = info["protocolVersion"]
        self._rpc("notifications/initialized", {})
        names = {tool["name"] for tool in self._rpc("tools/list", {})["tools"]}
        if not EXPECTED <= names:
            raise Unavailable("Lesewerkzeuge fehlen")
        self.advertised = names

    def _rpc(self, method, params):
        packet = {"jsonrpc": "2.0", "method": method, "params": params}
        notice = method == "notifications/initialized"
        if not notice:
            packet["id"] = str(uuid4())
        with self.session.stream("POST", PATH, json=packet) as response:
            response.raise_for_status()
            if notice:
                return {}
            if method == "initialize" and "mcp-session-id" in response.headers:
                self.session.headers["Mcp-Session-Id"] = response.headers[
                    "mcp-session-id"
                ]
            body = bytearray()
            for chunk in response.iter_bytes():
                body.extend(chunk)
                if len(body) > 1_500_000:
                    raise Unavailable("Antwort zu groß")
            raw = body.decode()
            if response.headers.get("content-type", "").startswith("text/event-stream"):
                raw = next(
                    (line[5:] for line in raw.splitlines() if line.startswith("data:")),
                    "{}",
                )
            reply = json.loads(raw)
            if reply.get("id") != packet["id"] or "result" not in reply:
                raise Unavailable("MCP-Aufruf fehlgeschlagen")
            return reply["result"]

    def invoke(self, tool, arguments):
        if tool not in EXPECTED:
            raise PermissionError("Werkzeug nicht zugelassen")
        if tool == "search":
            if (
                set(arguments) != {"term"}
                or not isinstance(arguments["term"], str)
                or not re.fullmatch(r"[\w .äöüÄÖÜß-]{1,80}", arguments["term"])
            ):
                raise ValueError("Ungültige Suche")
            args = {
                "term_queries": [arguments["term"]],
                "semantic_queries": None,
                "recent": None,
                "type": ["question"],
                "collection_id": None,
                "created_by": None,
                "archived": False,
                "limit": 20,
                "offset": 0,
                "response_format": "concise",
                "fields": None,
            }
        else:
            key = arguments.get("id")
            if type(key) is not int or key not in self.questions:
                raise PermissionError("Frage nicht freigegeben")
            if tool == "get_content" and set(arguments) == {"id"}:
                args = {
                    "items": [{"id": key, "type": "question", "fields": None}],
                    "include": ["fields"],
                    "response_format": "concise",
                }
            elif tool == "run_saved_question" and set(arguments) <= {"id", "state"}:
                state = arguments.get("state")
                if state is not None and state not in (
                    "Abgeschlossen",
                    "Abgebrochen",
                    "Verpasst",
                    "Blockiert",
                    "Geplant",
                    "Wartend",
                    "Laufend",
                ):
                    raise ValueError("Unbekannter Zustand")
                args = {
                    "id": key,
                    "parameters": [{"id": "zustand", "value": [state]}]
                    if state
                    else None,
                    "row_limit": 50,
                }
            else:
                raise ValueError("Ungültige Parameter")
        data = self._rpc("tools/call", {"name": tool, "arguments": args})
        if data.get("isError"):
            raise Unavailable("Bericht nicht abrufbar")
        texts = [entry["text"] for entry in data["content"] if entry["type"] == "text"]
        if len(texts) != 1:
            raise Unavailable("Unbekanntes Antwortformat")
        match = re.fullmatch(
            r'<data boundary="([0-9a-f]+)">\s*(.*?)\s*</data boundary="\1">.*',
            texts[0],
            re.DOTALL,
        )
        answer = json.loads(match.group(2) if match else texts[0])
        if tool == "search":
            return {
                "data": [
                    row for row in answer["data"] if row.get("id") in self.questions
                ]
            }
        return answer
