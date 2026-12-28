---
title: "Proeftuin"
description: "Probeer het prototype van MijnOverheid Zakelijk zelf uit en vind de documentatie en broncode. Met dit prototype doen we ook gebruikersonderzoek."
weight: 5
aliases:
  - /onderwerpen/portaal/
---

In de proeftuin kun je MijnOverheid Zakelijk uitproberen met testgegevens. Zo zie je waar we aan werken.

## Probeer het zelf

Voor een [gebruikersonderzoek](/onderwerpen/gebruikersonderzoeken/) zetten we een versie klaar die we aan ondernemers voorleggen. De belangrijkste onderdelen die je in de proeftuin vindt:

- **Berichtenbox:** een overzicht van berichten van de overheid, op één plek. Lees meer over [berichten](/onderwerpen/berichten/).
- **Profielservice:** één plek om je contactvoorkeuren te beheren. Lees meer over de [profielservice](/onderwerpen/profielservice/).
- **Notificatiedienst:** een seintje zodra er informatie van de overheid voor je klaarstaat. Lees meer over de [notificatiedienst](/onderwerpen/notificatiedienst/).
- **Digitale assistent:** een slimme assistent die vragen beantwoordt op basis van registers en regelgeving. Lees meer over de [digitale assistent](/onderwerpen/digitale-assistent/).

## Zo probeer je het portaal

Je kunt op twee plekken beginnen:

- **[Huidige proefversie van het portaal](https://proef.mijnoverheidzakelijk.nl/) (`/`).** Open de startpagina en probeer het inloggen uit. Daarna kun je bijvoorbeeld berichten openen, bedrijfsgegevens bekijken of lopende zaken volgen.
- **[Eerste, kleine versie van het portaal](https://proef.mijnoverheidzakelijk.nl/v1) (`/v1`).** In deze versie (de MVP) kies je na het inloggen een testbedrijf. Je ziet alleen een overzicht van de bedrijfsgegevens, zoals de handelsnaam en het KVK-nummer. Je kunt de gegevens hier niet wijzigen.

## Techniek

We bouwen het portaal met Next.js, React en TypeScript. De [broncode van het portaal staat op GitHub](https://github.com/MinBZK/moza-portaal).

- [Technische documentatie van MijnOverheid Zakelijk](https://docs.mijnoverheidzakelijk.nl) over de opbouw van het systeem en hoe de diensten met elkaar gegevens uitwisselen.
- [Alle openbare broncodeprojecten van MijnOverheid Zakelijk op GitHub](https://github.com/topics/mijnoverheidzakelijk).

### Afgeschermde routes verwijderd

Voor eerdere technische proeven had het portaal aparte, afgeschermde pagina’s (*private paths*). Voor die pagina’s gebruikten we Keycloak als apart inlogsysteem. We hebben die pagina’s en de koppeling met Keycloak verwijderd. We hebben ze nu niet meer nodig voor de proeftuin.

Bekijk de [wijziging waarmee we de afgeschermde routes hebben verwijderd (pull request 330)](https://github.com/MinBZK/moza-portaal/pull/330).
