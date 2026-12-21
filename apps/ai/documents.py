"""Beschränkte Textextraktion aus lokalen Dokumenten. Keine externen Referenzen laden."""

import base64
import binascii
import json
from hashlib import sha256
from html.parser import HTMLParser
from io import BytesIO
from zipfile import BadZipFile, ZipFile

import httpx

from apps.ai.gateway import Refused
from apps.ai.guard import clean
from apps.api.security import vault


class Text(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts: list[str] = []

    def handle_data(self, data):
        self.parts.append(data)


def confluence(page):
    if page not in ("100", "101"):
        raise Refused("Nicht freigegebene Confluence-Seite")
    try:
        response = httpx.get(
            "http://sources:8000/wiki/api/v2/pages/" + page,
            params={"body-format": "storage"},
            headers={"Authorization": "Bearer " + vault.resolve("source_reader").value},
            trust_env=False,
            follow_redirects=False,
            timeout=4,
        )
        doc = response.raise_for_status().json()
        if doc["id"] != page or doc["status"] != "current":
            raise Refused("Confluence-Stand nicht verfügbar")
        parser = Text()
        parser.feed(doc["body"]["storage"]["value"])
        return " ".join(parser.parts), doc["version"]["number"]
    except (KeyError, ValueError, httpx.HTTPError):
        raise Refused("Confluence nicht verfügbar") from None


def inspect_image(raw):
    from PIL import Image

    with Image.open(BytesIO(raw), formats=["JPEG", "PNG"]) as img:
        if img.width * img.height > 8000000:
            raise Refused("Bild zu groß")
        img.verify()
        return {"width": img.width, "height": img.height, "format": img.format}


def extract(ext, encoded):
    try:
        raw = base64.b64decode(encoded, validate=True)
        if not raw or len(raw) > 3000000:
            raise Refused("Dateigröße unzulässig")
        pictures = []
        text = ""
        if ext == "docx":
            from docx import Document

            with ZipFile(BytesIO(raw)) as archive:
                if (
                    len(archive.infolist()) > 300
                    or sum(f.file_size for f in archive.infolist()) > 12000000
                ):
                    raise Refused("Dokument zu groß")
                for name in archive.namelist():
                    if name.startswith("word/media/"):
                        pictures.append(inspect_image(archive.read(name)))
            doc = Document(BytesIO(raw))
            text = "\n".join(
                [p.text for p in doc.paragraphs]
                + [c.text for t in doc.tables for row in t.rows for c in row.cells]
            )
        elif ext == "pdf":
            from pypdf import PdfReader

            pdf = PdfReader(BytesIO(raw), strict=True)
            if pdf.is_encrypted or len(pdf.pages) > 35:
                raise Refused("PDF zu groß oder verschlüsselt")
            for page in pdf.pages:
                text += (page.extract_text() or "") + "\n"
                for pic in page.images:
                    pictures.append(inspect_image(pic.data))
        elif ext in ("png", "jpeg", "jpg"):
            pictures.append(inspect_image(raw))
        elif ext == "json":
            api = json.loads(raw)
            if (
                not isinstance(api, dict)
                or not str(api.get("openapi", "")).startswith("3.")
                or not isinstance(api.get("paths"), dict)
            ):
                raise Refused("OpenAPI 3 mit paths erwartet")
            text = json.dumps({"Pfade": api["paths"]}, ensure_ascii=False)
        else:
            raise Refused("Dateityp nicht erlaubt")
        return {
            "text": clean(text[:24000], set()),
            "pictures": pictures,
            "digest": sha256(raw).hexdigest(),
        }
    except Refused:
        raise
    except (BadZipFile, binascii.Error, ValueError, KeyError, TypeError, OSError):
        raise Refused("Dokument nicht lesbar") from None
    except Exception:  # noqa: BLE001 - Parserfehler ohne Dokumentinhalt melden
        raise Refused("Dokument nicht verarbeitbar") from None
