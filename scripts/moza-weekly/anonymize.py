#!/usr/bin/env python3
"""Schrijf een geanonimiseerde JSON-versie van de fetch.py YAML-output.

De geanonimiseerde JSON is bedoeld als input voor een LLM (MOZa Weekly skill).
Authors krijgen per-run stabiele pseudoniemen (person_1, person_2, ... voor
mensen; bot_1, bot_2, ... voor bots). @mentions in message-bodies worden
vervangen door `[@collega]`. Bekende collega-namen (full name én voornaam ≥4
letters) worden in message-bodies vervangen door `[collega]`.

Beperking: namen in message-bodies die NIET in de auteur-set zitten worden
NIET geschrubd. Voor v0.1 is dit een bewuste tradeoff (geen NER). Plain-text
namen kunnen dus alsnog in de JSON staan.

Usage:
    uv run --project scripts/moza-weekly scripts/moza-weekly/anonymize.py <input.yaml> [--output PATH]
"""

from __future__ import annotations

import argparse
import json
import logging
import os
import re
import sys
from collections import OrderedDict
from datetime import datetime
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

# De scriptmap staat op sys.path, zodat de _-modules hiernaast importeerbaar zijn.
sys.path.insert(0, str(Path(__file__).parent))

from _mattermost import MattermostClient, MattermostError  # noqa: E402
from _util import (  # noqa: E402
    DEFAULT_SERVER,
    EXIT_CONFIG,
    MENTION_RE,
    ROUTES,
    load_dotenv,
    load_yaml,
    mattermost_token,
    veilige_url,
)

NL_TZ = ZoneInfo("Europe/Amsterdam")
EXIT_OK = 0
EXIT_NETWORK = 6
EXIT_YAML = 8

log = logging.getLogger("moza-weekly.anonymize")

_MIN_FIRSTNAME_LEN = 4  # voornamen <4 letters skippen (zoals "Ed", "Tim") om vals-positieven te voorkomen

# Naamdelen van iemand op de server die ook een gewoon woord zijn. Los blijven
# ze staan; in de volledige naam gaan ze er wel uit. Gemeten op echte input:
# zonder deze lijst werd "in de vorm van" "in de [collega] van".
_GEWONE_WOORDEN = frozenset({
    "bron", "digitaal", "digital", "geel", "geluk", "groen", "groot", "hamer",
    "heer", "hoeven", "klein", "kleine", "lange", "leest", "ligt", "link",
    "meer", "middag", "mooi", "onrust", "oude", "projectleider", "rest", "said",
    "sloten", "steen", "test", "velden", "verloop", "vorm", "wens",
})


def _parse_args(argv: list[str]) -> argparse.Namespace:
    p = argparse.ArgumentParser(prog="moza-weekly-anonymize", description=__doc__)
    p.add_argument("input", type=Path, help="Pad naar YAML-input van fetch.py")
    p.add_argument("--output", type=Path, default=None)
    p.add_argument("--verbose", action="store_true")
    return p.parse_args(argv)


def _collect_authors(
    channels: list[dict[str, Any]], references: list[dict[str, Any]] | None = None
) -> "OrderedDict[str, dict[str, Any]]":
    """Verzamel alle unieke auteurs in volgorde van voorkomen. Key = username.

    Ook de auteurs van berichten uit gevolgde verwijzingen tellen mee: zonder dat
    zouden zij zonder pseudoniem in de LLM-input belanden.
    """
    authors: OrderedDict[str, dict[str, Any]] = OrderedDict()

    def _add(post: dict[str, Any]) -> None:
        a = post.get("author", {})
        username = a.get("username", "")
        if username and username not in authors:
            authors[username] = {
                "display_name": a.get("display_name", username),
                "is_bot": bool(post.get("bot", False)),
            }

    for ch in channels:
        for th in ch.get("threads", []):
            for post in [th["root"], *th.get("replies", [])]:
                _add(post)
    for ref in references or []:
        for post in ref.get("posts", []):
            _add(post)
    return authors


def _build_pseudonym_map(
    authors: "OrderedDict[str, dict[str, Any]]",
) -> dict[str, str]:
    person_n = 0
    bot_n = 0
    out: dict[str, str] = {}
    for username, info in authors.items():
        if info["is_bot"]:
            bot_n += 1
            out[username] = f"bot_{bot_n}"
        else:
            person_n += 1
            out[username] = f"person_{person_n}"
    return out


# Klinkers met en zonder accent moeten elkaar matchen: "Renée" en "Renee"
# horen allebei geschrubd te worden, en in chat wordt het door elkaar gebruikt.
_ACCENTEN = {
    "a": "aàáâäã", "e": "eèéêë", "i": "iìíîï", "o": "oòóôöõ",
    "u": "uùúûü", "y": "yÿý", "c": "cç", "n": "nñ",
}
_OMGEKEERD = {v: basis for basis, varianten in _ACCENTEN.items() for v in varianten}


def _naam_patroon(naam: str) -> str:
    """Regexfragment voor een naam, waarbij accenten en hun kale vorm matchen."""
    delen = []
    for teken in naam:
        basis = _OMGEKEERD.get(teken.lower())
        if basis:
            # Hoofdletter bewaren: een achternaam matcht hoofdlettergevoelig.
            varianten = _ACCENTEN[basis]
            delen.append(f"[{varianten.upper() if teken.isupper() else varianten}]")
        else:
            delen.append(re.escape(teken))
    return "".join(delen)


def _build_name_redactor(
    authors: "OrderedDict[str, dict[str, Any]]",
    extra_names: "list[str] | None" = None,
    server_names: "list[tuple[str, str]] | None" = None,
) -> "re.Pattern[str] | None":
    """Bouw een regex die alle bekende namen matched. Langere matches eerst zodat
    `Pietje Puk` matcht vóór `Pietje` of `Puk`.

    Per bron:
    - auteurs en server (voornaam, achternaam): de volledige naam en losse
      voornamen van >= 4 letters, zonder op hoofdletters te letten. Een losse
      achternaam alleen met hoofdletter: achternamen als "Meer" of "Vorm" zijn
      ook gewone woorden. Woorden uit `_GEWONE_WOORDEN` blijven los staan.
    - extra namen: elk naamdeel, zonder uitzonderingen, want die lijst is met
      de hand gekozen.
    """
    # fragment -> hoofdletterongevoelig?
    fragments: dict[str, bool] = {}

    def _voeg_toe(naam: str, ongevoelig: bool) -> None:
        # In URL's en gebruikersnamen staat een streepje of punt in plaats van een spatie.
        fragment = r"[\s._-]+".join(_naam_patroon(deel) for deel in naam.split())
        fragments[fragment] = fragments.get(fragment, False) or ongevoelig

    def _persoon(voornaam: str, achternaam: str) -> None:
        volledig = f"{voornaam} {achternaam}".strip()
        if volledig:
            _voeg_toe(volledig, True)
        for deel, ongevoelig in [(d, True) for d in voornaam.split()] + [
            (d, False) for d in achternaam.split()
        ]:
            if len(deel) >= _MIN_FIRSTNAME_LEN and deel.lower() not in _GEWONE_WOORDEN:
                _voeg_toe(deel, ongevoelig)

    for username, info in authors.items():
        if _HANDLE_RE.search(username):
            _voeg_toe(username, True)
        # Een display_name is "Voornaam Achternaam"; het eerste woord is de voornaam.
        voornaam, _, achternaam = info["display_name"].strip().partition(" ")
        _persoon(voornaam, achternaam)
    for voornaam, achternaam in server_names or []:
        _persoon(voornaam.strip(), achternaam.strip())
    for naam in (n.strip() for n in extra_names or []):
        if not naam:
            continue
        _voeg_toe(naam, True)
        for deel in naam.split():
            # Een losse extra naam is een bewuste keuze, dus ook als hij korter
            # is dan de drempel (denk aan "Luc" of "Leo").
            if len(deel) >= _MIN_FIRSTNAME_LEN or len(naam.split()) == 1:
                _voeg_toe(deel, True)
    if not fragments:
        return None
    alternatieven = [
        f"(?i:{f})" if ongevoelig else f
        for f, ongevoelig in sorted(fragments.items(), key=lambda x: len(x[0]), reverse=True)
    ]
    # Bezitsvorm meepakken ("Jans voorstel").
    pattern = r"\b(?:" + "|".join(alternatieven) + r")(?:['’]?s)?\b"
    return re.compile(pattern)


# GitHub zet de auteur in de paginatitel: "… by jjansen · Pull Request #240 …".
# Die handle staat niet in de auteur-set, dus geen enkele naamregel vangt hem.
_GITHUB_ATTRIBUTIE_RE = re.compile(r"\bby\s+[\w][\w.-]{2,}\s+·")


# "Truus Bakker" werd anders "[collega] Bakker": nog steeds herleidbaar.
# Alleen een direct volgend hoofdletterwoord, eventueel na een tussenvoegsel van
# twee woorden ("van der", "op de"), zonder leesteken ertussen. Een los "van" of
# "de" geldt niet als tussenvoegsel, zodat "[collega] van Logius" en
# "[collega]. Deze week" heel blijven.
_ACHTERNAAM_RE = re.compile(
    r"(\[collega\]) +"
    r"(?:(?:van +(?:der|den|de|het|['’]t)|in +['’]t|op +de|uit +de) +)?"
    r"[A-Z][\w'’-]+"
)

# Het deel van een URL tot de eerste schuine streep: een eventueel
# gebruikersdeel plus de hostnaam met poort. In de hostnaam blijft de
# naamredactie af, zodat de link heel blijft; het pad, de query en het
# gebruikersdeel worden wel geredigeerd.
_URL_AUTHORITY_RE = re.compile(r"(https?://(?:[^/\s?#<>()\[\]]*@)?[^/\s?#<>()\[\]@]+)")
_URL_GEBRUIKERSDEEL_RE = re.compile(r"(https?://)([^/\s?#<>()\[\]]*)(@)")


def _redact_names(text: str, name_re: "re.Pattern[str]") -> str:
    delen = _URL_AUTHORITY_RE.split(text)

    def zonder_naam(match: "re.Match[str]") -> str:
        return match.group(1) + name_re.sub("[collega]", match.group(2)) + match.group(3)

    # Oneven plekken zijn de URL-delen (capture group van de split).
    for i, deel in enumerate(delen):
        if i % 2 == 0:
            delen[i] = name_re.sub("[collega]", deel)
        else:
            delen[i] = _URL_GEBRUIKERSDEEL_RE.sub(zonder_naam, deel)
    return "".join(delen)


# "git@github.com:org/repo" is geen e-mailadres.
_EMAIL_RE = re.compile(r"(?<![\w.+-])(?!git@)[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
# Nederlandse nummers. Datums ("06-12-2026 10:00") mogen niet matchen.
_TELEFOON_RE = re.compile(
    r"(?<![\w/=.+-])(?:"
    r"(?:\+31|0031)(?:[ -]?\(0\))?(?:[ -]?\d){9}"
    r"|06(?:[ -]?\d{8}|(?:[ -]\d{2}){4})"
    r"|0\d{1,3}[ -]\d{6,8}"
    r"|0\d{9}"
    r")(?!\d)"
)
# Een gebruikersnaam zonder teken of cijfer ("agenda") kan een gewoon woord zijn.
_HANDLE_RE = re.compile(r"[\d._-]")


def _redact_message(message: str, name_re: "re.Pattern[str] | None") -> str:
    if not message:
        return message
    # Het gebruikersdeel van een URL lijkt op een e-mailadres; dat doet _redact_names.
    delen = _URL_AUTHORITY_RE.split(message)
    delen[::2] = [_EMAIL_RE.sub("[e-mail]", deel) for deel in delen[::2]]
    redacted = "".join(delen)
    redacted = _TELEFOON_RE.sub("[telefoon]", redacted)
    redacted = MENTION_RE.sub("[@collega]", redacted)
    redacted = _GITHUB_ATTRIBUTIE_RE.sub("by [collega] ·", redacted)
    if name_re is not None:
        redacted = _redact_names(redacted, name_re)
        redacted = _ACHTERNAAM_RE.sub(r"\1", redacted)
    return redacted


def _anonymize_post(
    post: dict[str, Any],
    pseudonyms: dict[str, str],
    name_re: "re.Pattern[str] | None",
) -> dict[str, Any]:
    author = post.get("author", {})
    username = author.get("username", "")
    return {
        "id": post["id"],
        "author": pseudonyms.get(username, "unknown"),
        "is_bot": bool(post.get("bot", False)),
        "timestamp": post["timestamp"],
        "permalink": post["permalink"],
        "in_scope": post.get("in_scope", True),
        "context_only": post.get("context_only", False),
        "edited": post.get("edited", False),
        "attachments": [
            {**a, "filename": f"bijlage{Path(a.get('filename', '')).suffix}"}
            for a in post.get("attachments", [])
        ],
        "message": _redact_message(post.get("message", ""), name_re),
        "references": post.get("references", []),
    }


def _anonymize_channels(
    channels: list[dict[str, Any]],
    pseudonyms: dict[str, str],
    name_re: "re.Pattern[str] | None",
) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for ch in channels:
        anon_ch: dict[str, Any] = {
            "name": ch["name"],
            "id": ch.get("id", ""),
            "url": ch["url"],
            "threads": [],
        }
        if "error" in ch:
            anon_ch["error"] = _redact_message(ch["error"], name_re)
        if "note" in ch:
            anon_ch["note"] = _redact_message(ch["note"], name_re)
        for th in ch.get("threads", []):
            anon_ch["threads"].append(
                {
                    "root": _anonymize_post(th["root"], pseudonyms, name_re),
                    "replies": [
                        _anonymize_post(r, pseudonyms, name_re)
                        for r in th.get("replies", [])
                    ],
                }
            )
        out.append(anon_ch)
    return out


def _anonymize_references(
    references: list[dict[str, Any]],
    pseudonyms: dict[str, str],
    name_re: "re.Pattern[str] | None",
) -> list[dict[str, Any]]:
    """Redigeer verwijzingen: berichten via _anonymize_post, vrije tekst via de naam-regex."""
    out: list[dict[str, Any]] = []
    for ref in references:
        anon: dict[str, Any] = {
            k: ref[k] for k in ("id", "kind", "status", "bron") if k in ref
        }
        for key in ("site", "content_type", "channel", "truncated"):
            if key in ref:
                anon[key] = ref[key]
        for key in ("url", "note", "title", "description", "text"):
            if key in ref:
                anon[key] = _redact_message(ref[key], name_re)
        if "posts" in ref:
            anon["posts"] = [
                _anonymize_post(p, pseudonyms, name_re) for p in ref["posts"]
            ]
        out.append(anon)
    return out


def _namen_uit_mattermost(server: str) -> list[tuple[str, str]]:
    """Namen van iedereen op de Mattermost-server, live opgehaald.

    Bewust niet opgeslagen: een namenlijst op schijf is zelf een lek.
    """
    token = os.environ.get("MATTERMOST_TOKEN", "")
    if not token:
        return []
    with MattermostClient(server, token) as client:
        personen = list(client.iter_people())
    namen = [(u.first_name, u.last_name) for u in personen]
    log.info("Naamredactie: %d personen van de Mattermost-server", len(namen))
    return namen + [(u.username, "") for u in personen if _HANDLE_RE.search(u.username)]


def _namen_uit_bestand() -> list[str]:
    """Extra namen van mensen die niet op de Mattermost-server zitten.

    Staat buiten de repo, standaard ~/.config/moza-weekly/extra-namen.txt, één
    naam per regel. Regels die met # beginnen zijn commentaar.
    """
    pad = Path(
        os.environ.get("MOZA_WEEKLY_EXTRA_NAMES_FILE", "~/.config/moza-weekly/extra-namen.txt")
    ).expanduser()
    if not pad.exists():
        return []
    namen = [
        regel.strip()
        for regel in pad.read_text(encoding="utf-8").splitlines()
        if regel.strip() and not regel.strip().startswith("#")
    ]
    log.info("Naamredactie: %d extra namen uit %s", len(namen), pad)
    return namen


def _build_anonymized(data: dict[str, Any]) -> dict[str, Any]:
    channels = data.get("channels", [])
    references = data.get("references", []) or []
    authors = _collect_authors(channels, references)
    pseudonyms = _build_pseudonym_map(authors)
    server_names = _namen_uit_mattermost(
        # Niet uit de YAML: dan bepaalt een bestand waar het token heen gaat.
        veilige_url("MOZA_WEEKLY_SERVER_URL", DEFAULT_SERVER)
    )
    name_re = _build_name_redactor(authors, _namen_uit_bestand(), server_names)

    humans = sum(1 for info in authors.values() if not info["is_bot"])
    bots = sum(1 for info in authors.values() if info["is_bot"])

    meta = dict(data.get("meta", {}))
    meta["anonymized_at"] = datetime.now(NL_TZ).isoformat()
    meta["anonymization"] = {
        "strategy": "per-run pseudoniemen (person_N / bot_N), @mention-strip, bekende-naam-strip in bodies",
        "limitations": (
            "Namen die NIET voorkomen in de author-set worden NIET geschrubd. "
            "Voornamen korter dan 4 letters worden niet gesubstitueerd om "
            "vals-positieven te voorkomen. Dit geldt ook voor de tekst van "
            "gevolgde verwijzingen: namen op een externe pagina die niet in de "
            "author-set zitten blijven staan."
        ),
        "pseudonym_counts": {"humans": humans, "bots": bots},
    }

    stats = dict(data.get("stats", {}))
    stats["anonymized_humans"] = humans
    stats["anonymized_bots"] = bots

    return {
        "meta": meta,
        "stats": stats,
        "channels": _anonymize_channels(channels, pseudonyms, name_re),
        "references": _anonymize_references(references, pseudonyms, name_re),
    }


def main(argv: list[str] | None = None) -> int:
    load_dotenv(Path.cwd() / ".env")
    args = _parse_args(argv if argv is not None else sys.argv[1:])
    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(levelname)s %(message)s",
    )
    # Hun logregels bevatten URL's en, met --verbose, ook headers.
    for naam in ("httpx", "httpcore"):
        logging.getLogger(naam).setLevel(logging.WARNING)

    try:
        data = load_yaml(args.input)
    except (FileNotFoundError, ValueError) as e:
        log.error("%s", e)
        return EXIT_YAML

    if not mattermost_token():
        log.error("MATTERMOST_TOKEN is nodig om de namenlijst op te halen.\n%s", ROUTES)
        return EXIT_CONFIG
    try:
        schrijf_anoniem(data, args.output or args.input.with_suffix(".anonymized.json"))
    except MattermostError as e:
        log.error("Namenlijst ophalen mislukt, er is niets opgeslagen: %s", e)
        return EXIT_NETWORK
    return EXIT_OK


def schrijf_anoniem(data: dict[str, Any], output: Path) -> None:
    anonymized = _build_anonymized(data)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(anonymized, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )

    counts = anonymized["meta"]["anonymization"]["pseudonym_counts"]
    log.info(
        "Schreef %s (%d mensen → person_*, %d bots → bot_*)",
        output,
        counts["humans"],
        counts["bots"],
    )


if __name__ == "__main__":
    sys.exit(main())
