"""Einzelne Leseprobe vor der Einrichtung. Nicht Teil des Demo-Images."""

import json
import re
from pathlib import Path
from typing import Annotated, Literal
from uuid import UUID

import httpx
from pydantic import Field, TypeAdapter

from apps.worker.readers import LIMIT, Strict, document


class Confluence(Strict):
    service: Literal["confluence"]
    cloud: UUID
    page: str = Field(pattern=r"^[1-9][0-9]{0,18}$")

    def target(self):
        return (
            f"https://api.atlassian.com/ex/confluence/{self.cloud}/wiki/api/v2/pages/{self.page}",
            {"body-format": "storage"},
        )

    def accepts(self, data):
        n = data["version"]["number"]
        value = data["body"]["storage"]["value"]
        return (
            data["id"] == self.page
            and data["status"] == "current"
            and type(n) is int
            and n > 0
            and isinstance(value, str)
            and bool(value.strip())
        )


class Jira(Strict):
    service: Literal["jira"]
    cloud: UUID
    project: str = Field(pattern=r"^[A-Z][A-Z0-9]{1,19}$")

    def target(self):
        return (
            f"https://api.atlassian.com/ex/jira/{self.cloud}/rest/api/3/search/jql",
            {
                "jql": f'project = "{self.project}" AND statusCategory != Done',
                "maxResults": "1",
                "fields": "status,summary",
            },
        )

    def accepts(self, data):
        # Ein leeres Suchergebnis beweist keine Leseberechtigung.
        issues = data["issues"]
        if not isinstance(issues, list) or len(issues) != 1:
            return False
        item = issues[0]
        fields = item["fields"]
        return (
            bool(re.fullmatch(self.project + r"-[1-9][0-9]*", item["key"]))
            and isinstance(fields["summary"], str)
            and fields["status"]["statusCategory"]["key"] in ("new", "indeterminate")
        )


class Model(Strict):
    model: str = Field(pattern=r"^[a-zA-Z0-9][a-zA-Z0-9_.-]{1,79}$")

    def accepts(self, data):
        return isinstance(data["data"], list) and any(
            m["id"] == self.model for m in data["data"]
        )


class OpenAI(Model):
    service: Literal["openai"]

    def target(self):
        return "https://api.openai.com/v1/models", {}


class Amber(Model):
    service: Literal["amber"]
    tenant: str = Field(pattern=r"^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$")

    def target(self):
        return f"https://{self.tenant}.ambersearch.de/api/beta/openai/v1/models", {}


PROFILE = TypeAdapter(
    Annotated[Jira | Confluence | OpenAI | Amber, Field(discriminator="service")]
)


def probe(root: Path, keys: Path, transport: httpx.BaseTransport | None = None) -> int:
    try:
        config = PROFILE.validate_json(document(root / "profile.json"))
        url, params = config.target()
        token = document(keys / ("qs_" + config.service)).decode("ascii").strip()
        if not re.fullmatch(r"[!-~]{1,8192}", token):
            raise ValueError
        with (
            httpx.Client(
                trust_env=False, follow_redirects=False, timeout=5, transport=transport
            ) as client,
            client.stream(
                "GET",
                url,
                params=params,
                headers={
                    "Authorization": "Bearer " + token,
                    "Accept": "application/json",
                    "Accept-Encoding": "identity",
                },
            ) as response,
        ):
            if (
                response.status_code != 200
                or response.headers.get("content-type", "")
                .split(";")[0]
                .strip()
                .lower()
                != "application/json"
                or response.headers.get("content-encoding", "identity") != "identity"
            ):
                raise ValueError
            body = bytearray()
            for block in response.iter_bytes():
                if len(body) + len(block) > LIMIT:
                    raise ValueError
                body.extend(block)
            if not config.accepts(json.loads(body)):
                raise ValueError
    except (OSError, ValueError, KeyError, TypeError, RecursionError, httpx.HTTPError):
        print("Leseprobe nicht bestätigt")
        return 1
    print("Leseprobe bestanden")
    return 0


if __name__ == "__main__":
    raise SystemExit(probe(Path("/run/qs"), Path("/run/secrets")))
