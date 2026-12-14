# Globus dějin

*Poznej svět v souvislostech.* Interaktivní 3D zeměkoule světových dějin. Zvolíte rok nebo období a uvidíte:

- **říše a státy** té doby (rozmazané hranice = nejisté),
- **události** jako bubliny: bitvy, války, smlouvy, revoluce, katastrofy, výpravy, stavby. Po kliknutí se zobrazí popis, odkaz na Wikipedii a co se **mezitím dělo jinde ve světě**,
- **celosvětové události** (světové války, pandemie) se zvýrazní září kolem celé zeměkoule,
- **tematické vrstvy**, které se objevují s dobou: obchod (proudící šipky), náboženství, měna, epidemie, železnice.

Vyhledávání nahoře najde událost, místo nebo vrstvu (bez ohledu na diakritiku) a přenese zeměkouli na místo i do správného roku. Filtry vlevo jsou seřazené podle témat a oba panely jde zasunout do boku.

Ovládání: tažením otáčíte, kolečkem nebo dvěma prsty přibližujete, dvojklikem přiblížíte místo. Šipky ← → posouvají čas, tlačítko ▶ přehraje dějiny.

## Spuštění

Aplikace je statická stránka, stačí ji servírovat:

```bash
npm install
npm run build     # sestaví app.js ze src/main.js
npm run serve     # http://localhost:8000
```

Na GitHub Pages stačí zapnout Pages pro větev `main` (kořen repozitáře).

## Data

| Soubor | Obsah | Zdroj a licence |
|---|---|---|
| `data/events.json` | události | [Wikidata](https://www.wikidata.org), CC0 – `scripts/fetch_events.py`, `scripts/build_events.py` |
| `data/extracts.json` | úryvky článků | [Wikipedie](https://cs.wikipedia.org), CC BY-SA 4.0 – `scripts/fetch_extracts.py` |
| `data/borders/*.json` | hranice států pro ~50 let | [historical-basemaps](https://github.com/aourednik/historical-basemaps), GPL-3.0, zjednodušeno nástrojem mapshaper |
| `data/base/land-*.json` | pevniny | Natural Earth přes [world-atlas](https://github.com/topojson/world-atlas), volné dílo |
| `data/layers/*.json` | obchod, objevitelské plavby, náboženství, písmo, knihtisk, měna, výměna plodin, epidemie, železnice, elektřina | ručně sestaveno podle článků Wikipedie (zdroj je uveden v každém souboru) |
| `data/names_cs.json` | české názvy států | vlastní překlad |

### Aktualizace událostí

```bash
python3 scripts/fetch_events.py /tmp/raw        # stáhne surová data z Wikidat
python3 scripts/build_events.py /tmp/raw        # vytvoří data/events.json
python3 scripts/apply_translations.py           # české názvy a popisy (scripts/preklady/*.tsv)
python3 scripts/translate_polities.py           # české názvy států do data/names_cs.json
python3 scripts/fetch_extracts.py 4000          # úryvky pro 4000 nejvýznamnějších
```

### Přidání tematické vrstvy

Vrstva je JSON soubor v `data/layers/` se skupinami (barvy) a položkami
`{g, n, y, e, lat, lon, r, t}` = skupina, název, rok od, rok do (nepovinné), poloha, poloměr v km, popis.
Obchodní cesty mají místo položek `routes` s trasou `path` jako seznamem `[lon, lat]`.

## Další nápady

Viz `napady.md`: telegraf a telefon, rozhlas a televize, internet, zrušení otroctví, volební právo žen, univerzity, velká města…

Data jsou neúplná a víc pokrývají Evropu. Opravy a doplnění jsou vítány.
