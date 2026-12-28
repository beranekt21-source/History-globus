"""Z scripts/cache/places_raw.json (fetch_places.py) sestaví data/layers/towns.json a data/layers/castles.json ve formátu vrstvy bodů."""
import hashlib, json, math, os, re, urllib.parse
HERE = os.path.dirname(os.path.abspath(__file__)); DATA = os.path.join(HERE, '..', 'data')
R = json.load(open(os.path.join(HERE, 'cache', 'places_raw.json')))
CAS_CLS = {'Q23413': 'hrad', 'Q17715832': 'ruin', 'Q751876': 'zamek', 'Q16748868': 'zamek', 'Q1785071': 'fort', 'Q57831': 'fort', 'Q15848826': 'zamek'}  # jako ve fetch_places.py
FIX_Y = {'Q406': -660}  # Istanbul: Byzantion, ne dobytí 1453
ASIA = {'Q232', 'Q265', 'Q813', 'Q863', 'Q874'}  # Kazachstán a Střední Asie (jsou v seznamu evropských zemí kvůli části území)
LATE_CITIES = {'Q656': 1703, 'Q1874': 1794, 'Q1040': 1715, 'Q7525': 1783, 'Q2873': 1607}
COLS = ['q', 'n', 'n_en', 'y', 'e', 'lon', 'lat', 'sl', 'g', 'desc', 'desc_en', 'cs', 'en', 'img', 'imgh', 'au', 'kind', 'kind_en', 'pl', 'pl_en', 'at', 'bpl', 'wq', 'c', 'par']
def year(t):
    if not t: return None
    m = re.match(r'([+-]?\d+)-', t)
    if not m: return None
    return int(m.group(1)) or 1
def coord(c):
    m = re.match(r'Point\(([-\d.e]+) ([-\d.e]+)\)', c or '')
    return (round(float(m.group(1)), 3), round(float(m.group(2)), 3)) if m else None
md5 = lambda f: hashlib.md5(f.replace(' ', '_').encode()).hexdigest()[:2]
def img(u):
    if not u: return '', ''
    f = urllib.parse.unquote(u.rsplit('/', 1)[1]); return f, md5(f)
fmt = lambda p: f'{p:,}'.replace(',', '\u00a0')
SETTLE = re.compile(r'city|town|capital|municipality|commune|village|settlement|port|metropolis|borough|frazione|comune|urban', re.I)
NOTSETTLE = re.compile(r'region|state of|province|county|district|department|country|oblast|voivodeship|canton|island', re.I)

def out(name, items, groups, meta):
    items.sort(key=lambda x: -x[7])
    L = {'id': name, 'from': min(x[3] for x in items), 'cols': COLS, 'works': items, 'groups': groups, **meta}
    json.dump(L, open(os.path.join(DATA, 'layers', name + '.json'), 'w'), ensure_ascii=False, separators=(',', ':'))
    from collections import Counter
    print(name, len(items), Counter(x[8] for x in items), os.path.getsize(os.path.join(DATA, 'layers', name + '.json')) // 1024, 'KB')

# ---------- obce a města ----------
czs, sks, eus = set(R['cz']), set(R['sk']), set(R['eut'])
towns_cz = set(R['cz_town'])
items, skip = [], 0
for q, o in R['dt'].items():
    if not o: continue
    c = coord(o['cc']); n = o['lcs'] or o['les']
    if not (c and n): skip += 1; continue
    f, d = year(o['ff']), year(o['dd'])
    pop = int(float(o['pp'])) if o['pp'] else 0
    if q in czs or q in sks:
        y = f or (d if d and d < 1600 else None)
        g = 'town' if q in towns_cz or (q in sks and pop >= 5000) else 'vil'
    elif q in eus:
        if q in LATE_CITIES: y = LATE_CITIES[q]
        else: y = min([v for v in (f, d if d and d < 1600 else None) if v] or [None])
        de = o['des'] or ''
        if not SETTLE.search(de) or NOTSETTLE.search(de) or q in R['eu']: skip += 1; continue
        g = 'eu'
        if q in FIX_Y: y = FIX_Y[q]
        if not (-25 <= c[0] <= 60 and c[1] >= 34): skip += 1; continue  # jen Evropa (bez asijské části Ruska a Turecka)
    else: continue
    if y is None or y > 2026: skip += 1; continue
    sl = round(10 * math.log10(max(pop, 50)), 1)
    im, ih = img(o['im']) if g != 'vil' else ('', '')
    small = g != 'eu'  # u českých a slovenských obcí stačí český popis a článek, ať je soubor menší
    items.append([q, n, '' if (o['les'] or n) == n else o['les'], y, None, c[0], c[1], sl, g, o['dcs'] or '', '' if small else o['des'] or '', o['css'] or '', '' if small and o['css'] else o['ens'] or '', im, ih, [], '', '',
                  f'{fmt(pop)} obyvatel' if pop else '', f'{fmt(pop)} inhabitants' if pop else '', 0, '', q, 0, ''])
print('towns skip', skip)
out('towns', items, {
    'town': {'name': 'Města (Česko, Slovensko)', 'name_en': 'Towns (Czechia, Slovakia)', 'color': '#34495e', 'shape': 'dot', 'build': True,
             'verb': ['první písemná zmínka', 'first written record'], 'aul': ['', ''], 'pll': ['Dnes', 'Today']},
    'vil': {'name': 'Obce a vesnice (Česko, Slovensko)', 'name_en': 'Villages (Czechia, Slovakia)', 'color': '#7f8c8d', 'shape': 'dot', 'build': True,
            'verb': ['první písemná zmínka', 'first written record'], 'aul': ['', ''], 'pll': ['Dnes', 'Today']},
    'eu': {'name': 'Velká města Evropy', 'name_en': 'Major European cities', 'color': '#1a5276', 'shape': 'dot', 'build': True,
           'verb': ['doloženo od', 'recorded from'], 'aul': ['', ''], 'pll': ['Dnes', 'Today']},
}, {'name': 'Obce a města', 'name_en': 'Towns and villages', 'cap': 500, 'dense': True,
    'legend': 'Puntík = obec existuje (je doložena) v daném roce; velikost podle dnešního počtu obyvatel. Při přiblížení přibývají menší obce. Klepnutím druh skryjete.',
    'legend_en': 'Dot = the place exists (is on record) in the given year; size by today\'s population. Zooming in shows smaller places. Tap a type to hide it.',
    'desc': 'Obce a města Česka a Slovenska od roku první písemné zmínky a velká evropská města od nejstaršího doloženého data.',
    'desc_en': 'Towns and villages of Czechia and Slovakia from their first written record, and major European cities from their earliest recorded date.',
    'source': 'Wikidata (CC0): první písemná zmínka (P1249), u evropských měst i datum vzniku (P571) před rokem 1600. Obec mohla existovat i dříve.',
    'source_en': 'Wikidata (CC0): first written record (P1249), for European cities also the inception date (P571) before 1600. A place may be older than its first record.'})

# ---------- hrady a zámky ----------
items, skip = [], 0
GN = {'hrad': ('hrad', 'castle'), 'zamek': ('zámek', 'château'), 'ruin': ('zřícenina hradu', 'castle ruin'), 'fort': ('pevnost', 'fortress')}
for q, cc in R['cas'].items():
    o = R['dc'].get(q)
    if not o: continue
    c = coord(o['cc']); n = o['lcs'] or o['les']
    if not (c and n): skip += 1; continue
    if cc in ASIA or not (-25 <= c[0] <= 60 and c[1] >= 34): skip += 1; continue
    y = min([v for v in (year(o['ff']), year(o['dd'])) if v] or [None])
    if y is None or y > 2026: skip += 1; continue
    ts = {t.rsplit('/', 1)[1] for t in (o['ts'] or '').split(',') if t}
    kinds = [CAS_CLS[t] for t in ts if t in CAS_CLS]
    g = 'ruin' if 'ruin' in kinds else 'hrad' if 'hrad' in kinds else 'zamek' if 'zamek' in kinds else 'fort' if kinds else 'hrad'
    im, ih = img(o['im'])
    items.append([q, n, o['les'] or n, y, None, c[0], c[1], int(o['sl'] or 0) + (25 if cc == 'Q213' else 0), g, o['dcs'] or '', o['des'] or '', o['css'] or '', o['ens'] or '',
                  im, ih, [], '', '', 'zřícenina' if g == 'ruin' else '', 'ruin' if g == 'ruin' else '', 0, '', q, 0, ''])
print('castles skip', skip)
out('castles', items, {
    'hrad': {'name': 'Hrady', 'name_en': 'Castles', 'color': '#7b5e3b', 'shape': 'sq', 'build': True, 'verb': ['doložen', 'recorded'], 'aul': ['', ''], 'pll': ['Dnes', 'Today']},
    'zamek': {'name': 'Zámky', 'name_en': 'Châteaux and palaces', 'color': '#b9770e', 'shape': 'sq', 'build': True, 'verb': ['doložen', 'recorded'], 'aul': ['', ''], 'pll': ['Dnes', 'Today']},
    'ruin': {'name': 'Zříceniny hradů', 'name_en': 'Castle ruins', 'color': '#a6937c', 'shape': 'sq', 'build': True, 'verb': ['doložen', 'recorded'], 'aul': ['', ''], 'pll': ['Dnes', 'Today']},
    'fort': {'name': 'Pevnosti', 'name_en': 'Fortresses', 'color': '#566573', 'shape': 'sq', 'build': True, 'verb': ['doložena', 'recorded'], 'aul': ['', ''], 'pll': ['Dnes', 'Today']},
}, {'name': 'Hrady a zámky', 'name_en': 'Castles and châteaux', 'cap': 350, 'dense': True,
    'legend': 'Čtvereček = hrad či zámek je v daném roce doložen. Při přiblížení přibývají méně známé. Klepnutím druh skryjete.',
    'legend_en': 'Square = the castle or château is on record in the given year. Zooming in shows lesser-known ones. Tap a type to hide it.',
    'desc': 'Hrady, zámky a pevnosti od roku vzniku nebo první zmínky: v Česku všechny, které mají ve Wikidatech datum, z ostatní Evropy ty známější.',
    'desc_en': 'Castles, châteaux and fortresses from their founding or first record: all dated ones in Czechia, the better-known ones elsewhere in Europe.',
    'source': 'Wikidata (CC0): datum vzniku (P571) nebo první zmínky (P1249). Zříceniny jsou na mapě od vzniku – kdy zpustly, Wikidata většinou neuvádějí.',
    'source_en': 'Wikidata (CC0): inception (P571) or first record (P1249). Ruins are shown from their founding – when they were abandoned is mostly not recorded.'})
