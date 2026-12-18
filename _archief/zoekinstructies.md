# Zoekinstructies Huurhuis West-Brabant (gearchiveerd 18-12-2026)

Huurhuis gevonden; de zoektocht is gestopt op 18-12-2026.
Dit is de stand van de geplande taak "Huurhuis West-Brabant — scan elk uur"
(id `trig_01PuHw1HqpLL4QyPsDbJ7Ayx`, elk uur van 07:43 tot 23:43, met Gmail).
De taak staat UIT (18-12-2026), niet verwijderd: weer aanzetten kan op claude.ai/code → Routines.

## Doel en zoekgebied
- Huurwoning (huis of appartement) vanaf januari 2027, voor een moeder met 2 kinderen.
- Alleen de plaatsen zelf: Roosendaal, Etten-Leur, Breda, Oudenbosch, Zevenbergen.
  Geen omliggende dorpen (Hoeven, Bosschenhoofd, Bavel, Prinsenbeek, Teteringen, Rucphen, Rijsbergen, Oud Gastel, Klundert, Oosterhout, Bergen op Zoom, Tilburg, Hank, Dordrecht).

## Eisen
- Minimaal 3 slaapkamers (kamers incl. woonkamer: slaapkamers = kamers − 1, tenzij exact vermeld).
- Kale huur maximaal € 1.750 per maand; servicekosten apart noteren.
- Onbepaalde tijd of contract van minimaal 12 maanden. Niets vermeld = wettelijke standaard (onbepaalde tijd), tenzij de advertentie op tijdelijk wijst.
- Tijdelijk ≥ 1 jaar wel, onderaan. Tijdelijk < 1 jaar nooit.
- Nooit: antikraak, ad hoc, woningruil, kamers, studio's, onzelfstandig, recreatie/vakantie, chalets, senioren/55+, short stay.
- Geen tuineis; tuin of balkon noteren.

## Controle vóór plaatsing (harde regel)
Een woning kwam alleen op de site als in dezelfde run de detailpagina van de aanbieder (makelaar, verhuurder, corporatie; anders Funda, of de Pararius/Huurwoningen-pagina van de makelaar zelf) was geopend en alles klopte: beschikbaar (strengste status telt), juiste plaats, ≥ 3 slaapkamers, ≤ € 1.750, geen senioren, geen antikraak e.d., contractduur. Elke run werd elke bestaande woning opnieuw gecontroleerd; ouder dan 3 dagen niet gecontroleerd = van de site.

## Weergave op de site
- Eén lijst "Aangeboden huizen" op score (geen splitsing op prijs).
- Kop per woning: "Plaats – adres". Bij elke woning "te huur per" en "aangeboden sinds".
- Geen labels "mogelijk verhuurd" (Stekkies-reclame), "voorkeursplaats" of "station"; geen mediane huur, geen prijs- of Marktplaats-waarschuwing, geen regel "Inkomenseis".
- Klik voor Wonen: label + 15 punten lager (vaak per direct; zoektocht was voor na januari).
- noindex + robots.txt: nooit in Google.

## Zwarte lijst (oplichting)
morehuurwoningen.nl en snelwonen.nl. Ook verdacht: huur ver onder de markt (3 sk < ± € 800 vrije sector), verhuurder in buitenland, alleen WhatsApp, betalen vóór bezichtiging, sleutel per post.

## Bronnen
1. Gmail: Funda-zoekopdrachtmail (`from:funda.nl newer_than:2d`) en mails van Pararius, Klik voor Wonen, Huurwoningen.nl, Marktplaats, Stekkies.
2. Klik voor Wonen direct via API: `https://klikvoorwonen-aanbodapi.zig365.nl/api/v1/actueel-aanbod?limit=200&locale=nl_NL&page=0` (script `_build/refresh_kvw.py`).
3. Stekkies (alleen als tip): `https://www.stekkies.com/nl/huren/huurwoningen/{breda,roosendaal,etten-leur,oudenbosch,zevenbergen}/`
4. Funda huur: `https://www.funda.nl/zoeken/huur?selected_area=["breda","etten-leur","roosendaal","oudenbosch","zevenbergen"]&price="0-1750"&bedrooms="3-"&sort="date_down"`
5. Pararius (alleen WebFetch, plaatspagina's zonder filters): `https://www.pararius.nl/huurwoningen/{plaats}` (+ `/page-2` …)
6. Huurwoningen.nl (alleen WebFetch): `https://www.huurwoningen.nl/in/{plaats}/` (+ `?page=2` …)
7. 123Wonen: `https://www.123wonen.nl/huurwoningen/in/{plaats}`
8. Vesteda, 20 km rond Etten-Leur, € 500–1.750: `https://www.vesteda.com/nl/woning-zoeken?placeType=1&sortType=0&radius=20&s=Etten-Leur,+Nederland&sc=woning&latitude=51.5706&longitude=4.6356&filters=0,6883&priceFrom=500&priceTo=1750`
9. WonenBreburg vrije sector: `https://www.wonenbreburg.nl/ik-zoek/huurwoning/vrije-sector-huurwoning/`
10. Marktplaats, huizen te huur, 4 en 5+ kamers, max € 1.750, 3 km rond postcode 4811 (Breda), 4701 (Roosendaal), 4871 (Etten-Leur), 4731 (Oudenbosch), 4761 (Zevenbergen).
11. Makelaars: vb&t (vbtverhuurmakelaars.nl/huurwoningen-breda), Rotsvast (rotsvast.nl), Interhouse (interhouse.nl), HouseHunting (househunting.nl), CS Wonen (cswonen.nl/objecten/), Heijblom (heijblommakelaardij.nl), Bob van Dijk (bobvandijkmakelaardij.nl; certificaatketen onvolledig, dan via Pararius), MVGM/ikwilhuren (ikwilhuren.nu/aanbod/{breda,roosendaal,etten-leur}), Find a House (findahouse.nl/woningaanbod).
12. Extra bronnen: `_build/extra-bronnen.md`.

## Techniek
- Repo Mmmyrthe/myrthe-brabant, site myrthe.fereale.nl (GitHub Pages, main / root).
- `_build/render.py` maakt `index.html` uit `_build/listings.json` en `_build/template.html`; logboek in `claude/gevonden-huurwoningen.md`; afgewezen woningen in `_build/state.json`.
- Knop "Aanbod verversen": Klik voor Wonen live in de browser + Firebase-functie `huurscan` (project fereale-4e, europe-west1, geheimen ROUTINE_TOKEN en FIRE_URL) die de geplande taak startte; max 1 per 30 min, 10 per dag.
- GitHub Action `.github/workflows/verversen.yml` ververste Klik voor Wonen 4x per dag (staat uit; workflow staat nu in `_archief/.github/`).

## Terughalen
Alles staat in de map `_archief/` van deze repo (scripts, template, Firebase-functie, workflow, logboek, laatste overzicht).
De laatste live versie van de site is commit `5040334` ("Scan 2026-12-18 16:44") op main.
Weer starten: de mappen uit `_archief/` terugzetten in de hoofdmap (en `.nojekyll` terug), de geplande taak weer aanzetten
en de functie opnieuw deployen (`firebase deploy --only functions:huurscan --project fereale-4e`).
