"""Eigener lokaler Dienst im Netzwerk-Namensraum der aktuellen Ausführung."""

from fastapi.responses import HTMLResponse

from .target import app, order, site

HEAD = """<!doctype html><html lang="de"><meta charset="utf-8"><style>
body{font:22px system-ui;padding:42px;background:#ecf7fd;color:#153851}
button,input{padding:14px;font:inherit;border-radius:8px;border:1px solid #abc}
button{background:#006955;color:white}
</style><p>QS-A · Lokale Simulation</p><time id="clock"></time>
<script>setInterval(()=>clock.innerText=new Date().toISOString(),100)</script>""".replace(
    "QS-A", site
)


@app.get("/login", response_class=HTMLResponse)
def login():
    return (
        HEAD
        + """<h1>Anmeldung erforderlich</h1><p>Zweiter Faktor ausstehend</p>
    <button style="position:absolute;left:60px;top:260px;width:340px;height:64px" onclick="location.href='/home'">Bestätigung simulieren</button>"""
    )


@app.get("/home", response_class=HTMLResponse)
def home():
    return (
        HEAD
        + """<h1 id="account">Testkonto """
        + site
        + """</h1>
    <button id="open" onclick="location.href='/detail'">Auftrag öffnen</button>
    <label>Notiz <input autocomplete="off"></label>
    <button style="position:absolute;left:50px;top:380px" onclick="window.open('/home','_blank')">In neuem Tab öffnen</button>"""
    )


@app.get("/detail", response_class=HTMLResponse)
def detail():
    import os

    field = (
        "" if os.environ.get("SCENARIO") == "missing" else f'<b id="number">{order}</b>'
    )
    return (
        HEAD
        + '<h1 id="account">Testkonto '
        + site
        + "</h1><p>Auftrag "
        + field
        + '<span id="company">1000</span>'
        + (
            ""
            if os.environ.get("SCENARIO") == "customer-missing"
            else f'<span id="customer">K-{order}</span>'
        )
        + '</p><label>Notiz <input autocomplete="off"></label>'
    )


@app.get("/salesforce/customers/K-" + order)
def customer():
    return {"id": "K-" + order}
