"""Vrstvy Obce a města + Hrady a zámky z Wikidat → data/layers/towns.json, data/layers/castles.json.

Obce: Česko a Slovensko úplně (rok první písemné zmínky, P1249), z ostatní Evropy jen větší města s historickým datem
(P1249, nebo P571 před rokem 1600 – pozdější „vznik“ bývá jen administrativní reforma).
Hrady a zámky: Česko všechny s datem, zbytek Evropy jen známější (sitelinks ≥ EU_CAS_SL).
Mezivýsledky v scripts/cache/places_raw.json; --refresh stáhne znovu.
"""
import json, os, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); DATA = os.path.join(HERE, '..', 'data')
RAW = os.path.join(HERE, 'cache', 'places_raw.json')
EU_CAS_SL = 6
EU_TOWN_SL = 40
CAS_CLS = {'Q23413': 'hrad', 'Q17715832': 'ruin', 'Q751876': 'zamek', 'Q16748868': 'zamek', 'Q1785071': 'fort', 'Q57831': 'fort', 'Q15848826': 'zamek'}
LATE_CITIES = {'Q656': 1703, 'Q1874': 1794, 'Q1040': 1715, 'Q7525': 1783, 'Q2873': 1607}  # Petrohrad, Oděsa, Karlsruhe, Sevastopol, Mannheim

def sp(q):
    # curl místo urllib: delší odpovědi přes proxy urllib občas usekne (IncompleteRead)
    for i in range(8):
        try:
            out = subprocess.run(['curl', '-sf', '--max-time', '300', '-H', 'User-Agent: history-globe-builder/1.0', '--data-urlencode', 'query=' + q,
                                  '--data-urlencode', 'format=json', 'https://query.wikidata.org/sparql'], capture_output=True, check=True).stdout
            return json.loads(out, strict=False)['results']['bindings']
        except Exception as e:
            print('retry', str(e)[:80], flush=True); time.sleep(15 * (i + 1))
    raise SystemExit('SPARQL failed')
Q = lambda u: u.rsplit('/', 1)[1]
V = lambda r, k: r[k]['value'] if k in r else None
raw = json.load(open(RAW)) if os.path.exists(RAW) and '--refresh' not in sys.argv else {}
save = lambda: json.dump(raw, open(RAW, 'w'), ensure_ascii=False)
DET = '''(SAMPLE(?lc) AS ?lcs) (SAMPLE(?le) AS ?les) (SAMPLE(?dc) AS ?dcs) (SAMPLE(?de) AS ?des) (MIN(?f) AS ?ff) (MIN(?d) AS ?dd) (SAMPLE(?co) AS ?cc)
  (MAX(?p) AS ?pp) (SAMPLE(?cs) AS ?css) (SAMPLE(?en) AS ?ens) (SAMPLE(?img) AS ?im) (GROUP_CONCAT(DISTINCT STR(?t); separator=",") AS ?ts) (SAMPLE(?sl0) AS ?sl)'''
OPT = '''?x wikibase:sitelinks ?sl0 . OPTIONAL { ?x rdfs:label ?lc FILTER(lang(?lc) = "cs") } OPTIONAL { ?x rdfs:label ?le FILTER(lang(?le) = "en") }
  OPTIONAL { ?x schema:description ?dc FILTER(lang(?dc) = "cs") } OPTIONAL { ?x schema:description ?de FILTER(lang(?de) = "en") }
  OPTIONAL { ?x wdt:P1249 ?f } OPTIONAL { ?x wdt:P571 ?d } OPTIONAL { ?x wdt:P625 ?co } OPTIONAL { ?x wdt:P1082 ?p } OPTIONAL { ?x wdt:P18 ?img }
  OPTIONAL { ?x wdt:P31 ?t } OPTIONAL { ?b schema:about ?x; schema:isPartOf <https://cs.wikipedia.org/>; schema:name ?cs }
  OPTIONAL { ?b2 schema:about ?x; schema:isPartOf <https://en.wikipedia.org/>; schema:name ?en }'''
def details(key, qs):
    out = raw.setdefault(key, {})
    todo = sorted(set(qs) - set(out))
    for i in range(0, len(todo), 150):
        for r in sp('SELECT ?x %s WHERE { VALUES ?x { %s } %s } GROUP BY ?x' % (DET, ' '.join('wd:' + q for q in todo[i:i + 150]), OPT)):
            out[Q(V(r, 'x'))] = {k: V(r, k) for k in ('lcs', 'les', 'dcs', 'des', 'ff', 'dd', 'cc', 'pp', 'css', 'ens', 'im', 'ts', 'sl')}
        for q in todo[i:i + 150]: out.setdefault(q, None)
        print(key, i + 150, len(todo), flush=True)
        if i % 1500 == 0: save()
    save()

if 'eu' not in raw:
    raw['eu'] = sorted({Q(V(r, 'c')) for r in sp('SELECT DISTINCT ?c WHERE { ?c wdt:P31 wd:Q6256 ; wdt:P30 wd:Q46 . }')} | {'Q159', 'Q43', 'Q229', 'Q227', 'Q230', 'Q399'})
    save()
if 'cz' not in raw:
    raw['cz'] = sorted({Q(V(r, 'x')) for r in sp('SELECT ?x WHERE { ?x wdt:P31 wd:Q5153359 }')})
    raw['cz_town'] = sorted({Q(V(r, 'x')) for r in sp('SELECT ?x WHERE { ?x wdt:P31 wd:Q5153359 ; wdt:P31 wd:Q15978299 }')})
    raw['sk'] = sorted({Q(V(r, 'x')) for r in sp('SELECT DISTINCT ?x WHERE { ?x wdt:P17 wd:Q214 ; wdt:P1249 ?f ; wdt:P625 ?c }')})
    raw['sk_town'] = sorted({Q(V(r, 'x')) for r in sp('SELECT ?x WHERE { ?x wdt:P31 wd:Q21672098 }')})
    save()
if 'eut' not in raw:
    s = set()
    for c in raw['eu']:
        if c in ('Q213', 'Q214'): continue
        for r in sp('SELECT DISTINCT ?x WHERE { ?x wdt:P17 wd:%s ; wikibase:sitelinks ?sl . hint:Prior hint:rangeSafe true . FILTER(?sl >= %d) ?x wdt:P625 ?co . FILTER EXISTS { ?x wdt:P1082 ?p } FILTER EXISTS { { ?x wdt:P1249 ?f } UNION { ?x wdt:P571 ?d } } }' % (c, EU_TOWN_SL)):
            s.add(Q(V(r, 'x')))
        print('eut', c, len(s), flush=True)
    raw['eut'] = sorted(s | set(LATE_CITIES)); save()
if 'cas' not in raw:
    K = ' '.join('wd:' + k for k in CAS_CLS)
    s = {}
    for c in raw['eu']:
        mn = 0 if c == 'Q213' else EU_CAS_SL
        for r in sp('SELECT DISTINCT ?x WHERE { VALUES ?k { %s } ?x wdt:P31 ?k ; wdt:P17 wd:%s ; wikibase:sitelinks ?sl . FILTER(?sl >= %d) FILTER EXISTS { { ?x wdt:P1249 ?f } UNION { ?x wdt:P571 ?d } } }' % (K, c, mn)):
            s[Q(V(r, 'x'))] = c
        print('cas', c, len(s), flush=True)
    raw['cas'] = s; save()
if 'cas_cw' not in raw:  # české hrady a zámky bez data ve Wikidatech, které mají článek na cs Wikipedii (rok doplní build_places.py z článku)
    K = ' '.join('wd:' + k for k in CAS_CLS)
    raw['cas_cw'] = sorted({Q(V(r, 'x')) for r in sp('SELECT DISTINCT ?x WHERE { VALUES ?k { %s } ?x wdt:P31 ?k ; wdt:P17 wd:Q213 . ?a schema:about ?x ; schema:isPartOf <https://cs.wikipedia.org/> . }' % K)} - set(raw['cas']))
    save()
details('dt', raw['cz'] + raw['sk'] + raw['eut'])
details('dc', list(raw['cas']) + raw['cas_cw'])
print('done')
