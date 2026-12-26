#!/usr/bin/env python3
"""Haal Mattermost-input op voor de MOZa Weekly en schrijf een geanonimiseerde JSON.

De versie met namen blijft in het geheugen, tenzij je --bewaar-ruw meegeeft.

Usage:
    uv run --project scripts/moza-weekly scripts/moza-weekly/fetch.py
        [--from YYYY-MM-DD] [--to YYYY-MM-DD] [--channel NAME ...]
        [--docs-folder UUID ...] [--extra-url URL ...]
        [--alleen-extra URL ...]
        [--output PATH] [--no-bots] [--force] [--bewaar-ruw]
        [--no-references | --no-external] [--no-docs] [--verbose | --quiet]
"""

from __future__ import annotations

import argparse
import logging
import os
import sys
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

# De scriptmap staat op sys.path, zodat de _-modules hiernaast importeerbaar zijn.
sys.path.insert(0, str(Path(__file__).parent))

import yaml  # noqa: E402

import anonymize  # noqa: E402
import render  # noqa: E402
from _docs_login import DEFAULT_LOGIN_URL, DocsLogin  # noqa: E402
from _mattermost import (  # noqa: E402
    AuthError,
    ChannelNotFoundError,
    MattermostClient,
    MattermostError,
    RawPost,
    TeamNotFoundError,
)
from _model import (  # noqa: E402
    Attachment,
    Author,
    Channel,
    Period,
    Post,
    Reference,
    Report,
    Thread,
)
from _util import (  # noqa: E402
    DEFAULT_SERVER,
    ROUTES,
    load_dotenv,
    mattermost_token,
    veilige_url,
)
from _walletbrief import collect_walletbrief  # noqa: E402

from _references import (  # noqa: E402
    NIET_INGELOGD,
    STATUS_OK,
    DocsClient,
    ReferenceCollector,
    WebFetcher,
)

GENERATOR = "moza-weekly fetch.py v0.2.0"
NL_TZ = ZoneInfo("Europe/Amsterdam")
DEFAULT_TEAM = "mijnoverheid-zakelijk"
DEFAULT_CHANNELS = (
    "check-in",
    "agenda",
    "sprint-faq",
    "business-wallet",
    "wie-mag-wat",
    "berichtenservice",
    "notificatiedienst",
    "profielservice",
    "mijnomgeving",
    "digitale-assistent",
    "regelhulpen",
    "fbs",
    "in-de-kamer",
    "in-de-media",
    "regelrecht/moza",
    "nldd/traject-moza",
)
DEFAULT_DOCS_URL = "https://docs.rijksapp.nl"
DEFAULT_DOCS_FOLDERS = ("0ade01c4-e8cd-48fe-a58e-423c22ace232",)
DEFAULT_WALLETBRIEF_URL = "https://mcdrizzle-prod.github.io/Nieuwsbrief/"

# Exit-codes
EXIT_OK = 0
EXIT_CONFIG = 2
EXIT_AUTH = 3
EXIT_TEAM_NOT_FOUND = 4
EXIT_PARTIAL = 5
EXIT_NETWORK = 6
EXIT_OUTPUT_EXISTS = 7

log = logging.getLogger("moza-weekly.fetch")


# --------------------------------------------------------------------------- env / cli


def _parse_args(argv: list[str]) -> argparse.Namespace:
    p = argparse.ArgumentParser(prog="moza-weekly-fetch", description=__doc__)
    p.add_argument(
        "--from",
        dest="date_from",
        help="YYYY-MM-DD (default: 6 dagen terug; periode van 7 dagen incl. vandaag)",
    )
    p.add_argument("--to", dest="date_to", help="YYYY-MM-DD (default: vandaag)")
    p.add_argument(
        "--channel",
        action="append",
        default=None,
        dest="channels",
        help="Haal alleen dit kanaal op, in plaats van de vaste kanalen (herhaalbaar)",
    )
    p.add_argument(
        "--docs-folder",
        action="append",
        default=None,
        dest="docs_folders",
        metavar="UUID",
        help="Neem alleen deze Docs-map mee, in plaats van de vaste mappen (herhaalbaar)",
    )
    p.add_argument(
        "--extra-url",
        action="append",
        default=[],
        dest="extra_urls",
        metavar="URL",
        help="Extra link (Mattermost-permalink, Docs of webpagina) om mee te nemen (herhaalbaar)",
    )
    p.add_argument(
        "--alleen-extra",
        nargs="+",
        default=[],
        metavar="URL",
        help="Haal alleen deze links op, in een eigen bestand naast de nieuwste weekly-input",
    )
    p.add_argument(
        "--no-walletbrief",
        action="store_true",
        help="Neem de Walletbrief (publieke nieuwsbrief over wallets) niet mee",
    )
    p.add_argument(
        "--output",
        type=Path,
        default=None,
        help="Pad van de geanonimiseerde JSON (moet eindigen op .json)",
    )
    p.add_argument(
        "--bewaar-ruw",
        action="store_true",
        help="Schrijf ook de YAML en het HTML-rapport. Daar staan namen in.",
    )
    p.add_argument("--no-bots", action="store_true")
    p.add_argument(
        "--no-references",
        action="store_true",
        help="Volg geen verwijzingen naar andere Mattermost-berichten of webpagina's",
    )
    p.add_argument(
        "--no-external",
        action="store_true",
        help="Volg alleen Mattermost-verwijzingen, geen externe webpagina's",
    )
    p.add_argument(
        "--no-docs",
        action="store_true",
        help="Neem geen verslagen uit Docs mee; je hoeft dan niet in te loggen",
    )
    p.add_argument("--force", action="store_true")
    g = p.add_mutually_exclusive_group()
    g.add_argument("--verbose", action="store_true")
    g.add_argument("--quiet", action="store_true")
    return p.parse_args(argv)


def _setup_logging(verbose: bool, quiet: bool) -> None:
    level = logging.DEBUG if verbose else logging.WARNING if quiet else logging.INFO
    logging.basicConfig(level=level, format="%(levelname)s %(message)s")
    # Hun logregels bevatten URL's en, met --verbose, ook headers.
    for naam in ("httpx", "httpcore"):
        logging.getLogger(naam).setLevel(logging.WARNING)


def _build_period(date_from: str | None, date_to: str | None) -> Period:
    today = datetime.now(NL_TZ).date()
    end_date = date.fromisoformat(date_to) if date_to else today
    start_date = (
        date.fromisoformat(date_from) if date_from else end_date - timedelta(days=6)
    )
    if start_date > end_date:
        raise ValueError(f"--from ({start_date}) ligt na --to ({end_date})")
    start = datetime.combine(start_date, time(0, 0, 0), tzinfo=NL_TZ)
    end = datetime.combine(end_date, time(23, 59, 59), tzinfo=NL_TZ)
    return Period(start=start, end=end)


def _split_channel(spec: str, default_team: str) -> tuple[str, str]:
    """Splits 'team/kanaal' in een team en een kanaal; zonder / geldt het standaardteam."""
    team, _, channel = spec.rpartition("/")
    return (team or default_team, channel)


def _channel_url(server: str, team: str, channel: str) -> str:
    return f"{server.rstrip('/')}/{team}/channels/{channel}"


def _permalink(server: str, team: str, post_id: str) -> str:
    return f"{server.rstrip('/')}/{team}/pl/{post_id}"


def _to_dt(ms: int) -> datetime:
    return datetime.fromtimestamp(ms / 1000, tz=NL_TZ)


def _bijgewerkt_in_periode(updated_at: str | None, period: Period) -> bool:
    """True als de ISO-tijdstempel van Docs binnen de periode valt."""
    if not updated_at:
        return False
    try:
        moment = datetime.fromisoformat(updated_at.replace("Z", "+00:00"))
    except ValueError:
        return False
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=NL_TZ)
    return period.start <= moment <= period.end


# --------------------------------------------------------------------------- channel fetch


@dataclass
class _RawChannelData:
    """Tussenresultaat: alles wat we voor één kanaal van de API hebben getrokken."""

    channel_id: str
    posts_in_period: list[RawPost]
    threads_by_root: dict[str, list[RawPost]]  # root_id -> [root, *replies]


def _fetch_channel_raw(
    client: MattermostClient, team_id: str, channel: str, period: Period
) -> _RawChannelData:
    """Haal alle ruwe posts en threads op voor één kanaal."""
    channel_id = client.get_channel_id(team_id, channel)

    posts_in_period: list[RawPost] = []
    for raw in client.iter_posts_before(channel_id, period.start_ms):
        if raw.create_at > period.end_ms:
            continue
        if raw.create_at < period.start_ms:
            break
        if raw.delete_at > 0:
            continue
        if raw.type:
            continue
        posts_in_period.append(raw)

    in_period_root_ids = {p.id for p in posts_in_period if not p.root_id}
    external_root_ids = {
        p.root_id for p in posts_in_period if p.root_id and p.root_id not in in_period_root_ids
    }

    threads_by_root: dict[str, list[RawPost]] = {}
    for root_id in in_period_root_ids | external_root_ids:
        thread_posts = client.get_thread(root_id)
        if not thread_posts:
            continue
        thread_posts = [p for p in thread_posts if p.delete_at == 0 and not p.type]
        thread_posts.sort(key=lambda p: p.create_at)
        threads_by_root[root_id] = thread_posts

    standalone_roots = [p for p in posts_in_period if not p.root_id and p.id not in threads_by_root]
    for r in standalone_roots:
        threads_by_root[r.id] = [r]

    return _RawChannelData(
        channel_id=channel_id,
        posts_in_period=posts_in_period,
        threads_by_root=threads_by_root,
    )


def _build_thread(
    client: MattermostClient,
    raw_posts: list[RawPost],
    period: Period,
    server: str,
    team: str,
    no_bots: bool,
) -> Thread | None:
    """Bouw één Thread; bepaal in_scope en context_only. Zie README.md voor de scope-regels."""
    if not raw_posts:
        return None
    root_raw = raw_posts[0]
    reply_raws = raw_posts[1:]

    if no_bots:
        if _is_bot(root_raw) and not any(period.contains_ms(r.create_at) for r in reply_raws):
            return None

    root_in = period.contains_ms(root_raw.create_at)
    reply_in_period = [r for r in reply_raws if period.contains_ms(r.create_at)]

    if not root_in and not reply_in_period:
        return None

    root = _build_post(
        client, root_raw, period, server, team,
        force_context_only=not root_in and bool(reply_in_period),
    )
    replies = [_build_post(client, r, period, server, team) for r in reply_raws]
    if no_bots:
        replies = [r for r in replies if not r.bot]
    return Thread(root=root, replies=replies)


def _is_bot(raw: RawPost) -> bool:
    return bool(raw.props.get("from_bot") or raw.props.get("from_webhook"))


def _message_attachments_text(props: dict) -> str:
    """Zet de message attachments van een bot of webhook om naar Markdown.

    Zulke berichten hebben vaak een lege `message`: de inhoud staat in
    `props.attachments`, met titel, link, tekst en velden."""
    blokken: list[str] = []
    for a in props.get("attachments") or []:
        if not isinstance(a, dict):
            continue
        regels: list[str] = []
        titel = (a.get("title") or "").strip()
        link = (a.get("title_link") or "").strip()
        if titel:
            regels.append(f"**[{titel}]({link})**" if link else f"**{titel}**")
        for sleutel in ("pretext", "text"):
            tekst = (a.get(sleutel) or "").strip()
            if tekst:
                regels.append(tekst)
        for veld in a.get("fields") or []:
            naam = str(veld.get("title") or "").strip()
            waarde = str(veld.get("value") or "").strip()
            if naam or waarde:
                regels.append(f"- {naam}: {waarde}" if naam else f"- {waarde}")
        if not regels:
            fallback = (a.get("fallback") or "").strip()
            if fallback:
                regels.append(fallback)
        if regels:
            blokken.append("\n\n".join(regels))
    return "\n\n".join(blokken)


def _build_post(
    client: MattermostClient,
    raw: RawPost,
    period: Period,
    server: str,
    team: str,
    *,
    force_context_only: bool = False,
) -> Post:
    user = client.get_user(raw.user_id)
    attachments: list[Attachment] = []
    for fid in raw.file_ids:
        info = client.get_file_info(fid)
        if info is not None:
            attachments.append(Attachment(filename=info.name, size_bytes=info.size))
    return Post(
        id=raw.id,
        author=Author(username=user.username, display_name=user.display_name),
        timestamp=_to_dt(raw.create_at),
        permalink=_permalink(server, team, raw.id),
        in_scope=period.contains_ms(raw.create_at),
        edited=raw.edit_at > 0,
        bot=_is_bot(raw),
        attachments=attachments,
        message="\n\n".join(
            t for t in (raw.message, _message_attachments_text(raw.props)) if t
        ),
        context_only=force_context_only,
    )


def _fetch_channel(
    client: MattermostClient,
    team_id: str,
    channel_name: str,
    period: Period,
    server: str,
    team: str,
    no_bots: bool,
) -> Channel:
    url = _channel_url(server, team, channel_name)
    try:
        raw_data = _fetch_channel_raw(client, team_id, channel_name, period)
    except ChannelNotFoundError as e:
        log.error("✗ %s: %s", channel_name, e)
        return Channel(name=channel_name, id="", url=url, error=str(e))

    threads: list[Thread] = []
    for raw_posts in raw_data.threads_by_root.values():
        thread = _build_thread(client, raw_posts, period, server, team, no_bots)
        if thread is not None:
            threads.append(thread)
    threads.sort(key=lambda t: t.root.timestamp)

    channel = Channel(name=channel_name, id=raw_data.channel_id, url=url, threads=threads)
    if not threads:
        channel.note = "Geen posts binnen periode."

    in_period_count = sum(
        1 for t in threads for p in [t.root, *t.replies] if p.in_scope
    )
    ext_root_count = sum(1 for t in threads if t.root.context_only)
    log.info(
        "✓ %s: %d posts in periode, %d threads%s",
        channel_name,
        in_period_count,
        len(threads),
        f" ({ext_root_count} external roots opgehaald)" if ext_root_count else "",
    )
    return channel


# --------------------------------------------------------------------------- references


BRON_DOCS_MAP = "docs-map"
BRON_EXTRA = "extra"
BRON_WALLETBRIEF = "walletbrief"


def _walletbrief_url(uitgezet: bool) -> str:
    """De Walletbrief-URL, of "" als de bron uit staat (flag of lege env)."""
    if uitgezet:
        return ""
    return os.environ.get("MOZA_WEEKLY_WALLETBRIEF_URL", DEFAULT_WALLETBRIEF_URL).strip()


def _collect_docs_folders(
    collector: ReferenceCollector,
    docs_client: DocsClient | None,
    folders: list[str],
    period: Period,
    docs_url: str,
) -> None:
    """Neem documenten uit Docs-mappen mee die in de periode zijn bijgewerkt."""
    if docs_client is None:
        log.info("%d Docs-map(pen) overgeslagen (--no-docs)", len(folders))
        return
    for folder in folders:
        listing = docs_client.list_children(folder)
        if listing.status != STATUS_OK:
            log.warning("⚠ Docs-map %s (%s): %s", folder, listing.status, listing.error)
            continue
        recent = [
            d for d in listing.items
            if d.get("id") and _bijgewerkt_in_periode(d.get("updated_at"), period)
        ]
        log.info(
            "Docs-map %s: %d documenten, %d bijgewerkt in de periode",
            folder, len(listing.items), len(recent),
        )
        for doc in recent:
            collector.resolve_extra(
                f"{docs_url.rstrip('/')}/docs/{doc['id']}/", BRON_DOCS_MAP
            )


def _collect_references(
    client: MattermostClient,
    channels: list[Channel],
    period: Period,
    server: str,
    team: str,
    follow_external: bool,
    docs_url: str,
    docs_login: DocsLogin | None,
    docs_folders: list[str] = (),
    extra_urls: list[str] = (),
    walletbrief_url: str = "",
) -> list[Reference]:
    """Volg verwijzingen in alle opgehaalde berichten en log wat niet lukte."""
    known_post_ids = {
        p.id for ch in channels for th in ch.threads for p in (th.root, *th.replies)
    }
    fetcher = WebFetcher() if follow_external else None
    docs_client = DocsClient(docs_url, docs_login) if docs_login else None
    collector = ReferenceCollector(
        client=client,
        server=server,
        build_post=lambda raw: _build_post(client, raw, period, server, team),
        fetcher=fetcher,
        known_post_ids=known_post_ids,
        docs_client=docs_client,
        docs_url=docs_url,
    )
    try:
        for ch in channels:
            for th in ch.threads:
                for post in (th.root, *th.replies):
                    post.references = collector.collect_from(post.message)
        if docs_folders:
            _collect_docs_folders(collector, docs_client, docs_folders, period, docs_url)
        for url in extra_urls:
            collector.resolve_extra(url, BRON_EXTRA)
        if walletbrief_url:
            brief = collect_walletbrief(walletbrief_url, period)
            if brief is not None:
                brief.bron = BRON_WALLETBRIEF
                collector.add_reference(brief)
    finally:
        if fetcher is not None:
            fetcher.close()
        if docs_client is not None:
            docs_client.close()

    references = collector.references
    mm = sum(1 for r in references if r.kind == "mattermost")
    web = sum(1 for r in references if r.kind == "web")
    docs = sum(1 for r in references if r.kind == "docs")
    log.info(
        "Verwijzingen: %d Mattermost-threads, %d webpagina's, %d Docs-verslagen",
        mm, web, docs,
    )
    if collector.skipped_external:
        log.info("%d externe links overgeslagen (--no-external)", collector.skipped_external)

    if collector.overgeslagen_docs:
        log.info("%d links naar Docs overgeslagen (--no-docs)", collector.overgeslagen_docs)
    niet_ingelogd = {r.url for r in references if r.kind == "docs" and r.note == NIET_INGELOGD}
    if docs_client is not None and docs_client.login_mislukt:
        log.warning(
            "⚠ Docs is niet (helemaal) meegenomen: je was niet ingelogd. "
            "Haal opnieuw op met --force en log dan in, of gebruik --no-docs."
        )
    for ref in references:
        if ref.status != STATUS_OK and ref.url not in niet_ingelogd:
            log.warning("⚠ %s (%s): %s", ref.url, ref.status, ref.note or "")
    if collector.pdf_urls:
        log.warning(
            "PDF-verwijzingen niet meegenomen; tekstextractie is bewust niet gebouwd. "
            "Kom hierop terug als dit vaker voorkomt:\n  %s",
            "\n  ".join(collector.pdf_urls),
        )
    return references


# --------------------------------------------------------------------------- yaml


def _str_representer(dumper: yaml.Dumper, data: str):
    """Serialiseer meerregelige strings als `|` block-scalar (leesbaarder in YAML)."""
    style = "|" if "\n" in data else None
    return dumper.represent_scalar("tag:yaml.org,2002:str", data, style=style)


yaml.add_representer(str, _str_representer)


def _write_yaml(report: Report, output: Path, force: bool) -> None:
    if output.exists() and not force:
        raise FileExistsError(
            f"Output bestaat al: {output} (gebruik --force om te overschrijven)"
        )
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", encoding="utf-8") as f:
        yaml.dump(
            report.to_dict(),
            f,
            allow_unicode=True,
            sort_keys=False,
            default_flow_style=False,
            width=100,
        )


def _mislukt_kanaal(server: str, team: str, naam: str, fout: Exception) -> Channel:
    return Channel(name=naam, id="", url=_channel_url(server, team, naam), error=str(fout))


def _met_extra(vast: tuple[str, ...], naam: str) -> list[str]:
    """De vaste waarden, aangevuld met de komma-gescheiden waarden uit de omgeving."""
    extra = os.environ.get(naam, "").split(",")
    return list(dict.fromkeys([*vast, *(e.strip() for e in extra if e.strip())]))


def _nieuwste_weekly() -> str | None:
    """Einddatum van de nieuwste input in tmp/moza-weekly; None als die er niet is."""
    datums = [
        pad.name.removesuffix(".anonymized.json")
        for pad in Path("tmp/moza-weekly").glob("????-??-??.anonymized.json")
    ]
    return max(datums, default=None)


def _standaard_output(period: Period, alleen_extra: bool) -> Path:
    basis = Path("tmp/moza-weekly") / period.end.date().isoformat()
    if not alleen_extra:
        return basis.with_name(f"{basis.name}.anonymized.json")
    nr = 1
    while (pad := basis.with_name(f"{basis.name}.extra-{nr}.anonymized.json")).exists():
        nr += 1
    return pad


def _ruwe_paden(output: Path) -> tuple[Path, Path]:
    basis = output.name.removesuffix(".json").removesuffix(".anonymized")
    return output.with_name(f"{basis}.yaml"), output.with_name(f"{basis}.html")


# --------------------------------------------------------------------------- main


def main(argv: list[str] | None = None) -> int:
    load_dotenv(Path.cwd() / ".env")
    args = _parse_args(argv if argv is not None else sys.argv[1:])
    _setup_logging(args.verbose, args.quiet)

    server = veilige_url("MOZA_WEEKLY_SERVER_URL", DEFAULT_SERVER)
    docs_url = veilige_url("MOZA_WEEKLY_DOCS_URL", DEFAULT_DOCS_URL)
    login_url = veilige_url("MOZA_WEEKLY_DOCS_LOGIN_URL", DEFAULT_LOGIN_URL)
    team = os.environ.get("MOZA_WEEKLY_TEAM", DEFAULT_TEAM)

    if args.alleen_extra:
        if args.channels or args.docs_folders or args.no_references:
            log.error(
                "--alleen-extra kan niet samen met --channel, --docs-folder of --no-references"
            )
            return EXIT_CONFIG
        args.date_to = args.date_to or _nieuwste_weekly()

    if args.alleen_extra:
        docs_folders = []
    elif args.docs_folders:
        docs_folders = args.docs_folders
    else:
        docs_folders = _met_extra(DEFAULT_DOCS_FOLDERS, "MOZA_WEEKLY_DOCS_FOLDERS")

    walletbrief_url = _walletbrief_url(args.no_walletbrief or bool(args.alleen_extra))

    channels: list[str]
    if args.alleen_extra:
        channels = []
    elif args.channels:
        channels = args.channels
    else:
        channels = _met_extra(DEFAULT_CHANNELS, "MOZA_WEEKLY_CHANNELS")

    try:
        period = _build_period(args.date_from, args.date_to)
    except ValueError as e:
        log.error("%s", e)
        return EXIT_CONFIG

    output: Path = args.output or _standaard_output(period, bool(args.alleen_extra))
    if output.suffix != ".json":
        log.error("--output moet eindigen op .json: %s", output)
        return EXIT_CONFIG
    ruw_yaml, ruw_html = _ruwe_paden(output)
    te_schrijven = [output, ruw_yaml, ruw_html] if args.bewaar_ruw else [output]
    for pad in te_schrijven:
        if pad.exists() and not args.force:
            log.error("Output bestaat al: %s (gebruik --force om te overschrijven)", pad)
            return EXIT_OUTPUT_EXISTS

    token = mattermost_token()
    if not token:
        log.error("MATTERMOST_TOKEN ontbreekt. Kies een van deze manieren:\n%s", ROUTES)
        return EXIT_CONFIG

    log.info(
        "Periode: %s t/m %s (NL-tijd)",
        period.start.date().isoformat(),
        period.end.date().isoformat(),
    )
    log.info("Server: %s, Team: %s, Kanalen: %s", server, team, ", ".join(channels))

    exit_code = EXIT_OK
    fetched_channels: list[Channel] = []
    references: list[Reference] = []
    try:
        with MattermostClient(server, token) as client:
            team_ids: dict[str, str] = {}
            for spec in channels:
                ch_team, ch_name = _split_channel(spec, team)
                if ch_team not in team_ids:
                    try:
                        team_ids[ch_team] = client.get_team_id(ch_team)
                    except (TeamNotFoundError, AuthError) as e:
                        if ch_team == team:
                            log.error("%s", e)
                            return EXIT_AUTH if isinstance(e, AuthError) else EXIT_TEAM_NOT_FOUND
                        log.error("✗ %s: %s", spec, e)
                        fetched_channels.append(_mislukt_kanaal(server, ch_team, ch_name, e))
                        exit_code = EXIT_PARTIAL
                        continue
                try:
                    ch = _fetch_channel(
                        client,
                        team_ids[ch_team],
                        ch_name,
                        period,
                        server,
                        ch_team,
                        args.no_bots,
                    )
                except AuthError as e:
                    log.error("✗ %s: %s", spec, e)
                    fetched_channels.append(_mislukt_kanaal(server, ch_team, ch_name, e))
                    exit_code = EXIT_PARTIAL
                else:
                    if ch.error:
                        exit_code = EXIT_PARTIAL
                    fetched_channels.append(ch)

            if args.no_references:
                log.info("Verwijzingen worden niet gevolgd (--no-references)")
            else:
                references = _collect_references(
                    client,
                    fetched_channels,
                    period,
                    server,
                    team,
                    follow_external=not args.no_external,
                    docs_url=docs_url,
                    docs_login=None if args.no_docs else DocsLogin(login_url),
                    docs_folders=docs_folders,
                    extra_urls=[*args.extra_urls, *args.alleen_extra],
                    walletbrief_url=walletbrief_url,
                )
    except MattermostError as e:
        log.error("Netwerk/server-fout: %s", e)
        return EXIT_NETWORK

    report = Report(
        generated_at=datetime.now(NL_TZ),
        generator=GENERATOR,
        period=period,
        server=server,
        team=team,
        channels=fetched_channels,
        references=references,
    )
    try:
        anonymize.schrijf_anoniem(report.to_dict(), output)
    except MattermostError as e:
        log.error("Namenlijst ophalen mislukt, er is niets opgeslagen: %s", e)
        return EXIT_NETWORK
    if args.bewaar_ruw:
        _write_yaml(report, ruw_yaml, force=args.force)
        render.main([str(ruw_yaml), "--output", str(ruw_html)])
        log.warning("⚠ Met namen, niet anoniem: %s en %s", ruw_yaml, ruw_html)
    else:
        for pad in (ruw_yaml, ruw_html):
            if pad.exists():
                log.warning("⚠ Er staat nog een ouder bestand met namen: %s", pad)

    stats = report.stats()
    log.info(
        "%d posts in periode, %d auteurs",
        stats["posts_in_period"],
        stats["unique_authors"],
    )
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
