"""Tests voor inloggen bij Docs, met een nagemaakte Keycloak."""

from urllib.parse import parse_qs

import httpx
import pytest

import _docs_login
from _docs_login import DocsLogin

DEVICE = {
    "device_code": "geheimDevice", "user_code": "ABCD-EFGH", "expires_in": 600, "interval": 5,
    "verification_uri": "https://kc.example/device",
    "verification_uri_complete": "https://kc.example/device?user_code=ABCD-EFGH",
}


class _Keycloak:
    """Geeft per aanroep van /token het volgende antwoord uit de lijst."""

    def __init__(self, *antwoorden, revoke=200):
        self.antwoorden = list(antwoorden)
        self.revoke = revoke
        self.calls = []

    def __call__(self, request):
        pad = request.url.path.rsplit("/", 1)[-1]
        data = {k: v[0] for k, v in parse_qs(request.content.decode()).items()}
        self.calls.append((pad, data))
        if pad == "device":
            return httpx.Response(200, json=DEVICE)
        if pad == "revoke":
            return httpx.Response(self.revoke)
        antwoord = self.antwoorden.pop(0)
        if isinstance(antwoord, BaseException):
            raise antwoord
        if isinstance(antwoord, int):
            return httpx.Response(antwoord, text="<html>")
        return httpx.Response(400 if "error" in antwoord else 200, json=antwoord)

    def paden(self):
        return [pad for pad, _ in self.calls]


def _tokens(n, expires_in=300):
    return {"access_token": f"access{n}", "refresh_token": f"refresh{n}", "expires_in": expires_in}


@pytest.fixture
def klok(monkeypatch):
    nu = [1000.0]
    monkeypatch.setattr(_docs_login.time, "monotonic", lambda: nu[0])
    monkeypatch.setattr(_docs_login.time, "sleep", lambda s: nu.__setitem__(0, nu[0] + s))
    return nu


def _login(kc):
    client = httpx.Client(transport=httpx.MockTransport(kc))
    return DocsLogin("https://kc.example/realm", client=client)


def test_zonder_docs_geen_inlog():
    kc = _Keycloak()
    _login(kc).close()
    assert kc.calls == []


def test_inloggen_en_intrekken(klok, capsys):
    kc = _Keycloak(
        {"error": "authorization_pending"}, {"error": "slow_down"}, 502,
        httpx.ConnectError("weg"), _tokens(1),
    )
    login = _login(kc)
    assert login.token() == login.token() == "access1"
    assert klok[0] == 1000 + 5 + 5 + 10 * 3
    login.close()
    assert kc.paden() == ["device", *["token"] * 5, "revoke"]
    assert kc.calls[-1][1]["token"] == "refresh1"
    fout = capsys.readouterr().err
    assert "ABCD-EFGH" in fout and "https://kc.example/device" in fout
    # De link met de code erin slaat het scherm over waar je de code controleert.
    assert "user_code=" not in fout
    assert not any(g in fout for g in ("geheimDevice", "access1", "refresh1"))


def test_vernieuwt_voor_het_verlopen(klok):
    kc = _Keycloak(_tokens(1), _tokens(2))
    login = _login(kc)
    assert login.token() == "access1"
    klok[0] += 280
    assert login.token() == "access2"
    login.close()
    assert kc.paden().count("device") == 1
    assert kc.calls[-1] == ("revoke", {
        "client_id": "docs-api", "token": "refresh2", "token_type_hint": "refresh_token",
    })


def test_mislukt_vernieuwen_vraagt_niet_opnieuw_en_trekt_in(klok):
    kc = _Keycloak(_tokens(1), {"error": "invalid_grant"})
    login = _login(kc)
    login.token()
    klok[0] += 280
    assert login.token() == login.token() == ""
    login.close()
    assert kc.paden() == ["device", "token", "token", "revoke"]


@pytest.mark.parametrize(
    "antwoorden",
    [
        [{"error": "access_denied"}],
        [{"error": "expired_token"}],
        [{"error": "authorization_pending"}] * 200,
        [KeyboardInterrupt()],
        [404],
    ],
)
def test_niet_ingelogd_vraagt_maar_een_keer(klok, antwoorden, capsys):
    kc = _Keycloak(*antwoorden)
    login = _login(kc)
    assert login.token() == login.token() == ""
    assert login.mislukt
    login.close()
    assert kc.paden().count("device") == 1
    assert "revoke" not in kc.paden()
    assert "zonder Docs" in capsys.readouterr().err


def test_intrekken_mislukt_geeft_waarschuwing(klok, caplog):
    login = _login(_Keycloak(_tokens(1), revoke=500))
    login.token()
    login.close()
    assert "niet ingetrokken" in caplog.text
    assert "refresh1" not in caplog.text
