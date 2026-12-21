import shutil
from pathlib import Path
from uuid import uuid4

import pytest
from playwright.sync_api import expect
from test_T02 import client, login

from apps.api.security import vault
from apps.api.storage import connect
from apps.runner.validate import validate
from tools.starter import validation_command


@pytest.fixture
def source(tmp_path):
    for folder in ("suites", "resources", "catalog"):
        shutil.copytree(Path("examples") / folder, tmp_path / folder)
    return tmp_path


def test_CREATE_009_A01(source):
    for extension in ["robot", "json"]:
        path = source / ("suites/bestand." + extension)
        path.write_text(
            path.read_text().replace("Bestand prüfen", "Unbekannte Prüfung")
        )
    assert validate(source) == "dryrun"


def test_CREATE_009_A02(page):
    with connect() as db:
        count = db.execute("select count(*) as n from execution").fetchone()
    page.goto("http://api:8000")
    page.get_by_label("Benutzername").fill("admin")
    page.get_by_label("Passwort").fill(vault.resolve("admin").value)
    page.get_by_role("button", name="Anmelden").click()
    page.get_by_text("Testkatalog", exact=True).click()
    page.get_by_role("button", name="Entwurf prüfen").click()
    expect(page.get_by_role("status")).to_contain_text(
        "Entwurfsprüfung bestanden", timeout=20000
    )
    key = page.get_by_role("status").inner_text().split()[-1]
    with client() as c:
        login(c, "admin")
        check = c.get("validations/" + key).raise_for_status().json()
        assert (
            check["validation_id"] == key
            and check["revision"]
            == page.get_by_label("Version", exact=True).input_value()
        )
        assert "run_id" not in check and "execution_id" not in check
        assert c.post("validations", json={"revision": "HEAD"}).status_code == 422
    with client() as c:
        login(c, "sap")
        assert c.get("validations/" + key).status_code == 403
        assert (
            c.post("validations", json={"revision": check["revision"]}).status_code
            == 403
        )
    with connect() as db:
        assert db.execute("select count(*) as n from execution").fetchone() == count


def test_CREATE_011_A01():
    job = {
        "validation": str(uuid4()),
        "image": "sha256:" + "a" * 64,
        "profile": "validation",
    }
    args = validation_command("aitf-m01", job["image"], job)
    assert args[args.index("--user") + 1] == "1000:1000"
    assert "--read-only" in args and args[args.index("--mount") + 1].endswith(
        ",readonly"
    )
    assert "docker.sock" not in str(args)
    with pytest.raises(ValueError):
        validation_command("aitf-m01", job["image"], job | {"args": "other"})


def test_CREATE_012_A01(source):
    marker = source / "marker"
    path = source / "resources/basis.resource"
    path.write_text(
        path.read_text().replace(
            "*** Settings ***", "*** Settings ***\nLibrary    Marker.py"
        )
    )
    (source / "resources/Marker.py").write_text(f"open('{marker}','w').close()")
    assert validate(source) == "policy" and not marker.exists()
    (source / "resources/Marker.py").unlink()
    assert validate(source) == "policy"
    shutil.copyfile("examples/resources/basis.resource", path)
    suite = source / "suites/bestand.robot"
    text = suite.read_text()
    for value in ("Run Keyword", "Evaluate", "${Aktion}"):
        suite.write_text(text.replace("Bestand prüfen", value))
        assert validate(source) == "policy"
    suite.write_text(text.replace("../resources/", "../../resources/"))
    assert validate(source) == "policy"
    suite.unlink()
    suite.symlink_to("/src/examples/suites/bestand.robot")
    assert validate(source) == "policy"


def test_CREATE_013_A01():
    image = "sha256:" + "a" * 64
    args = validation_command(
        "aitf-m01",
        image,
        {"validation": str(uuid4()), "image": image, "profile": "validation"},
    )
    assert args[args.index("--network") + 1] == "none" and "-e" not in args
