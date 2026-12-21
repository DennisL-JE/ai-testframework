import os
from typing import Literal

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse

app = FastAPI()
site = os.environ["SITE"]
order = "4711" if site == "QS-A" else "8123"


@app.get("/orders/{number}")
def read(number: str):
    if number != order:
        raise HTTPException(404, "Auftrag unbekannt")
    return {
        "number": order,
        "site": site,
        "company": "1000",
        "sales": "1100/01/00" if site == "QS-A" else "2000/02/00",
        "customer": "K-" + order,
        "product": "P-" + order,
        "exclusive": site == "QS-A",
    }


@app.get("/", response_class=HTMLResponse)
def page(scenario: Literal["normal", "missing", "error"] = "normal"):
    if scenario == "error":
        raise HTTPException(503, "Simulierter Ausfall")
    field = f'<strong id="number">{order}</strong>' if scenario == "normal" else ""
    return f"""<!doctype html><html lang="de"><title>Simulation</title>
    <style>body{{font:24px system-ui;padding:50px;background:#eef6fb;color:#183351}}</style>
    <p>Lokaler Simulator · {site}</p><h1>Auftrag {field}</h1>
    <label>Notiz <input></label><p id="clock"></p><script>setInterval(()=>clock.innerText=new Date().toISOString(),100)</script></html>"""


if "SIM_STORE" in os.environ:
    from .receipts import database, router

    database().close()

    app.include_router(router)
