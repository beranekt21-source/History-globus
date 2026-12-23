"""Stavby a díla z Wikidat: slavné stavby (s polohou a rokem vzniku) a umělecká díla
(obrazy, sochy, literatura, hudba, film). Syrová data -> scripts/cache/works_raw.json (--refresh = znovu)."""
import json, os, sys, time, urllib.parse, urllib.request
UA = {'User-Agent': 'history-globe-builder/1.0'}
HERE = os.path.dirname(os.path.abspath(__file__)); RAW = os.path.join(HERE, 'cache', 'works_raw.json')
def sp(q):
    for k in range(8):
        try:
            req = urllib.request.Request('https://query.wikidata.org/sparql', data=urllib.parse.urlencode({'query': q, 'format': 'json'}).encode(), headers=UA)
            with urllib.request.urlopen(req, timeout=150) as r: return json.loads(r.read().decode(), strict=False)['results']['bindings']
        except Exception as e: print('retry', str(e)[:80], flush=True); time.sleep(10 * (k + 1))
    raise SystemExit('failed')
V = lambda r, k: r[k]['value'] if k in r else None
Q = lambda u: u.rsplit('/', 1)[1]
raw = json.load(open(RAW)) if os.path.exists(RAW) and '--refresh' not in sys.argv else {}
raw.setdefault('items', {}); raw.setdefault('cls', {})

# 1) kandidáti: stavby = známé položky se souřadnicemi a datem vzniku; díla podle druhu
if 'cand' not in raw:
    cand = {}
    for r in sp('SELECT ?x ?sl WHERE { ?x wikibase:sitelinks ?sl . hint:Prior hint:rangeSafe true . FILTER(?sl >= 35) ?x wdt:P625 ?c . ?x wdt:P571 ?d . }'):
        cand[Q(r['x']['value'])] = ['b', int(r['sl']['value'])]
    WORKS = [('paint', 'Q3305213', 18), ('sculp', 'Q860861', 18), ('sculp', 'Q179700', 18), ('lit', 'Q7725634', 40), ('lit', 'Q37484', 20),
             ('mus', 'Q105543609', 28), ('mus', 'Q1344', 25), ('film', 'Q11424', 85)]
    for g, cls, mn in WORKS:
        for r in sp('SELECT ?x ?sl WHERE { ?x wikibase:sitelinks ?sl . hint:Prior hint:rangeSafe true . FILTER(?sl >= %d) ?x wdt:P31 wd:%s . }' % (mn, cls)):
            cand[Q(r['x']['value'])] = [g, int(r['sl']['value'])]
        print('works', g, cls, flush=True)
    raw['cand'] = cand; json.dump(raw, open(RAW, 'w'), ensure_ascii=False)
cand = raw['cand']
# doplněné druhy děl (divadelní hry, písemná díla, posvátné texty)
for g, cls, mn in [('lit', 'Q116476516', 30), ('lit', 'Q47461344', 40), ('lit', 'Q179461', 40)]:
    if cls in raw.setdefault('extra', []): continue
    for r in sp('SELECT ?x ?sl WHERE { ?x wikibase:sitelinks ?sl . hint:Prior hint:rangeSafe true . FILTER(?sl >= %d) ?x wdt:P31 wd:%s . }' % (mn, cls)):
        if Q(r['x']['value']) not in cand: cand[Q(r['x']['value'])] = [g, int(r['sl']['value'])]
    raw['extra'].append(cls); print('extra', cls, flush=True)
print('candidates', len(cand), flush=True)

# 2) třídy (P31) všech kandidátů na stavby
bids = [q for q, v in cand.items() if v[0] == 'b' and q not in raw['items']]
p31 = raw.setdefault('p31', {})
todo = [q for q in bids if q not in p31]
for i in range(0, len(todo), 400):
    for q in todo[i:i + 400]: p31[q] = []
    for r in sp('SELECT ?x ?c WHERE { VALUES ?x { %s } ?x wdt:P31 ?c }' % ' '.join('wd:' + q for q in todo[i:i + 400])):
        p31[Q(r['x']['value'])].append(Q(r['c']['value']))
    print('p31', i, len(todo), flush=True)
json.dump(raw, open(RAW, 'w'), ensure_ascii=False)
KEYS = {'sac': ['Q24398318', 'Q16970', 'Q32815', 'Q44539', 'Q44613', 'Q2977', 'Q160742', 'Q108325'],
        'cas': ['Q23413', 'Q16560', 'Q57821', 'Q1785071', 'Q88205', 'Q751876'],
        'anc': ['Q839954', 'Q12516', 'Q4989906', 'Q5003624', 'Q2232001'],
        'eng': ['Q12280', 'Q12518', 'Q11303', 'Q12323', 'Q483110', 'Q11166728', 'Q1440300'],
        'bld': ['Q41176', 'Q811979']}
allc = sorted({c for v in p31.values() for c in v} - set(raw['cls']))
keys = ' '.join('wd:' + k for v in KEYS.values() for k in v)
for i in range(0, len(allc), 150):
    for c in allc[i:i + 150]: raw['cls'][c] = []
    for r in sp('SELECT ?c ?k WHERE { VALUES ?c { %s } VALUES ?k { %s } ?c wdt:P279* ?k }' % (' '.join('wd:' + c for c in allc[i:i + 150]), keys)):
        raw['cls'][Q(r['c']['value'])].append(Q(r['k']['value']))
    print('cls', i, len(allc), flush=True)
json.dump(raw, open(RAW, 'w'), ensure_ascii=False)
# vyřadit: sídla a státy, letiště, okruhy, silnice, jeskyně, sportoviště (ta jen nejznámější)
EXCL = {'city': ['Q515', 'Q1549591', 'Q6256', 'Q3624078', 'Q7275', 'Q5119', 'Q1637706', 'Q200250'], 'set': ['Q486972', 'Q133442', 'Q15661340'],
        'nat': ['Q8502', 'Q8072', 'Q23397', 'Q4022', 'Q23442'], 'air': ['Q1248784', 'Q62447'],
        'misc': ['Q2338524', 'Q133056', 'Q34442', 'Q35509', 'Q2001305'], 'spo': ['Q1076486']}
if raw.get('excl_v') != 2: raw['excl'] = {}; raw['excl_v'] = 2
ex = raw.setdefault('excl', {})
allc2 = sorted({c for v in p31.values() for c in v} - set(ex))
ekeys = ' '.join('wd:' + k for v in EXCL.values() for k in v)
E2G = {k: g for g, v in EXCL.items() for k in v}
for i in range(0, len(allc2), 150):
    for c in allc2[i:i + 150]: ex[c] = []
    for r in sp('SELECT ?c ?k WHERE { VALUES ?c { %s } VALUES ?k { %s } ?c wdt:P279* ?k }' % (' '.join('wd:' + c for c in allc2[i:i + 150]), ekeys)):
        g = E2G[Q(r['k']['value'])]
        if g not in ex[Q(r['c']['value'])]: ex[Q(r['c']['value'])].append(g)
    print('excl', i, len(allc2), flush=True)
json.dump(raw, open(RAW, 'w'), ensure_ascii=False)
K2G = {k: g for g, v in KEYS.items() for k in v}
ORDER = list(KEYS)
def bgroup(q):
    xs = {g for c in p31.get(q, []) for g in ex.get(c, [])}
    gs0 = {K2G[k] for c in p31.get(q, []) for k in raw['cls'].get(c, []) if k in K2G}
    # starověká sídla (Pompeje, Machu Picchu) zůstávají, pokud jsou zároveň archeologickou lokalitou; dnešní města ne
    if 'anc' in gs0 and not xs & {'nat', 'air', 'misc'}: xs -= {'set', 'city'}
    if xs - {'spo'} or ('spo' in xs and cand[q][1] < 70): return None
    gs = {K2G[k] for c in p31.get(q, []) for k in raw['cls'].get(c, []) if k in K2G}
    for g in ORDER:
        if g in gs: return g
    return None
sel = {q: v for q, v in cand.items() if v[0] != 'b'}
for q, v in cand.items():
    if v[0] == 'b':
        g = bgroup(q)
        if g: sel[q] = [g, v[1]]
print('selected', len(sel), flush=True)
raw['sel'] = sel

# 3) podrobnosti
todo = [q for q in sel if q not in raw['items']]
for i in range(0, len(todo), 200):
    b = ' '.join('wd:' + q for q in todo[i:i + 200]); part = {q: {} for q in todo[i:i + 200]}
    for r in sp('''SELECT ?x ?lc ?le ?dc ?de ?ac ?ae ?img ?c WHERE { VALUES ?x { %s }
        OPTIONAL{?x rdfs:label ?lc FILTER(lang(?lc)="cs")} OPTIONAL{?x rdfs:label ?le FILTER(lang(?le)="en")}
        OPTIONAL{?x schema:description ?dc FILTER(lang(?dc)="cs")} OPTIONAL{?x schema:description ?de FILTER(lang(?de)="en")}
        OPTIONAL{?ac schema:about ?x ; schema:isPartOf <https://cs.wikipedia.org/>} OPTIONAL{?ae schema:about ?x ; schema:isPartOf <https://en.wikipedia.org/>}
        OPTIONAL{?x wdt:P18 ?img} OPTIONAL{?x wdt:P625 ?c} }''' % b):
        o = part[Q(r['x']['value'])]
        for k in ('lc', 'le', 'dc', 'de', 'img', 'c'):
            if V(r, k) and k not in o: o[k] = V(r, k)
        for k in ('ac', 'ae'):
            if V(r, k) and k not in o: o[k] = urllib.parse.unquote(V(r, k).rsplit('/wiki/', 1)[1]).replace('_', ' ')
    # data: vznik / vydání / zánik
    for prop, key in (('P571', 'd'), ('P577', 'pub'), ('P576', 'end'), ('P1619', 'open')):
        for r in sp('SELECT ?x ?t ?pr WHERE { VALUES ?x { %s } ?x p:%s/psv:%s [wikibase:timeValue ?t ; wikibase:timePrecision ?pr] }' % (b, prop, prop)):
            o = part[Q(r['x']['value'])]
            if key not in o or V(r, 't') < o[key][0]: o[key] = [V(r, 't'), int(V(r, 'pr'))]
    # autor (tvůrce, spisovatel, skladatel, režisér, architekt)
    for prop in ('P170', 'P50', 'P86', 'P57', 'P84'):
        for r in sp('SELECT ?x ?a ?ac ?ae ?bp ?bc ?bn WHERE { VALUES ?x { %s } ?x wdt:%s ?a . OPTIONAL{?a rdfs:label ?ac FILTER(lang(?ac)="cs")} OPTIONAL{?a rdfs:label ?ae FILTER(lang(?ae)="en")} OPTIONAL{?a wdt:P19 ?bp . ?bp wdt:P625 ?bc . OPTIONAL{?bp rdfs:label ?bn FILTER(lang(?bn)="cs")}} }' % (b, prop)):
            o = part[Q(r['x']['value'])]; o.setdefault('au', {})
            a = Q(r['a']['value'])
            if a not in o['au']: o['au'][a] = [V(r, 'ac'), V(r, 'ae'), V(r, 'bc'), V(r, 'bn'), prop]
    # místo vzniku, dnešní umístění (sbírka / místo)
    for prop, key in (('P1071', 'made'), ('P195', 'coll'), ('P276', 'loc')):
        for r in sp('SELECT ?x ?p ?c ?nc ?ne WHERE { VALUES ?x { %s } ?x wdt:%s ?p . OPTIONAL{?p wdt:P625 ?c} OPTIONAL{?p rdfs:label ?nc FILTER(lang(?nc)="cs")} OPTIONAL{?p rdfs:label ?ne FILTER(lang(?ne)="en")} }' % (b, prop)):
            o = part[Q(r['x']['value'])]
            if key not in o or (not o[key][1] and V(r, 'c')): o[key] = [Q(r['p']['value']), V(r, 'c'), V(r, 'nc'), V(r, 'ne')]
    # druh (P31) s názvem – podtitulek
    for r in sp('SELECT ?x ?c ?nc ?ne WHERE { VALUES ?x { %s } ?x wdt:P31 ?c . OPTIONAL{?c rdfs:label ?nc FILTER(lang(?nc)="cs")} OPTIONAL{?c rdfs:label ?ne FILTER(lang(?ne)="en")} }' % b):
        o = part[Q(r['x']['value'])]; o.setdefault('kind', [V(r, 'nc'), V(r, 'ne')])
    raw['items'].update(part); json.dump(raw, open(RAW, 'w'), ensure_ascii=False)
    print('items', i + 200, len(todo), flush=True)
json.dump(raw, open(RAW, 'w'), ensure_ascii=False)
print('done', len(raw['items']))
