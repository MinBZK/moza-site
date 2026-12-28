"""Tests voor de macOS-sleutelhanger, met een nagemaakt `security`-commando."""

import os
import shutil
import subprocess
from pathlib import Path

import pytest

import _util

REPO = Path(__file__).parents[3]
NEP = """#!/bin/sh
echo "$1 $3" >> "$NEP_LOG"
case "$1 $3" in
    "find-generic-password moza-weekly-mattermost") [ -z "$NEP_TOKEN" ] || echo "$NEP_TOKEN"; exit "$NEP_RC" ;;
esac
"""


@pytest.fixture
def nep(monkeypatch, tmp_path):
    bin_ = tmp_path / "bin"
    bin_.mkdir()
    (bin_ / "security").write_text(NEP)
    (bin_ / "security").chmod(0o755)
    (tmp_path / "nep.keychain-db").touch()
    monkeypatch.setattr(_util.sys, "platform", "darwin")
    monkeypatch.setattr(_util.sys.stdin, "isatty", lambda: False, raising=False)
    for naam, waarde in {
        "PATH": f"{bin_}:{os.environ['PATH']}",
        "MOZA_WEEKLY_SLEUTELHANGER": str(tmp_path / "nep.keychain-db"),
        "NEP_LOG": str(tmp_path / "log"),
        "NEP_TOKEN": "nepToken",
        "NEP_RC": "0",
        "MATTERMOST_TOKEN": "",
    }.items():
        monkeypatch.setenv(naam, waarde)
    return tmp_path / "log"


def _op_slot(log):
    return log.read_text().splitlines()[-1].startswith("lock-keychain")


def test_leest_token(nep):
    assert _util.mattermost_token() == "nepToken"
    assert _op_slot(nep)


def test_kluis_gaat_voor(nep, monkeypatch):
    monkeypatch.setenv("MATTERMOST_TOKEN", "uitKluis")
    assert _util.mattermost_token() == "uitKluis"
    assert not nep.exists()


def test_geweigerd_stopt(nep, monkeypatch, capsys):
    monkeypatch.setenv("NEP_TOKEN", "")
    monkeypatch.setenv("NEP_RC", "128")
    with pytest.raises(SystemExit):
        _util.mattermost_token()
    assert "Geen toestemming" in capsys.readouterr().err
    assert _op_slot(nep)


def test_sleutelhanger_zonder_token_is_leeg(nep, monkeypatch):
    monkeypatch.setenv("NEP_TOKEN", "")
    monkeypatch.setenv("NEP_RC", "44")
    assert _util.mattermost_token() == ""
    assert _op_slot(nep)


@pytest.mark.parametrize("situatie", ["geen bestand", "linux"])
def test_zonder_sleutelhanger_geen_venster(nep, monkeypatch, tmp_path, situatie):
    if situatie == "linux":
        monkeypatch.setattr(_util.sys, "platform", "linux")
    else:
        monkeypatch.setenv("MOZA_WEEKLY_SLEUTELHANGER", str(tmp_path / "weg"))
    assert _util.mattermost_token() == ""
    assert not nep.exists()


@pytest.mark.skipif(not shutil.which("just"), reason="just ontbreekt")
def test_recept_voert_argumenten_niet_uit(tmp_path):
    bin_ = tmp_path / "bin"
    bin_.mkdir()
    (bin_ / "uv").write_text('#!/bin/sh\nprintf "%s\\n" "$@"\n')
    (bin_ / "uv").chmod(0o755)
    url = "https://x.nl/?a=1&b=2;touch${IFS}gehackt$(touch gehackt)"
    uit = subprocess.run(
        ["just", "moza-weekly", "--force", "--extra-url", url],
        cwd=REPO, capture_output=True, text=True, check=True,
        env={**os.environ, "PATH": f"{bin_}:{os.environ['PATH']}"},
    )
    assert uit.stdout.splitlines()[-3:] == ["--force", "--extra-url", url]
    assert not (REPO / "gehackt").exists()
