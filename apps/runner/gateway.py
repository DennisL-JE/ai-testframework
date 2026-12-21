"""Flüchtiger Livezugang für den unveränderlichen lokalen Demo-Ursprung."""

import asyncio
import base64
import os
import subprocess
import sys
import time
from pathlib import Path
from typing import Literal

import uvicorn
from fastapi import FastAPI, HTTPException, Response
from leitstand_rf.plan import Limits
from leitstand_rf.variants import Inputs
from playwright.async_api import Error as BrowserError
from playwright.async_api import async_playwright
from pydantic import BaseModel, ConfigDict, Field

from .process import execute

BASE = "http://127.0.0.1:8090"
WORK = Path("/work")
app = FastAPI()


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid")
    action: Literal["click", "type", "scroll"]
    phase: Literal["login", "view"]
    x: int = Field(default=0, ge=0, lt=960)
    y: int = Field(default=0, ge=0, lt=540)
    text: str = Field(default="", max_length=1, pattern=r"^[^\x00-\x1f]*$")
    delta: int = Field(default=0, ge=-600, le=600)
    expires: float


async def permitted(phase):
    page = app.state.page
    if phase != app.state.phase or page.is_closed() or Path("/tmp/abort").exists():
        return False
    if phase == "login":
        return page.url == BASE + "/login" and time.time() < app.state.deadline
    return (
        phase == "view"
        and page.url in {BASE + "/home", BASE + "/detail"}
        and await page.locator("#account").text_content(timeout=300) == app.state.signal
    )


@app.get("/frame/{phase}")
async def frame(phase: str):
    if not await permitted(phase):
        raise HTTPException(403)
    page = app.state.page
    session = await page.context.new_cdp_session(page)
    packet = asyncio.get_running_loop().create_future()

    def receive(message):
        if not packet.done():
            packet.set_result(message)

    session.on("Page.screencastFrame", receive)
    try:
        await session.send("Page.startScreencast", {"format": "jpeg", "quality": 70})
        message = await asyncio.wait_for(packet, timeout=1)
        data = base64.b64decode(message["data"])
        captured = message["metadata"].get("timestamp", time.time())
    finally:
        await session.detach()
    if page != app.state.page:
        raise HTTPException(403)
    if not await permitted(phase):
        raise HTTPException(403)
    return Response(
        data,
        media_type="image/jpeg",
        headers={"X-Captured": str(captured), "X-Tabs": str(len(page.context.pages))},
    )


@app.post("/input")
async def control(command: Input):
    if (
        not await permitted(command.phase)
        or not time.time() < command.expires <= time.time() + 1
    ):
        raise HTTPException(403)
    page = app.state.page
    if command.action == "click":
        await page.mouse.click(command.x, command.y)
    elif command.action == "type":
        await page.keyboard.insert_text(command.text)
    else:
        await page.mouse.wheel(0, command.delta)
    return {"accepted": True}


def phase(value):
    app.state.phase = value
    temp = WORK / "phase.tmp"
    temp.write_text(value)
    temp.replace(WORK / "phase")


async def main():
    guided = os.environ.get("GUIDED_ID")
    folder = Path("/input") if guided else WORK / "source"
    suite = (folder / "suite").read_text()
    extra = []
    if guided:
        from leitstand_rf.guided import verify

        from .booking import arguments

        if suite != "guided.robot" or os.environ["SCENARIO"] != "mfa":
            raise ValueError("Unzulässige Probe")
        rule = verify(folder)
        if (folder / "permission").is_file() and rule.operation == "anlegen":
            extra = arguments((folder / "permission").read_text(), guided, "normal") + [
                "--variable",
                "FREIGABE:ja",
            ]
    elif suite not in ("demo.robot", "read.robot"):
        raise ValueError("Unbekannte Suite")
    inputs = Inputs.model_validate_json((WORK / "inputs.json").read_bytes())
    os.environ["SITE"] = inputs.site
    app.state.signal = inputs.profiles[0].signal
    scenario = os.environ["SCENARIO"]
    target = await asyncio.create_subprocess_exec(
        *[
            sys.executable,
            "-m",
            "uvicorn",
            "demo.login:app",
            "--host",
            "127.0.0.1",
            "--port",
            "8090",
            "--no-access-log",
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    async with asyncio.timeout(10):
        while True:
            try:
                _, writer = await asyncio.open_connection("127.0.0.1", 8090)
                writer.close()
                break
            except OSError:
                await asyncio.sleep(0.05)
    phase("starting")
    async with async_playwright() as engine:
        browser = await engine.chromium.launch(
            executable_path=engine.chromium.executable_path,
            args=[
                "--remote-debugging-port=9222",
                "--remote-debugging-address=127.0.0.1",
            ],
        )
        context = await browser.new_context(
            viewport={"width": 960, "height": 540}, accept_downloads=False
        )
        page = await context.new_page()
        app.state.page = page

        def follow(new):
            app.state.page = new

            def closed(_):
                if context.pages:
                    app.state.page = context.pages[-1]

            new.on("close", closed)

        async def capture_detail():
            try:
                if page.url != BASE + "/detail" or not await permitted("view"):
                    return
                field = page.locator("main dl")
                if await field.locator("input,textarea,[contenteditable]").count():
                    return
                cropped = await field.screenshot(timeout=1200)
                if page.url == BASE + "/detail" and await permitted("view"):
                    (WORK / "detail.png").write_bytes(cropped)
            except BrowserError:
                return

        page.on("load", capture_detail)
        context.on("page", follow)
        server = uvicorn.Server(
            uvicorn.Config(
                app, uds="/work/live.sock", log_level="critical", access_log=False
            )
        )
        serving = asyncio.create_task(server.serve())
        while not server.started:
            await asyncio.sleep(0.02)
        limits = Limits.model_validate_json((WORK / "limits.json").read_bytes())
        rf = asyncio.create_task(
            execute(
                WORK,
                folder / suite,
                [
                    "--listener",
                    "/src/apps/runner/listener.py",
                    *inputs.arguments(),
                    *extra,
                ],
                limits,
            )
        )
        while not (WORK / "started").exists() and not rf.done():
            await asyncio.sleep(0.01)
        await page.goto(BASE + ("/login" if scenario == "mfa" else "/home"))
        if scenario == "mfa":
            app.state.deadline = time.time() + min(
                limits.login_seconds, *(p.seconds for p in inputs.profiles)
            )
            (WORK / "deadline").write_text(str(app.state.deadline))
            phase("login")
        while not rf.done():
            if (WORK / "cancel").exists() or (
                scenario == "mfa" and time.time() >= app.state.deadline
            ):
                phase("cancelled" if (WORK / "cancel").exists() else "timeout")
                Path("/tmp/abort").touch()
                break
            if (
                page.url == BASE + "/home"
                and await page.locator("#account").text_content() == app.state.signal
            ):
                phase("view")
                Path("/tmp/ready").touch()
                break
            await asyncio.sleep(0.05)
        await rf
        if app.state.phase == "view":
            phase("ended")
        server.should_exit = True
        await serving
        if browser.is_connected():
            await browser.close()
    target.terminate()
    await target.wait()


if __name__ == "__main__":
    asyncio.run(main())
