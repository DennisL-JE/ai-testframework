import json
import subprocess

import httpx
import pytest
from playwright.sync_api import expect

from apps.api.storage import connect, migrate, settings


def test_NFR_007_A01_installation(tmp_path):
    cfg = tmp_path / "config.json"
    config = settings().model_dump()
    cfg.write_text(json.dumps(dict(config, title="Testlabor")))
    assert settings(cfg).title == "Testlabor"
    for change in (
        {"external": True},
        {"profile": "qs"},
        {"unknown": True},
        {"title": ""},
    ):
        cfg.write_text(json.dumps(config | change))
        with pytest.raises(ValueError):
            settings(cfg)
    with connect() as db:
        migrate(db)
        assert db.execute("select send_images from installation").fetchone() == {
            "send_images": False
        }
    assert httpx.get("http://metabase:3000/api/health").json()["status"] == "ok"
    for site, number in [("qs-a", "4711"), ("qs-b", "8123")]:
        url = "http://" + site + ":8000"
        assert httpx.get(url + "/orders/" + number).json()["site"] == site.upper()
        assert httpx.get(url + "/orders/0").status_code == 404
        assert httpx.get(url + "/?scenario=error").status_code == 503
    subprocess.run(
        [
            "git",
            "-c",
            "safe.directory=/remote/orders.git",
            "clone",
            "/remote/orders.git",
            tmp_path / "repo",
        ],
        check=True,
    )
    assert (tmp_path / "repo/README.md").exists()
    assert httpx.post("http://api:8000/api/v1/health").status_code == 405


def test_NFR_007_A01_browser(page):
    url = "http://api:8000/"
    page.route("**/api/v1/health", lambda r: r.fulfill(status=503))
    page.goto(url)
    expect(page.get_by_text("Dienst nicht erreichbar")).to_be_visible()
    page.unroute("**/api/v1/health")
    page.get_by_text("Erneut versuchen").click()
    expect(page.locator("footer")).to_contain_text("Betriebsbereit")
    expect(page.locator("footer")).to_contain_text("Europe/Berlin")
    page.set_viewport_size({"width": 375, "height": 700})
    assert page.evaluate("document.body.scrollWidth <= innerWidth")
