"""Inloggen bij Docs per keer ophalen, met de device flow van Keycloak (RFC 8628)."""

from __future__ import annotations

import logging
import sys
import time

import httpx

log = logging.getLogger("moza-weekly.docs-login")

DEFAULT_LOGIN_URL = (
    "https://keycloak.rijksapp.nl/realms/mb-docs-helmfile-odcn-production/protocol/openid-connect"
)
CLIENT_ID = "docs-api"
DEVICE_GRANT = "urn:ietf:params:oauth:grant-type:device_code"
# Zoveel seconden voor het verlopen vragen we al een nieuw access token.
MARGE = 30


class DocsLogin:
    """Vraagt pas om in te loggen als er een token nodig is, en hooguit één keer.

    De tokens staan alleen in het geheugen; `close` trekt ze in.
    """

    def __init__(self, login_url: str = DEFAULT_LOGIN_URL, *, client: httpx.Client | None = None) -> None:
        self._base = login_url.rstrip("/")
        self._client = client or httpx.Client(timeout=30, follow_redirects=False)
        self._access = ""
        self._refresh = ""
        self._geldig_tot = 0.0
        self.mislukt = False

    def token(self) -> str:
        """Een geldig access token, of "" als inloggen niet is gelukt."""
        if self.mislukt:
            return ""
        if self._access and time.monotonic() < self._geldig_tot - MARGE:
            return self._access
        try:
            fout = self._vernieuw() if self._refresh else self._log_in()
        except KeyboardInterrupt:
            fout = "gestopt"
        except (httpx.HTTPError, ValueError, KeyError, TypeError) as e:
            fout = type(e).__name__
        if fout:
            self.mislukt = True
            print(f"Niet ingelogd bij Docs ({fout}). Ik ga door zonder Docs.", file=sys.stderr, flush=True)
            return ""
        return self._access

    def close(self) -> None:
        try:
            if self._refresh:
                self._trek_in()
        finally:
            self._access = self._refresh = ""
            self._client.close()

    def _trek_in(self) -> None:
        try:
            code = self._post("/revoke", token=self._refresh, token_type_hint="refresh_token").status_code
        except httpx.HTTPError as e:
            code = type(e).__name__
        if code != 200:
            log.warning("⚠ Het Docs-token is niet ingetrokken (%s). Het verloopt vanzelf.", code)

    def _post(self, pad: str, **data: str) -> httpx.Response:
        return self._client.post(self._base + pad, data={"client_id": CLIENT_ID, **data})

    def _bewaar(self, tokens: dict) -> None:
        self._refresh = tokens.get("refresh_token") or self._refresh
        self._access = tokens["access_token"]
        self._geldig_tot = time.monotonic() + int(tokens.get("expires_in", 60))

    def _vernieuw(self) -> str:
        r = self._post("/token", grant_type="refresh_token", refresh_token=self._refresh)
        if r.status_code != 200:
            return "de inlog is verlopen"
        self._bewaar(r.json())
        return ""

    def _log_in(self) -> str:
        r = self._post("/auth/device", scope="openid")
        if r.status_code != 200:
            return f"HTTP {r.status_code}"
        aanvraag = r.json()
        duur = int(aanvraag["expires_in"])
        # Bewust de link zonder code: Keycloak toont de code anders niet, en dan
        # kan de gebruiker niet zien wiens aanvraag hij goedkeurt.
        print(
            "\nLog in om verslagen uit Docs mee te nemen:\n"
            f"  1. Open {aanvraag['verification_uri']}\n"
            f"  2. Vul deze code in: {aanvraag['user_code']}\n"
            f"Dit kan {duur // 60} minuten. Daarna, of na Ctrl+C, ga ik door zonder Docs.\n",
            file=sys.stderr,
            flush=True,
        )
        einde = time.monotonic() + duur
        wacht = int(aanvraag.get("interval", 5))
        while time.monotonic() < einde:
            time.sleep(wacht)
            try:
                r = self._post("/token", grant_type=DEVICE_GRANT, device_code=aanvraag["device_code"])
            except httpx.TransportError:
                continue
            if r.status_code == 200:
                self._bewaar(r.json())
                print("Ingelogd bij Docs.", file=sys.stderr, flush=True)
                return ""
            if r.status_code >= 500:
                continue
            fout = r.json().get("error")
            if fout == "slow_down":
                wacht += 5
            elif fout == "access_denied":
                return "toegang geweigerd"
            elif fout != "authorization_pending":
                break
        return "er is niet op tijd ingelogd"
