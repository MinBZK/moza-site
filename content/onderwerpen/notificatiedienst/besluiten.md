---
title: "Besluiten uit de werksessies"
description: "De besluiten over de notificatiedienst die we samen met dienstverleners nemen in de maandelijkse werksessies."
status: "In ontwikkeling"
weight: 1
---

We ontwikkelen de notificatiedienst samen met dienstverleners. Elke maand houden we daarvoor een werksessie. Daarin nemen we samen besluiten over hoe de dienst werkt. Op deze pagina staan de besluiten die we tot nu toe hebben genomen.

De besluiten zijn voor deze pagina herschreven. De tekst is daardoor niet letterlijk die uit de werksessie, de betekenis is wel hetzelfde. Achter de datum staat tussen haakjes het nummer uit de werksessie, zodat je een besluit kunt terugvinden.

De besluiten zijn doorlopend genummerd en houden hun nummer. Vult een latere werksessie een besluit aan, dan staat die aanvulling bij het oorspronkelijke besluit.

Wil je meedenken in de werksessies? [Praat met ons mee!](/contact/)

## Besluiten

| Nr | Onderwerp | Besluit | Besloten op |
| --- | --- | --- | --- |
| <span id="besluit-1">1</span> | Adres ongeldig maken als een notificatie niet aankomt | Komt een notificatie niet aan, dan wordt het adres direct als ongeldig gemarkeerd. Er gaan dan geen notificaties meer naar dat adres, en je kunt de juiste acties starten. Het markeren gebeurt op de plek waar het adres is vastgelegd, bijvoorbeeld in de (lokale) profielservice. | <time datetime="2026-09-02">2 september 2026</time> (B20260902_01) |
| <span id="besluit-2">2</span> | Status informatie notificatie opslag | Geen expliciete opslag van aanvullende persoonsinformatie. Vastgelegd worden: het notificatie-ID en de status, zolang relevant. Het uitgangspunt voor nu is dat de informatie weg kan als het proces is afgerond. *Aangevuld op 28 oktober 2026: in een eerste versie hoeft de notificatiedienst de status niet te bewaren zodra zeker is dat de notificatie goed is aangekomen.* | <time datetime="2026-09-02">2 september 2026</time> (B20260902_02), aangevuld <time datetime="2026-10-28">28 oktober 2026</time> |
| <span id="besluit-3">3</span> | Verwerking | Is er 7 dagen na verzending van de e-mail geen negatieve DSN ontvangen, dan is er een juridische basis om aan te nemen dat de verzending is gelukt. | <time datetime="2026-09-02">2 september 2026</time> (B20260902_03) |
| <span id="besluit-4">4</span> | Bounce | Bij een bounce altijd contactherstel starten. Alleen bij een 4xx-foutcode opnieuw proberen, niet bij een 5xx-foutcode.[^awb-2-11] | <time datetime="2026-09-02">2 september 2026</time> (B20260902_04) |
| <span id="besluit-5">5</span> | Bulkverwerking | We moeten een piek van 2,2 miljoen berichten per piekmaand aankunnen. | <time datetime="2026-09-02">2 september 2026</time> (B20260902_05) |
| <span id="besluit-6">6</span> | Referentie-ID | Er wordt altijd een referentie-ID meegegeven door de aanroeper. De aanname is dat de referentie-ID per notificatie uniek is. *Aangevuld op 28 oktober 2026: eventueel kan dit via templates worden afgedwongen met een verplicht veld.* | <time datetime="2026-09-02">2 september 2026</time> (B20260902_06), aangevuld <time datetime="2026-10-28">28 oktober 2026</time> |
| <span id="besluit-7">7</span> | Time-out | Een time-out wordt anders behandeld dan een reguliere verzending: we nemen aan dat het bericht niet is verstuurd, en behandelen het ook zo. | <time datetime="2026-09-02">2 september 2026</time> (B20260902_07) |
| <span id="besluit-8">8</span> | Templates: historie en template-register | Er moet historie/versiebeheer zijn op de templates, zodat reconstructie mogelijk is. Dit moet een nog vast te stellen periode beschikbaar zijn (naar verwachting 7 jaar). *Aangevuld op 28 oktober 2026: templates worden vastgelegd in een template-register; de aanroepende partij geeft een template-ID mee. Zo is altijd te reconstrueren hoe een template er op welk moment uitzag, en dus wat er is verstuurd.* | <time datetime="2026-09-30">30 september 2026</time> (B20260930_01), aangevuld <time datetime="2026-10-28">28 oktober 2026</time> |
| <span id="besluit-9">9</span> | Beschikbaarheid (RTO) en verwerkingstijd | Voor nu gaan we uit van een maximale verwerkingstijd van 24 uur, vanaf het verzoek van de dienstverlener. Een storing telt mee in die tijd. De dienst moet na een storing dus ruim binnen 24 uur weer werken (RTO). Hoe snel precies, werken we nog uit, ten opzichte van de totale wettelijke termijn van 48 uur ([artikel 2:10, lid 1, Awb](https://wetten.overheid.nl/BWBR0005537/2026-08-15#Hoofdstuk2_Afdeling2.3_Paragraaf2.3.2_Artikel2:10)). *Deze uitwerking bevestigen we nog in de werksessie van 13 januari 2027.* | <time datetime="2026-10-28">28 oktober 2026</time> (B20261028_01) |
| <span id="besluit-10">10</span> | Bewijslast/bewaartermijnen | De dienstverlener legt de opdracht vast op basis van de terugmeldingen. Voor een eerste versie slaan organisaties dit zelf op. Voor nu worden alleen templates bewaard, voor een nog vast te stellen periode. | <time datetime="2026-10-28">28 oktober 2026</time> (B20261028_03) |

De nummers B20261028_02, B20261028_04 en B20261028_05 zijn samengevoegd met de besluiten 2, 6 en 8.

## Afkortingen

* **4xx en 5xx:** foutcodes van een mailserver. Een code die begint met een 4 is een tijdelijke fout, een code die begint met een 5 een blijvende fout.
* **Awb:** Algemene wet bestuursrecht.
* **DSN:** Delivery Status Notification. Een automatisch bericht van een mailserver over de aflevering van een e-mail. Een negatieve DSN meldt dat de e-mail niet is afgeleverd.
* **RTO:** Recovery Time Objective. De tijd waarbinnen de dienst na een storing weer moet werken.

[^awb-2-11]: Dit past bij [artikel 2:11, lid 2, Awb](https://wetten.overheid.nl/BWBR0005537/2026-08-15#Hoofdstuk2_Afdeling2.3_Paragraaf2.3.2_Artikel2:11). Lukt het niet om een kennisgeving (melding) te bezorgen, dan heeft de overheid twee mogelijkheden. Ze verstuurt de kennisgeving opnieuw, of ze spant zich in om de ontvanger op een andere manier te informeren. Bij een 5xx-foutcode heeft een nieuwe poging geen zin. Daarom starten we contactherstel.
