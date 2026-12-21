"""Einmalige Zustimmung ausschließlich für das lokale Simulationskonto."""

import base64
import hashlib
import secrets
from http.server import BaseHTTPRequestHandler, HTTPServer
from threading import Thread
from urllib.parse import parse_qs, urlencode, urlsplit

from apps.accounts import TECH, secret
from apps.api.metabase_mcp import RESOURCE, Credentials, client


def authorize(page, credentials: Credentials):
    captured = []
    nonce = secrets.token_urlsafe(32)
    verifier = secrets.token_urlsafe(48)
    challenge = (
        base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest())
        .decode()
        .rstrip("=")
    )
    scope = "agent:content:read agent:query:run"

    class Callback(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_GET(self):
            url = urlsplit(self.path)
            result = parse_qs(url.query)
            if (
                url.path != "/authorized"
                or result.get("state") != [nonce]
                or len(result.get("code", [])) != 1
            ):
                self.send_error(403)
                return
            captured.append(result["code"][0])
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"Lokale Anmeldung abgeschlossen")

    with client() as session, HTTPServer(("127.0.0.1", 0), Callback) as server:
        redirect = f"http://127.0.0.1:{server.server_port}/authorized"
        registration = (
            session.post(
                "/oauth/register",
                json={
                    "redirect_uris": [redirect],
                    "client_name": "Leitstand lokal",
                    "scope": scope,
                    "grant_types": ["authorization_code", "refresh_token"],
                    "response_types": ["code"],
                    "token_endpoint_auth_method": "none",
                },
            )
            .raise_for_status()
            .json()
        )
        cid = registration["client_id"]
        params = {
            "response_type": "code",
            "client_id": cid,
            "redirect_uri": redirect,
            "state": nonce,
            "code_challenge": challenge,
            "code_challenge_method": "S256",
            "scope": scope,
            "resource": RESOURCE,
        }
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            page.goto("http://metabase:3000/oauth/authorize?" + urlencode(params))
            page.locator("input[type=email]").fill(TECH)
            page.locator("input[type=password]").fill(secret("mb_reader"))
            page.get_by_role("button", name="Anmelden", exact=True).click()
            consent = page.get_by_role("button", name="Authorize", exact=True)
            consent.wait_for()
            body = page.locator("body").inner_text()
            assert (
                all(s in body for s in scope.split())
                and ":write" not in body
                and "agent:sql" not in body
            )
            consent.click()
            page.wait_for_url(lambda url: url.startswith(redirect))
        finally:
            server.shutdown()
            thread.join()
        assert len(captured) == 1
        token = (
            session.post(
                "/oauth/token",
                data={
                    "grant_type": "authorization_code",
                    "client_id": cid,
                    "redirect_uri": redirect,
                    "code": captured[0],
                    "code_verifier": verifier,
                    "resource": RESOURCE,
                },
            )
            .raise_for_status()
            .json()
        )
        credentials.save(cid, token["refresh_token"])


def main():
    from playwright.sync_api import sync_playwright

    with sync_playwright() as browser:
        chrome = browser.chromium.launch(args=["--no-sandbox"])
        try:
            authorize(chrome.new_page(), Credentials())
        finally:
            chrome.close()
    print("Lokales Berichtskonto autorisiert")


if __name__ == "__main__":
    main()
