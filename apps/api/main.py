import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from .catalog import router as catalog_router
from .executions import router as run_router
from .identity import router, seed
from .security import SafeLog
from .storage import connect, migrate, settings
from .validation import router as validation_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.config = settings()
    with connect() as db:
        migrate(db)
        seed(db)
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


@app.get("/api/v1/health")
def health() -> Health:
    cfg = app.state.config
    with connect() as db:
        db.execute("SELECT id FROM installation").fetchone()
    return Health(
        title=cfg.title, version=app.version, timezone=cfg.timezone, ready=True
    )


app.include_router(router)
app.include_router(run_router)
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
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; img-src 'self' blob:; object-src 'none'; frame-ancestors 'none'"
    )
    return response


@app.exception_handler(RequestValidationError)
async def invalid(request, exc):
    return JSONResponse({"detail": "Ungültige Eingabe"}, 422)


app.mount("/", StaticFiles(directory="apps/web/dist", html=True, check_dir=False))
