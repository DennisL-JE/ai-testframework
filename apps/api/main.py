import logging
import secrets
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated

import psycopg
from fastapi import Depends, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from .analysis import router as analysis_router
from .authoring import router as authoring_router
from .catalog import router as catalog_router
from .drafts import router as drafts_router
from .executions import router as run_router
from .followup import router as followup_router
from .identity import User, admin, router, seed
from .insights import router as insights_router
from .models import router as models_router
from .parameters import router as parameters_router
from .probes import router as probes_router
from .profiles import router as profiles_router
from .recordings import router as recordings_router
from .records import router as records_router
from .releases import router as releases_router
from .releases import seed_release
from .reporting import router as reporting_router
from .retention import router as retention_router
from .scopes import router as scopes_router
from .security import SafeLog
from .skills import router as skills_router
from .storage import connect, migrate, settings
from .validation import router as validation_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.config = settings()
    with connect() as db:
        migrate(db)
        seed(db)
        seed_release(db)
        db.execute("insert into service_event(event) values('Portal gestartet')")
    for logger in (logging.getLogger(), logging.getLogger("uvicorn")):
        for handler in logger.handlers:
            handler.addFilter(SafeLog())
    yield


app = FastAPI(
    title="Testleitstand",
    version="0.1.0",
    lifespan=lifespan,
    docs_url=None,
    redoc_url=None,
)


class Health(BaseModel):
    title: str
    version: str
    timezone: str
    ready: bool
    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "title": "Testleitstand",
                    "version": "0.1.0",
                    "timezone": "Europe/Berlin",
                    "ready": True,
                }
            ]
        }
    }


@app.get(
    "/api/v1/service",
    responses={
        200: {
            "content": {"application/json": {"example": {"events": [], "probe": None}}}
        }
    },
)
def service(user: Annotated[User, Depends(admin)]) -> dict:
    with connect() as db:
        return {
            "probe": db.execute(
                "select ready,checked,checked<now()-interval '5 seconds' stale from service_probe"
            ).fetchone(),
            "events": db.execute(
                "select * from service_event where recorded+keep_for('audit')>now() order by id desc limit 30"
            ).fetchall(),
        }


@app.get("/api/v1/health")
def health() -> Health:
    cfg = app.state.config
    with connect() as db:
        db.execute("SELECT id FROM installation").fetchone()
    return Health(
        title=cfg.title, version=app.version, timezone=cfg.timezone, ready=True
    )


app.include_router(router)
app.include_router(followup_router)
app.include_router(analysis_router)
app.include_router(insights_router)
app.include_router(authoring_router)
app.include_router(retention_router)
app.include_router(models_router)
app.include_router(skills_router)
app.include_router(probes_router)
app.include_router(records_router)
app.include_router(recordings_router)
app.include_router(drafts_router)
app.include_router(reporting_router)
app.include_router(releases_router)
app.include_router(scopes_router)
app.include_router(parameters_router)
app.include_router(run_router)
app.include_router(profiles_router)
app.include_router(catalog_router)
app.include_router(validation_router)


@app.middleware("http")
async def protect(request: Request, call_next):
    if (
        request.method in {"PUT", "POST", "DELETE", "PATCH"}
        and request.url.path != "/api/v1/health"
        and request.headers.get("x-portal") != "1"
    ):
        return JSONResponse({"detail": "Ungültige Herkunft"}, 403)
    origin = request.headers.get("origin")
    if origin and origin not in (
        "http://" + request.headers["host"],
        "https://" + request.headers["host"],
    ):
        return JSONResponse({"detail": "Fremder Ursprung"}, 403)
    nonce = secrets.token_urlsafe(24)
    if request.url.path in ("/", "/index.html") and request.method == "GET":
        response = HTMLResponse(
            Path("apps/web/dist/index.html")
            .read_text()
            .replace("<head>", f'<head><meta name="style-nonce" content="{nonce}">')
        )
    else:
        response = await call_next(request)
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Content-Security-Policy"] = (
        f"default-src 'self'; style-src 'self' 'nonce-{nonce}'; img-src 'self' blob:; object-src 'none'; frame-ancestors 'none'"
    )
    return response


@app.exception_handler(psycopg.Error)
async def database_failure(request: Request, exc: psycopg.Error):
    if exc.sqlstate == "PT503":
        return JSONResponse(
            {"detail": "Wartung aktiv. Neue Starts sind vorübergehend gesperrt."}, 503
        )
    return JSONResponse(
        {"detail": "Datenbankfehler. Vorgang in der Übersicht prüfen."}, 503
    )


@app.exception_handler(RequestValidationError)
async def invalid(request, exc):
    return JSONResponse({"detail": "Ungültige Eingabe"}, 422)


app.mount("/", StaticFiles(directory="apps/web/dist", html=True, check_dir=False))
