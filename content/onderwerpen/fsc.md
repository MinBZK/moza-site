---
title: "FSC: veilig gegevens delen"
card_title: "FSC"
description: "FSC is een standaard waarmee overheidsorganisaties veilig gegevens met elkaar delen. Lees hoe het werkt en hoe MijnOverheid Zakelijk het nu uitprobeert."
status: "Verkenning"
weight: 11
draft: true
---

> [!NOTE] Concept
> Dit document is gemaakt met ondersteuning van AI. De tekst moet nog worden afgestemd.

## Wat is FSC?

Overheidsorganisaties hebben vaak gegevens van elkaar nodig. Die wil je veilig delen. Je wilt zeker weten met wie je te maken hebt, en wat die ander mag.

Zonder gezamenlijke afspraken zoeken organisaties dit voor elke verbinding opnieuw uit. Dat kost tijd, en elke verbinding werkt net anders.

Federatieve Service Connectiviteit (FSC) lost dat op. FSC is een standaard: een set afspraken over hoe systemen van organisaties veilig verbinding met elkaar maken. Iedereen die meedoet, werkt op dezelfde manier.

Met FSC regel je vier dingen:

- **Een beveiligde verbinding.** De gegevens zijn onderweg versleuteld. Ze gaan rechtstreeks van de ene organisatie naar de andere.
- **Zekerheid over wie de ander is.** Beide organisaties bewijzen dat met een digitaal certificaat.
- **Duidelijkheid over wat de ander mag.** Dat staat in een digitaal contract.
- **Een logboek.** Je legt vast welke organisatie wanneer wat heeft gebruikt. Zo kun je dat later aantonen.

### Wat levert het op?

- **Eén manier van aansluiten.** Ben je eenmaal aangesloten, dan kun je op dezelfde manier ook gegevens delen met andere organisaties.
- **Systemen die op elkaar passen.** Iedereen volgt dezelfde afspraken, ook als hun eigen systemen verschillen.
- **Overzicht en controle.** Je ziet wie toegang heeft tot jouw gegevens. Die toegang kun je ook weer intrekken.

## Zo gebruiken wij FSC nu

We onderzoeken hoe we FSC binnen MijnOverheid Zakelijk kunnen inzetten. Dat doen we in een eigen testomgeving: het [FSC-testnet](https://github.com/MinBZK/moza-fsc-testnet). We beginnen met de [notificatiedienst](/onderwerpen/notificatiedienst/) en het [Federatief Berichtenstelsel](/onderwerpen/berichten/fbs/).

We werken hieraan samen met Logius en RINIS. [Logius](https://www.logius.nl/) beheert de FSC-standaard. [RINIS](https://www.rinis.nl/) beheert het register waarin organisaties elkaar vinden en maakt OpenFSC: de software die we in ons testnet gebruiken.

## Voorbeeld: een e-mail aan een ondernemer

Een overheidsorganisatie heeft een nieuw bericht voor een ondernemer. De organisatie wil de ondernemer dat per e-mail laten weten. De notificatiedienst verstuurt die e-mail.

Daarvoor gaan er twee dingen over de verbinding:

1. **De opdracht.** De overheidsorganisatie vraagt de notificatiedienst om de e-mail te versturen.
2. **De terugkoppeling.** De notificatiedienst laat weten of de e-mail is aangekomen.

FSC zorgt dat beide veilig verlopen. De notificatiedienst weet zeker van wie de opdracht komt en of die organisatie dit mag vragen. Andersom weet de organisatie zeker dat de terugkoppeling van de notificatiedienst komt.

## Zo werkt het

Gegevens delen via FSC gaat in drie stappen:

1. **Aanmelden.** Beide organisaties melden zich aan bij een gezamenlijk register. Daarin kunnen ze elkaar vinden.
2. **Afspraken vastleggen.** In een digitaal contract staat wie welke service mag gebruiken en voor welke periode. Beide organisaties ondertekenen het.
3. **Gegevens delen.** De systemen van de twee organisaties maken verbinding. Bij elk verzoek controleert FSC of het contract dit toestaat. Zo niet, dan houdt FSC het verzoek tegen.

Aanmelden doe je één keer. Wil je met nog een organisatie gegevens delen, dan sluit je alleen een nieuw contract.

## FSC stap voor stap

Achter de drie stappen zitten een paar vaste onderdelen, die elk een eigen taak hebben. De schuingedrukte woorden komen uit de standaard en staan ook in de [begrippenlijst](#begrippen). Alle details staan in onze [volledige uitwerking van FSC](https://toon.rijks.app/moza/fsc/ "besloten").

### De onderdelen van FSC

Een organisatie die meedoet aan FSC heet een [*peer*](#begrip-peer). Peers die dezelfde afspraken volgen, vormen samen een [*groep*](#begrip-groep).

Elke peer werkt met [*FSC-componenten*](#begrip-fsc-componenten). Dat zijn de technische onderdelen die de verbinding regelen:

- **[Manager](#begrip-manager):** beheert de contracten en geeft toegang.
- **[Outway](#begrip-outway):** de uitgang. Hierdoor gaan verzoeken naar buiten.
- **[Inway](#begrip-inway):** de ingang. Hier komen verzoeken binnen.

Een manager heb je altijd nodig. Verstuur je alleen verzoeken, dan is een outway genoeg. Ontvang je ook verzoeken, zoals statusupdates van de notificatiedienst, dan heb je daarnaast een inway nodig.

Een verzoek gaat altijd naar een [*service*](#begrip-service): een API van de peer die het verzoek ontvangt. Een API is een vaste manier waarop systemen gegevens met elkaar uitwisselen. Waar het verzoek over gaat, maakt voor FSC niet uit.

De peer die de service gebruikt, heet de *afnemer*. De peer die de service aanbiedt, heet de *aanbieder*.

{{< diagram-fsc caption="Twee peers in dezelfde groep. Beide hebben een manager, een outway en een inway. In de directory vinden ze elkaar." >}}

### Aanmelden en contract sluiten

**Stap 1: Aanmelden.** Beide managers melden zich aan bij de [*directory*](#begrip-directory). De directory controleert hun certificaat. De aanbieder zet zijn services in de directory, zodat de afnemer ze kan vinden.

{{< diagram-fsc-stap "1" >}}

**Stap 2: Contract sluiten.** De afnemer kiest een of meer services en ondertekent als eerste het [*contract*](#begrip-contract). De aanbieder controleert het contract en beslist of de afnemer toegang krijgt. Het contract is geldig als beide peers hebben ondertekend.

{{< diagram-fsc plaat="contract" caption="De afnemer kiest twee van de drie services van de aanbieder. Die staan samen in één contract." >}}

Een contract geldt voor een afgesproken periode. Beide peers kunnen het ook eerder intrekken. Dan stopt de toegang.

Wil de afnemer later ook service 3 gebruiken? Dan sluiten beide peers daarvoor een nieuw contract. Opnieuw aanmelden is niet nodig.

### Verzoeken versturen

**Stap 3: Token aanvragen.** De outway van de afnemer vraagt een [*token*](#begrip-token) aan bij de manager van de aanbieder. Een token is een tijdelijk toegangsbewijs.

**Stap 4: Token krijgen.** De manager controleert het contract en het certificaat van de afnemer. Klopt alles? Dan krijgt de outway een token. Zolang het token geldig is, kan de outway er meer verzoeken mee versturen.

{{< diagram-fsc-stap "3-4" >}}

**Stap 5: Verzoek versturen.** De afnemer werkt met een eigen systeem: de procesapplicatie. Die geeft het verzoek door aan de outway. De outway verstuurt het verzoek met het token naar de inway van de aanbieder.

**Stap 6: Verzoek binnenlaten.** De inway controleert of het token geldig is voor deze afnemer en deze service. Klopt het? Dan gaat het verzoek door naar de service. Zo niet, dan houdt de inway het tegen. Beide peers leggen elk verzoek vast in hun [*transaction log*](#begrip-transaction-log).

{{< diagram-fsc-stap "5-6" >}}

In het voorbeeld van de e-mail gaat de opdracht op deze manier naar de notificatiedienst. De terugkoppeling gaat andersom: van de outway van de notificatiedienst naar de inway van de overheidsorganisatie.

## Begrippen

In deze tabel staan de begrippen van FSC die je op deze pagina tegenkomt, op alfabetische volgorde.

| Begrip | Uitleg |
|---|---|
| <strong id="begrip-contract">Contract</strong> | Digitale overeenkomst tussen peers. Hierin staat welke services de afnemer mag gebruiken en hoelang het contract geldig is. Alle betrokken peers moeten het ondertekenen. |
| <strong id="begrip-directory">Directory</strong> | Register met alle peers in een groep en de services die ze publiceren. RINIS beheert de [directory van de groep Digikoppeling](https://fsc-standaard.nl/directory). |
| <strong id="begrip-fsc-componenten">FSC-componenten</strong> | De manager, de outway en de inway. Lees meer over [hoe de componenten werken](https://fsc-standaard.nl/hoe-werkt-fsc). |
| <strong id="begrip-groep">Groep</strong> | Peers die dezelfde afspraken volgen en dezelfde certificaten vertrouwen. Bijvoorbeeld de [groep Digikoppeling](https://fsc-standaard.nl/groepen). Digikoppeling is de standaard waarmee overheidsorganisaties onderling gegevens uitwisselen. |
| <strong id="begrip-inway">Inway</strong> | FSC-component dat verzoeken ontvangt, het token controleert en goedgekeurde verzoeken doorgeeft aan de service. |
| <strong id="begrip-manager">Manager</strong> | FSC-component dat contracten beheert en tokens afgeeft. |
| <strong id="begrip-outway">Outway</strong> | FSC-component dat tokens aanvraagt en verzoeken verstuurt naar de inway van een andere peer. |
| <strong id="begrip-peer">Peer</strong> | Organisatie die deelneemt aan een groep. Gebruikt een peer een service van een ander, dan is die afnemer. Biedt een peer zelf een service aan, dan is die aanbieder. |
| <strong id="begrip-service">Service</strong> | API die een peer aanbiedt aan andere peers. |
| <strong id="begrip-token">Token</strong> | Digitaal toegangsbewijs dat een beperkte tijd geldig is. De manager van de aanbieder geeft het af als er een geldig contract is. |
| <strong id="begrip-transaction-log">Transaction log</strong> | Logboek waarin een peer vastlegt welke verzoeken via FSC zijn verstuurd en ontvangen. |

## Verder lezen

- **De standaard:** het [overzicht van alle onderdelen](https://fsc-standaard.nl/standaard) en de [technische beschrijving (FSC Core)](https://gitdocumentatie.logius.nl/publicatie/fsc/core/2.0.0/).
- **OpenFSC:** [kant-en-klare FSC-componenten](https://gitlab.com/rinis-oss/fsc/open-fsc) van RINIS. Ze zijn open source en werken volgens de standaard.
- **Zelf aansluiten:** op fsc-standaard.nl lees je [hoe je FSC inricht](https://fsc-standaard.nl/adoptie) en [hoe je je aanmeldt](https://fsc-standaard.nl/directory).
- **FSC voor Burgers:** de naam lijkt op FSC, maar dit is een [andere standaard](https://docs.fsc4b.nl/specs/protocol/). FSC gaat over gegevens delen tussen organisaties. FSC voor Burgers gaat over burgers die diensten van organisaties gebruiken, bijvoorbeeld via een app. Deze standaard is nog in ontwikkeling.

## Meedoen

Heb je een vraag over FSC bij MijnOverheid Zakelijk? Of wil je meedenken? [Neem contact met ons op!](/contact/)
