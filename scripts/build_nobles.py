"""Vrstva Šlechtické rody (data/layers/nobles.json): kdo držel české hrady, zámky (a města) v daném roce.
Z článků české Wikipedie (castles_cswiki.json, towns_cswiki.json) vybírá věty s rokem, odkazem na rod nebo jeho člena
a slovesem držení („koupil“, „drželi“, „připadl“…); rod z odkazu najde resolve_families.py ve Wikidatech (P31 rod, P53 rod osoby).
Každý úsek držení je bod v místě sídla, vidět od roku, kdy ho rod získal, do doby, kdy ho získal jiný rod."""
import json, os, re, colorsys, hashlib
from collections import Counter, defaultdict
from cswiki_castles import infobox, owner_events, LINK
HERE = os.path.dirname(os.path.abspath(__file__)); DATA = os.path.join(HERE, '..', 'data'); C = os.path.join(HERE, 'cache')
FR = json.load(open(os.path.join(C, 'families.json')))
norm = lambda t: (t[:1].upper() + t[1:]).replace('_', ' ').strip()
fam_of = lambda t: FR['titles'].get(norm(t)) or None
FAM = FR['fam']
ROYAL_N = {'Lucemburkové', 'Přemyslovci', 'Habsburkové', 'Habsbursko-Lotrinští', 'Jagellonci', 'Hunyadyové', 'Wittelsbachové'}
ROYAL = {q for q, v in FAM.items() if v[0] in ROYAL_N}
NOBLE_CLS = {'Q13417114', 'Q164950', 'Q171541', 'Q1156073', 'Q62796544', 'Q27062351', 'Q58804331', 'Q61881926', 'Q1517820'}
NOBLE_RX = re.compile(r'^(páni|pánové|vladykové|hrabata|vévodové)\s+z|\w+(ové|ští|čtí|ci)\s+z\s', re.I)
# jen šlechtické a panovnické rody (ne rodiny umělců, stavitelů…; obecná „rodina“ jen s predikátem „z …“)
NOBLE = {q for q, v in FAM.items() if NOBLE_CLS & set(FR.get('cls', {}).get(q, [])) or ('Q8436' in FR.get('cls', {}).get(q, []) and NOBLE_RX.search(v[0] or ''))}
NOT_FAM = {q for q in FAM if q not in NOBLE} | {q for q, v in FAM.items() if re.search(r'řád|klášter|biskup|arcibiskup|kapitul|jezuit|premonstr|cisterc|johanit|templ|město|obec', (v[0] or '').lower())}
COLS = ['q', 'n', 'n_en', 'y', 'e', 'lon', 'lat', 'sl', 'g', 'desc', 'desc_en', 'cs', 'en', 'img', 'imgh', 'au', 'kind', 'kind_en', 'pl', 'pl_en', 'at', 'bpl', 'wq', 'c', 'par']

def spans(ev, y0, y_end):
    """události (rok, rod, přibližně) → úseky (od, do, rod, přibližně); c == 'until' = rod držel sídlo do daného roku"""
    until = [(y, f) for y, f, c in ev if c == 'until']
    ev = [(y, f, c) for y, f, c in ev if c != 'until']
    for yu, f in until:  # držení „až do roku X“ bez začátku: od předchozího známého majitele, jinak od vzniku sídla
        if any(f == f2 and y2 <= yu for y2, f2, _ in ev): ev.append((yu, '_end_' + f, True)); continue
        prev = [y2 for y2, f2, _ in ev if y2 < yu]
        ev.append((max(prev) + 1 if prev else (y0 or yu - 50), f, True)); ev.append((yu, '_end_' + f, True))
    ev = sorted((y, f, c) for y, f, c in ev if y >= (y0 or 0) - 30)
    out = []
    for y, f, c in ev:
        y = max(y, y0 or y)
        if out and out[-1][2] == f: continue
        if f.startswith('_end_') and (not out or out[-1][2] != f[5:]): continue
        if out and out[-1][0] == y: out[-1] = [y, None, f, c]; continue
        if out: out[-1][1] = y
        out.append([y, None, f, c])
    for s in out:
        if s[1] is None: s[1] = min(y_end or 9999, 1948 if s[0] >= 1700 else s[0] + 100)
    for s in out: s[1] = min(s[1], s[0] + 300)  # bez další zprávy nejvýš 300 let
    return [s for s in out if s[1] > s[0] and not s[2].startswith('_end_')]

def build(place_layer, cw_file, kind_cs, kind_en, typ):
    P = json.load(open(os.path.join(DATA, 'layers', place_layer + '.json')))
    ix = {c: i for i, c in enumerate(P['cols'])}
    CW = json.load(open(os.path.join(C, cw_file))) if os.path.exists(os.path.join(C, cw_file)) else {}
    res = []
    for r in P['works']:
        q = r[ix['q']]
        if q not in CW or not CW[q][1]: continue
        w = CW[q][1]; ib = infobox(w)
        al = {fam_of(m.group(1)) for m in LINK.finditer(ib.get('investor', '') + ' ' + ib.get('další majitelé', '') + ' ' + ib.get('stavitel', ''))} - {None}
        # u měst jen silná slovesa vlastnictví a bez panovnických rodů (královská města patřila koruně, ne rodu)
        ev = [e for e in owner_events(w, fam_of, ROYAL, al if len(al) >= 2 else None, strict=typ == 't') if e[1] not in NOT_FAM and e[1] in FAM and not (typ == 't' and e[1] in ROYAL)]
        y0 = r[ix['y']]
        # zakladatel z infoboxu (investor) drží sídlo od jeho vzniku
        inv = [fam_of(m.group(1)) for m in LINK.finditer(ib.get('investor', ''))]
        inv = [f for f in inv if f and f in FAM and f not in NOT_FAM]
        # (jen u hradů: u zámků bývá investorem až stavebník pozdější přestavby)
        if inv and y0 and r[ix['g']] in ('hrad', 'ruin') and not any(e[0] <= y0 + 30 for e in ev): ev.append((y0, inv[0], True))
        for a, b, f, c in spans(ev, y0, r[ix['e']]):
            res.append((q, r, a, b, f, c))
    return res, ix, typ, kind_cs, kind_en

parts = [build('castles', 'castles_cswiki.json', 'hrad či zámek', 'castle or château', 'c')]
if os.path.exists(os.path.join(C, 'towns_cswiki.json')): parts.append(build('towns', 'towns_cswiki.json', 'město', 'town', 't'))
cnt = Counter(f for res, *_ in parts for *_, f, c in res)
# barvy: nejčastější rody výrazné barvy z palety, ostatní odvozené z názvu
PAL = ['#c0392b', '#2471a3', '#d4ac0d', '#1e8449', '#7d3c98', '#ca6f1e', '#17a589', '#a93226', '#5b2c6f', '#2e4053', '#b9770e', '#148f77',
       '#922b21', '#1a5276', '#7b7d7d', '#e67e22', '#27ae60', '#884ea0', '#f1c40f', '#566573', '#cb4335', '#2e86c1', '#229954', '#af601a']
def hcol(q):
    h = int(hashlib.md5(q.encode()).hexdigest()[:6], 16)
    r, g, b = colorsys.hls_to_rgb((h % 360) / 360, 0.42 + (h >> 9) % 15 / 100, 0.45 + (h >> 13) % 30 / 100)
    return '#%02x%02x%02x' % (round(r * 255), round(g * 255), round(b * 255))
col = {f: (PAL[i] if i < len(PAL) else hcol(f)) for i, (f, _) in enumerate(cnt.most_common())}
items = []
for res, ix, typ, kcs, ken in parts:
    for q, r, a, b, f, c in res:
        fn = FAM[f]
        items.append([f'{q}-{f}-{a}', r[ix['n']], r[ix['n_en']] or r[ix['n']], a, b, r[ix['lon']], r[ix['lat']], r[ix['sl']] + min(20, cnt[f]), f,
                      r[ix['desc']], r[ix['desc_en']], r[ix['cs']], r[ix['en']], r[ix['img']], r[ix['imgh']], [], kcs, ken, '', '', 0, '', q, int(c), typ])
groups = {f: {'name': FAM[f][0] or FAM[f][1] or f, 'name_en': FAM[f][1] or FAM[f][0] or f, 'color': col[f], 'shape': 'sq', 'range': True,
              'verb': ['v držení rodu', 'held by the family'], 'aul': ['', ''], 'pll': ['', ''], 'art': FAM[f][2]} for f in cnt}
L = {'id': 'nobles', 'from': min(i[3] for i in items), 'cols': COLS, 'works': sorted(items, key=lambda x: -x[7]), 'groups': groups,
     'legendNow': True, 'nb': True, 'cap': 300, 'dense': True, 'name': 'Šlechtické rody', 'name_en': 'Noble families',
     'legend': 'Čtvereček = hrad, zámek či město v držení rodu v daném roce (barva = rod). V legendě jsou rody, kterým v tomto období něco patřilo. Údaje jsou vytěžené z textu článků, berte je jako přibližné.',
     'legend_en': 'Square = a castle, château or town held by the family in the given year (colour = family). The legend lists the families holding something in this period. The data is extracted from article text, treat it as approximate.',
     'desc': 'Kterému rodu patřily české a moravské hrady, zámky a města: od roku, kdy je rod získal, do doby, kdy přešly na jiný rod.',
     'desc_en': 'Which family held the castles, châteaux and towns of Bohemia and Moravia: from the year the family acquired them until they passed to another family.',
     'source': 'Vytěženo z článků české Wikipedie (CC BY-SA): věty s rokem, odkazem na rod nebo jeho člena a slovesem držení (koupil, zdědil, drželi…); příslušnost osob k rodu podle Wikidat (P53). Jde o strojové vytěžení – u jednotlivých sídel může být chyba nebo mezera; kdy rod sídlo ztratil, je odhad (do dalšího známého majitele, nejdéle 300 let; po posledním známém majiteli nejdéle 100 let, od roku 1700 do roku 1948). U měst jen silná slovesa vlastnictví a bez panovnických rodů.',
     'source_en': 'Extracted from Czech Wikipedia articles (CC BY-SA): sentences with a year, a link to a family or one of its members and a verb of holding (bought, inherited, held…); people\'s families from Wikidata (P53). This is machine extraction – individual seats may have errors or gaps; when a family lost a seat is estimated (until the next known owner, at most 300 years; after the last known owner at most 100 years, from 1700 until 1948). For towns only strong verbs of ownership and no royal houses.'}
json.dump(L, open(os.path.join(DATA, 'layers', 'nobles.json'), 'w'), ensure_ascii=False, separators=(',', ':'))
print('nobles', len(items), 'families', len(groups), 'seats', len({i[22] for i in items}), [(FAM[f][0], n) for f, n in cnt.most_common(25)])
