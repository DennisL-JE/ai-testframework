import json

import pytest

from tools.backup import CONFIG, FILES, KEYS, VOLUMES, sha, valid, verify


def test_NFR_010_A01(tmp_path):
    assert {
        "git",
        "data",
        "metadata",
        "jobs",
        "report_secrets",
        "simulation_data",
        "trust",
        "jira_data",
    } == set(VOLUMES)
    assert (
        "model_key" in KEYS and "jira_writer" in KEYS and "deploy/skills.json" in CONFIG
    )
    tmp_path.chmod(0o700)
    for name in FILES:
        target = tmp_path / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text("Lokale Prüfdaten")
    manifest = {
        "source": "aitf-m08",
        "format": 1,
        "image": "sha256:" + "f" * 64,
        "files": {name: sha(tmp_path / name) for name in FILES},
    }
    (tmp_path / "manifest.json").write_text(json.dumps(manifest))
    assert verify(tmp_path) == manifest
    with pytest.raises(ValueError):
        valid("aitf-../fremd")
    tmp_path.chmod(0o755)
    with pytest.raises(ValueError):
        verify(tmp_path)
    tmp_path.chmod(0o700)
    (tmp_path / "git.tar.gz").write_bytes(b"")
    with pytest.raises(ValueError):
        verify(tmp_path)
    del manifest["files"]["git.tar.gz"]
    (tmp_path / "manifest.json").write_text(json.dumps(manifest))
    with pytest.raises(ValueError):
        verify(tmp_path)


def test_NFR_010_A01_retains_assignment_history():
    from apps.ai.gateway import current
    from apps.api.storage import connect
    from tools.recover import suspend_assignments

    with connect() as db:
        try:
            revision = db.execute(
                "insert into ai_access(name,config,actor) values('Restore-Probe','{}','admin') returning revision"
            ).fetchone()["revision"]
            version = db.execute(
                "insert into ai_binding(skill,revision,actor) values('Bericht',%s,'admin') returning version",
                (revision,),
            ).fetchone()["version"]
            job = db.execute(
                "insert into ai_job(skill,skill_version,revision,binding,actor,state) values('Bericht','1',%s,%s,'admin','Fehler') returning id",
                (revision, version),
            ).fetchone()["id"]
            assert current(db, "Bericht")["version"] == version
            suspend_assignments(db)
            assert current(db, "Bericht") is None
            assert not db.execute(
                "select 1 from (select distinct on(skill) revision from ai_binding order by skill,version desc) active where revision is not null"
            ).fetchone()
            assert (
                db.execute(
                    "select b.revision from ai_job j join ai_binding b on b.version=j.binding where j.id=%s",
                    (job,),
                ).fetchone()["revision"]
                == revision
            )
            count = db.execute("select count(*) from ai_binding").fetchone()
            suspend_assignments(db)
            assert db.execute("select count(*) from ai_binding").fetchone() == count
        finally:
            db.rollback()
