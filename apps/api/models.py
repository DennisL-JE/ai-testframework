from typing import Annotated, Literal

import httpx
from fastapi import APIRouter, Depends, HTTPException
from psycopg.types.json import Jsonb
from pydantic import BaseModel, ConfigDict, Field

from apps.ai import gateway, skills
from apps.ai.gateway import Refused, bind, perform
from apps.ai.guard import color_sample
from apps.ai.provider import BASES, Access

from .identity import User, admin, audit, current
from .parameters import read as settings
from .security import vault
from .skills import capabilities
from .storage import connect

router = APIRouter(prefix="/api/v1/ai")
Admin = Annotated[User, Depends(admin)]


class Policy(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        strict=True,
        json_schema_extra={
            "examples": [{"send_images": False, "private_fields": ["Adresse"]}]
        },
    )
    send_images: bool
    private_fields: list[Annotated[str, Field(pattern=r"^[\p{L}0-9 _.-]{1,60}$")]] = (
        Field(max_length=60)
    )


class Assignment(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        strict=True,
        json_schema_extra={"examples": [{"skill": "Analyse", "revision": 1}]},
    )
    skill: str = Field(max_length=60)
    revision: int | None = Field(ge=1)


class Toggle(BaseModel):
    model_config = ConfigDict(
        extra="forbid", strict=True, json_schema_extra={"examples": [{"online": True}]}
    )
    online: bool


class PromptAgent(BaseModel):
    agent: Literal["Bericht", "Erstellen"]
    reason: str | None


@router.get(
    "/agents",
    responses={
        200: {
            "content": {
                "application/json": {
                    "example": [
                        {"agent": "Bericht", "reason": None},
                        {"agent": "Erstellen", "reason": "SAP-Berechtigung fehlt."},
                    ]
                }
            }
        },
        401: {"description": "Anmeldung erforderlich"},
        503: {"description": "Skill-Stand nicht lesbar"},
    },
)
def prompt_agents(user: Annotated[User, Depends(current)]) -> list[PromptAgent]:
    """Nur frei adressierbare Agenten, ohne Zugangsdaten oder Anlage eines KI-Auftrags."""
    try:
        _, registry = skills.read()
    except Refused as err:
        raise HTTPException(503, str(err)) from None
    result = []
    with connect() as db:
        for agent in ("Bericht", "Erstellen"):
            reason = None
            skill = next((s for s in registry.skills if s.agent == agent), None)
            if agent == "Erstellen" and not user.allowed(["SAP"]):
                reason = "SAP-Berechtigung fehlt."
            elif not skill:
                reason = "Kein Skill zugeordnet."
            else:
                try:
                    gateway.checked_access(
                        gateway.current(db, skill.name), skill.images
                    )
                except Refused as err:
                    reason = str(err)
                except ValueError:
                    reason = "Anbieter oder Modell ist ungültig."
            result.append(PromptAgent(agent=agent, reason=reason))
    return result


@router.get(
    "",
    responses={
        200: {
            "content": {
                "application/json": {
                    "example": {
                        "access": [],
                        "policy": {"send_images": False, "private_fields": []},
                    }
                }
            }
        }
    },
)
def read(user: Admin) -> dict:
    with connect() as db:
        models = db.execute(
            "select distinct on (name) revision,config,verified from ai_access order by name,revision desc"
        ).fetchall()
        assigned = db.execute(
            "select distinct on (skill) skill,revision,version from ai_binding order by skill,version desc"
        ).fetchall()
        usage = db.execute("""select config->>'provider' provider,config->>'model' model,j.skill,
         count(*) requests,count(*) filter(where picture) pictures,round(avg(elapsed_ms),1) latency,
         round(100*avg((failure is not null)::int),1) errors,sum(prompt) inputs,sum(completion) outputs,
         case when count(cost)=count(*) then sum(cost) end cost
         from ai_usage u join ai_job j on u.job=j.id join ai_access a using(revision)
         group by 1,2,3 order by 1,2,3""").fetchall()
        return {
            "bases": BASES,
            "references": [
                key
                for key, source in settings()[1].references.items()
                if source == "model_key"
            ],
            "access": models,
            "assignments": assigned,
            "skills": capabilities(),
            "usage": usage,
            "policy": db.execute(
                "select send_images,private_fields from installation"
            ).fetchone(),
        }


@router.put("/policy")
def change(user: Admin, policy: Policy) -> dict:
    with connect() as db:
        db.execute(
            "update installation set send_images=%s,private_fields=%s",
            (policy.send_images, policy.private_fields),
        )
        audit(
            db,
            user.name,
            "KI-Datenregeln geändert",
            "Bilder erlaubt" if policy.send_images else "Bilder gesperrt",
        )
        return policy.model_dump()


@router.post("/access", status_code=201)
def save(user: Admin, access: Access) -> dict:
    if settings()[1].references.get(access.reference) != "model_key":
        raise HTTPException(422, "Unbekannte Modellreferenz")
    with connect() as db:
        row = db.execute(
            "insert into ai_access(name,config,actor) values(%s,%s,%s) returning revision",
            (access.name, Jsonb(access.model_dump()), user.name),
        ).fetchone()
        audit(
            db,
            user.name,
            "KI-Zugang gespeichert",
            access.name + " · " + str(row["revision"]),
        )
        return row


@router.post(
    "/test/{revision}",
    responses={
        200: {"content": {"application/json": {"example": {"verified": ["text"]}}}}
    },
)
def test_access(user: Admin, revision: Annotated[int, Field(gt=0)]) -> dict:
    with connect() as db:
        row = db.execute(
            "update ai_access set verified='{}' where revision=%s returning config",
            (revision,),
        ).fetchone()
        if not row:
            raise HTTPException(404, "Zugang fehlt")
    try:
        plain = bind(user.name, "Verbindungstest", "1", probe=revision)
        if perform(plain, {"Frage": "Antworte nur mit BEREIT"}) != "BEREIT":
            raise Refused("Textprüfung fehlgeschlagen")
        verified = ["text"]
        if row["config"]["images"]:
            visual = bind(user.name, "Bildtest", "1", True, revision)
            if (
                perform(
                    visual,
                    {"Frage": "Welche Farbe hat das Bild? Nur Großbuchstaben."},
                    color_sample(),
                )
                != "BLAU"
            ):
                raise Refused("Bildprüfung fehlgeschlagen")
            verified.append("images")
    except Refused as error:
        raise HTTPException(409, str(error)) from None
    with connect() as db:
        db.execute(
            "update ai_access set verified=%s where revision=%s", (verified, revision)
        )
        audit(db, user.name, "KI-Zugang geprüft", str(revision))
    return {"verified": verified}


@router.put("/assignment")
def assign(user: Admin, change: Assignment) -> dict:
    with connect() as db:
        skills = capabilities()
        if change.skill not in skills:
            raise HTTPException(404, "Skill fehlt")
        if change.revision is not None:
            row = db.execute(
                """select * from ai_access a where revision=%s and not exists
             (select 1 from ai_access x where x.name=a.name and x.revision>a.revision) for share""",
                (change.revision,),
            ).fetchone()
            if (
                not row
                or not row["config"]["active"]
                or "text" not in row["verified"]
                or (skills[change.skill] and "images" not in row["verified"])
            ):
                raise HTTPException(
                    409, "Aktiver Zugang mit geprüfter Fähigkeit erforderlich"
                )
        out = db.execute(
            "insert into ai_binding(skill,revision,actor) values(%s,%s,%s) returning version",
            (change.skill, change.revision, user.name),
        ).fetchone()
        audit(
            db,
            user.name,
            "KI-Zuordnung geändert",
            f"{change.skill} · {change.revision} · {out['version']}",
        )
        return out


@router.put("/simulation")
def simulate(user: Admin, value: Toggle) -> dict:
    try:
        response = httpx.put(
            "http://model:8000/status",
            params={"online": value.online},
            headers={"Authorization": "Bearer " + vault.resolve("model_key").value},
            trust_env=False,
            follow_redirects=False,
            timeout=2,
        )
        response.raise_for_status()
    except httpx.HTTPError:
        raise HTTPException(503, "Simulator nicht erreichbar") from None
    with connect() as db:
        audit(db, user.name, "Modellsimulation geändert", str(value.online))
    return response.json()
