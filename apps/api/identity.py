import secrets
from hashlib import sha256
from typing import Annotated, Literal, Protocol

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, ConfigDict, Field, SecretStr

from .security import vault
from .storage import connect

router = APIRouter(prefix="/api/v1")
hasher = PasswordHasher()
dummy = hasher.hash(secrets.token_urlsafe())


class User(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={
            "examples": [
                {
                    "name": "team",
                    "role": "Fachanwender",
                    "active": True,
                    "apps": ["SAP"],
                }
            ]
        },
    )
    name: str = Field(pattern="^[a-z][a-z0-9_-]{1,39}$")
    role: Literal["Admin", "Fachanwender"]
    active: bool
    apps: list[str] = Field(max_length=100)

    def allowed(self, apps):
        return self.active and (self.role == "Admin" or set(apps) <= set(self.apps))


class Change(User):
    password: SecretStr | None = Field(default=None, min_length=12, max_length=128)


class Login(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str = Field(pattern="^[a-z][a-z0-9_-]{1,39}$", examples=["team"])
    password: SecretStr = Field(min_length=1, max_length=128)


class Identity(Protocol):
    def authenticate(self, db, credentials: Login) -> User | None: ...


class LocalIdentity:
    def authenticate(self, db, credentials: Login) -> User | None:
        row = db.execute(
            "select * from account where name=%s for share", (credentials.name,)
        ).fetchone()
        digest = row.pop("password_hash") if row else dummy
        try:
            hasher.verify(digest, credentials.password.get_secret_value())
        except VerifyMismatchError:
            return None
        return User(**row) if row and row["active"] else None


provider: Identity = LocalIdentity()


def seed(db):
    for name, role, apps in [
        ("admin", "Admin", []),
        ("sap", "Fachanwender", ["SAP"]),
        ("team", "Fachanwender", ["SAP", "Salesforce"]),
    ]:
        password = vault.resolve(name)
        if not db.execute("select 1 from account where name=%s", (name,)).fetchone():
            db.execute(
                "insert into account values(%s,%s,%s,true,%s)",
                (name, role, apps, hasher.hash(password.value)),
            )


def audit(db, actor, action, subject=None):
    db.execute(
        "insert into audit(actor,action,subject) values(%s,%s,%s)",
        (actor, action, subject),
    )


def digest(token):
    return sha256(token.encode()).digest()


def current(request: Request) -> User:
    with connect() as db:
        row = db.execute(
            "select a.name,role,apps,active from account a join portal_session using(name) where active and expires>now() and digest=%s",
            (digest(request.cookies.get("session", "")),),
        ).fetchone()
    if not row:
        raise HTTPException(401, "Bitte anmelden")
    return User(**row)


def admin(user: Annotated[User, Depends(current)]) -> User:
    if user.role != "Admin":
        raise HTTPException(403, "Admin-Rechte erforderlich")
    return user


@router.post("/session")
def login(data: Login, response: Response) -> User:
    with connect() as db:
        user = provider.authenticate(db, data)
        db.execute("delete from portal_session where expires<=now()")
        if user:
            token = secrets.token_urlsafe(32)
            db.execute(
                "insert into portal_session(digest,name) values(%s,%s)",
                (digest(token), user.name),
            )
            audit(db, user.name, "Anmeldung")
            response.set_cookie(
                "session", token, httponly=True, samesite="strict", max_age=28800
            )
        else:
            audit(db, None, "Anmeldung abgelehnt")
    if not user:
        raise HTTPException(401, "Anmeldung fehlgeschlagen")
    return user


@router.get("/session")
def session(user: Annotated[User, Depends(current)]) -> User:
    return user


@router.delete("/session", status_code=204)
def logout(
    request: Request, response: Response, user: Annotated[User, Depends(current)]
):
    with connect() as db:
        db.execute(
            "delete from portal_session where digest=%s",
            (digest(request.cookies["session"]),),
        )
        audit(db, user.name, "Abmeldung")
    response.delete_cookie("session")


@router.get("/users")
def users(actor: Annotated[User, Depends(admin)]) -> list[User]:
    with connect() as db:
        return [
            User(**row)
            for row in db.execute(
                "select name,role,active,apps from account order by name"
            )
        ]


@router.put("/users")
def save(change: Change, actor: Annotated[User, Depends(admin)]) -> User:
    if change.name == actor.name:
        raise HTTPException(409, "Eigenes Konto ist geschützt")
    with connect() as db:
        db.execute("select pg_advisory_xact_lock(15313)")
        if not db.execute(
            "select 1 from account where name=%s and role='Admin' and active for share",
            (actor.name,),
        ).fetchone():
            raise HTTPException(403, "Keine Berechtigung")
        row = db.execute(
            "select password_hash,active from account where name=%s for update",
            (change.name,),
        ).fetchone()
        if row and change.password:
            raise HTTPException(409, "Konto bereits vorhanden")
        if not row and not change.password:
            raise HTTPException(422, "Passwort für neues Konto erforderlich")
        from .parameters import read

        if set(change.apps) - {r.key for r in read()[1].rows if r.kind == "app"}:
            raise HTTPException(422, "Unbekannte Anwendung")
        if len(set(change.apps)) != len(change.apps):
            raise HTTPException(422, "Doppelte Anwendung")
        if row:
            db.execute(
                "update account set role=%s,active=%s,apps=%s where name=%s",
                (change.role, change.active, change.apps, change.name),
            )
        else:
            assert change.password
            db.execute(
                "insert into account values(%s,%s,%s,%s,%s)",
                (
                    change.name,
                    change.role,
                    change.apps,
                    change.active,
                    hasher.hash(change.password.get_secret_value()),
                ),
            )
        if not row or row["active"] != change.active:
            from .reporting import sync

            sync(db, change.name, change.active, actor=actor.name)
        if not change.active:
            db.execute("delete from portal_session where name=%s", (change.name,))
        audit(
            db, actor.name, "Konto geändert" if row else "Konto angelegt", change.name
        )
    return User(**change.model_dump(exclude={"password"}))
