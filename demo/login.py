"""Lokale Seiten im Netzwerk-Namensraum genau einer Ausführung."""

import json
import os
from pathlib import Path

from fastapi.responses import HTMLResponse

from .target import app, order, read, site

SCENARIO = os.environ.get("SCENARIO")
HEAD = """<!doctype html><html lang="de"><meta charset="utf-8"><style>
*{box-sizing:border-box}
body{font:18px system-ui;margin:0;background:#f2f5f8;color:#183550}
header{display:flex;align-items:center;justify-content:space-between;padding:0 36px;height:62px;background:#153a58;color:white;font-weight:600}
time{font:14px ui-monospace,monospace}
main{margin:24px 38px;padding:22px 28px;background:white;border-radius:12px;box-shadow:0 2px 5px #16354e17}
h1{font-size:26px;margin:4px 0 16px}p{line-height:1.55}
#account{font-size:15px;color:#335974;float:right}
button,input{font:inherit;padding:12px 18px;border-radius:7px;border:1px solid #879aab}
button{background:#0866ba;color:white;border:none;font-weight:550;cursor:pointer}
button:hover{background:#085497}
label{display:block}
[role=alert]{padding:10px 14px;border-left:4px solid #ba3636;background:#fff0ed}
dl{display:grid;grid-template-columns:repeat(3,1fr);gap:6px;padding:18px 0}
dt{font-size:14px;color:#546b80} dd{margin:0;font-size:23px;font-weight:600}
</style><header>Vertrieb · QS-A · Lokale Simulation<time id="clock"></time></header>
<script>setInterval(()=>clock.innerText=new Date().toISOString(),100)</script><main>""".replace(
    "QS-A", site
)
ACCOUNT = '<div id="account">Testkonto ' + site + "</div>"


@app.get("/login", response_class=HTMLResponse)
def login():
    return (
        HEAD
        + """<h1>Anmeldung erforderlich</h1><p>Zweiter Faktor ausstehend</p>
    <label style="position:absolute;left:460px;top:200px">Testcode <input autocomplete="off" type="password"></label>
    <button style="position:absolute;left:60px;top:260px;width:340px;height:64px" onclick="location.href='/home'">Bestätigung simulieren</button></main>"""
    )


@app.get("/home", response_class=HTMLResponse)
def home():
    action = "" if SCENARIO == "no-detail" else "location.href='/detail'"
    return (
        HEAD
        + ACCOUNT
        + f"""<h1>Vertriebsaufträge</h1>
    <p>Ausgewählter Vorgang · Standardauftrag</p>
    <button id="open" onclick="{action}">Auftrag öffnen</button>
    <label style="position:absolute;left:356px;top:228px">Notiz <input autocomplete="off"></label>
    <button style="position:absolute;left:50px;top:380px" onclick="window.open('/home','_blank')">In neuem Tab öffnen</button></main>"""
    )


def record_evidence(source, **fields):
    # Nur Simulatorwerte aus dem Auftrag. Login und Eingaben bleiben unberührt.
    if Path("/work").is_dir():
        with Path("/work/business.jsonl").open("a") as log:
            log.write(json.dumps({"source": source, **fields}) + "\n")


@app.get("/detail", response_class=HTMLResponse)
def detail():
    number = "" if SCENARIO == "empty" else order
    record_evidence(
        "SAP",
        number=number if SCENARIO != "missing" else None,
        alert=SCENARIO == "warning",
        company="1000",
    )
    field = "" if SCENARIO == "missing" else f'<span id="number">{number}</span>'
    customer = (
        ""
        if SCENARIO == "customer-missing"
        else f'<span id="customer">K-{order}</span>'
    )
    message = (
        '<p role="alert">Auftrag nicht freigegeben</p>' if SCENARIO == "warning" else ""
    )
    return (
        HEAD
        + ACCOUNT
        + f"""<h1>Standardauftrag</h1>{message}
    <dl><dt>Auftragsnummer</dt><dt>Auftraggeber</dt><dt>Buchungskreis</dt>
    <dd>{field}</dd><dd>{customer}</dd><dd id="company">1000</dd></dl>
    <label>Notiz <input autocomplete="off"></label></main>"""
    )


@app.get("/cpi/orders/{number}")
def routed_order(number: str):
    record = read(number)
    if SCENARIO == "wrong-object":
        record["number"] = "0000"
    record_evidence(
        "CPI",
        method="GET",
        path="/cpi/orders/" + number,
        number=record["number"],
        company=record["company"],
        status=200,
    )
    return record


@app.get("/salesforce/customers/K-" + order)
def customer():
    record_evidence("Salesforce", object="Customer", key="K-" + order, status=200)
    return {"id": "K-" + order}
