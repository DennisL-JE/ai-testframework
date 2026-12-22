"""Vertragstests für das getrennte Leseprofil ohne externe Netzwerkverbindung."""

from uuid import uuid4

import httpx
import pytest

from qs.readiness import probe


def run(tmp_path, capsys, profile, respond, code=0):
    import json

    service = profile["service"]
    (tmp_path / "profile.json").write_text(json.dumps(profile))
    (tmp_path / ("qs_" + service)).write_text("synthetic-key")
    seen = []

    def handler(request):
        assert request.method == "GET"
        assert request.headers["Authorization"] == "Bearer synthetic-key"
        assert not request.content
        assert request.url.scheme == "https"
        assert not seen
        seen.append(request.url)
        return respond(request.url)

    assert probe(tmp_path, tmp_path, httpx.MockTransport(handler)) == code
    out = capsys.readouterr()
    assert out.err == ""
    assert out.out == (
        "Leseprobe bestanden\n" if code == 0 else "Leseprobe nicht bestätigt\n"
    )
    return seen


def test_CREATE_001_A01_page(tmp_path, capsys):
    cloud = str(uuid4())

    def page(url):
        assert url.host == "api.atlassian.com"
        assert url.path == f"/ex/confluence/{cloud}/wiki/api/v2/pages/4711"
        assert dict(url.params) == {"body-format": "storage"}
        return httpx.Response(
            200,
            json={
                "id": "4711",
                "status": "current",
                "version": {"number": 9},
                "body": {"storage": {"value": "<p>privater Text</p>"}},
            },
        )

    profile = {"service": "confluence", "cloud": cloud, "page": "4711"}
    assert run(tmp_path, capsys, profile, page)
    for bad in ["4711/../12", "0", "12?fields=x"]:
        assert not run(tmp_path, capsys, dict(profile, page=bad), page, 1)
    assert run(
        tmp_path,
        capsys,
        profile,
        lambda url: httpx.Response(
            200,
            json={
                "id": "4712",
                "status": "current",
                "version": {"number": 9},
                "body": {"storage": {"value": "<p>anderer Text</p>"}},
            },
        ),
        1,
    )


def test_ANALYSIS_009_A01_read(tmp_path, capsys):
    cloud = str(uuid4())

    def search(url):
        assert url.host == "api.atlassian.com"
        assert url.path == f"/ex/jira/{cloud}/rest/api/3/search/jql"
        assert dict(url.params) == {
            "jql": 'project = "QS" AND statusCategory != Done',
            "maxResults": "1",
            "fields": "status,summary",
        }
        return httpx.Response(
            200, json={"issues": [issue], "isLast": False, "nextPageToken": "privat"}
        )

    profile = {"service": "jira", "cloud": cloud, "project": "QS"}
    issue = {
        "key": "QS-10",
        "fields": {
            "summary": "vertraulich",
            "status": {"name": "Offen", "statusCategory": {"key": "new"}},
        },
    }
    assert run(tmp_path, capsys, profile, search)
    issue["key"] = "OTHER-10"
    assert run(tmp_path, capsys, profile, search, 1)
    issue["key"] = "QS-10"
    issue["fields"]["status"]["statusCategory"]["key"] = "done"
    assert run(tmp_path, capsys, profile, search, 1)
    for bad in ["Q OR 1", "QS-2", 'QS"', "QS\n"]:
        assert not run(tmp_path, capsys, dict(profile, project=bad), search, 1)


@pytest.mark.parametrize(
    "service,tenant,host,path",
    [
        ("openai", {}, "api.openai.com", "/v1/models"),
        (
            "amber",
            {"tenant": "synthetisch"},
            "synthetisch.ambersearch.de",
            "/api/beta/openai/v1/models",
        ),
    ],
)
def test_ACCESS_014_A01_models(tmp_path, capsys, service, tenant, host, path):
    profile = dict(service=service, model="text-local", **tenant)

    def models(url):
        assert url.host == host and url.path == path and not url.query
        return httpx.Response(200, json={"data": [{"id": "text-local"}]})

    assert run(tmp_path, capsys, profile, models)
    assert run(tmp_path, capsys, dict(profile, model="unknown"), models, 1)
    assert not run(tmp_path, capsys, dict(profile, tenant="bad.test"), models, 1)
    assert not run(
        tmp_path, capsys, dict(profile, url="https://other.invalid"), models, 1
    )


def test_ACCESS_010_A01_no_redirect(tmp_path, capsys):
    profile = {"service": "openai", "model": "text-local"}
    for response in (
        httpx.Response(302, headers={"Location": "https://other.invalid"}),
        httpx.Response(401, json={"error": "privater Text"}),
        httpx.Response(200, text="kein Ergebnis"),
        httpx.Response(200, json={"data": None}),
        httpx.Response(200, json={"data": [], "padding": "x" * 2_000_000}),
    ):
        assert run(tmp_path, capsys, profile, lambda url, reply=response: reply, 1)
    (tmp_path / "qs_openai").unlink()
    assert (
        probe(
            tmp_path,
            tmp_path,
            httpx.MockTransport(lambda req: pytest.fail("Keine Anfrage erlaubt")),
        )
        == 1
    )
    assert capsys.readouterr().out == "Leseprobe nicht bestätigt\n"
