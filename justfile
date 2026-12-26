# Image naam en tag op basis van git branch
image := "moza-site:" + `git branch --show-current`

[private]
default:
    @just --list

# Installeer dependencies (eenmalig)
setup:
    npm install

# Stop met een duidelijke melding als de Node-dependencies ontbreken
[private]
node-deps:
    @test -d node_modules || { echo "node_modules ontbreekt: draai eerst 'just setup'." >&2; exit 1; }

# Voer tests uit
test: node-deps
    npm test

# Schrijf alles wat uit het NLDD Designsysteem komt opnieuw weg (na een upgrade van het pakket)
nldd: nldd-tokens nldd-iconen

# Genereer alleen de kleurprimitives
[private]
nldd-tokens: node-deps
    npm run nldd-tokens

# Genereer alleen de iconen, de favicon en het touch-icon
[private]
nldd-iconen: node-deps
    npm run nldd-iconen

# Werk de vendored Fuse.js bij (zoeken); zonder versie de nieuwste
fuse versie="latest": node-deps
    npm run vendor-fuse -- {{versie}}

# Genereer de afbeeldingen die bij een gedeelde link worden getoond, op een
# bestaande build
og-cards: node-deps
    npm run og-cards

# Render Mermaid-diagrammen als SVG
render-mermaid: node-deps
    npm run render-mermaid

# Start development server
up: node-deps
    npm run render-mermaid
    hugo server

# Preview mét de .odt- en .pdf-downloads (statisch, dus zonder live herladen)
up-downloads: node-deps
    npm run render-mermaid
    just wis tmp/preview && hugo --minify --quiet --baseURL / --destination tmp/preview
    npm run render-downloads -- tmp/preview
    npm run og-cards -- tmp/preview
    python3 -m http.server 1313 --directory tmp/preview

# Watch mermaid-bestanden en herrender bij wijzigingen (apart terminal)
watch-mermaid: node-deps
    npm run render-mermaid -- --watch

# Bouw de site
build: node-deps
    npm run render-mermaid
    just wis public && hugo --minify --gc --logLevel warn
    npm run render-downloads
    npm run og-cards

# Genereer alleen de downloadbestanden (.odt en .pdf), vereist een bestaande build
render-downloads: node-deps
    npm run render-downloads

# Controleer of het toegankelijkheidslabel bij de bron is gewijzigd
check-label: node-deps
    npm run check-label

# Controleer of elk beeldbestand ergens gebruikt wordt
beeld: node-deps
    npm run beeld

# Draai alle controles op één build, oplopend in kosten
checks: build-check
    npm test
    npm run beeld
    npm run csp
    npm run urls
    npm run a11y
    htmltest
    just wis tmp/public

# Controleer op broken links
links: build-check
    htmltest
    just wis tmp/public

# Toets toegankelijkheid (WCAG 2.1 AA) op de gebouwde site
a11y: build-check
    npm run a11y
    just wis tmp/public

# Toets op horizontale overloop bij kleine vensters en grote tekst
reflow: build-check
    npm run reflow -- tmp/public
    just wis tmp/public

# Controleer op constructies die de Content-Security-Policy blokkeert
csp: build-check
    npm run csp
    just wis tmp/public

# Controleer op URL's die te lang zijn voor documenten
urls: build-check
    npm run urls
    just wis tmp/public

# Toets de gegenereerde PDF's tegen PDF/UA (vereist: brew install verapdf)
pdfua: build-check
    npm run render-downloads -- tmp/public
    npm run pdfua -- tmp/public
    just wis tmp/public

# Exporteer een presentatie (ook een draft) als één HTML-bestand in
# tmp/export/<slug>/, klaar om te publiceren met: toon publish tmp/export/<slug> ...
presentatie-export slug: node-deps
    @grep -qs "layout: nldd-deck" content/documenten/presentaties/{{quote(slug)}}/index.html || { printf 'Geen nldd-deck-presentatie: "%s". Kies uit:\n' {{quote(slug)}} >&2; grep -l "layout: nldd-deck" content/documenten/presentaties/*/index.* | cut -d/ -f4 >&2; exit 1; }
    npm run render-mermaid
    just wis tmp/presentatie
    hugo -D -F --minify --quiet --baseURL / --destination tmp/presentatie
    node scripts/presentatie-export.js tmp/presentatie {{slug}} tmp/export/{{slug}}/index.html
    just wis tmp/presentatie

# Exporteer een presentatie als OpenDocument-presentatie: elke opbouwstap een
# dia, als beeld, met notities. Zonder uitvoer komt <slug>.odp in de map waar
# je just aanroept; geef anders een map of een bestandsnaam op.
presentatie-odp slug uitvoer="": (presentatie-export slug)
    cd {{quote(invocation_directory())}} && node {{quote(justfile_directory() / "scripts/presentatie-odp.js")}} {{quote(justfile_directory() / "tmp/export" / slug / "index.html")}} {{quote(uitvoer)}}

# Bouw de site naar tmp/public, waarop links, a11y en csp draaien
[private]
build-check: node-deps
    npm run render-mermaid
    just wis tmp/public && HUGO_PARAMS_LINKCONTROLE=true hugo --minify --quiet --baseURL / --destination tmp/public

# Verplaats paden naar de prullenbak; paden die niet bestaan worden overgeslagen
[private]
wis +paden:
    #!/usr/bin/env bash
    set -euo pipefail
    for pad in {{paden}}; do [ ! -e "$pad" ] || trash "$pad"; done

# Voer pre-commit checks uit
pre-commit:
    lefthook run pre-commit

# Verwijder gegenereerde bestanden
clean:
    just wis public static/images/render .cache tmp/public

# Bewaar je Mattermost-token in de macOS-sleutelhanger: just add weekly-token
[positional-arguments]
add WAT:
    #!/usr/bin/env bash
    set -euo pipefail
    . scripts/moza-weekly/sleutelhanger.sh
    sleutelhanger_opslaan "$1"

# Haal Mattermost-input op voor MOZa Weekly en schrijf alleen de geanonimiseerde
# JSON. Met --bewaar-ruw ook de YAML en het HTML-rapport, met namen. Token uit
# een wachtwoordkluis, anders uit de sleutelhanger (macOS), anders vraagt het
# script erom; zie scripts/moza-weekly/README.md.
[positional-arguments]
moza-weekly *FLAGS:
    uv run --locked --project scripts/moza-weekly scripts/moza-weekly/fetch.py "$@"

# Alleen HTML opnieuw renderen (na --bewaar-ruw en een YAML-bewerking)
[positional-arguments]
moza-weekly-render YAML:
    uv run --locked --project scripts/moza-weekly scripts/moza-weekly/render.py "$1"

# Alleen geanonimiseerde JSON regenereren (na --bewaar-ruw en een YAML-bewerking)
[positional-arguments]
moza-weekly-anonymize YAML *FLAGS:
    uv run --locked --project scripts/moza-weekly scripts/moza-weekly/anonymize.py "$@"

# Zoek namen die de anonimisering heeft gemist. Rapporteert alleen; haalt
# eenmalig een NER-model van ruim 500 MB binnen.
[positional-arguments]
moza-weekly-namencheck JSON:
    uv run --locked --project scripts/moza-weekly --group ner \
        scripts/moza-weekly/namencheck.py "$1"

# Draai de unit-tests van de moza-weekly-scripts
moza-weekly-test:
    uv run --project scripts/moza-weekly pytest scripts/moza-weekly/tests/ -q

# Bouw container image
cbuild:
    podman build -t {{image}} -f container/Containerfile .

# Start container op localhost:8080
crun:
    podman run --rm --replace --name moza-site -p 8080:8080 {{image}}

# Stop container
cstop:
    podman stop moza-site
    podman rm moza-site

# Verwijder container image en build cache
cclean:
    podman rm -f moza-site || true
    podman rmi {{image}} || true
    podman system prune -f
