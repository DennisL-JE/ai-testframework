"""Isolierter Playwright-Dienst mit flüchtigen Kontexten und kontrollierter Übergabe."""

import asyncio
import base64
import hmac
import time
from contextlib import asynccontextmanager, suppress
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
from uuid import UUID

from fastapi import FastAPI, HTTPException, Request
from leitstand_rf.recorded import Step
from playwright.async_api import Error, async_playwright

from demo.record import router

BASE = "http://127.0.0.1:8000/site/"
SECRET = Path("/run/secrets/recorder_key").read_text().strip()


@dataclass
class Session:
    ctx: Any
    page: Any
    until: float
    tab: str = "login"
    original: Any = None
    steps: list[Step] = field(default_factory=list)
    lock: asyncio.Lock = field(default_factory=asyncio.Lock)


sessions: dict[UUID, Session] = {}


async def cleanup():
    while True:
        await asyncio.sleep(5)
        for key, s in list(sessions.items()):
            if s.until <= time.monotonic() and not s.lock.locked():
                sessions.pop(key, None)
                await s.ctx.close()


@asynccontextmanager
async def lifespan(app):
    async with async_playwright() as engine:
        app.state.browser = await engine.chromium.launch()
        timer = asyncio.create_task(cleanup())
        try:
            yield
        finally:
            timer.cancel()
            with suppress(asyncio.CancelledError):
                await timer
            await app.state.browser.close()


app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None)
app.include_router(router)


async def trusted(s):
    if s.tab == "login" or s.page.url != BASE + s.tab:
        raise HTTPException(409)
    signal = "Auftrag · QS-A" if s.tab == "order" else "Belege · QS-A"
    if await s.page.locator("#account").inner_text() != signal:
        raise HTTPException(409)


async def view(s):
    targets = []
    frame = None
    if s.tab != "login":
        await trusted(s)
        image = await s.page.screenshot(type="jpeg", quality=78)
        await trusted(s)
        frame = base64.b64encode(image).decode()
        for kind in (
            ("ref", "region", "row", "qty", "open", "login", "unknown")
            if s.tab == "order"
            else ("upload", "download")
        ):
            root = s.page.frame_locator("#items") if kind == "qty" else s.page
            rect = await root.locator("#" + kind).bounding_box()
            if rect:
                targets.append({"kind": kind, **rect})
    return {"tab": s.tab, "frame": frame, "steps": s.steps, "targets": targets}


async def operate(s, step):
    await trusted(s)
    page = s.page
    key = step.kind
    if (s.tab == "files") != (key in ("upload", "download", "back")) or len(
        s.steps
    ) >= 100:
        raise HTTPException(409)
    # Nur bekannte Geschäftsfelder der positiv bestätigten Seite auslesen.
    if key in ("ref", "qty"):
        area = page.frame_locator("#items") if key == "qty" else page
        target = area.locator("#" + key)
        if await target.get_attribute("type") in ("password", "hidden"):
            raise HTTPException(403)
        await target.fill(step.value)
        step = Step(kind=key, value=await target.input_value())
    elif key == "region":
        target = page.locator("#region")
        await target.select_option(step.value)
        step = Step(kind=key, value=await target.input_value())
    elif key == "open":
        async with page.expect_popup() as opened:
            await page.locator("#open").click()
        s.original = page
        s.page = await opened.value
        await s.page.wait_for_url(BASE + "files")
        s.tab = "files"
    elif key == "back":
        await s.original.bring_to_front()
        await page.close()
        s.page = s.original
        s.tab = "order"
    elif key == "upload":
        await page.locator("#upload").set_input_files(
            {"name": "Beleg.txt", "mimeType": "text/plain", "buffer": b"Beleg 4711"}
        )
    elif key == "download":
        async with page.expect_download() as pending:
            await page.locator("#download").click()
        file = await pending.value
        if file.suggested_filename != "Beleg.txt" or await file.failure():
            raise HTTPException(409)
        await file.delete()
    elif key == "login":
        s.tab = "login"
        await page.locator("#login").click()
        await page.wait_for_url(BASE + "login")
    else:
        await page.locator("#" + key).click()
    s.steps.append(step)
    return await view(s)


@app.post("/capture/{key}/{action}")
async def command(req: Request, key: UUID, action: str, step: Step | None = None):
    if not hmac.compare_digest(
        req.headers.get("authorization", ""), "Bearer " + SECRET
    ):
        raise HTTPException(403)
    s = sessions.get(key)
    if action == "open":
        if s or len(sessions) >= 12:
            raise HTTPException(409)
        ctx = await app.state.browser.new_context(
            viewport={"width": 820, "height": 486}, service_workers="block"
        )
        ctx.set_default_timeout(3500)

        async def route(r):
            if r.request.url.startswith(BASE):
                await r.continue_()
            else:
                await r.abort()

        await ctx.route("**/*", route)
        page = await ctx.new_page()
        s = Session(ctx, page, time.monotonic() + 900)
        sessions[key] = s
        await page.goto(BASE + "login")
        return await view(s)
    if not s or s.until <= time.monotonic():
        raise HTTPException(410)
    async with s.lock:
        try:
            if action == "close":
                sessions.pop(key, None)
                await s.ctx.close()
                return {"closed": True}
            if (
                action == "confirm"
                and s.tab == "login"
                and s.page.url == BASE + "login"
            ):
                await s.page.locator("#confirm").click()
                await s.page.wait_for_url(BASE + "order")
                s.tab = "order"
                return await view(s)
            if action == "step" and step:
                return await operate(s, step)
            if action == "read":
                return await view(s)
            raise HTTPException(409)
        except Error:
            raise HTTPException(409) from None
