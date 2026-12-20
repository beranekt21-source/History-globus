"""Anglická data pro verzi Globe in Time: krátké popisy událostí z Wikidat (en)
a úvodní úryvky z anglické Wikipedie. Mezivýsledky v scripts/cache/en_*.json."""
import json, os, re, time, urllib.request, urllib.parse
UA = {'User-Agent': 'history-globe-builder/1.0'}
HERE = os.path.dirname(__file__); C = os.path.join(HERE, 'cache'); DATA = os.path.join(HERE, '..', 'data')
def get(url):
    for i in range(60):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r: return json.loads(r.read().decode())
        except Exception as e: print("retry", e, flush=True); time.sleep(min(90, 15 + 10 * i))
    raise SystemExit('failed')
def load(p): return json.load(open(p)) if os.path.exists(p) else {}
ev = json.load(open(os.path.join(DATA, 'events.json')))
# 1) anglické názvy a krátké popisy z Wikidat (SPARQL, po 400 položkách)
p = os.path.join(C, 'en_wd.json'); wd = load(p)
ids = [r[0] for r in ev if r[0].startswith('Q') and r[0] not in wd]
for i in range(0, len(ids), 400):
    b = ids[i:i + 400]
    q = 'SELECT ?i ?l ?d WHERE { VALUES ?i { %s } OPTIONAL{?i rdfs:label ?l FILTER(lang(?l)="en")} OPTIONAL{?i schema:description ?d FILTER(lang(?d)="en")} }' % ' '.join('wd:' + x for x in b)
    for k in range(8):
        try:
            req = urllib.request.Request('https://query.wikidata.org/sparql', data=urllib.parse.urlencode({'query': q, 'format': 'json'}).encode(), headers=UA)
            with urllib.request.urlopen(req, timeout=120) as r: d = json.loads(r.read().decode()); break
        except Exception as e: print('retry', e, flush=True); time.sleep(20 * (k + 1))
    for x in b: wd.setdefault(x, ['', ''])
    for r in d['results']['bindings']:
        x = r['i']['value'].rsplit('/', 1)[1]
        wd[x] = [r.get('l', {}).get('value', wd[x][0]), r.get('d', {}).get('value', wd[x][1])]
    print('wd', i, len(ids), flush=True); json.dump(wd, open(p, 'w'))
    time.sleep(2)
# 2) úryvky z anglické Wikipedie pro události, které mají český úryvek
ex = json.load(open(os.path.join(DATA, 'extracts.json')))
title = {r[0]: r[12] for r in ev if r[12]}
p = os.path.join(C, 'en_ex.json'); out = load(p)
todo = [q for q in ex if q in title and q not in out]
for i in range(0, len(todo), 20):
    b = todo[i:i + 20]; t2q = {title[q]: q for q in b}
    d = get('https://en.wikipedia.org/w/api.php?' + urllib.parse.urlencode({'action': 'query', 'prop': 'extracts', 'exintro': 1, 'explaintext': 1, 'exlimit': 20, 'redirects': 1, 'titles': '|'.join(t2q), 'format': 'json'}))
    q_ = d.get('query', {}); m = {x['from']: x['to'] for x in q_.get('normalized', []) + q_.get('redirects', [])}
    back = {}
    for t, q in t2q.items():
        tt = m.get(t, t); tt = m.get(tt, tt); back[tt] = q
    for pg in q_.get('pages', {}).values():
        q = back.get(pg.get('title'))
        if q: out[q] = pg.get('extract', '')
    for q in b: out.setdefault(q, '')
    if i % 100 == 0: print('ex', i, len(todo), flush=True); json.dump(out, open(p, 'w'))
    time.sleep(3)
json.dump(out, open(p, 'w'))
print('done', len(wd), len(out))
