"""Sestaví vrstvu ligových mistrů z scripts/cache/<sport>_raw.json (fetch_leagues.py).
Výstup: data/layers/<sport>.json (mistři, kluby, poháry, ocenění) a data/layers/<sport>_tab.json (tabulky, načítají se až na požádání)."""
import json, os, re, sys, hashlib
HERE = os.path.dirname(os.path.abspath(__file__)); DATA = os.path.join(HERE, '..', 'data', 'layers')
SPORT = sys.argv[1]
CFG = json.load(open(os.path.join(HERE, 'leagues_cfg.json')))[SPORT]
R = json.load(open(os.path.join(HERE, 'cache', f'{SPORT}_raw.json')))
IT = R['items']
SKIP = re.compile(r'Division Two|Second Division|Division 2|\bB\b|women|ženy|Frauen|Damen|Elitettan|First Division \(women', re.I)

def season_year(s):
    lab = s.get('le') or s.get('lc') or ''
    m = re.search(r'(\d{4})\s*[–\-/]\s*(\d{2,4})', lab)
    if m:
        a, b = m.group(1), m.group(2)
        e = int(a[:4 - len(b)] + b) if len(b) < 4 else int(b)
        return e + 100 if e < int(a) else e
    m = re.search(r'\b(1[89]\d\d|20\d\d)\b', lab)
    if m: return int(m.group(1))
    for k in ('d1', 'pt'):
        if s.get(k): return int(s[k][:4])
    if s.get('d0'): return int(s['d0'][:4]) + (1 if int(s['d0'][5:7]) >= 7 else 0)
    return None

def season_label(s, y):
    lab = s.get('le') or ''
    m = re.search(r'(\d{4})\s*[–\-/]\s*(\d{2,4})', lab)
    return f'{m.group(1)}/{str(y)[2:]}' if m else str(y)

# reprezentace: místo „Česká hokejová reprezentace“ jen název země
NT = re.compile(r'reprezentace|national .*team', re.I)
def nt_names():
    ccs = sorted({o['cc'] for o in IT.values() if o.get('cc') and NT.search((o.get('lc') or '') + (o.get('le') or ''))} - set(R.get('cc', {})))
    if ccs:
        import urllib.request, urllib.parse
        R.setdefault('cc', {})
        q = 'SELECT ?c ?lc ?le WHERE { VALUES ?c { %s } OPTIONAL{?c rdfs:label ?lc FILTER(lang(?lc)="cs")} OPTIONAL{?c rdfs:label ?le FILTER(lang(?le)="en")} }' % ' '.join('wd:' + c for c in ccs)
        req = urllib.request.Request('https://query.wikidata.org/sparql', data=urllib.parse.urlencode({'query': q, 'format': 'json'}).encode(), headers={'User-Agent': 'history-globe-builder/1.0'})
        for r in json.loads(urllib.request.urlopen(req, timeout=120).read())['results']['bindings']:
            R['cc'][r['c']['value'].rsplit('/', 1)[1]] = [r.get('lc', {}).get('value'), r.get('le', {}).get('value')]
        json.dump(R, open(os.path.join(HERE, 'cache', f'{SPORT}_raw.json'), 'w'), ensure_ascii=False)
nt_names()
def name(q, lang):
    o = IT.get(q, {})
    n = _name(q, lang, o)
    return re.sub(r'\s*\((lední hokej|fotbal|hokej|ice hockey|football|klub)[^)]*\)', '', n)
def _name(q, lang, o):
    if o.get('cc') and NT.search((o.get('lc') or '') + (o.get('le') or '')) and R.get('cc', {}).get(o['cc']):
        c = R['cc'][o['cc']]
        n = (c[0] or c[1]) if lang == 'cs' else (c[1] or c[0])
        if n: return n
    return (o.get('lc') or o.get('le') or q) if lang == 'cs' else (o.get('le') or o.get('lc') or q)
# zaniklé kluby bez polohy: město podle názvu (velká města z vrstvy obyvatel)
CITIES = {c['n']: [c['lon'], c['lat']] for c in json.load(open(os.path.join(DATA, 'population.json')))['cities']}
CITIES.update({'Praha': CITIES.get('Praha') or [14.42, 50.088]})
def coord(q):
    m = re.match(r'Point\(([-\d.e]+) ([-\d.e]+)\)', IT.get(q, {}).get('c') or '')
    if m: return [round(float(m.group(1)), 3), round(float(m.group(2)), 3)]
    lab = (IT.get(q, {}).get('lc') or '') + ' ' + (IT.get(q, {}).get('le') or '')
    for n, c in CITIES.items():
        if re.search(r'\b' + re.escape(n) + r'\b', lab): return c
    return None

def color(q):
    col = [c for c in IT.get(q, {}).get('col', []) if re.fullmatch(r'[0-9A-Fa-f]{6}', c)]
    # bílou dát na druhé místo, ať je puntík vidět
    col.sort(key=lambda c: c.upper() in ('FFFFFF', 'FFFFF0'))
    if not col:
        col = ['56657a']  # barvy klubu ve Wikidatech chybí: neutrální
    return ['#' + c.lower() for c in col[:2]]

clubs, people, champs, tabs, scorers = {}, {}, [], {}, {}
def club(q):
    if q not in clubs:
        c = coord(q); col = color(q); o = IT.get(q, {})
        clubs[q] = [name(q, 'cs'), name(q, 'en'), c[0] if c else None, c[1] if c else None, col[0], col[1] if len(col) > 1 else '', o.get('wcs', ''), o.get('wen', '')]
    return q
def person(q):
    if q not in people: people[q] = [name(q, 'cs'), name(q, 'en')]
    return q

leagues = []
for li, L in enumerate(CFG['leagues']):
    leagues.append({'c': L['c'], 'n': L['n']})
    seen = set()
    for lk in L['chain']:
        for sq, s in sorted(R['seasons'].items(), key=lambda kv: kv[1].get('le') or ''):
            if s['l'] != lk['id'] or SKIP.search((s.get('le') or '') + ' ' + (s.get('lc') or '')): continue
            y = season_year(s)
            if not y or y in seen or y > 2026: continue
            w = s['w'][0] if len(s['w']) == 1 else None
            tab = sorted(s['tab'], key=lambda t: int(float(t['P1352'])))
            if not w and tab and int(float(tab[0]['P1352'])) == 1: w = tab[0]['t']
            if not w or w.startswith('_'): continue
            if not coord(w): continue  # bez polohy ho na mapě nelze ukázat
            seen.add(y)
            champs.append([li, y, club(w), sq, season_label(s, y)] + ([s['wn']] if s.get('wn') and not any(s['wn'].lower() in n.lower() for n in (name(w, 'cs'), name(w, 'en'))) else []))
            if len(tab) >= 4:
                rows = []
                for t in tab:
                    g = lambda k: int(float(t[k])) if t.get(k) not in (None, '') else None
                    rows.append([club(t['t']), g('P1352'), g('P1350'), g('P1355'), g('P1357'), g('P1356'), g('P1351'), g('P1359')])
                tabs[sq] = rows
            ts = [x for x in s['ts'] if x[2]]
            if ts:
                best = max(int(float(x[2])) for x in ts)
                scorers[sq] = [[person(x[0]), club(x[1]) if x[1] else None, int(float(x[2]))] for x in ts if int(float(x[2])) == best]
champs.sort(key=lambda c: (c[1], c[0]))

cups = {}
for C in CFG.get('cups', []):
    ed = []
    for sq, s in R['seasons'].items():
        if s['l'] != C['id']: continue
        y = season_year(s)
        if not y or y > 2026: continue
        tab = sorted(s['tab'], key=lambda t: int(float(t['P1352'])))
        top = [t['t'] for t in tab if int(float(t['P1352'])) <= 4][:4]
        w = s['w'][0] if s['w'] else (top[0] if top else None)
        if not w: continue
        if C.get('top4'):
            top = top if top and top[0] == w else [w] + [t for t in top if t != w]
            ed.append([y, sq, club(w), [club(t) for t in top[1:4]]])
        else:
            ed.append([y, sq, club(w), [club(top[1])] if len(top) > 1 and top[1] != w else []])
    ed.sort()
    cups[C['k']] = {'n': C['n'], 'ed': ed}

awards = {}
for A in CFG.get('awards', []):
    lst = sorted({(int(d[:4]), person(p)) for p, d in R['awards'][A['id']] if d})
    awards[A['k']] = {'n': A['n'], 'list': [list(x) for x in lst]}

out = {'id': SPORT, 'name': CFG['name'], 'from': min(c[1] for c in champs), 'leagues': leagues, 'clubs': clubs, 'people': people,
       'champs': champs, 'scorers': scorers, 'cups': cups, 'awards': awards, 'withTab': sorted(tabs)}
json.dump(out, open(os.path.join(DATA, f'{SPORT}.json'), 'w'), ensure_ascii=False, separators=(',', ':'))
json.dump(tabs, open(os.path.join(DATA, f'{SPORT}_tab.json'), 'w'), ensure_ascii=False, separators=(',', ':'))
from collections import Counter
print(SPORT, 'champs', len(champs), 'tabs', len(tabs), 'scorers', len(scorers), 'clubs', len(clubs), {k: len(v['ed']) for k, v in cups.items()}, {k: len(v['list']) for k, v in awards.items()})
print(Counter(leagues[c[0]]['c'] for c in champs))
