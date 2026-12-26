"""Gedeelde helpers voor de moza-weekly-scripts (anonymize.py, render.py)."""

from __future__ import annotations

import getpass
import os
import re
import subprocess
import sys
from collections.abc import Iterable
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

import yaml

EXIT_CONFIG = 2
DEFAULT_SERVER = "https://digilab.overheid.nl/chat"
DEFAULT_SLEUTELHANGER = "~/Library/Keychains/moza-weekly.keychain-db"
SLEUTELHANGER_ITEM = "moza-weekly-mattermost"


# Geheimen horen niet als tekst in .env: elk programma in deze map kan dat lezen.
GEHEIMEN = {
    "MATTERMOST_TOKEN": re.compile(r"[A-Za-z0-9]+"),
}
VERWIJZINGEN = ("pass://", "op://")
ROUTES = """\
  - macOS-sleutelhanger: just add weekly-token, daarna just moza-weekly
  - Wachtwoordkluis (Proton Pass of 1Password): een verwijzing in .env, daarna
    pass-cli run --env-file .env -- just moza-weekly
    of op run --env-file=.env -- just moza-weekly
  - Zelf invullen: draai just moza-weekly in een eigen terminal
  Zie scripts/moza-weekly/README.md."""


def load_dotenv(path: Path) -> None:
    """Minimale .env-loader voor de MOZA_WEEKLY_-instellingen.

    Andere namen tellen niet mee: een HTTPS_PROXY in .env zou het token langs een
    andere server sturen. Verwijzingen naar een kluis vult `pass-cli run` of
    `op run` in. Stopt als er een geheim als gewone tekst in staat, ook achter #.
    """
    if not path.exists():
        return
    regels: list[tuple[str, str]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        key, is_teken, value = line.strip().partition("=")
        if is_teken:
            regels.append((key.strip(), value.strip().strip('"').strip("'").strip()))

    fout = [
        naam
        for key, value in regels
        if (naam := key.lstrip("# ").removeprefix("export").strip()) in GEHEIMEN
        and value.strip("x")
        and not value.startswith(("#", *VERWIJZINGEN))
    ]
    if fout:
        raise _stop(
            f"In {path} staat een waarde voor {' en '.join(dict.fromkeys(fout))}. "
            "Dat mag niet meer.\n"
            "Haal de waarde weg en vernieuw hem, want andere programma's konden hem lezen.\n"
            f"Gebruik daarna een van deze manieren:\n{ROUTES}"
        )

    for key, value in regels:
        if key.startswith("MOZA_WEEKLY_") and value and key not in os.environ:
            os.environ[key] = value


def _stop(melding: str) -> SystemExit:
    print(melding, file=sys.stderr)
    return SystemExit(EXIT_CONFIG)


def veilige_url(naam: str, standaard: str) -> str:
    """Adres uit de omgeving waar een geheim heen gaat: alleen https."""
    url = os.environ.get(naam, "").strip() or standaard
    delen = urlsplit(url)
    if delen.scheme != "https" and delen.hostname not in ("localhost", "127.0.0.1", "::1"):
        raise _stop(f"{naam} moet met https:// beginnen.")
    return url


def uit_sleutelhanger() -> None:
    """Zet het token uit de eigen macOS-sleutelhanger in de omgeving, als die
    sleutelhanger er is.

    In een terminal vraagt `security` om het wachtwoord; zonder terminal opent
    macOS zelf een venster zodra `security` leest.
    """
    pad = Path(os.environ.get("MOZA_WEEKLY_SLEUTELHANGER") or DEFAULT_SLEUTELHANGER).expanduser()
    if sys.platform != "darwin" or not pad.exists():
        return

    def security(*args: str, **opties: Any) -> subprocess.CompletedProcess[str]:
        return subprocess.run(["security", *args, str(pad)], text=True, check=False, **opties)

    try:
        security("lock-keychain", capture_output=True)
        if sys.stdin.isatty():
            print("Typ het wachtwoord van je MOZa Weekly-sleutelhanger.", file=sys.stderr)
            if security("unlock-keychain").returncode:
                raise _stop("De sleutelhanger is niet geopend.")
        else:
            print(
                "Typ het wachtwoord van je MOZa Weekly-sleutelhanger in het venster op je Mac.",
                file=sys.stderr,
                flush=True,
            )
        token = security(
            "find-generic-password", "-s", SLEUTELHANGER_ITEM, "-w", capture_output=True
        )
        if token.returncode == 44:
            print("In de sleutelhanger staat geen Mattermost-token.", file=sys.stderr)
            return
        if token.returncode:
            raise _stop("Geen toestemming gekregen om de sleutelhanger te openen.")
    except KeyboardInterrupt:
        raise _stop("\nGestopt.") from None
    finally:
        security("lock-keychain", capture_output=True)
    os.environ["MATTERMOST_TOKEN"] = token.stdout.strip()


def _ingevuld(naam: str) -> str:
    waarde = os.environ.get(naam, "").strip()
    return "" if waarde.startswith(VERWIJZINGEN) else waarde


def mattermost_token() -> str:
    """Het token uit de omgeving, anders uit de sleutelhanger, anders gevraagd."""
    if not _ingevuld("MATTERMOST_TOKEN"):
        uit_sleutelhanger()
    return geheim("MATTERMOST_TOKEN", "Plak je Mattermost-token")


def _geldig(naam: str, waarde: str) -> str:
    # Zonder deze controle zet httpx een waarde met vreemde tekens in zijn foutmelding.
    if not GEHEIMEN[naam].fullmatch(waarde):
        raise _stop(f"Dit lijkt geen geldige waarde voor {naam}.")
    return waarde


def geheim(naam: str, vraag: str) -> str:
    """Een geheim uit de omgeving, of in een terminal verborgen gevraagd.

    Geeft "" als het ontbreekt. Een ingetypte waarde komt alleen in de omgeving
    van dit proces, zodat de volgende stap hem ook vindt.
    """
    if waarde := _ingevuld(naam):
        return _geldig(naam, waarde)
    os.environ.pop(naam, None)
    if not sys.stdin.isatty():
        return ""
    try:
        waarde = getpass.getpass(f"{vraag} (je ziet niets verschijnen): ").strip()
    except (EOFError, KeyboardInterrupt):
        raise _stop("\nGestopt.") from None
    if not waarde:
        return ""
    os.environ[naam] = _geldig(naam, waarde)
    return waarde


# @mention: @naam, eventueel met punt of streep (bijv. @jan.jansen).
MENTION_RE = re.compile(r"(?<![\w])@([a-zA-Z][\w]*(?:[.\-][\w]+)*)")


def load_yaml(path: Path, required_keys: Iterable[str] = ()) -> dict[str, Any]:
    """Laad een YAML-bestand als dict. Controleert optioneel verplichte sleutels."""
    if not path.exists():
        raise FileNotFoundError(f"YAML-input bestaat niet: {path}")
    try:
        with path.open("r", encoding="utf-8") as f:
            data = yaml.safe_load(f)
    except yaml.YAMLError as e:
        raise ValueError(f"YAML-parse-fout in {path}: {e}") from e
    if not isinstance(data, dict):
        raise ValueError(f"YAML-root is geen object in {path}")
    for key in required_keys:
        if key not in data:
            raise ValueError(f"YAML mist verplichte sleutel '{key}' in {path}")
    return data
