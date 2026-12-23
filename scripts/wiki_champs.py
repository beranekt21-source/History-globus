"""Doplní mistry lig, které ve Wikidatech chybějí, z přehledových tabulek české Wikipedie.
Použití: python3 scripts/wiki_champs.py <sport> <Q ligy> <wikitext.json z API parse> [...další dvojice Q a soubor]
Z tabulky se berou dvojice „[[…|rok]] || [[klub]]“ (rok = konec sezóny); klub se převede na položku Wikidat
podle článku na cs.wikipedii. Výsledek se uloží do scripts/cache/<sport>_raw.json jako sezóny „wk:…“;
podrobnosti o klubech pak doplní fetch_leagues.py (stáhne jen chybějící položky)."""
import json, os, re, sys, time, urllib.parse, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__))
SPORT = sys.argv[1]
RAW = os.path.join(HERE, 'cache', f'{SPORT}_raw.json')
raw = json.load(open(RAW))
def sp(q):
    for k in range(6):
        try:
            req = urllib.request.Request('https://query.wikidata.org/sparql', data=urllib.parse.urlencode({'query': q, 'format': 'json'}).encode(), headers={'User-Agent': 'history-globe-builder/1.0'})
            with urllib.request.urlopen(req, timeout=120) as r: return json.loads(r.read().decode())['results']['bindings']
        except Exception as e: print('retry', e); time.sleep(10 * (k + 1))
    raise SystemExit('failed')
PAIR = re.compile(r'\[\[[^\]|]*\|\s*(\d{4})(?:\s*/\s*(\d{2,4}))?\s*\]\]\s*\|\|[^\[\n]*?\[\[([^\]|#]+)(?:\|([^\]]+))?')
def end_year(a, b):
    if not b: return int(a)
    e = int(a[:4 - len(b)] + b) if len(b) < 4 else int(b)
    return e + 100 if e < int(a) else e
args = sys.argv[2:]
for lid, path in zip(args[::2], args[1::2]):
    t = json.load(open(path))['parse']['wikitext']['*']
    pairs = [(end_year(a, b), c.strip(), (d or c).strip()) for a, b, c, d in PAIR.findall(t)]
    titles = sorted({c for _, c, _ in pairs})
    m = {}
    for i in range(0, len(titles), 80):
        vals = ' '.join('<https://cs.wikipedia.org/wiki/%s>' % urllib.parse.quote(x.replace(' ', '_'), safe='()_,\'-.') for x in titles[i:i + 80])
        for r in sp('SELECT ?a ?x WHERE { VALUES ?a { %s } ?a schema:about ?x }' % vals):
            m[urllib.parse.unquote(r['a']['value'].rsplit('/wiki/', 1)[1]).replace('_', ' ')] = r['x']['value'].rsplit('/', 1)[1]
    n = 0
    for y, c, dn in pairs:
        q = m.get(c)
        if not q: print('  nenalezeno', y, c); continue
        raw['seasons'][f'wk:{lid}:{y}'] = {'l': lid, 'le': f'{y - 1}–{str(y)[2:]}', 'w': [q], 'tab': [], 'ts': [], 'src': 'cswiki', 'wn': dn}
        n += 1
    print(lid, len(pairs), 'párů,', n, 'doplněno')
json.dump(raw, open(RAW, 'w'), ensure_ascii=False)
