"""Nur synthetische Anmeldung und Belege im abgeschotteten Aufnahmedienst."""

from fastapi import APIRouter
from fastapi.responses import HTMLResponse, PlainTextResponse

router = APIRouter(prefix="/site")
HEAD = """<!doctype html><html lang=de><meta charset=utf-8><style>
body{font:20px system-ui;color:#153753;background:#f3f7fa;padding:16px;margin:0}
main{margin-top:12px;padding:14px;background:white;border-radius:10px}
button,input,select{font:inherit;padding:7px;border-radius:4px;border:1px solid #7d9bad}
button{background:#0964a1;color:white}iframe{width:95%;height:92px;border:0}
td{padding:9px}label{display:block;margin:4px 0 14px}</style>"""


@router.get("/login", response_class=HTMLResponse)
def login():
    return (
        HEAD
        + """<h1>Bestätigung der Testanmeldung</h1><input type=password autocomplete=off>
    <button id=confirm onclick="location.href='/site/order'">Bestätigen</button>"""
    )


@router.get("/order", response_class=HTMLResponse)
def order():
    return (
        HEAD
        + """<b id=account>Auftrag · QS-A</b><main>
    <label>Referenz <input id=ref autocomplete=off></label>
    <label>Region <select id=region><option value=DE>Deutschland</option><option value=AT>Österreich</option></select></label>
    <table><tr><td>Artikel 4711</td><td><button id=row onclick="this.textContent='Gewählt'">Auswählen</button></td></tr></table>
    <iframe id=items src="/site/items"></iframe>
    <button id=open onclick="window.open('/site/files','_blank')">Dokumente öffnen</button>
    <button id=login onclick="location.href='/site/login'">Erneut anmelden</button>
    <button id=unknown>Zeichnung</button></main>"""
    )


@router.get("/items", response_class=HTMLResponse)
def items():
    return HEAD + "<label>Menge <input id=qty inputmode=numeric></label>"


@router.get("/files", response_class=HTMLResponse)
def files():
    return (
        HEAD
        + """<b id=account>Belege · QS-A</b><main>
    <label>Beleg anhängen <input id=upload type=file></label>
    <a id=download href="/site/document" download="Beleg.txt">Beleg herunterladen</a>
    </main>"""
    )


@router.get("/document", response_class=PlainTextResponse)
def document():
    return "Beleg 4711"
