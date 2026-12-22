"""Osobnosti z Wikidat: lidé (Q5) s nejvíc jazykovými verzemi Wikipedie.
Syrová data -> scripts/cache/people_raw.json (znovu stáhnout: --refresh)."""
import json, os, sys, time, urllib.parse, urllib.request
UA = {'User-Agent': 'history-globe-builder/1.0'}
HERE = os.path.dirname(os.path.abspath(__file__)); RAW = os.path.join(HERE, 'cache', 'people_raw.json')
MIN_SL = int(os.environ.get('MIN_SL', 60))
def sp(q):
    for k in range(8):
        try:
            req = urllib.request.Request('https://query.wikidata.org/sparql', data=urllib.parse.urlencode({'query': q, 'format': 'json'}).encode(), headers=UA)
            with urllib.request.urlopen(req, timeout=120) as r: return json.loads(r.read().decode())['results']['bindings']
        except Exception as e: print('retry', e, flush=True); time.sleep(10 * (k + 1))
    raise SystemExit('failed')
V = lambda r, k: r[k]['value'] if k in r else None
Q = lambda u: u.rsplit('/', 1)[1]
raw = json.load(open(RAW)) if os.path.exists(RAW) and '--refresh' not in sys.argv else {}
ids = {Q(r['p']['value']): int(r['sl']['value']) for r in sp('SELECT ?p ?sl WHERE { ?p wikibase:sitelinks ?sl . hint:Prior hint:rangeSafe true . FILTER(?sl >= %d) ?p wdt:P31 wd:Q5 . }' % MIN_SL)}
print('people', len(ids), flush=True)
todo = [q for q in ids if q not in raw]
for i in range(0, len(todo), 250):
    b = ' '.join('wd:' + q for q in todo[i:i + 250])
    base = {q: {'sl': ids[q], 'occ': [], 'bp': None, 'wp': [], 'dp': None} for q in todo[i:i + 250]}
    # jména, popisy, články
    for r in sp('''SELECT ?p ?lc ?le ?dc ?de ?ac ?ae ?img WHERE { VALUES ?p { %s }
      OPTIONAL{?p rdfs:label ?lc FILTER(lang(?lc)="cs")} OPTIONAL{?p rdfs:label ?le FILTER(lang(?le)="en")}
      OPTIONAL{?p schema:description ?dc FILTER(lang(?dc)="cs")} OPTIONAL{?p schema:description ?de FILTER(lang(?de)="en")}
      OPTIONAL{?ac schema:about ?p ; schema:isPartOf <https://cs.wikipedia.org/>} OPTIONAL{?ae schema:about ?p ; schema:isPartOf <https://en.wikipedia.org/>}
      OPTIONAL{?p wdt:P18 ?img} }''' % b):
        o = base[Q(r['p']['value'])]
        for k in ('lc', 'le', 'dc', 'de', 'img'): o.setdefault(k, V(r, k))
        for k in ('ac', 'ae'):
            if V(r, k) and not o.get(k): o[k] = urllib.parse.unquote(V(r, k).rsplit('/wiki/', 1)[1]).replace('_', ' ')
    # data narození a úmrtí (s přesností), místa a souřadnice
    for r in sp('''SELECT ?p ?b ?bpr ?d ?dpr WHERE { VALUES ?p { %s }
      OPTIONAL{?p p:P569/psv:P569 [wikibase:timeValue ?b ; wikibase:timePrecision ?bpr]}
      OPTIONAL{?p p:P570/psv:P570 [wikibase:timeValue ?d ; wikibase:timePrecision ?dpr]} }''' % b):
        o = base[Q(r['p']['value'])]
        if V(r, 'b') and 'b' not in o: o['b'] = V(r, 'b'); o['bpr'] = int(V(r, 'bpr'))
        if V(r, 'd') and 'd' not in o: o['d'] = V(r, 'd'); o['dpr'] = int(V(r, 'dpr'))
    for prop, key in (('P19', 'bp'), ('P20', 'dp'), ('P937', 'wp')):
        for r in sp('SELECT ?p ?pl ?n ?c WHERE { VALUES ?p { %s } ?p wdt:%s ?pl . ?pl wdt:P625 ?c . OPTIONAL{?pl rdfs:label ?n FILTER(lang(?n)="cs")} }' % (b, prop)):
            o = base[Q(r['p']['value'])]; val = [Q(r['pl']['value']), V(r, 'n'), V(r, 'c')]
            if key == 'wp': o['wp'].append(val)
            elif not o[key]: o[key] = val
    for r in sp('SELECT ?p ?o WHERE { VALUES ?p { %s } ?p wdt:P106 ?o }' % b):
        o = base[Q(r['p']['value'])]; o['occ'].append(Q(r['o']['value']))
    raw.update(base); json.dump(raw, open(RAW, 'w'), ensure_ascii=False)
    print('details', i + 250, len(todo), flush=True); time.sleep(1)
print('done', len(raw))
