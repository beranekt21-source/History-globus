# Provoz na vlastní doméně

Aplikace je čistě statická (index.html, app.js, style.css, data/), takže ji stačí
servírovat jako soubory. Nejjednodušší je GitHub Pages přímo z tohoto repozitáře.

## 1. Zapnutí GitHub Pages

1. Na GitHubu otevři repozitář → **Settings → Pages**.
2. *Source*: **Deploy from a branch**, větev **main**, složka **/ (root)** → Save.
3. Za minutu až dvě poběží web na `https://beranekt21-source.github.io/History-globus/`.

Soubor `.nojekyll` v kořeni zajišťuje, že GitHub soubory nijak nepřevádí.

## 2. Jazyky

- `globeintime.com` (a cokoli s „globeintime“ v názvu) → anglická verze **Globe in Time**,
- ostatní adresy → česká verze **Globus dějin**,
- jazyk jde vždy přepnout tlačítkem CZ/EN vedle názvu nebo parametrem `?lang=en` / `?lang=cs`
  (volba se pamatuje v prohlížeči).

Jeden web tak může běžet na obou doménách: česká doména jako hlavní, anglická jako přesměrování,
nebo obráceně. GitHub Pages umí pro jeden repozitář jen **jednu** vlastní doménu; druhou
doménu je pak nejjednodušší u registrátora přesměrovat (např. `globusdejin.cz` → `https://globeintime.com/?lang=cs`).

## 3. Vlastní doména (příklad pro globeintime.com)

U registrátora domény nastav DNS záznamy:

| Typ   | Název (host) | Hodnota                         |
|-------|--------------|---------------------------------|
| A     | @            | 185.199.108.153                 |
| A     | @            | 185.199.109.153                 |
| A     | @            | 185.199.110.153                 |
| A     | @            | 185.199.111.153                 |
| AAAA  | @            | 2606:50c0:8000::153             |
| AAAA  | @            | 2606:50c0:8001::153             |
| AAAA  | @            | 2606:50c0:8002::153             |
| AAAA  | @            | 2606:50c0:8003::153             |
| CNAME | www          | beranekt21-source.github.io.    |

Pak v **Settings → Pages → Custom domain** zadej `globeintime.com`, ulož a po ověření DNS
zaškrtni **Enforce HTTPS** (certifikát vystaví GitHub zdarma, trvá to až pár hodin).
GitHub tím do repozitáře sám přidá soubor `CNAME`.

Doporučení: v **Settings → Pages** (u účtu, ne repozitáře) doménu ověř (*Verified domains*),
aby ji nikdo jiný nemohl použít pro svůj Pages web.

## 4. Aktualizace dat

- `npm run build` – sestaví `app.js` ze `src/main.js`.
- `python3 scripts/build_en.py` – sestaví anglická data do `data/en/`
  z překladů ve `scripts/preklady/en/` a z mezipaměti `scripts/cache/en_*.json`.
- `python3 scripts/fetch_en.py` – stáhne anglické popisy z Wikidat a úryvky z anglické
  Wikipedie (pokračuje tam, kde skončil; Wikipedie občas omezuje počet dotazů).
