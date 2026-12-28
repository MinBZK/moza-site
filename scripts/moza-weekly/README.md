# MOZa Weekly — Mattermost-input

Python-pipeline die input verzamelt voor de wekelijkse MOZa Weekly-publicatie. Standaard komt alleen de geanonimiseerde versie op schijf; de versie met namen blijft in het geheugen.

1. **`fetch.py`** haalt berichten en threads op uit Mattermost-kanalen (default: `check-in`, `agenda`, `sprint-faq`, `business-wallet`, `wie-mag-wat`, `berichtenservice`, `notificatiedienst`, `profielservice`, `mijnomgeving`, `digitale-assistent`, `regelhulpen`, `fbs`, `in-de-kamer`, `in-de-media`, `regelrecht/moza`, `nldd/traject-moza`), volgt de verwijzingen in die berichten (permalinks naar andere threads, publieke webpagina's) en schrijft het resultaat geanonimiseerd weg.
2. **`anonymize.py`** vervangt de namen en schrijft de JSON — de input voor de MOZa Weekly skill. Niet elke naam gaat er gegarandeerd uit, zie [Bewuste beperking](#anonimisering).
3. **`render.py`** maakt met `--bewaar-ruw` een single-file HTML-rapport in de nldd-stijl (voor menselijke lezers).

| Output | Bestemming | Bevat namen / mentions? |
|---|---|---|
| `.yaml` (alleen met `--bewaar-ruw`) | Editor (mens) | ✅ ja |
| `.html` (alleen met `--bewaar-ruw`) | Lezer (mens) | ✅ ja |
| `.anonymized.json` | LLM / MOZa Weekly skill | ❌ pseudoniemen + mentions/namen geschrubd |

## Vereisten

- [uv](https://docs.astral.sh/uv/) — bewaakt automatisch de omgeving.
- Een Mattermost personal access token met leesrechten op de gewenste kanalen.

De dependencies staan in `pyproject.toml` in deze map, vastgezet in `uv.lock`. Je hoeft niets te installeren: `uv run --project scripts/moza-weekly …` maakt de omgeving aan en houdt hem bij. De `just`-commando's hieronder doen dat al voor je.

Dependabot bewaakt dit `pyproject.toml` via het `uv`-ecosysteem. Voeg een dependency daarom toe met `uv add --project scripts/moza-weekly <pakket>` en commit de bijgewerkte `uv.lock` mee, zodat de bewaking en de werkelijkheid gelijk blijven.

## Setup token

Genereer een **personal access token** in Mattermost:
**Account Settings → Security → Personal Access Tokens → Create New Token.**

Geef de token op een van deze drie manieren mee. Werk je niet op macOS en heb je geen wachtwoordkluis, kies dan C. Het commando is altijd `just moza-weekly`: het gebruikt eerst een token uit je kluis, dan de sleutelhanger als je die hebt gemaakt, en vraagt er anders om.

### A. macOS-sleutelhanger (aanbevolen op macOS)

Bewaar de Mattermost-token in de sleutelhanger van je Mac:

```bash
just add weekly-token
```

De eerste keer kies je zelf een wachtwoord voor deze sleutelhanger. Het is dus niet het wachtwoord waarmee je op je Mac inlogt. De token komt in een eigen sleutelhanger, `~/Library/Keychains/moza-weekly.keychain-db`. Hij staat dus niet tussen je andere wachtwoorden: die sleutelhanger is open zolang je bent ingelogd, en dan kan elk programma onder jouw account de token lezen.

Haal daarna de input op:

```bash
just moza-weekly
```

Je typt elke keer het wachtwoord; daarna gaat de sleutelhanger meteen weer op slot. Een AI-assistent mag dit commando ook starten. macOS toont dan een venster op je Mac: "security wil de sleutelhanger 'moza-weekly' gebruiken". Typ daar het wachtwoord dat je bij `just add weekly-token` koos. Staat er een andere naam, of heb je niet om het ophalen gevraagd, klik dan op Annuleer. Typ het wachtwoord nooit in het gesprek.

De assistent krijgt de token zo niet te zien, maar dit is geen harde grens. De assistent werkt onder jouw account. Hij kan het script aanpassen, of meelezen in de paar seconden dat de sleutelhanger open is of zolang het ophalen loopt. Typ het wachtwoord daarom alleen als je zelf om het ophalen hebt gevraagd. Wil je zekerheid, draai het commando dan in een eigen terminal.

`just moza-weekly-anonymize <yaml>` leest de sleutelhanger ook. Een nieuwe token sla je op met hetzelfde `just add weekly-token`. Wachtwoord vergeten? Gooi `moza-weekly.keychain-db` weg en sla de token opnieuw op; je andere wachtwoorden staan daar niet in.

### B. Wachtwoordkluis (Proton Pass of 1Password)

De token staat in je kluis; in `.env` staat alleen een verwijzing. Kopieer `.env.example` naar `.env` en gebruik de namen uit je eigen kluis:

```
# Proton Pass
MATTERMOST_TOKEN=pass://MOZa Weekly/Mattermost/token

# 1Password
MATTERMOST_TOKEN=op://MOZa Weekly/Mattermost/token
```

Haal de input zelf op, in een eigen terminal en niet vanuit een AI-assistent: een open sessie kan bij alles waar die sessie rechten op heeft.

**1Password:** met de [1Password CLI](https://developer.1password.com/docs/cli/):

```bash
op run --env-file=.env -- just moza-weekly
```

**Proton Pass:** maak een aparte kluis met alleen de weekly-token, en een [CLI-token](https://protonpass.github.io/pass-cli/commands/personal-access-token/) dat alleen die kluis kan lezen. Eenmalig, na het [installeren van `pass-cli`](https://protonpass.github.io/pass-cli/get-started/installation/):

```bash
pass-cli login
pass-cli pat create --name moza-weekly --expiration 3m
pass-cli pat access grant --pat-name moza-weekly --vault-name "MOZa Weekly" --role viewer
pass-cli logout
```

Bewaar het CLI-token in de Proton Pass-app, buiten de weekly-kluis. Zet het niet in `.env` of een ander bestand. Log er bij elke run mee in; zo komt het niet in je shellgeschiedenis:

```bash
( printf 'Plak je CLI-token: '; read -rs t; PROTON_PASS_PERSONAL_ACCESS_TOKEN=$t pass-cli login )
pass-cli run --env-file .env -- just moza-weekly
pass-cli logout
```

Een sessie met een CLI-token duurt 2 uur en kan geen slot krijgen. Log daarom na het ophalen uit.

Zet `pass-cli run --env-file .env --` of `op run --env-file=.env --` ook voor `just moza-weekly-anonymize`: dat commando haalt met de token de namen op die eruit moeten. Zonder token stopt het.

### C. Zelf invullen

Draai `just moza-weekly` in een eigen terminal. Het script vraagt om de Mattermost-token; je ziet niet wat je plakt en er wordt niets opgeslagen.

### Niet in `.env`

Staat er een echte token in `.env`, dan stopt het script: elk programma in deze map kan dat bestand lezen, ook een AI-assistent. Haal de waarde weg en vernieuw hem. Verwijzingen en instellingen die met `MOZA_WEEKLY_` beginnen mogen er wel in; andere namen negeert het script. De controle kijkt alleen in de map waar je het script draait.

Een token die je zelf met `export` zet, houdt het script niet tegen, want die ziet er hetzelfde uit als een token uit een kluis. Doe het niet: hij blijft in je shellgeschiedenis staan, en elk programma dat je vanuit die terminal start, krijgt hem mee.

## Inloggen bij Docs

Voor de vaste Docs-mappen en voor links naar Docs vraagt het script tijdens het ophalen om in te loggen. Het toont een link en een code. Open de link, vul de code zelf in en keur de toegang goed. Vul alleen een code in van een run die je zelf hebt gestart.

Je hebt daar 10 minuten voor. Log je niet in, dan gaat het ophalen door zonder Docs en meldt het script dat. Wil je Docs niet meenemen, gebruik dan `--no-docs`.

Het script leest alleen, maar het token kan meer: Docs geeft het dezelfde rechten als jijzelf, voor alle acties die in de externe API aanstaan. Daarom bewaart het script het token alleen in het geheugen, en trekt het na het ophalen in.

## Gebruik

### Eén commando: ophalen en anonimiseren

```bash
just moza-weekly
```

Output landt in `tmp/moza-weekly/<einde-datum>.anonymized.json`. Verkort schema:

| Default | Wat |
|---|---|
| Periode | Vandaag - 6 dagen t/m vandaag (7 kalenderdagen) |
| Kanalen | de vaste kanalen uit `DEFAULT_CHANNELS` in `fetch.py`, plus `MOZA_WEEKLY_CHANNELS`; met `--channel` alleen de kanalen die je opgeeft |
| Output | `tmp/moza-weekly/<einde-datum>.anonymized.json` |

### Periode overschrijven

```bash
# Alleen --from; --to blijft default (vandaag)
just moza-weekly --from 2026-05-13

# Beide
just moza-weekly --from 2026-05-13 --to 2026-05-20
```

### Kanaal uit een ander team

Een kanaal hoort bij het team uit `MOZA_WEEKLY_TEAM`. Staat het in een ander
team, schrijf het dan als `team/kanaal`:

```bash
just moza-weekly --channel regelrecht/moza
```

### Specifieke kanalen

```bash
just moza-weekly --channel check-in
just moza-weekly --channel check-in --channel agenda --channel werkdomein
```

### Bestaand outputbestand overschrijven

```bash
just moza-weekly --force
```

### Ook de versie met namen bewaren

```bash
just moza-weekly --bewaar-ruw
```

Dit schrijft ook de `.yaml` en het `.html`-rapport. Daar staan namen in, en een AI-assistent die in deze map werkt kan ze lezen. Gooi ze na gebruik weg.

### Alleen HTML opnieuw renderen

Dit werkt alleen na `--bewaar-ruw`. Handig wanneer je in de YAML handmatig posts hebt geschrapt of geredigeerd:

```bash
just moza-weekly-render tmp/moza-weekly/2026-05-27.yaml
```

### Alleen geanonimiseerde JSON regenereren

Ook alleen na `--bewaar-ruw`, wanneer je YAML hebt bijgewerkt en de JSON moet bijwerken:

```bash
just moza-weekly-anonymize tmp/moza-weekly/2026-05-27.yaml
```

### Docs-mappen en extra links

Een map in Docs waarvan de documenten in de periode zijn bijgewerkt, komt mee, ook als niemand ze in Mattermost linkt. De vaste mappen staan in `DEFAULT_DOCS_FOLDERS` in `fetch.py`. Je hebt er zelf leesrechten in Docs voor nodig; zonder die rechten krijg je een waarschuwing en gaat het script door. Wil je zelf nog andere mappen meenemen, zet de uuid's dan (komma-gescheiden) in `MOZA_WEEKLY_DOCS_FOLDERS`; ze komen boven op de vaste mappen.

Met `--docs-folder` neem je in één run alleen de map mee die je opgeeft:

```bash
just moza-weekly --docs-folder 00000000-0000-0000-0000-000000000000
```

Een link die niet in de opgehaalde kanalen staat, voeg je toe met `--extra-url`. Dat kan een Mattermost-permalink, een Docs-document of een webpagina zijn.

```bash
just moza-weekly --extra-url https://docs.rijksapp.nl/docs/<uuid>/ --extra-url https://example.nl/pagina
```

Beide komen in het top-level `references:`-blok, zonder dat een post ernaar verwijst. Het veld `bron` zegt waar ze vandaan komen: `docs-map` of `extra`. Een document dat ook in een bericht staat, blijft één referentie zonder `bron`. Een permalink naar een post die al in het rapport staat, wordt overgeslagen.

### Later iets toevoegen

Werk je later verder aan een weekly, dan staat de eerdere input nog in `tmp/moza-weekly/`. Daarvoor hoef je niets opnieuw op te halen. Mist er nog een document, haal dan alleen dat op. Dat kan een Docs-document, een Mattermost-permalink of een webpagina zijn, en ook meer links achter elkaar:

```bash
just moza-weekly --alleen-extra https://docs.rijksapp.nl/docs/<uuid>/
```

De eerdere input blijft staan; het nieuwe komt in `<datum>.extra-1.anonymized.json`, daarna `extra-2`, enzovoort. De datum is die van de nieuwste input in `tmp/moza-weekly/`; hoort het bij een oudere weekly, geef dan `--to` mee. Je typt weer het wachtwoord van de sleutelhanger, want het script haalt de namenlijst op, en je logt opnieuw in bij Docs. Geef daarom alle links in één keer mee.

`person_1` is in elk bestand iemand anders: de nummering begint per bestand opnieuw.

### Walletbrief

De Walletbrief (publieke nieuwsbrief over EUDI en European Business Wallet) komt standaard mee als één referentie met `bron: walletbrief`: de berichten uit de periode, nieuwste eerst, en de komende evenementen. `fetch.py` leest de JSON naast de pagina (`data/items.json` en `data/agenda.json`); de pagina zelf is een lege JavaScript-shell. Een andere locatie zet je in `MOZA_WEEKLY_WALLETBRIEF_URL`; een lege waarde schakelt de bron uit, net als `--no-walletbrief`. Bij `--no-references` wordt hij ook overgeslagen. Lukt het ophalen niet, dan waarschuwt `fetch.py` en gaat de run door.

### Bots uitsluiten

```bash
just moza-weekly --no-bots
```

### Verwijzingen niet volgen

```bash
just moza-weekly --no-external      # alleen Mattermost-verwijzingen volgen
just moza-weekly --no-references    # helemaal geen verwijzingen volgen
```

### Verbose / quiet

```bash
just moza-weekly --verbose   # toont elke HTTP-call en retry
just moza-weekly --quiet     # alleen errors
```

## Workflow voor een MOZa Weekly

1. **Verzamel**: met de sleutelhanger start de skill `/nieuwe-weekly` zelf `just moza-weekly`; anders draai je dat zelf. In `tmp/moza-weekly/` staat daarna `<datum>.anonymized.json`.
2. **Controleer op gemiste namen**: `just moza-weekly-namencheck tmp/moza-weekly/<datum>.anonymized.json`. Mist er een, zet hem dan in `~/.config/moza-weekly/extra-namen.txt` en haal de input opnieuw op met `just moza-weekly --force`.
3. **MOZa Weekly skill aanroepen** met de JSON als input (de skill leest geen tokens). Zeg erbij welke berichten niet mee hoeven.
4. **Schrijf MOZa Weekly markdown**: definitief opslaan in `content/weekly/<jaar>/<datum>.md`.

Opnieuw ophalen vraagt weer om je token en geeft de stand van dat moment: berichten die intussen zijn gewijzigd of verwijderd, zien er dan anders uit. Wil je de YAML zelf bewerken of het HTML-rapport lezen, gebruik dan `--bewaar-ruw`, en ververs de JSON daarna met `just moza-weekly-anonymize`.

## Anonimisering

De `anonymized.json` wijkt op deze punten af van de opgehaalde berichten:

- **Authors** → vervangen door pseudoniemen `person_1`, `person_2`, ... (en `bot_1` voor bots). De mapping is stabiel binnen één run (dezelfde persoon krijgt dezelfde ID in zowel root als replies), maar verandert tussen runs.
- **`@mentions`** in message-bodies → `[@collega]`.
- **Bekende namen** → `[collega]`. De namenlijst komt uit drie bronnen: de auteurs van deze periode, **iedereen op de Mattermost-server** (die worden live opgehaald en niet opgeslagen), en `~/.config/moza-weekly/extra-namen.txt` voor anderen, met één naam per regel. Van een naam wordt de volledige vorm vervangen, en een losse voornaam van ≥ 4 letters ook. Een losse achternaam alleen als hij met een hoofdletter staat: veel achternamen zijn ook gewone woorden ("meer", "vorm", "ligt"). Naamdelen die vaak als gewoon woord voorkomen, staan in `_GEWONE_WOORDEN` in `anonymize.py` en blijven los altijd staan. Een handmatig opgegeven extra naam kent die uitzonderingen niet, en een losse voornaam daar mag ook korter zijn, zodat "Luc" en "Leo" er ook uit gaan.
- **Bot-flag** blijft bewaard (`is_bot: true/false`).
- **Permalinks, timestamps en scope-flags** blijven onveranderd.
- **Bijlagen**: van de bestandsnaam blijft alleen de extensie over (`bijlage.pdf`).
- **E-mailadressen en telefoonnummers** → `[e-mail]` en `[telefoon]`. Nummers buiten de gangbare Nederlandse schrijfwijzen kunnen blijven staan.
- **Verwijzingen** gaan door dezelfde molen: auteurs van opgehaalde Mattermost-berichten krijgen een pseudoniem uit dezelfde mapping, en URL, titel, description, notitie en opgehaalde tekst worden op dezelfde manier geschrubd.

- **Een achternaam pal naast een geschrubde voornaam** gaat mee. Zonder die regel leverde "Truus Bakker" nog "[collega] Bakker" op: even herleidbaar als daarvoor, maar met de schijn van anonimiteit. Alleen een direct volgend hoofdletterwoord zonder leesteken ertussen, zodat "[collega] van Logius" blijft staan.

**Bewuste beperking**: een naam die in geen van de bronnen voorkomt blijft staan. Gebruik daarom `just moza-weekly-namencheck` om te zien wat er is blijven liggen, en lees de weekly zelf na. Lukt het ophalen van de namenlijst niet, dan slaat het script niets op.

**Ook besloten inhoud komt mee.** Het script haalt op met jouw rechten. Linkt iemand naar een bericht in een besloten kanaal of naar een Docs-document dat jij mag zien, dan staat die tekst geanonimiseerd in de JSON. Gelinkte privégesprekken, ook met een groep, slaat het script over.

Ter illustratie, gemeten over de periode 30 juli t/m 2 september 2026: zonder deze uitbreiding stonden er 62 losse voornamen in de berichten en 10 in de opgehaalde verwijzingen. De teamledenlijst bracht dat naar 42 en 5; met de externe namen erbij naar 0. Een onafhankelijke steekproef op woorden die na een aanloop als "gesproken met" staan, vond daarna nog één gemiste naam.

Wat we bewust **niet** schrubben: organisaties en teams (Logius, Maykin, Lovelace) en persona-namen uit gebruikersonderzoek, want die horen juist in de weekly thuis.

### Controleren wat er is blijven liggen

```bash
just moza-weekly-namencheck tmp/moza-weekly/<datum>.anonymized.json
```

Dit haalt eenmalig een Nederlands NER-model binnen (ruim 500 MB, in de aparte `ner`-groep, dus buiten de gewone pipeline en buiten CI) en rapporteert wie er ná anonimisering nog als persoon wordt herkend. Het **vervangt niets**; jij beslist wat er in het extra-namenbestand hoort.

Twee detectoren, omdat ze verschillende dingen missen:

- **Het NER-model** kijkt naar context, dus het weet dat "Jan" in een zin een naam is. Op onze eigen input wees het echter ook MOZa, Claude en Lovelace aan als personen; als automatische redactor zou het de tekst slopen. Vandaar dat het alleen rapporteert, met een filter op bekend jargon in `GEEN_PERSOON`.
- **Deelnemerslijstjes** in de vorm `Naam (Organisatie)` worden apart herkend. Juist daar faalt het NER-model: het mist een naam in een opsomming als "Pietje (ADR)" volledig, terwijl dat patroon glashelder is.

## Verwijzingen volgen

Berichten verwijzen regelmatig naar context die buiten de opgehaalde kanalen ligt: een gespreksverslag elders in Mattermost, of een externe pagina. `fetch.py` haalt die context erbij en zet hem in een top-level `references:`-blok. Posts verwijzen ernaar met `references: [ref_1, ref_3]`.

**Mattermost-permalinks** (`…/<team>/pl/<post-id>`) leveren het bericht plus de volledige thread op. Ontdubbeling gebeurt op thread-root: vijf links naar dezelfde thread geven één referentie. Een permalink naar een post die al in het rapport staat wordt overgeslagen: die inhoud hebben we al. Kanaallinks worden genegeerd.

**Externe links** worden anoniem opgehaald: geen token, geen cookies, eigen user-agent, 15 seconden timeout, maximaal 5 redirects en 2 MB. Omdat de URL's uit berichten van anderen komen, controleert het script vóór elk verzoek of de hostnaam naar een publiek internetadres wijst; `localhost`, private ranges en link-local adressen (zoals het cloud-metadata-endpoint) worden geweigerd. Redirects volgt het script zelf, zodat elke hop opnieuw langs die controle gaat. Van een publieke pagina bewaren we titel, meta-description en de hoofdtekst (`<main>`/`<article>`, anders `<body>`, met nav/header/footer/script/style eruit), afgekapt op 4.000 tekens. Ontdubbeling gebeurt op de genormaliseerde URL: fragment en trackingparameters (`utm_*`, `telem_*`) eraf.

Verwijzingen worden één niveau diep gevolgd: verwijzingen bínnen een opgehaalde thread of pagina volgen we niet.

**Van `github.com` bewaren we alleen titel en description** (`SAMENVATTING_HOSTS` in `_references.py`). Een PR- of issue-pagina levert duizenden tekens navigatie en diff-gepraat op, terwijl titel en `og:description` samen al zeggen waar het over gaat. In een proefrun over vijf weken was 75 van de 116 verwijzingen een GitHub-link; zonder deze regel bestond de LLM-input voor 80% uit opgehaalde pagina's in plaats van uit de berichten zelf.

De handle in zo'n GitHub-titel (`… by jjansen · Pull Request #240 …`) wordt in `anonymize.py` vervangen door `[collega]`. Die staat namelijk niet in de auteur-set, dus geen enkele naamregel vangt hem, en een weekly hoort geen namen te bevatten.

**Pagina's die hun inhoud met JavaScript laden** (zoals de Docs-applicatie op `docs.rijksapp.nl`) geven anoniem een lege shell terug. Die krijgen `niet_publiek` met die reden erbij, niet `fout`: er is niets stuk, de inhoud komt simpelweg niet zonder browser en meestal ook niet zonder inlog. Verslagen uit Docs komen wel mee als je inlogt; andere pagina's moet je zelf openen.

| `status` | Betekenis | Inhoud opgeslagen? |
|---|---|---|
| `ok` | Opgehaald | ✅ |
| `niet_publiek` | 401/403, loginpad in de URL, of een wachtwoordveld op de pagina | ❌ alleen de URL |
| `geen_toegang` | Je token mag die Mattermost-thread niet lezen | ❌ |
| `niet_gevonden` | Post of thread bestaat niet (meer) | ❌ |
| `pdf_niet_ondersteund` | PDF, tekstextractie is bewust niet gebouwd | ❌ |
| `leeg` | Document zonder inhoud, meestal een overzichtsmap in Docs | ❌ |
| `geblokkeerd` | De URL wijst niet naar een publiek internetadres | ❌ |
| `overgeslagen` | Ander content-type dan HTML of platte tekst, of een privégesprek in Mattermost | ❌ |
| `fout` | Netwerkfout, HTTP-fout of geen leesbare tekst | ❌ |

Alles wat niet `ok` is, logt `fetch.py` als waarschuwing. PDF's krijgen een aparte melding met de volledige lijst URL's, zodat we kunnen heroverwegen of PDF-extractie de moeite waard wordt.

## Hoe threading werkt

Berichten in Mattermost kunnen in threads zitten. Het script hanteert deze regels (zie ook design-spec):

| Situatie | Wat we ophalen | Hoe het in YAML staat |
|---|---|---|
| Root **én** replies binnen periode | Alles | `in_scope: true` voor allemaal |
| Root binnen, sommige replies buiten | Alles | Late reply `in_scope: false`, root gewoon |
| Root **buiten** periode, reply binnen | Root + replies | Root `context_only: true` + `in_scope: false`; reply `in_scope: true` |

In het HTML-rapport wordt een buiten-periode root visueel gedimd met een banner "Buiten periode — context", zodat duidelijk is dat die niet hoort in de MOZa Weekly maar er staat voor context.

## Exit-codes

| Code | Betekenis |
|---|---|
| 0 | Volledig succes |
| 2 | Configuratie-fout (token mist, ongeldige args) |
| 3 | Auth-fout (401/403) |
| 4 | Team niet gevonden |
| 5 | Eén+ kanaal faalde, andere wel succesvol |
| 6 | Netwerk- of server-fout na retries |
| 7 | Output-bestand bestaat al, `--force` ontbreekt |
| 8 | YAML-input parse- of schema-fout (alleen `render.py`) |

## Troubleshooting

**`MATTERMOST_TOKEN ontbreekt`**: het script vond geen token en kon er niet om vragen, omdat het niet in een terminal draait. Sla de token op met `just add weekly-token`, of draai het in een eigen terminal. Staat er een verwijzing (`pass://…` of `op://…`) in `.env`, zet er dan `pass-cli run --env-file .env --` of `op run --env-file=.env --` voor.

**`In .env staat een waarde voor …`**: zie [Niet in `.env`](#niet-in-env).

**`401 Unauthorized`** — token verlopen of ingetrokken. Vernieuw via Mattermost-UI.

**`403 Forbidden op …`** — je account heeft geen leesrechten op dat kanaal. Vraag toegang. De andere kanalen worden wel opgehaald.

**`Team 'mijnoverheid-zakelijk' niet gevonden`** — andere team-slug? Check de URL in Mattermost (`/<team>/channels/...`).

**`Kanaal '...' niet gevonden`** — kanaal hernoemd of niet bestaand. Andere kanalen worden alsnog opgehaald — exit-code is 5.

**Verbose-mode toont paden maar geen content**: `--verbose` logt geen berichten, headers of token.

**HTML toont posts niet, alleen lege tab** — geen posts in periode voor dat kanaal? Check YAML; daar staat `note: "Geen posts binnen periode."` als het kanaal echt leeg was.

## Bestandslayout

```
scripts/moza-weekly/
├── fetch.py              # CLI-script: ophalen, anonimiseren, wegschrijven
├── sleutelhanger.sh      # token bewaren in de macOS-sleutelhanger
├── anonymize.py          # anonimiseren; los te draaien op een bewaarde YAML
├── render.py             # HTML-rapport van een bewaarde YAML
├── namencheck.py         # los hulpmiddel: welke namen bleven staan?
├── _mattermost.py        # API-client (intern)
├── _docs_login.py        # inloggen bij Docs (intern)
├── _references.py        # verwijzingen volgen: permalinks + webpagina's (intern)
├── _model.py             # dataclasses (intern)
├── pyproject.toml        # dependencies (bewaakt door Dependabot)
├── uv.lock               # vastgezette versies
├── templates/
│   ├── report.html.j2    # hoofdtemplate
│   └── _rijkslogo.svg    # inline-include
└── README.md             # dit bestand

tmp/moza-weekly/          # gitignored output
└── <datum>.anonymized.json   # met --bewaar-ruw ook .yaml en .html
```

## Verder

Het design-document staat in `status-rapportage/docs/superpowers/specs/2026-05-27-moza-weekly-mattermost-input-design.md`.

De tests draai je met `just moza-weekly-test`.
