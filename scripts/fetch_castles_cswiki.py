"""Stáhne wikitext článků o českých hradech a zámcích (nebo městech: argument towns) z české Wikipedie (action=raw, ~1 stránka/s).
Slouží k doplnění data vzniku či první zmínky a k vytěžení majitelů (build_places.py, build_houses.py).
Výstup: scripts/cache/castles_cswiki.json {Q: [název článku, wikitext]}"""
import json, os, subprocess, sys, time, urllib.parse
HERE = os.path.dirname(os.path.abspath(__file__))
MODE = sys.argv[1] if len(sys.argv) > 1 else 'castles'  # castles | towns (česká města)
CACHE = os.path.join(HERE, 'cache', f'{MODE}_cswiki.json')
def sp(q):
    for i in range(6):
        try:
            out = subprocess.run(['curl', '-sf', '--max-time', '300', '-H', 'User-Agent: history-globe-builder/1.0', '--data-urlencode', 'query=' + q,
                                  '--data-urlencode', 'format=json', 'https://query.wikidata.org/sparql'], capture_output=True, check=True).stdout
            return json.loads(out)['results']['bindings']
        except Exception as e: print('retry', e, flush=True); time.sleep(15 * (i + 1))
    raise SystemExit('SPARQL failed')
V = 'wd:Q23413 wd:Q17715832 wd:Q751876 wd:Q16748868 wd:Q15848826 wd:Q1785071 wd:Q57831'
if MODE == 'towns': V = 'wd:Q15978299'  # město v Česku
r = sp(f'SELECT DISTINCT ?x ?t WHERE {{ VALUES ?k {{ {V} }} ?x wdt:P31 ?k ; wdt:P17 wd:Q213 . ?a schema:about ?x ; schema:isPartOf <https://cs.wikipedia.org/> ; schema:name ?t . }}')
todo = {b['x']['value'].rsplit('/', 1)[1]: b['t']['value'] for b in r}
out = json.load(open(CACHE)) if os.path.exists(CACHE) else {}
print('articles', len(todo), 'cached', len(out), flush=True)
n = 0
for q, t in todo.items():
    if q in out: continue
    url = 'https://cs.wikipedia.org/w/index.php?' + urllib.parse.urlencode({'title': t, 'action': 'raw'})
    for i in range(10):
        p = subprocess.run(['curl', '-s', '-L', '--max-time', '60', '-A', 'history-globe-builder/1.0', '-w', '\n%{http_code}', url], capture_output=True)
        body, code = p.stdout.rsplit(b'\n', 1)
        if code == b'200': out[q] = [t, body.decode('utf-8', 'replace')]; break
        if code == b'404': out[q] = [t, '']; break
        time.sleep(3 + 5 * i)  # 429: Wikipedie omezuje rychlost, krátce počkat
    n += 1
    if n % 50 == 0: json.dump(out, open(CACHE, 'w'), ensure_ascii=False); print(n, flush=True)
    time.sleep(1.0)
json.dump(out, open(CACHE, 'w'), ensure_ascii=False); print('done', len(out), flush=True)
