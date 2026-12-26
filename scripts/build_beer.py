"""Vrstva Pivo: ručně sestavené milníky a styly (beer_curated.py) + pivovary z Wikidat → data/layers/beer.json.

Stažená data se ukládají do scripts/cache/beer_raw.json; --refresh je stáhne znovu.
"""
import hashlib, json, os, re, sys, time, urllib.parse, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__)); DATA = os.path.join(HERE, '..', 'data')
sys.path.insert(0, HERE)
from beer_curated import MILESTONES, STYLES, EXTRA_BREWERIES, BAD_BREWERIES
RAW = os.path.join(HERE, 'cache', 'beer_raw.json')
MIN_SL = 6
REAL_END = {'Q2252562', 'Q9180133'}

def sp(q):
    for i in range(6):
        try:
            req = urllib.request.Request('https://query.wikidata.org/sparql', data=urllib.parse.urlencode({'query': q, 'format': 'json'}).encode(),
                                         headers={'User-Agent': 'history-globe-builder/1.0'})
            return json.loads(urllib.request.urlopen(req, timeout=300).read(), strict=False)['results']['bindings']
        except Exception as e:
            print('retry', e, flush=True); time.sleep(10 * (i + 1))
    raise SystemExit('SPARQL failed')
Q = lambda u: u.rsplit('/', 1)[1]
V = lambda r, k: r[k]['value'] if k in r else None

raw = json.load(open(RAW)) if os.path.exists(RAW) and '--refresh' not in sys.argv else {}
if 'arts' not in raw:
    titles = sorted({m[9] for m in MILESTONES if not m[9].startswith('cs:')} | {s[8] for s in STYLES})
    raw['arts'] = {}
    for i in range(0, len(titles), 40):
        vals = ' '.join('"%s"@en' % t.replace('"', '\\"') for t in titles[i:i + 40])
        for r in sp('''SELECT ?t ?x ?sl (SAMPLE(?cs) AS ?css) (SAMPLE(?img) AS ?im) WHERE { VALUES ?t { %s }
          ?a schema:about ?x; schema:isPartOf <https://en.wikipedia.org/>; schema:name ?t . ?x wikibase:sitelinks ?sl .
          OPTIONAL { ?b schema:about ?x; schema:isPartOf <https://cs.wikipedia.org/>; schema:name ?cs }
          OPTIONAL { ?x wdt:P18 ?img } } GROUP BY ?t ?x ?sl''' % vals):
            raw['arts'][V(r, 't')] = {'q': Q(V(r, 'x')), 'sl': int(V(r, 'sl')), 'cs': V(r, 'css'), 'img': V(r, 'im')}
    print('arts', len(raw['arts']), 'of', len(titles), 'missing:', [t for t in titles if t not in raw['arts']])
    json.dump(raw, open(RAW, 'w'), ensure_ascii=False)
if 'brw' not in raw:
    qs = {Q(V(r, 'x')) for r in sp('SELECT DISTINCT ?x WHERE { ?x wdt:P31/wdt:P279* wd:Q131734 ; wikibase:sitelinks ?sl . FILTER(?sl >= %d) }' % MIN_SL)}
    qs |= set(EXTRA_BREWERIES)
    raw['brw'] = {}
    ql = sorted(qs)
    for i in range(0, len(ql), 60):
        vals = ' '.join('wd:' + q for q in ql[i:i + 60])
        for r in sp('''SELECT ?x ?sl (SAMPLE(?lc) AS ?lcs) (SAMPLE(?le) AS ?les) (SAMPLE(?dc) AS ?dcs) (SAMPLE(?de) AS ?des) (MIN(?d) AS ?dd) (MIN(?e) AS ?ee)
          (SAMPLE(?c) AS ?cc) (SAMPLE(?hc) AS ?hh) (SAMPLE(?pc) AS ?pp) (SAMPLE(?img) AS ?im) (SAMPLE(?cs) AS ?css) (SAMPLE(?en) AS ?ens)
          (GROUP_CONCAT(DISTINCT CONCAT(STR(?f), "|", COALESCE(?fc, ""), "|", COALESCE(?fe, "")); separator="##") AS ?fs)
          (SAMPLE(CONCAT(COALESCE(?oc, ""), "|", COALESCE(?oe, ""))) AS ?ow) (GROUP_CONCAT(DISTINCT STR(?t); separator=",") AS ?ts) WHERE {
          VALUES ?x { %s } ?x wikibase:sitelinks ?sl .
          OPTIONAL { ?x rdfs:label ?lc FILTER(lang(?lc) = "cs") } OPTIONAL { ?x rdfs:label ?le FILTER(lang(?le) = "en") }
          OPTIONAL { ?x schema:description ?dc FILTER(lang(?dc) = "cs") } OPTIONAL { ?x schema:description ?de FILTER(lang(?de) = "en") }
          OPTIONAL { ?x wdt:P571 ?d } OPTIONAL { ?x wdt:P576 ?e } OPTIONAL { ?x wdt:P625 ?c } OPTIONAL { ?x wdt:P159/wdt:P625 ?hc }
          OPTIONAL { ?x wdt:P131/wdt:P625 ?pc } OPTIONAL { ?x wdt:P18 ?img } OPTIONAL { ?x wdt:P31 ?t }
          OPTIONAL { ?b schema:about ?x; schema:isPartOf <https://cs.wikipedia.org/>; schema:name ?cs }
          OPTIONAL { ?b2 schema:about ?x; schema:isPartOf <https://en.wikipedia.org/>; schema:name ?en }
          OPTIONAL { ?x wdt:P112 ?f . OPTIONAL { ?f rdfs:label ?fc FILTER(lang(?fc) = "cs") } OPTIONAL { ?f rdfs:label ?fe FILTER(lang(?fe) = "en") } }
          OPTIONAL { ?x wdt:P749 ?o . OPTIONAL { ?o rdfs:label ?oc FILTER(lang(?oc) = "cs") } OPTIONAL { ?o rdfs:label ?oe FILTER(lang(?oe) = "en") } }
          } GROUP BY ?x ?sl''' % vals):
            q = Q(V(r, 'x'))
            raw['brw'][q] = {k: V(r, k) for k in ('sl', 'lcs', 'les', 'dcs', 'des', 'dd', 'ee', 'cc', 'hh', 'pp', 'im', 'css', 'ens', 'fs', 'ow', 'ts')}
        print('brw', i, len(ql), flush=True)
    json.dump(raw, open(RAW, 'w'), ensure_ascii=False)

def year(t):
    if not t: return None
    y = int(re.match(r'[+-]?\d+', t).group(0))
    return y or 1
def coord(c):
    m = re.match(r'Point\(([-\d.e]+) ([-\d.e]+)\)', c or '')
    return (round(float(m.group(1)), 3), round(float(m.group(2)), 3)) if m else None
md5 = lambda f: hashlib.md5(f.replace(' ', '_').encode()).hexdigest()[:2]
def img(u):
    if not u: return '', ''
    f = urllib.parse.unquote(u.rsplit('/', 1)[1]); return f, md5(f)

COLS = ['q', 'n', 'n_en', 'y', 'e', 'lon', 'lat', 'sl', 'g', 'desc', 'desc_en', 'cs', 'en', 'img', 'imgh', 'au', 'kind', 'kind_en', 'pl', 'pl_en', 'at', 'bpl', 'wq', 'c', 'par']
items = []
for (i, y, e, lat, lon, nc, ne, dc, de, art, circa) in MILESTONES:
    a = raw['arts'].get(art, {'cs': art[3:]} if art.startswith('cs:') else {})
    if art.startswith('cs:'): art = ''
    im, ih = img(a.get('img')) if art not in ('History of beer', 'Uruk', 'Beer in the United States', 'Beer in the Czech Republic', 'Plzeň', 'Hanseatic League', 'Lager') else ('', '')
    items.append([i, nc, ne, y, e, lon, lat, 40 + min(60, a.get('sl', 20)), 'mil', dc, de, a.get('cs') or '', art, im, ih, [], '', '', '', '', 0, '', a.get('q', ''), 1 if circa else 0, ''])
for (i, y, lat, lon, nc, ne, dc, de, art, circa, par, au) in STYLES:
    a = raw['arts'].get(art, {})
    im, ih = img(a.get('img'))
    items.append([i, nc, ne, y, None, lon, lat, 30 + min(50, a.get('sl', 15)), 'sty', dc, de, a.get('cs') or '', art, im, ih, [['', au, au]] if au else [], '', '', '', '', 0, '', a.get('q', ''), 1 if circa else 0, par or ''])
skip = []
for q, o in raw['brw'].items():
    if q in BAD_BREWERIES: continue
    ex = EXTRA_BREWERIES.get(q, (None, None, None))
    y = ex[0] or year(o['dd'])
    c = (ex[1], ex[2]) if ex[1] is not None else coord(o['cc']) or coord(o['hh']) or coord(o['pp'])
    n_cs, n_en = o['lcs'] or o['les'], o['les'] or o['lcs']
    if not (y and c and n_cs) or y > 2026: skip.append(n_en or q); continue
    sl = int(o['sl'])
    if q not in EXTRA_BREWERIES and sl < MIN_SL: continue
    im, ih = img(o['im'])
    fs = [f.split('|') for f in (o['fs'] or '').split('##') if f]
    au = [[Q(f[0]), f[1] or f[2], f[2] or f[1]] for f in fs if f[1] or f[2]][:2]
    ow = (o['ow'] or '|').split('|')
    # P576 u pivovarů většinou znamená zánik firmy při fúzi, ne konec vaření – zánik jen u ověřených
    end = year(o['ee']) if q in REAL_END else None
    items.append([q, n_cs, n_en, y, end, c[0], c[1], sl, 'brw', o['dcs'] or '', o['des'] or '', o['css'] or '', o['ens'] or '', im, ih, au, '', '', ow[0] or ow[1], ow[1] or ow[0], 0, '', q, 0, ''])
print('skip', len(skip), skip[:40])
items.sort(key=lambda x: -x[7])
L = {'id': 'beer', 'from': min(x[3] for x in items), 'cols': COLS, 'works': items,
     'groups': {
         'mil': {'name': 'Milníky dějin piva', 'name_en': 'Milestones of beer history', 'color': '#7b3f00', 'shape': 'dot', 'range': True,
                 'verb': ['', ''], 'aul': ['', '']},
         'sty': {'name': 'Pivní styly', 'name_en': 'Beer styles', 'color': '#e0a526', 'shape': 'dia', 'build': True,
                 'verb': ['vznik', 'originated'], 'aul': ['Poprvé uvařil', 'First brewed by']},
         'brw': {'name': 'Pivovary', 'name_en': 'Breweries', 'color': '#a0522d', 'shape': 'sq', 'build': True,
                 'verb': ['založen', 'founded'], 'aul': ['Zakladatel', 'Founder'], 'pll': ['Dnes patří', 'Now owned by'], 'end': ['zanikl', 'closed']},
     },
     'name': 'Pivo', 'name_en': 'Beer',
     'desc': 'Dějiny piva: milníky od pravěku po dnešek, pivní styly v místě a době vzniku a nejstarší a nejznámější pivovary světa.',
     'desc_en': 'The history of beer: milestones from prehistory to today, beer styles where and when they originated, and the oldest and best-known breweries of the world.',
     'source': 'Milníky a styly sestaveny podle Wikipedie, pivovary z Wikidat (CC0).',
     'source_en': 'Milestones and styles compiled from Wikipedia, breweries from Wikidata (CC0).'}
json.dump(L, open(os.path.join(DATA, 'layers', 'beer.json'), 'w'), ensure_ascii=False, separators=(',', ':'))
from collections import Counter
print('beer', len(items), Counter(x[8] for x in items))
