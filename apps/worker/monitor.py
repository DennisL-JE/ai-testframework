"""Unabhängige Erreichbarkeitsprüfung. Keine Steuerrechte und keine Anfrageinhalte."""

import time

import httpx
import psycopg

from apps.api.storage import connect


def record(db, ready):
    previous = db.execute("select ready from service_probe for update").fetchone()
    db.execute(
        """insert into service_probe(ready) values(%s) on conflict(singleton) do update
                set ready=excluded.ready,checked=clock_timestamp()""",
        (ready,),
    )
    if not previous or previous["ready"] != ready:
        db.execute(
            "insert into service_event(event) values(%s)",
            ("Portal erreichbar" if ready else "Portal ausgefallen",),
        )


def main():
    with httpx.Client(timeout=1, trust_env=False) as client:
        while True:
            try:
                ready = (
                    client.get("http://api:8000/api/v1/health")
                    .raise_for_status()
                    .json()
                    .get("ready")
                    is True
                )
            except (httpx.HTTPError, ValueError, AttributeError):
                ready = False
            try:
                with connect() as db:
                    record(db, ready)
            except psycopg.Error:
                print("Betriebsprotokoll nicht erreichbar", flush=True)
            time.sleep(0.75)


if __name__ == "__main__":
    main()
