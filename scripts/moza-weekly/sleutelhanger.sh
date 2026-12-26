#!/usr/bin/env bash
# Mattermost-token in een eigen macOS-sleutelhanger met een eigen wachtwoord.
# Niet in de login-sleutelhanger: die staat open zolang je bent ingelogd, en
# `security` leest er zonder vraag uit, ook bij items met een lege -T.

SLEUTELHANGER=${MOZA_WEEKLY_SLEUTELHANGER:-$HOME/Library/Keychains/moza-weekly.keychain-db}
SLEUTELHANGER_ITEM=moza-weekly-mattermost

_sleutelhanger_fout() {
    echo "$1" >&2
    exit 2
}

_sleutelhanger_controle() {
    [ "$(uname)" = Darwin ] ||
        _sleutelhanger_fout "De sleutelhanger werkt alleen op macOS. Zie scripts/moza-weekly/README.md voor de andere opties."
}

_sleutelhanger_slot() {
    security lock-keychain "$SLEUTELHANGER" 2>/dev/null || true
}

_sleutelhanger_open() {
    echo "Typ het wachtwoord van je MOZa Weekly-sleutelhanger." >&2
    security unlock-keychain "$SLEUTELHANGER" ||
        _sleutelhanger_fout "De sleutelhanger is niet geopend."
}

_sleutelhanger_lees() {
    security find-generic-password -s "$1" -w "$SLEUTELHANGER" 2>/dev/null
}

# $1: weekly-token
sleutelhanger_opslaan() {
    local waarde
    [ "$1" = weekly-token ] ||
        _sleutelhanger_fout "Onbekend: '$1'. Bedoel je: just add weekly-token"
    _sleutelhanger_controle
    [ -t 0 ] ||
        _sleutelhanger_fout "Draai dit in een eigen terminal: je moet een waarde kunnen plakken."
    echo "De waarde komt in de macOS-sleutelhanger, in een eigen bestand:"
    echo "  $SLEUTELHANGER"
    read -rsp "Plak je Mattermost-token (je ziet niets verschijnen): " waarde
    echo
    [[ $waarde =~ ^[A-Za-z0-9]+$ ]] ||
        _sleutelhanger_fout "Dit lijkt geen Mattermost-token. Er is niets opgeslagen."
    trap _sleutelhanger_slot EXIT
    if [ -e "$SLEUTELHANGER" ]; then
        _sleutelhanger_open
    else
        echo "Die bestaat nog niet. Kies er een wachtwoord voor, anders dan dat van je Mac."
        security create-keychain "$SLEUTELHANGER" ||
            _sleutelhanger_fout "De sleutelhanger is niet gemaakt."
        security set-keychain-settings -l -u -t 60 "$SLEUTELHANGER"
    fi
    # Via stdin, zodat de waarde niet in de procesargumenten staat.
    printf 'add-generic-password -a "%s" -s %s -U -w "%s" "%s"\n' \
        "$USER" "$SLEUTELHANGER_ITEM" "$waarde" "$SLEUTELHANGER" | security -i >/dev/null
    [ "$(_sleutelhanger_lees "$SLEUTELHANGER_ITEM")" = "$waarde" ] ||
        _sleutelhanger_fout "Opslaan in de sleutelhanger is niet gelukt."
    echo "Opgeslagen in de macOS-sleutelhanger. Haal de input op met: just moza-weekly"
}
