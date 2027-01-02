"""K odkazům z článků o hradech (a obcích) najde ve Wikidatech rod: článek o rodu přímo, nebo osobu a její rod (P53).
Výstup: scripts/cache/families.json {"titles": {název článku: Q rodu | ""}, "fam": {Q rodu: [název cs, název en, článek cs, počet]}}"""
import json, os, subprocess, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cswiki_castles import links_all
HERE = os.path.dirname(os.path.abspath(__file__)); C = os.path.join(HERE, 'cache')
OUT = os.path.join(C, 'families.json')
def sp(q):
    for i in range(8):
        try:
            out = subprocess.run(['curl', '-sf', '--max-time', '300', '-H', 'User-Agent: history-globe-builder/1.0', '--data-urlencode', 'query=' + q,
                                  '--data-urlencode', 'format=json', 'https://query.wikidata.org/sparql'], capture_output=True, check=True).stdout
            return json.loads(out)['results']['bindings']
        except Exception as e: print('retry', e, flush=True); time.sleep(10 * (i + 1))
    raise SystemExit('SPARQL failed')
FAM_CLS = 'wd:Q13417114 wd:Q8436 wd:Q171541 wd:Q1344963 wd:Q211048 wd:Q20746611 wd:Q11369226 wd:Q110937154'  # šlechtický rod, rodina, dynastie, větev rodu…
R = json.load(open(OUT)) if os.path.exists(OUT) else {'titles': {}, 'fam': {}}
titles = set()
for f in sys.argv[1:]:
    for t, w in json.load(open(os.path.join(C, f))).values(): titles |= links_all(w)
norm = lambda t: (t[:1].upper() + t[1:]).replace('_', ' ').strip()
todo = sorted({norm(t) for t in titles if t and ':' not in t} - set(R['titles']))
print('titles', len(todo), flush=True)
esc = lambda t: t.replace('\\', '\\\\').replace('"', '\\"')
for i in range(0, len(todo), 250):
    chunk = todo[i:i + 250]
    V = ' '.join(f'"{esc(t)}"@cs' for t in chunk)
    r = sp(f'''SELECT ?t ?x ?f WHERE {{ VALUES ?t {{ {V} }} ?a schema:name ?t ; schema:isPartOf <https://cs.wikipedia.org/> ; schema:about ?x .
      {{ VALUES ?k {{ {FAM_CLS} }} ?x wdt:P31 ?k . BIND(?x AS ?f) }} UNION {{ ?x wdt:P31 wd:Q5 ; wdt:P53 ?f . }} }}''')
    for t in chunk: R['titles'].setdefault(t, '')
    for b in r:
        t = b['t']['value']; f = b['f']['value'].rsplit('/', 1)[1]
        if not R['titles'].get(t): R['titles'][t] = f
    print(i + len(chunk), flush=True)
    json.dump(R, open(OUT, 'w'), ensure_ascii=False)
need = sorted({f for f in R['titles'].values() if f} - set(R['fam']))
for i in range(0, len(need), 300):
    V = ' '.join('wd:' + q for q in need[i:i + 300])
    r = sp(f'''SELECT ?f ?cs ?en ?art WHERE {{ VALUES ?f {{ {V} }} OPTIONAL {{ ?f rdfs:label ?cs FILTER(lang(?cs)="cs") }} OPTIONAL {{ ?f rdfs:label ?en FILTER(lang(?en)="en") }}
      OPTIONAL {{ ?a schema:about ?f ; schema:isPartOf <https://cs.wikipedia.org/> ; schema:name ?art }} }}''')
    for b in r:
        q = b['f']['value'].rsplit('/', 1)[1]
        R['fam'][q] = [b.get('cs', {}).get('value', ''), b.get('en', {}).get('value', ''), b.get('art', {}).get('value', '')]
json.dump(R, open(OUT, 'w'), ensure_ascii=False)
print('families', len(R['fam']), 'resolved titles', sum(1 for v in R['titles'].values() if v))
