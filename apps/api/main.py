from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from .storage import connect, migrate, settings


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.config = settings()
    with connect() as db:
        migrate(db)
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


app.mount("/", StaticFiles(directory="apps/web/dist", html=True, check_dir=False))
