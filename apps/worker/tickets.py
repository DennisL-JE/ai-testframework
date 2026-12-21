"""Die Buchungsentscheidung bleibt bei unklarer Antwort gesperrt."""

import os
import time

import httpx

from apps.ai.gateway import Refused
from apps.ai.skills import read
from apps.api.identity import audit
from apps.api.jira import Jira
from apps.api.storage import connect


def process():
    with connect() as db:
        row = db.execute("""select t.*,f.execution_id,e.apps,a.role,a.apps assigned,a.active,i.jira_write,f.details
          from followup t join visible_finding f using(cause_id) join execution e using(execution_id)
          join account a on a.name=t.owner_name cross join installation i
          where t.state='Bestätigt' and t.kind='Jira' order by t.decided limit 1 for update of t skip locked""").fetchone()
        if not row:
            return False
        allowed = (
            row["jira_write"]
            and row["active"]
            and row["details"]
            and (row["role"] == "Admin" or set(row["apps"]) <= set(row["assigned"]))
        )
        try:
            revision, registry = read()
            allowed = (
                allowed
                and revision == row["draft"]["skill"]
                and any(s.agent == "Jira" for s in registry.skills)
            )
            if allowed:
                matches = Jira().similar(row["draft"]["query"])
                allowed = matches == row["draft"]["matches"]
        except (Refused, KeyError, OSError, httpx.HTTPError, ValueError, TypeError):
            allowed = False
        if not allowed:
            db.execute("update followup set state='Gesperrt' where id=%s", (row["id"],))
            audit(db, row["owner_name"], "Jira-Aktion gesperrt", str(row["id"]))
            return True
        # Ab hier niemals automatisch wiederholen. Auch ein verlorenes ACK kann eine Anlage bedeuten.
        db.execute(
            "update followup set state='Ausgang ungeklärt' where id=%s", (row["id"],)
        )
    try:
        url = (
            f"http://127.0.0.1:{int(os.environ['PORTAL_PORT'])}/#{row['execution_id']}"
        )
        result = Jira(True).send(row["action"], url)
    except (PermissionError, OSError, httpx.HTTPError, ValueError, KeyError, TypeError):
        return True
    with connect() as db:
        db.execute(
            "update followup set state='Ausgeführt',response=%s where id=%s",
            (result, row["id"]),
        )
        audit(db, row["owner_name"], "Jira-Aktion bestätigt", str(row["id"]))
    return True


if __name__ == "__main__":
    while True:
        if not process():
            time.sleep(0.5)
