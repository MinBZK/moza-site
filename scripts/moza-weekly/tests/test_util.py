"""Tests voor _util: gedeelde YAML-loader en @mention-regex."""

import os

import pytest

from _util import MENTION_RE, load_yaml


def test_load_yaml_roundtrip(tmp_path):
    p = tmp_path / "in.yaml"
    p.write_text("meta:\n  team: moza\nchannels: []\n", encoding="utf-8")
    data = load_yaml(p)
    assert data["meta"]["team"] == "moza"
    assert data["channels"] == []


def test_load_yaml_missing_file(tmp_path):
    with pytest.raises(FileNotFoundError):
        load_yaml(tmp_path / "bestaat-niet.yaml")


def test_load_yaml_non_dict_root(tmp_path):
    p = tmp_path / "list.yaml"
    p.write_text("- een\n- twee\n", encoding="utf-8")
    with pytest.raises(ValueError):
        load_yaml(p)


def test_load_yaml_required_key_missing(tmp_path):
    p = tmp_path / "in.yaml"
    p.write_text("meta: {}\n", encoding="utf-8")
    with pytest.raises(ValueError, match="channels"):
        load_yaml(p, required_keys=("meta", "channels"))


def test_load_yaml_invalid_yaml(tmp_path):
    p = tmp_path / "bad.yaml"
    p.write_text("meta: [onafgesloten\n", encoding="utf-8")
    with pytest.raises(ValueError, match="parse-fout"):
        load_yaml(p)


@pytest.mark.parametrize(
    "text,expected",
    [
        ("hoi @jan", ["jan"]),
        ("cc @jan.jansen en @piet", ["jan.jansen", "piet"]),
        ("mail foo@bar.nl", []),  # geen mention: @ voorafgegaan door woordteken
    ],
)
def test_mention_regex(text, expected):
    assert MENTION_RE.findall(text) == expected


def test_load_dotenv_slaat_proton_pass_verwijzing_over(tmp_path, monkeypatch):
    from _util import load_dotenv

    monkeypatch.delenv("MATTERMOST_TOKEN", raising=False)
    env = tmp_path / ".env"
    env.write_text('MATTERMOST_TOKEN="pass://Mijn kluis/MOZa Mattermost/token"\n', encoding="utf-8")
    load_dotenv(env)
    assert "MATTERMOST_TOKEN" not in os.environ


def test_load_dotenv_behoudt_waarde_van_pass_cli(tmp_path, monkeypatch):
    from _util import load_dotenv

    monkeypatch.setenv("MATTERMOST_TOKEN", "ingevuld")
    env = tmp_path / ".env"
    env.write_text("MATTERMOST_TOKEN=pass://Werk/MOZa Mattermost/token\n", encoding="utf-8")
    load_dotenv(env)
    assert os.environ["MATTERMOST_TOKEN"] == "ingevuld"


@pytest.mark.parametrize(
    "regel",
    [
        "MATTERMOST_TOKEN=geheim123",
        "MATTERMOST_TOKEN = 'geheim123' ",
        'export MATTERMOST_TOKEN="geheim123"',
        "MATTERMOST_TOKEN=geheim123 pass://a/b/c",
        "# MATTERMOST_TOKEN=geheim123",
    ],
)
def test_load_dotenv_weigert_geheim_als_tekst(tmp_path, monkeypatch, capsys, regel):
    from _util import load_dotenv

    for naam in ("MATTERMOST_TOKEN", "MOZA_WEEKLY_TEAM"):
        monkeypatch.delenv(naam, raising=False)
    env = tmp_path / ".env"
    env.write_text(f"MOZA_WEEKLY_TEAM=x\n{regel}\n", encoding="utf-8")
    with pytest.raises(SystemExit) as stop:
        load_dotenv(env)
    assert stop.value.code == 2
    fout = capsys.readouterr().err
    assert "geheim123" not in fout
    assert "just add weekly-token" in fout
    assert "MOZA_WEEKLY_TEAM" not in os.environ


def test_load_dotenv_laat_verwijzingen_en_instellingen_toe(tmp_path, monkeypatch):
    from _util import load_dotenv

    monkeypatch.delenv("MATTERMOST_TOKEN", raising=False)
    monkeypatch.setenv("MOZA_WEEKLY_TEAM", "weg")
    monkeypatch.delenv("MOZA_WEEKLY_TEAM")
    env = tmp_path / ".env"
    env.write_text(
        "MATTERMOST_TOKEN=op://Kluis/Item/token\nMATTERMOST_TOKEN=\nMATTERMOST_TOKEN= # leeg\n"
        "# MATTERMOST_TOKEN=pass://a/b/c\n#   MATTERMOST_TOKEN=xxxxxxxx\nMOZA_WEEKLY_TEAM=x\n",
        encoding="utf-8",
    )
    load_dotenv(env)
    assert "MATTERMOST_TOKEN" not in os.environ
    assert os.environ["MOZA_WEEKLY_TEAM"] == "x"


def _terminal(monkeypatch, antwoord):
    import _util

    monkeypatch.setattr(_util.sys.stdin, "isatty", lambda: antwoord is not None, raising=False)
    monkeypatch.setattr(_util.getpass, "getpass", lambda _: antwoord)


@pytest.mark.parametrize("omgeving", ["", "pass://a/b/c", "op://a/b/c"])
def test_geheim_vraagt_in_terminal(monkeypatch, omgeving):
    from _util import geheim

    monkeypatch.setenv("MATTERMOST_TOKEN", omgeving)
    _terminal(monkeypatch, " nep1 ")
    assert geheim("MATTERMOST_TOKEN", "?") == "nep1"
    assert os.environ["MATTERMOST_TOKEN"] == "nep1"


def test_geheim_zonder_terminal_of_met_enter_is_leeg(monkeypatch):
    from _util import geheim

    monkeypatch.setenv("MATTERMOST_TOKEN", "")
    for antwoord in (None, ""):
        _terminal(monkeypatch, antwoord)
        assert geheim("MATTERMOST_TOKEN", "?") == ""


def test_geheim_weigert_vreemde_tekens_zonder_waarde_te_tonen(monkeypatch, capsys):
    from _util import geheim

    monkeypatch.setenv("MATTERMOST_TOKEN", "")
    _terminal(monkeypatch, "nép token")
    with pytest.raises(SystemExit):
        geheim("MATTERMOST_TOKEN", "?")
    assert "nép" not in capsys.readouterr().err


def test_load_dotenv_neemt_alleen_eigen_instellingen_over(tmp_path, monkeypatch):
    from _util import load_dotenv

    monkeypatch.delenv("HTTPS_PROXY", raising=False)
    env = tmp_path / ".env"
    env.write_text("HTTPS_PROXY=http://127.0.0.1:9\n", encoding="utf-8")
    load_dotenv(env)
    assert "HTTPS_PROXY" not in os.environ


def test_geheim_controleert_ook_de_omgeving(monkeypatch, capsys):
    from _util import geheim

    monkeypatch.setenv("MATTERMOST_TOKEN", "geheim123\nx")
    with pytest.raises(SystemExit):
        geheim("MATTERMOST_TOKEN", "?")
    assert "geheim123" not in capsys.readouterr().err


@pytest.mark.parametrize(
    ("url", "mag"),
    [
        ("https://chat.example.nl", True),
        ("http://127.0.0.1:8065", True),
        ("http://chat.example.nl", False),
        ("http://127.0.0.1@chat.example.nl", False),
    ],
)
def test_veilige_url(monkeypatch, url, mag):
    from _util import veilige_url

    monkeypatch.setenv("MOZA_WEEKLY_SERVER_URL", url)
    if mag:
        assert veilige_url("MOZA_WEEKLY_SERVER_URL", "") == url
    else:
        with pytest.raises(SystemExit):
            veilige_url("MOZA_WEEKLY_SERVER_URL", "")
