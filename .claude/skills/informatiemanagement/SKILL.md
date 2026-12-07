---
name: informatiemanagement
description: Gebruik bij de vraag waar iets hoort of moet komen te staan (samenwerkruimte, GitHub, Docs op docs.rijksapp.nl of Toon), bijvoorbeeld bij een verslag, besluit, presentatie, notitie, onepager, prototype of onderzoeksdata, bij delen met een partner, of als dezelfde informatie op meer plekken staat.
---

# Wat komt er waar

> [!NOTE]
> Dit is een voorstel van het team en nog niet vastgesteld. Wat we nog niet
> weten, staat onder [Open vragen](#open-vragen). Komt een vraag daarop uit,
> zeg dat dan en kies niet zelf.

We werken met vier plekken: de samenwerkruimte, GitHub, Docs en Toon. Elke
soort informatie heeft één vaste plek: de bron. Op andere plekken zet je een
link naar die bron, geen kopie. Twee kopieën lopen uit elkaar, en dan weet
niemand meer welke klopt.

## Kiezen in drie vragen

1. **Mag iedereen het zien?** GitHub en de site zijn openbaar. Is het niet
   openbaar, dan kan het niet op GitHub of de site, ook niet in een commit,
   issue of PR. Deze vraag gaat voor de andere twee: een besluit met
   beveiligingsdetails hoort bijvoorbeeld niet in een openbare PDR.
2. **Schrijf je nog samen aan een tekst?** Gebruik dan Docs. Dit geldt
   alleen voor tekst. Iets wat op de site komt, maak je in een draft-PR op
   moza-site, ook als het nog niet af is. Andere dingen die niet af zijn,
   volgen vraag 3.
3. **Wat voor ding is het?**
   - een Office-bestand (docx, pptx, xlsx): samenwerkruimte;
   - code, een issue, planning of een besluit over een product: GitHub;
   - een HTML-pagina om te bekijken: Toon;
   - een tekst die je samen schrijft: Docs.

## De vier plekken

| Plek | Wat hoort er | Wie kan erbij |
|------|--------------|---------------|
| [Samenwerkruimte](https://www.samenwerkruimten.nl/teamsites/programma%20mijnoverheid%20voor%20ondernemers/) | Programmadocumenten: plan per fase, governance, roadmaps, architectuurstukken. Stukken en verslagen van stuurgroep en regieteam. Rapportages van gebruikersonderzoek. Smoelenboek en contentkalender. | BZK en het MOZa-team |
| GitHub ([MinBZK](https://github.com/topics/mijnoverheidzakelijk), topic `mijnoverheidzakelijk`) | Code, issues en planning ([projectborden](https://github.com/orgs/MinBZK/projects/40/)). Technische documentatie over één product in de map `docs/` van de repo van dat product. Besluiten over een product als decision record (PDR) in de repo van dat product. Via moza-site: wat af is en openbaar mag, op [mijnoverheidzakelijk.nl](https://mijnoverheidzakelijk.nl). | Iedereen: onze repo's zijn openbaar |
| [Docs](https://docs.rijksapp.nl/) | Samen schrijven aan een tekst die nog niet af is. Informatie bundelen rond een onderwerp dat nog loopt. | Alleen het interne team |
| [Toon](https://toon.rijks.app/) | Communicatie met stakeholders: HTML-pagina's om te bekijken en te delen, zoals presentaties (export van de site), onepagers en klikbare prototypes. Ook de preview van elke PR op moza-site. | Per site in te stellen, passend bij met wie je deelt. MOZa-sites staan in de groep `moza`. Toegang SSO Rijk betekent: iedereen die inlogt met een Rijksaccount, dus niet alleen het team. |

Architectuur die over meer producten gaat of over het hele programma, staat
in de samenwerkruimte. Het technisch ontwerp van één product staat in de repo
van dat product.

Mattermost is voor het gesprek, niet de bron. Wordt er in een kanaal iets
besloten over een product, leg het dan vast als PDR en zet de link in het
kanaal. Waar een afspraak over onze werkwijze komt, is open vraag 2.

### Mappen in de samenwerkruimte

Gebruik de genummerde mappen onder `Gedeelde documenten`:

- `01 - Programmadocumenten`: governance, communicatie, team;
- `02 - Overleggen - Presentaties - Gesprekken`: per overleg een map, zoals
  `01 - Stuurgroepen` en `03 - Regieteam`;
- `03 - Programma inhoudelijke documenten`: onder andere gebruikersonderzoek
  en enterprisearchitectuur.

Er staan ook oudere mappen naast, zoals `Programmadocumentatie`. Zet daar
niets nieuws in. Weet je niet welke map past, vraag het dan.

## Voorbeelden

| Wat | Waar |
|-----|------|
| Verslag (notulen) of presentatie van het regieteam | Samenwerkruimte, `02 - Overleggen - Presentaties - Gesprekken/03 - Regieteam` |
| Presentatie (pptx) voor de stuurgroep | Samenwerkruimte, `02 - Overleggen - Presentaties - Gesprekken/01 - Stuurgroepen` |
| Concept van een notitie dat je met collega's schrijft | Docs. Waar hij heen gaat als hij af is, is open vraag 1. |
| Besluit van het team over hoe het portaal inlogt | GitHub, PDR in de repo van het portaal |
| HTML-onepager die je met stakeholders wilt delen | Toon, met de toegang van de site ingesteld op wie hem moet zien. Waar de bron staat, is open vraag 5. |
| HTML-presentatie voor de site, eerst aan collega's laten zien | Draft-PR op moza-site. De PR krijgt een preview op Toon. |
| MOZa Weekly | moza-site, met de skill `/nieuwe-weekly` |
| Code van een prototype en een demo om te bekijken | Code op GitHub, de demo op Toon |
| Ruwe onderzoeksdata met namen of andere persoonsgegevens | Nooit op GitHub, Toon of de site. De plek is een open vraag: vraag het voordat je iets opslaat. |

## Wat je doet als Claude

- Noem de plek en de reden kort, met de vragen uit "Kiezen in drie vragen"
  die de doorslag gaven.
- Staat iets al op een andere plek, link er dan naar en kopieer het niet.
- Kom je dezelfde informatie op twee plekken tegen, meld dat aan de gebruiker.
  Verplaats of verwijder niets zelf.
- Wil iemand iets delen met een stakeholder buiten het team, gebruik dan
  Toon en stel de toegang van de site in op wie het moet zien. Docs is alleen
  voor het interne team, de samenwerkruimte alleen voor BZK en het MOZa-team.
- Persoonsgegevens en stukken die niet openbaar zijn, komen niet in moza-site
  of een andere openbare repo. Ook niet in een commit message, issue of PR.
- Een link naar de samenwerkruimte of Docs werkt alleen voor wie toegang
  heeft. Een bezoeker van de site kan hem niet openen.
- Publiceren op Toon gaat met de skill `toon:toon-publish`. Voor presentaties
  staat het in `/nieuwe-presentatie`.

## Open vragen

Deze vragen moet het team nog beantwoorden. Komt een vraag op een van deze
punten uit, zeg dat en vraag de gebruiker wat er moet gebeuren.

1. **Docs:** blijft een tekst in Docs staan als hij af is, of gaat hij naar
   de samenwerkruimte?
2. **Besluiten buiten een product:** waar leggen we besluiten over onze
   werkwijze vast? Het systeem voor decision records is nog in opbouw (zie
   `content/handboek/over-moza/governance.md`).
3. **Oude mappen in de samenwerkruimte:** verhuizen we wat er in de oudere
   mappen staat, of laten we het staan?
4. **Onderzoeksdata met persoonsgegevens:** waar staan ze, wie kan erbij en
   hoe lang bewaren we ze?
5. **Bron van een Toon-site:** staat de bron van een onepager of prototype
   altijd in een repo, of mag die ook in de samenwerkruimte?
6. **Preview van een PR op moza-site:** wie kan die zien, alleen met SSO
   Rijk of iedereen met de link?
