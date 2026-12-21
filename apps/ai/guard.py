"""Regeln auf Geschäftsdaten und geschützte Bildquellen vor jedem Versuch anwenden."""

import base64
import json
import re
import struct
import zlib
from dataclasses import dataclass

from apps.api.security import vault


@dataclass(frozen=True)
class SafePicture:
    data: bytes
    mime: str


def color_sample():
    def chunk(kind, data):
        return (
            struct.pack(">I", len(data))
            + kind
            + data
            + struct.pack(">I", zlib.crc32(kind + data))
        )

    return SafePicture(
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">IIBBBBB", 32, 32, 8, 2, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress((b"\0" + b"\0\0\xff" * 32) * 32))
        + chunk(b"IEND", b""),
        "image/png",
    )


def clean(value, fields):
    value = vault.export(value)

    def visit(v):
        if isinstance(v, dict):
            return {
                visit(str(k)): (
                    "[geschützt]"
                    if k.casefold() in fields
                    or re.search(
                        "cookie|passcode|otp|anmeldung|kennwort|image|screenshot|base64",
                        k,
                        re.IGNORECASE,
                    )
                    else visit(x)
                )
                for k, x in v.items()
            }
        if isinstance(v, list):
            return [visit(x) for x in v]
        if isinstance(v, str):
            v = re.sub(
                r"(?i)(?:bearer\s+|(?:passwort|password|secret|token|kennwort|api[_ -]?key|otp|cookie|pin|passcode)[\s\"']*[:=]\s*)[^\n]+",
                "[geschützt]",
                v,
            )
            v = re.sub(r"(?i)data:image/\S+|[a-z0-9+/=_-]{80,}", "[geschützt]", v)
            return v
        return v

    return visit(value)


def outbound(data, picture, policy, capable):
    text = json.dumps(
        clean(data, {x.casefold() for x in policy["private_fields"]}),
        ensure_ascii=False,
        allow_nan=False,
        sort_keys=True,
    )
    parts: list[dict] = [{"type": "text", "text": text}]
    if (
        policy["send_images"]
        and capable
        and isinstance(picture, SafePicture)
        and picture.mime in ("image/jpeg", "image/png")
    ):
        parts.append(
            {
                "type": "image_url",
                "image_url": {
                    "url": "data:"
                    + picture.mime
                    + ";base64,"
                    + base64.b64encode(picture.data).decode()
                },
            }
        )
    return parts


def execution_picture(actor, key):
    """Keine Live-Verbindung vor Freigabe. Nur die bekannte, nicht übernommene Demoansicht."""
    from uuid import UUID

    import httpx

    from apps.ai.gateway import Refused
    from apps.api.executions import ROOT
    from apps.api.storage import connect

    key = UUID(str(key))
    with connect() as db:
        row = db.execute(
            """select e.*,a.role,a.apps rights from execution e join account a on a.name=%s and a.active
        where execution_id=%s and phase='view' and state='Laufend' and not manual and not stop_requested for share""",
            (actor, key),
        ).fetchone()
        if not row or (
            row["role"] != "Admin" and not set(row["apps"]) <= set(row["rights"])
        ):
            raise Refused("Browserinhalt gesperrt")
        try:
            with httpx.Client(
                transport=httpx.HTTPTransport(uds=str(ROOT / str(key) / "live.sock")),
                base_url="http://localhost",
                timeout=1.5,
            ) as client:
                resp = client.get("/frame/view").raise_for_status()
                return SafePicture(resp.content, "image/jpeg")
        except httpx.HTTPError:
            raise Refused("Keine bestätigte Ansicht") from None
