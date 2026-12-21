"""Jira-Cloud-v3-Adapter mit festem Labornetz für das Demo-Profil."""

import re

import httpx

from apps.api.security import vault

KEY = r"LAB-[1-9][0-9]{0,9}"


class Jira:
    def __init__(self, writer=False):
        self.writer = writer

    def request(self, method, path, data=None):
        if self.writer:
            if method != "POST" or not re.fullmatch(
                "issue(?:/" + KEY + "/(?:comment|remotelink))?", path
            ):
                raise PermissionError
        elif not (
            (method == "POST" and path == "search/jql")
            or (method == "GET" and re.fullmatch("issue/" + KEY, path))
        ):
            raise PermissionError
        reference = "jira_writer" if self.writer else "jira_reader"
        with httpx.Client(
            base_url="http://jira:8000/rest/api/3/",
            headers={"Authorization": "Bearer " + vault.resolve(reference).value},
            timeout=4,
            follow_redirects=False,
            trust_env=False,
        ) as client:
            return client.request(method, path, json=data).raise_for_status().json()

    def similar(self, text):
        result = self.request(
            "POST",
            "search/jql",
            {
                "jql": "project = LAB AND statusCategory != Done",
                "fields": ["summary", "status"],
                "maxResults": 100,
            },
        )
        if not result.get("isLast"):
            raise ValueError("Suche nicht vollständig")

        def terms(value):
            return set(re.findall(r"[a-zäöüß]{4,}|cpi|sap", value.casefold())) - {
                "oder",
                "eine",
                "einen",
                "nicht",
                "diese",
                "beim",
                "kein",
            }

        words = terms(text)
        hits = []
        for issue in result["issues"]:
            fields = issue["fields"]
            key = issue["key"]
            if (
                not re.fullmatch(KEY, key)
                or fields["status"]["statusCategory"]["key"] == "done"
            ):
                continue
            tokens = terms(fields["summary"])
            if overlap := words & tokens:
                hits.append(
                    {
                        "key": key,
                        "title": vault.clean(fields["summary"])[:200],
                        "status": fields["status"]["name"],
                        "similarity": round(len(overlap) / len(words | tokens), 3),
                        "url": "/api/v1/followup/tickets/" + key,
                    }
                )
        return sorted(hits, key=lambda hit: -hit["similarity"])

    def send(self, action, url):
        if not self.writer:
            raise PermissionError
        text = action["body"]
        doc = {
            "type": "doc",
            "version": 1,
            "content": [
                {"type": "paragraph", "content": [{"type": "text", "text": line}]}
                for line in text.splitlines()
                if line.strip()
            ],
        }
        if action["operation"] == "Anlegen":
            result = self.request(
                "POST",
                "issue",
                {
                    "fields": {
                        "project": {"key": "LAB"},
                        "issuetype": {"name": "Bug"},
                        "summary": action["title"],
                        "description": doc,
                    }
                },
            )
            if not re.fullmatch(KEY, result["key"]):
                raise ValueError
            return result["key"]
        key = action["key"]
        if action["operation"] == "Ergänzen":
            result = self.request("POST", "issue/" + key + "/comment", {"body": doc})
        elif action["operation"] == "Verknüpfen":
            result = self.request(
                "POST",
                "issue/" + key + "/remotelink",
                {"object": {"url": url, "title": action["title"]}},
            )
        else:
            raise PermissionError
        if not result.get("id"):
            raise ValueError
        return key
