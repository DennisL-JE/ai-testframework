"""Dauerhafte Bindung je Auftrag, technische Wiederholungen nur am gebundenen Zugang."""

import json
import time
from dataclasses import dataclass
from uuid import UUID

from apps.api.security import vault
from apps.api.storage import connect

from .guard import SafePicture, clean, outbound
from .provider import BASES, Access, OpenAICompatible, ProviderAdapter, ProviderError

adapter: ProviderAdapter = OpenAICompatible()


class Refused(Exception):
    pass


@dataclass(frozen=True)
class Job:
    id: UUID
    revision: int
    access: Access
    required: bool
    probe: bool


def current(db, skill):
    return db.execute(
        """select a.*,b.version from
       (select * from ai_binding where skill=%s order by version desc limit 1) b
       join ai_access a on b.revision=a.revision where not exists
       (select from ai_access x where x.name=a.name and x.revision>a.revision)""",
        (skill,),
    ).fetchone()


def checked_access(row, required, probe=False) -> Access:
    if not row or not row["config"]["active"]:
        raise Refused(
            "Kein aktiver Zugang zugeordnet. Bitte die Administration verständigen."
        )
    access = Access(**row["config"])
    if access.base != BASES[access.provider]:
        raise Refused("Gespeicherter Endpunkt ist im lokalen Profil nicht freigegeben.")
    if access.reference != "model_key":
        from apps.api.parameters import read

        if read()[1].references.get(access.reference) != "model_key":
            raise Refused("Geheimnisreferenz für dieses Modell fehlt.")
    if not access.text or (required and not access.images):
        raise Refused("Die benötigte Modellfähigkeit fehlt.")
    if not probe and (
        "text" not in row["verified"] or (required and "images" not in row["verified"])
    ):
        raise Refused("Die Modellfähigkeit ist ungeprüft.")
    # Vor dem Binden des Auftrags auf die erlaubte Vault-Referenz auflösen.
    return access.model_copy(update={"reference": "model_key"})


def bind(actor, skill, version, required=False, probe=None):
    with connect() as db:
        row = (
            current(db, skill)
            if probe is None
            else db.execute(
                "select * from ai_access where revision=%s", (probe,)
            ).fetchone()
        )
        access = checked_access(row, required, probe is not None)
        job = db.execute(
            """insert into ai_job(skill,skill_version,revision,binding,actor)
         values(%s,%s,%s,%s,%s) returning id""",
            (skill, version, row["revision"], row.get("version"), actor),
        ).fetchone()
        return Job(job["id"], row["revision"], access, required, probe is not None)


def perform(job: Job, data: dict, picture: SafePicture | None = None):
    cfg = job.access
    with connect() as db:
        if not db.execute(
            "update ai_job set state='läuft' where id=%s and state='gebunden' returning id",
            (job.id,),
        ).fetchone():
            raise Refused("Auftrag wurde bereits verarbeitet.")
    state = "Fehler"
    try:
        for attempt in range(cfg.retries + 1):
            if attempt:
                time.sleep(0.2 * 2 ** (attempt - 1))
            with connect() as db:
                # Transaktionssperren werden auch nach einem Prozessabbruch freigegeben.
                if not any(
                    db.execute(
                        "select pg_try_advisory_xact_lock(hashtext(%s),%s) ok",
                        (cfg.name, i),
                    ).fetchone()["ok"]
                    for i in range(cfg.parallel)
                ):
                    raise Refused("Zugang ist ausgelastet.")
                policy = db.execute(
                    "select send_images,private_fields from installation for share"
                ).fetchone()
                vault.resolve(cfg.reference)
                parts = outbound(data, picture, policy, cfg.images)
                if job.required and len(parts) == 1:
                    raise Refused(
                        "Bildversand ist gesperrt oder die Bildquelle ist ungeprüft."
                    )
                size = len(json.dumps(parts, ensure_ascii=False).encode())
                if size > cfg.input_bytes:
                    raise Refused("Eingabe zu groß.")
                if (
                    cfg.limit is not None
                    and (attempt + 1)
                    * (
                        (size + 64) * (cfg.price_in or 0)
                        + cfg.output_tokens * (cfg.price_out or 0)
                    )
                    / 1e6
                    > cfg.limit
                ):
                    raise Refused("Kostenlimit überschritten.")
                started = time.monotonic()
                result = None
                failure = None
                retry = False
                price = None
                try:
                    result = adapter.request(cfg, parts, job.probe)
                except ProviderError as err:
                    failure = (
                        "Technischer Fehler"
                        if err.retry
                        else "Zugang oder Modell ungeeignet"
                    )
                    retry = err.retry
                if (
                    result
                    and result.prompt is not None
                    and result.completion is not None
                    and cfg.price_in is not None
                    and cfg.price_out is not None
                ):
                    price = (
                        result.prompt * cfg.price_in + result.completion * cfg.price_out
                    ) / 1e6
                db.execute(
                    """insert into ai_usage(job,elapsed_ms,prompt,completion,picture,failure,cost)
                values(%s,%s,%s,%s,%s,%s,%s)""",
                    (
                        job.id,
                        round((time.monotonic() - started) * 1000),
                        result.prompt if result else None,
                        result.completion if result else None,
                        len(parts) > 1,
                        failure,
                        price,
                    ),
                )
                if result:
                    state = "beendet"
                    return clean(result.answer, set())
            if not retry:
                break
        raise Refused(failure or "Modell nicht erreichbar")
    finally:
        with connect() as db:
            db.execute("update ai_job set state=%s where id=%s", (state, job.id))
