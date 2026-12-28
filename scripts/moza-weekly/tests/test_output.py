"""Tests voor wat fetch.main op schijf zet: standaard niets met namen erin."""

import json
import threading
from datetime import datetime
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

import anonymize
import fetch
from _references import STATUS_OK, DocsResult

USER = {"id": "u1", "username": "zelda.nepnaam", "first_name": "Zelda", "last_name": "Nepnaam"}
POST = {
    "id": "p1", "user_id": "u1", "channel_id": "c1",
    "create_at": int(datetime(2026, 5, 22, 12, tzinfo=fetch.NL_TZ).timestamp() * 1000),
    "message": "Groet van Zelda Nepnaam, vraag het @zelda.nepnaam\nof bel Zelda",
}
BASIS = ["--from", "2026-05-20", "--to", "2026-05-27", "--channel", "test", "--no-references"]
JSON = "tmp/moza-weekly/2026-05-27.anonymized.json"


class _Server(BaseHTTPRequestHandler):
    def do_GET(self):
        pad = self.path.split("?")[0].removeprefix("/api/v4")
        antwoord = {
            "/users": [USER],
            "/users/u1": USER,
            "/channels/c1/posts": {"order": ["p1"], "posts": {"p1": POST}},
            "/posts/p1/thread": {"order": ["p1"], "posts": {"p1": POST}},
        }.get(pad, {"id": "c1"})
        self.send_response(200)
        self.end_headers()
        self.wfile.write(json.dumps(antwoord).encode())

    def log_message(self, *_):
        pass


@pytest.fixture
def werkmap(monkeypatch, tmp_path):
    server = HTTPServer(("127.0.0.1", 0), _Server)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("MATTERMOST_TOKEN", "nep")
    monkeypatch.setenv("MOZA_WEEKLY_SERVER_URL", f"http://127.0.0.1:{server.server_port}")
    monkeypatch.setenv("MOZA_WEEKLY_EXTRA_NAMES_FILE", str(tmp_path / "geen.txt"))
    yield tmp_path
    server.shutdown()
    server.server_close()


def _bestanden(map_):
    return sorted(p.name for p in map_.rglob("*") if p.is_file())


def test_standaard_alleen_anonieme_json(werkmap, caplog, capfd):
    caplog.set_level("DEBUG")
    assert fetch.main(BASIS) == fetch.EXIT_OK
    assert _bestanden(werkmap) == ["2026-05-27.anonymized.json"]
    uit = capfd.readouterr()
    for tekst in ((werkmap / JSON).read_text(encoding="utf-8"), caplog.text, uit.out, uit.err):
        assert "zelda" not in tekst.lower()
        assert "nepnaam" not in tekst.lower()
    assert json.loads((werkmap / JSON).read_text(encoding="utf-8"))["stats"]["posts_in_period"] == 1


def test_bewaar_ruw_schrijft_ook_yaml_en_html(werkmap):
    assert fetch.main([*BASIS, "--bewaar-ruw"]) == fetch.EXIT_OK
    assert _bestanden(werkmap) == [
        "2026-05-27.anonymized.json", "2026-05-27.html", "2026-05-27.yaml",
    ]
    ruw = werkmap / "tmp/moza-weekly/2026-05-27.yaml"
    assert "Zelda Nepnaam" in ruw.read_text(encoding="utf-8")

    los = werkmap / "los.json"
    assert anonymize.main([str(ruw), "--output", str(los)]) == anonymize.EXIT_OK
    direct, via_yaml = (json.loads(p.read_text(encoding="utf-8")) for p in (werkmap / JSON, los))
    for data in (direct, via_yaml):
        del data["meta"]["anonymized_at"]
    assert direct == via_yaml


def test_bestaand_bestand_blijft_staan_zonder_force(werkmap):
    ruw = werkmap / "tmp/moza-weekly/2026-05-27.yaml"
    ruw.parent.mkdir(parents=True)
    ruw.write_text("oud", encoding="utf-8")
    assert fetch.main([*BASIS, "--bewaar-ruw"]) == fetch.EXIT_OUTPUT_EXISTS
    assert ruw.read_text(encoding="utf-8") == "oud"


def test_oud_ruw_bestand_geeft_waarschuwing(werkmap, caplog):
    ruw = werkmap / "tmp/moza-weekly/2026-05-27.yaml"
    ruw.parent.mkdir(parents=True)
    ruw.write_text("oud", encoding="utf-8")
    assert fetch.main(BASIS) == fetch.EXIT_OK
    assert "ouder bestand met namen" in caplog.text
    assert ruw.read_text(encoding="utf-8") == "oud"


def test_output_moet_json_zijn(werkmap):
    assert fetch.main([*BASIS, "--output", "x.yaml"]) == fetch.EXIT_CONFIG
    assert _bestanden(werkmap) == []


@pytest.mark.parametrize("fout", [401, 500])
def test_zonder_namenlijst_geen_bestand(werkmap, monkeypatch, fout, caplog):
    def do_GET(self):
        if self.path.startswith("/api/v4/users?"):
            self.send_response(fout)
            self.end_headers()
        else:
            _Server.oud(self)

    monkeypatch.setattr(_Server, "oud", _Server.do_GET, raising=False)
    monkeypatch.setattr(_Server, "do_GET", do_GET)
    assert fetch.main(BASIS) == fetch.EXIT_NETWORK
    assert "niets opgeslagen" in caplog.text
    assert _bestanden(werkmap) == []


def test_bestaand_bestand_vraagt_niet_om_wachtwoord(werkmap, monkeypatch):
    (werkmap / JSON).parent.mkdir(parents=True)
    (werkmap / JSON).write_text("{}", encoding="utf-8")
    monkeypatch.setattr(fetch, "mattermost_token", lambda: pytest.fail("venster"))
    assert fetch.main(BASIS) == fetch.EXIT_OUTPUT_EXISTS


EXTRA = [
    "--no-external",
    "--alleen-extra", "https://docs.rijksapp.nl/docs/8e032c52-8bcc-4133-b883-b3e3302e5372/",
]


def test_alleen_extra_laat_de_eerdere_input_staan(werkmap, monkeypatch):
    class _Login:
        mislukt = False

        def __init__(self, _):
            pass

        def token(self):
            return "nepDocs"

        def close(self):
            pass

    monkeypatch.setattr(fetch, "DocsLogin", _Login)
    monkeypatch.setattr(
        fetch.DocsClient, "fetch",
        lambda *_: DocsResult(STATUS_OK, "Verslag", "Afspraak met Zelda Nepnaam"),
    )
    monkeypatch.setattr(fetch, "collect_walletbrief", lambda *_: pytest.fail("walletbrief"))
    monkeypatch.setattr(fetch, "_fetch_channel", lambda *_: pytest.fail("kanaal"))
    monkeypatch.setenv("MOZA_WEEKLY_DOCS_FOLDERS", "00000000-0000-0000-0000-000000000000")
    monkeypatch.setattr(fetch, "_collect_docs_folders", lambda *_: pytest.fail("map uit .env"))
    (werkmap / JSON).parent.mkdir(parents=True)
    (werkmap / JSON).write_text("eerder", encoding="utf-8")
    ouder = (werkmap / JSON).with_name("2026-05-20.anonymized.json")
    ouder.write_text("ouder", encoding="utf-8")

    assert fetch.main(EXTRA) == fetch.main(EXTRA) == fetch.EXIT_OK
    assert (werkmap / JSON).read_text(encoding="utf-8") == "eerder"
    assert _bestanden(werkmap) == [
        "2026-05-20.anonymized.json",
        "2026-05-27.anonymized.json",
        "2026-05-27.extra-1.anonymized.json",
        "2026-05-27.extra-2.anonymized.json",
    ]
    extra = json.loads((werkmap / JSON).with_name("2026-05-27.extra-1.anonymized.json").read_text())
    assert extra["channels"] == []
    assert [(r["bron"], r["text"]) for r in extra["references"]] == [("extra", "Afspraak met [collega]")]


@pytest.mark.parametrize("rest", [["--channel", "x"], ["--docs-folder", "x"], ["--no-references"]])
def test_alleen_extra_met_andere_bron_stopt(werkmap, monkeypatch, rest):
    monkeypatch.setattr(fetch, "mattermost_token", lambda: pytest.fail("venster"))
    assert fetch.main([*EXTRA, *rest]) == fetch.EXIT_CONFIG
    assert _bestanden(werkmap) == []


@pytest.mark.parametrize("fout", [fetch.AuthError("403"), fetch.TeamNotFoundError("weg")])
def test_kanaal_uit_ontoegankelijk_team_stopt_de_rest_niet(werkmap, monkeypatch, fout):
    echt = fetch.MattermostClient.get_team_id

    def get_team_id(self, team):
        if team == "ander":
            raise fout
        return echt(self, team)

    monkeypatch.setattr(fetch.MattermostClient, "get_team_id", get_team_id)
    assert fetch.main([*BASIS, "--channel", "ander/dicht"]) == fetch.EXIT_PARTIAL
    data = json.loads((werkmap / JSON).read_text(encoding="utf-8"))
    assert [(c["name"], "error" in c) for c in data["channels"]] == [("test", False), ("dicht", True)]
