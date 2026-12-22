"""Nach kaltem Restore vor jeder Freigabe und ohne laufende Portalprozesse."""

from pathlib import Path

from apps.api.catalog import REMOTE, git
from apps.api.identity import audit
from apps.api.storage import connect, migrate
from apps.worker.retention import sweep


def suspend_assignments(db):
    # Alte Aufträge müssen ihre ursprüngliche Zuordnung behalten. Wie bei
    # der manuellen Aufhebung sperrt eine neue Fassung ohne Zugang den Skill.
    changes = db.execute("""
        insert into ai_binding(skill, revision, actor)
        select skill, null, 'Rücksicherung'
        from (select distinct on (skill) skill, revision
              from ai_binding order by skill, version desc) latest
        where revision is not null
        returning skill, version
    """).fetchall()
    for row in changes:
        audit(
            db,
            "Rücksicherung",
            "KI-Zuordnung aufgehoben",
            f"{row['skill']} · {row['version']}",
        )


def prepare():
    git(REMOTE, "fsck", "--full")
    with connect() as db:
        migrate(db)
        db.execute("update installation set jira_write=false,send_images=false")
        db.execute("delete from portal_session")
        db.execute("update active_suite set enabled=false")
        db.execute(
            "update execution set state='Abgebrochen',ended=now(),phase='ended',reason='Rücksicherung · Abgleich erforderlich',stop_requested=true,controller=null,connection=null where state in ('Geplant','Wartend','Laufend')"
        )
        db.execute(
            "update validation set status='error',finished=now() where status in ('running','queued')"
        )
        db.execute(
            "update followup set state='Gesperrt' where state in ('Entwurf','Bestätigt')"
        )
        db.execute(
            "update finding set finished=now(),category='Unbekannte Ursache',decision='Rücksicherung' where finished is null"
        )
        db.execute(
            "update ai_job set state='Fehler' where state in ('gebunden','läuft')"
        )
        db.execute("update permission_probe set approved=false where used_by is null")
        suspend_assignments(db)
        sweep(db, Path("/jobs"), force=True)
        if db.execute("select 1 from active_suite where enabled").fetchone():
            raise RuntimeError("Ungeprüfte Freigabe")
        print("Git und Fristen geprüft. Keine aktive Suite oder erneute Ausführung.")


if __name__ == "__main__":
    prepare()
