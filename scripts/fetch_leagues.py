"""Ligoví mistři, tabulky, střelci a globální soutěže z Wikidat (fotbal, hokej).
Použití: python3 scripts/fetch_leagues.py football|hockey [--refresh]
Syrová data -> scripts/cache/<sport>_raw.json, hotová vrstva -> scripts/build_leagues.py."""
import json, os, sys, time, urllib.parse, urllib.request
UA = {'User-Agent': 'history-globe-builder/1.0'}
HERE = os.path.dirname(os.path.abspath(__file__))
SPORT = sys.argv[1]
CFG = json.load(open(os.path.join(HERE, 'leagues_cfg.json')))[SPORT]
RAW = os.path.join(HERE, 'cache', f'{SPORT}_raw.json')
def sp(q):
    for k in range(8):
        try:
            req = urllib.request.Request('https://query.wikidata.org/sparql', data=urllib.parse.urlencode({'query': q, 'format': 'json'}).encode(), headers=UA)
            with urllib.request.urlopen(req, timeout=150) as r: return json.loads(r.read().decode())['results']['bindings']
        except Exception as e: print('retry', str(e)[:80], flush=True); time.sleep(10 * (k + 1))
    raise SystemExit('failed')
V = lambda r, k: r[k]['value'] if k in r else None
Q = lambda u: u.rsplit('/', 1)[1]
raw = json.load(open(RAW)) if os.path.exists(RAW) and '--refresh' not in sys.argv else {}
raw.setdefault('seasons', {}); raw.setdefault('items', {})

def seasons(lid):
    """sezóny soutěže: název, data, vítěz, účastníci s pořadím a statistikami, nejlepší střelec"""
    S = {}
    for r in sp('''SELECT ?s ?le ?lc ?d0 ?d1 ?pt ?w WHERE { { ?s wdt:P3450 wd:%s } UNION { ?s wdt:P31 wd:%s }
        OPTIONAL{?s rdfs:label ?le FILTER(lang(?le)="en")} OPTIONAL{?s rdfs:label ?lc FILTER(lang(?lc)="cs")}
        OPTIONAL{?s wdt:P580 ?d0} OPTIONAL{?s wdt:P582 ?d1} OPTIONAL{?s wdt:P585 ?pt} OPTIONAL{?s wdt:P1346 ?w} }''' % (lid, lid)):
        q = Q(r['s']['value']); o = S.setdefault(q, {'l': lid, 'w': [], 'tab': [], 'ts': []})
        for k in ('le', 'lc', 'd0', 'd1', 'pt'):
            if V(r, k) and not o.get(k): o[k] = V(r, k)
        if V(r, 'w') and Q(V(r, 'w')) not in o['w']: o['w'].append(Q(V(r, 'w')))
    ids = list(S)
    for i in range(0, len(ids), 40):
        b = ' '.join('wd:' + q for q in ids[i:i + 40])
        rows = {}
        for r in sp('''SELECT ?s ?st ?t ?q ?v WHERE { VALUES ?s { %s } ?s p:P1923 ?st . ?st ps:P1923 ?t .
            ?st ?q ?v . VALUES ?q { pq:P1352 pq:P1350 pq:P1351 pq:P1355 pq:P1356 pq:P1357 pq:P1359 pq:P1358 } }''' % b):
            k = r['st']['value']; o = rows.setdefault(k, {'s': Q(r['s']['value']), 't': Q(r['t']['value'])})
            o[Q(r['q']['value'])] = V(r, 'v')
        for o in rows.values():
            if 'P1352' in o: S[o['s']]['tab'].append(o)
        for r in sp('''SELECT ?s ?x ?team ?g ?crit WHERE { VALUES ?s { %s } ?s p:P3279 ?st . ?st ps:P3279 ?x .
            OPTIONAL{?st pq:P54 ?team} OPTIONAL{?st pq:P1351 ?g} OPTIONAL{?st pq:P1013 ?crit} }''' % b):
            S[Q(r['s']['value'])]['ts'].append([Q(V(r, 'x')), Q(V(r, 'team')) if V(r, 'team') else None, V(r, 'g'), Q(V(r, 'crit')) if V(r, 'crit') else None])
        time.sleep(0.5)
    return S

comps = [l['id'] for c in CFG['leagues'] for l in c['chain']] + [c['id'] for c in CFG.get('cups', [])]
for lid in comps:
    if any(s['l'] == lid for s in raw['seasons'].values()): continue
    S = seasons(lid); raw['seasons'].update(S)
    json.dump(raw, open(RAW, 'w'), ensure_ascii=False)
    print(lid, len(S), sum(1 for s in S.values() if s['tab']), flush=True)

# ocenění (Zlatý míč apod.)
if CFG.get('awards') and ('awards' not in raw or '--refresh' in sys.argv):
    raw['awards'] = {}
    for a in CFG['awards']:
        raw['awards'][a['id']] = [[Q(r['p']['value']), V(r, 'd')] for r in sp('SELECT ?p ?d WHERE { ?p p:P166 ?st . ?st ps:P166 wd:%s . OPTIONAL{?st pq:P585 ?d} }' % a['id'])]
        print('award', a['id'], len(raw['awards'][a['id']]), flush=True)

# položky: kluby, hráči, reprezentace – jména, souřadnice, barvy
need = set()
for s in raw['seasons'].values():
    need.update(s['w']); need.update(t['t'] for t in s['tab']); need.update(x[0] for x in s['ts']); need.update(x[1] for x in s['ts'] if x[1])
for a in raw.get('awards', {}).values(): need.update(x[0] for x in a)
need = sorted(need - set(raw['items']))
for i in range(0, len(need), 200):
    b = ' '.join('wd:' + q for q in need[i:i + 200]); part = {q: {} for q in need[i:i + 200]}
    for r in sp('''SELECT ?x ?le ?lc ?cs ?en WHERE { VALUES ?x { %s }
        OPTIONAL{?x rdfs:label ?le FILTER(lang(?le)="en")} OPTIONAL{?x rdfs:label ?lc FILTER(lang(?lc)="cs")}
        OPTIONAL{?cs schema:about ?x ; schema:isPartOf <https://cs.wikipedia.org/>} OPTIONAL{?en schema:about ?x ; schema:isPartOf <https://en.wikipedia.org/>} }''' % b):
        o = part[Q(r['x']['value'])]
        for k in ('le', 'lc'):
            if V(r, k): o[k] = V(r, k)
        for k in ('cs', 'en'):
            if V(r, k): o['w' + k] = urllib.parse.unquote(V(r, k).rsplit('/wiki/', 1)[1]).replace('_', ' ')
    # poloha: stadion (P115), sídlo (P159), obec (P131), přímo P625
    for prop in ('P115', 'P159', 'P131'):
        for r in sp('SELECT ?x ?c WHERE { VALUES ?x { %s } ?x wdt:%s ?p . ?p wdt:P625 ?c }' % (b, prop)):
            o = part[Q(r['x']['value'])]; o.setdefault('c', V(r, 'c'))
    for r in sp('SELECT ?x ?c WHERE { VALUES ?x { %s } ?x wdt:P625 ?c }' % b):
        part[Q(r['x']['value'])].setdefault('c', V(r, 'c'))
    for r in sp('SELECT ?x ?h WHERE { VALUES ?x { %s } ?x p:P6364 ?st . ?st ps:P6364 ?col . ?col wdt:P465 ?h }' % b):
        o = part[Q(r['x']['value'])]; o.setdefault('col', [])
        if V(r, 'h') not in o['col']: o['col'].append(V(r, 'h'))
    for r in sp('SELECT ?x ?cc WHERE { VALUES ?x { %s } ?x wdt:P17|wdt:P1532 ?cc }' % b):
        part[Q(r['x']['value'])].setdefault('cc', Q(V(r, 'cc')))
    raw['items'].update(part); json.dump(raw, open(RAW, 'w'), ensure_ascii=False)
    print('items', i + 200, len(need), flush=True)
print('done', len(raw['seasons']), len(raw['items']))
