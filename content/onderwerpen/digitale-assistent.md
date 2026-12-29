---
title: "Digitale Assistent"
card_title: "Digitale Assistent"
description: "Slim regelen voor ondernemers: van oriëntatie tot aanvraag, met regels die een computer kan uitvoeren. Lees wat we uitproberen en wat we leerden."
weight: 6
---

Met de Digitale Assistent verkennen we hoe ondernemers makkelijker zaken regelen met de overheid. Welke regels en regelingen gelden er? Wat levert het op? En hoe vraag je het aan? We willen die stappen samenbrengen, van de eerste oriëntatie tot de aanvraag. We noemen dat ook wel **slim regelen**.

We begonnen begin 2026 met een assistent in een chatvenster. Sinds september 2026 werken we aan een volgende versie, zonder chatvenster. De basis is [RegelRecht](https://regelrecht.rijks.app/): wetten als regels die een computer kan uitvoeren.

> [!INFO]
> Dit is een verkenning. Het prototype werkt met voorbeeldgegevens en is niet aangesloten op de systemen van dienstverleners. Volgens onze [roadmap](/over-moza/roadmap/) verkennen we tot en met maart 2027. Het vervolg hangt af van de uitkomst.

## Welk probleem lost dit op?

Een ondernemer zoekt nu zelf uit welke regel of regeling geldt. Welke organisatie gaat erover? Welke gegevens zijn nodig? En welk formulier hoort erbij? De antwoorden staan verspreid over verschillende websites. Dat kost tijd en zorgt voor regeldruk.

Dit willen we bereiken:

- **Voor ondernemers:** één route van oriëntatie tot aanvraag, met uitleg die past bij de eigen situatie.
- **Voor dienstverleners:** informatie en uitvoering die op dezelfde regels steunen. Wat een ondernemer vooraf ziet, sluit dan aan op hoe de aanvraag wordt beoordeeld.
- **Voor de digitale overheid:** een open source opzet die op meer plekken te gebruiken is. Bijvoorbeeld in een portaal of in een bestaande regelhulp.

## Wat proberen we nu uit?

In het prototype wil een werkgever iemand aannemen met een afstand tot de arbeidsmarkt. Daar zijn verschillende regelingen voor, zoals loonkostensubsidie en loondispensatie. Ze hebben elk hun eigen voorwaarden en lopen via verschillende organisaties.

```mermaid
---
title: Van oriëntatie tot aanvraag
---
graph LR
  accTitle: Van oriëntatie tot aanvraag
  accDescr: De route van een werkgever in het prototype, in vier stappen. De werkgever beantwoordt eerst een paar vragen. RegelRecht rekent uit welke regelingen kunnen gelden en wat ze opleveren. Daarna kiest de werkgever de kandidaat. Tot slot controleert en verstuurt de werkgever de aanvraag.
  V@{ icon: "nldd:magnifier", label: "Vragen beantwoorden" }
  R@{ icon: "nldd:pipeline-machine-gear", label: "Regelingen en bedragen zien" }
  K@{ icon: "nldd:person", label: "Kandidaat kiezen" }
  A@{ icon: "nldd:paper-plane", label: "Controleren en versturen" }

  V --> R --> K --> A

  classDef inzicht fill:var(--color-bg-light),stroke:var(--color-rijks-oranje),color:var(--color-text);
  class R inzicht
```

1. **Vragen beantwoorden:** de werkgever beantwoordt een paar vragen, bijvoorbeeld over het aantal uren en het loon.
2. **Regelingen en bedragen zien:** het prototype laat zien welke regelingen kunnen gelden en geeft een voorbeeldberekening.
3. **Kandidaat kiezen:** de werkgever kiest voor wie de aanvraag is. De kandidaat geeft eerst toestemming om gegevens te gebruiken.
4. **Controleren en versturen:** de werkgever controleert de gegevens per regeling en verstuurt de aanvraag. Bij de uitkomst staat waarom die zo is, met het wetsartikel erbij.

Je kunt het prototype zelf bekijken in de [proeftuin](https://proef.mijnoverheidzakelijk.nl/). Zoek daar op "iemand aannemen".

## Wat leerden we van ondernemers?

We legden twee versies voor aan ondernemers, in twee [gebruikersonderzoeken](/onderwerpen/gebruikersonderzoeken/).

### Augustus 2026: de assistent in een chatvenster

Zes ondernemers probeerden de assistent uit met de energiebesparingsplicht als voorbeeld.

- Vijf van de zes waren enthousiast en vonden de assistent betrouwbaar. Dat laatste hadden we niet verwacht.
- Ze willen vooraf weten welke gegevens ze nodig hebben, of daar hulp bij krijgen.

### November 2026: het prototype voor werkgevers

Zes kleine ondernemers probeerden het prototype uit, van oriëntatie tot aanvraag.

- MijnOverheid Zakelijk vinden ze een logische plek, maar niet de enige. Hun zoektocht begint vaak via Google of AI.
- Ze willen eerst een overzicht van de regelingen.
- De gevraagde gegevens hebben ze vaak nog niet bij de hand. De kandidaat willen ze erbij betrekken.
- Na de aanvraag missen ze termijnen en bevestigingen.
- De meesten zouden de dienst gebruiken als die morgen beschikbaar was.

Het rapport over november verwachten we in januari 2027 te delen.

## Waarom gebruiken we RegelRecht?

[RegelRecht](https://regelrecht.rijks.app/) zet wetten om in regels die een computer kan uitvoeren. Een rekenprogramma past die regels toe op de gegevens van de ondernemer. Dat levert vier dingen op:

- **Een herhaalbare uitkomst:** dezelfde gegevens en dezelfde regels leiden altijd tot dezelfde uitkomst.
- **Eén plek voor wijzigingen:** verandert de wet, dan passen we de regel op één plek aan. Wie RegelRecht gebruikt, kan daarna de nieuwe versie overnemen.
- **Een uitlegbaar antwoord:** bij elke uitkomst is te zien op welk wetsartikel die steunt.
- **Hergebruik:** RegelRecht bestaat al en heeft een eigen team. We werken samen en bouwen geen eigen rekenprogramma.

In het prototype gebeurt de berekening in de browser. De antwoorden van de werkgever hoeven daarvoor niet naar een server. Dat is belangrijk, want ze gaan vaak ook over een kandidaat.

Een berekening is alleen goed als de regels erachter kloppen. Bij het omzetten van een wet moeten we soms keuzes maken, omdat de wet ruimte laat. Daarom lopen we de regels na met juristen, beleidsmakers en dienstverleners.

## Hoe willen we de formulieren maken?

Een formulier staat nu vaak los van de regels waar het op steunt. Verandert de wet, dan moet iemand ook het formulier aanpassen. We willen een formulier daarom afleiden uit de wet zelf. In RegelRecht leggen we vast welke gegevens nodig zijn voor een besluit en welke organisatie dat besluit neemt. Dat is de basis voor het formulier:

- **Alleen vragen wat nodig is:** elke vraag hoort bij een gegeven dat de wet of het beleid vraagt.
- **Invullen wat al bekend is:** gegevens die de overheid al heeft, staan klaar, met de bron erbij. De ondernemer controleert ze en vult aan wat ontbreekt.
- **Laten zien waarom we iets vragen:** bij een vraag is te vinden op welk wetsartikel die steunt.

Niet alles volgt uit de wet. Een begrijpelijke vraag, een logische volgorde en een goede toelichting blijven mensenwerk. Die leggen we apart vast, met een verwijzing naar het wetsartikel. Zo blijft duidelijk wat uit de wet komt en wat we zelf hebben bedacht.

Zover zijn we nog niet. De formulieren in ons prototype hebben we zelf ontworpen. RegelRecht heeft wel een [proef met invulhulpen](https://github.com/MinBZK/regelrecht/pull/2213), waarin de velden uit de regels komen. We onderzoeken hoe we daarop kunnen aansluiten.

## Waarom zetten we generatieve AI in?

In de eerste versie voerde een taalmodel het gesprek. Het begreep een vraag in gewone taal en zocht daar de juiste bronnen bij. Dat helpt een ondernemer die de naam van een regeling niet kent.

Er zijn ook nadelen. Een taalmodel antwoordt elke keer net iets anders, en klinkt ook overtuigend als het antwoord niet klopt. Het koos in de eerste versie bovendien welke wet erbij hoorde. Bij een verkeerde keuze klopt de berekening, maar beantwoordt die de verkeerde vraag.

In het nieuwe prototype is de rol van AI daarom kleiner. RegelRecht rekent en laat zien waarom de uitkomst zo is. Een taalmodel kan die uitleg in gewone taal zetten, als de ondernemer daarom vraagt. Daarna controleren we automatisch of de bedragen, de percentages en het wetsartikel uit de berekening komen.

```mermaid
---
title: Rolverdeling tussen RegelRecht en taalmodel
---
graph LR
  accTitle: Rolverdeling tussen RegelRecht en taalmodel
  accDescr: De ondernemer geeft antwoorden. RegelRecht rekent de regels uit. De ondernemer krijgt een uitkomst met het wetsartikel erbij. Alleen als de ondernemer daarom vraagt, zet een taalmodel de uitleg in gewone taal.
  O@{ icon: "nldd:person", label: "Antwoorden van de ondernemer" }
  R@{ icon: "nldd:pipeline-machine-gear", label: "RegelRecht rekent" }
  U@{ icon: "nldd:file-text-badge-check-mark", label: "Uitkomst met wetsartikel" }
  T@{ icon: "nldd:sparkles", label: "Taalmodel legt uit" }

  O --> R --> U
  U -->|op verzoek| T

  classDef inzicht fill:var(--color-bg-light),stroke:var(--color-rijks-oranje),color:var(--color-text);
  class U inzicht
```

### We willen niet nog een chatvenster erbij

Een los chatvenster is weer een extra kanaal, terwijl er juist stappen moeten verdwijnen. Als elke organisatie er een maakt, moet een ondernemer alsnog uitzoeken waar die moet zijn. We zoeken daarom naar hulp die in de dienstverlening zelf zit. Of een gesprek later terugkomt, en in welke vorm, weten we nog niet.

## Hoe gaan we nu verder?

- **Regels nalopen:** met RVO en het ministerie van Sociale Zaken en Werkgelegenheid (SZW) bespraken we 20 open normen. Dat zijn plekken waar de wet ruimte laat voor uitleg. Dit werk gaat door.
- **Leren van de praktijk:** UWV en een gemeente lieten ons zien hoe zij werkgevers begeleiden en aanvragen behandelen. Die kennis gebruiken we om de koers te bepalen.
- **Regelhulpen op RegelRecht:** met RVO willen we begin 2027 de regelhulp [Financieel CV](https://regelhulpenvoorbedrijven.nl/financieelcv/) vergelijken met een versie die met RegelRecht rekent.
- **Een kleinere casus:** iemand aannemen is ingewikkeld en vraagt veel maatwerk. We zoeken daarom ook een kleiner stuk dienstverlening dat sneller iets oplevert. Met KVK keken we naar het inschrijven van een nieuwe vestiging en een check op jaarstukken.
- **Besluiten door de tijd heen:** we onderzoeken of [chronolexografie](https://chronolexografie.nl/) helpt. Deze methode legt vast hoe een rechtstoestand in de tijd verandert.

## Waar we begonnen

Van januari tot en met april 2026 maakten we een eerste proefversie: een assistent waaraan een ondernemer in gewone taal een vraag stelt. De casus was de informatieplicht energiebesparing. De assistent haalde bedrijfsgegevens op uit de testomgeving van KVK en toetste met RegelRecht of de plicht gold. Daarna kon de ondernemer de rapportage indienen bij een nagebootste RVO.

```mermaid
---
title: Bronnen van de eerste versie
---
graph LR
  accTitle: Bronnen van de eerste versie
  accDescr: In de eerste versie stelde de ondernemer een vraag aan de Digitale Assistent. Die gebruikte drie bronnen. KVK leverde bedrijfsgegevens. RegelRecht toetste de regel. Bij een nagebootste RVO kon de ondernemer de rapportage indienen.
  O@{ icon: "nldd:person", label: "Ondernemer" }
  D@{ icon: "nldd:sparkles", label: "Digitale Assistent" }
  K@{ icon: "nldd:apartment-building", label: "KVK" }
  R@{ icon: "nldd:pipeline-machine-gear", label: "RegelRecht" }
  V@{ icon: "nldd:paper-plane", label: "RVO" }

  O <--> D
  D -->|ophalen| K
  D -->|toetsen| R
  D -->|indienen| V
```

De assistent sprak met de bronnen via het [Model Context Protocol (MCP)](https://modelcontextprotocol.io/). Dat is een standaard om AI-systemen te koppelen aan gegevens en programma's. Elke bron bleef zo bij de eigenaar, en het taalmodel was te vervangen.

De proefversie liet zien dat de techniek werkt. Ze maakte ook duidelijk dat we eerst zeker moeten weten dat de regels kloppen en dat de vorm past bij ondernemers.

## Doe mee en help ons met openstaande vraagstukken

We werken samen aan beleid, ontwerp, juridische kaders en techniek. Deze vragen staan nog open:

- Hoe zorgen we dat dienstverleners dezelfde regels ook gebruiken als ze een aanvraag beoordelen?
- Welke vorm past bij de ondernemer: hulp in het portaal, een regelhulp, een gesprek, of een aansluiting op de eigen software?
- Wie is verantwoordelijk als een uitkomst niet klopt, en hoe leggen we dat vast?
- Welke gegevens mag je al gebruiken als een ondernemer zich alleen nog oriënteert?
- Welke eisen stellen we aan een taalmodel, bijvoorbeeld voor privacy, afhankelijkheid van leveranciers en energieverbruik?

Werk je bij een overheidsorganisatie en wil je meedenken of meedoen? Neem [contact](/contact/) met ons op.

## Meer info

- [RegelRecht](https://regelrecht.rijks.app/)
- [Broncode van de Digitale Assistent](https://github.com/MinBZK/moza-poc-digitale-assistent)
- [Ontwerpbeslissingen van de Digitale Assistent](https://github.com/MinBZK/moza-poc-digitale-assistent/tree/main/docs/decisions)
- [Broncode van het prototype](https://github.com/MinBZK/moza-portaal)
