"""Stáhne medailové tabulky olympijských her z anglické Wikipedie (šablona Medals table)
a kódy MOV se souřadnicemi hlavních měst z Wikidat. Výsledek do scripts/cache/oly_*.json."""
import json, os, re, time, urllib.request, urllib.parse
UA = {'User-Agent': 'history-globe-builder/1.0'}
HERE = os.path.dirname(__file__)
C = os.path.join(HERE, 'cache')
SUMMER = [1896,1900,1904,1908,1912,1920,1924,1928,1932,1936] + list(range(1948, 2025, 4))
WINTER = [1924,1928,1932,1936] + list(range(1948, 1993, 4)) + list(range(1994, 2027, 4))

def get(url):
    for i in range(5):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
                return r.read().decode('utf-8')
        except Exception as e:
            print('retry', url, e); time.sleep(5 * (i + 1))
    raise SystemExit('failed ' + url)

def tables():
    path = os.path.join(C, 'oly_tables.json')
    out = json.load(open(path)) if os.path.exists(path) else {}
    for season, years in (('Summer', SUMMER), ('Winter', WINTER)):
        for y in years:
            key = f'{y} {season}'
            if key in out: continue
            t = get('https://en.wikipedia.org/w/index.php?' + urllib.parse.urlencode({'title': f'{y} {season} Olympics medal table', 'action': 'raw'}))
            m = re.search(r'\{\{\s*Medals table', t, re.I)
            if not m: print('NO TABLE', key); continue
            i, d = m.start(), 0
            while True:  # konec šablony podle vyvážených závorek
                if t.startswith('{{', i): d += 1; i += 2
                elif t.startswith('}}', i):
                    d -= 1; i += 2
                    if d == 0: break
                else: i += 1
            body = t[m.start():i]
            med = {}
            for kind, noc, v in re.findall(r'\|\s*(gold|silver|bronze)_([A-Z0-9]{3})\s*=\s*(\d+)', body):
                med.setdefault(noc, [0, 0, 0])['gold silver bronze'.split().index(kind)] = int(v)
            host = re.findall(r'host_([A-Z0-9]{3})\s*=\s*yes', body)
            out[key] = {'medals': med, 'host': host}
            print(key, len(med), host)
            json.dump(out, open(path, 'w'), ensure_ascii=False, indent=0)
            time.sleep(1.5)

def nocs():
    path = os.path.join(C, 'oly_nocs.json')
    if os.path.exists(path): return
    q = '''SELECT ?ioc ?c ?cs ?en ?coord ?ccoord WHERE {
      ?c wdt:P984 ?ioc .
      OPTIONAL { ?c wdt:P36 ?cap . ?cap wdt:P625 ?coord }
      OPTIONAL { ?c wdt:P625 ?ccoord }
      OPTIONAL { ?c rdfs:label ?cs FILTER(lang(?cs)='cs') }
      OPTIONAL { ?c rdfs:label ?en FILTER(lang(?en)='en') }
    }'''
    t = get('https://query.wikidata.org/sparql?' + urllib.parse.urlencode({'query': q, 'format': 'json'}))
    rows = json.loads(t)['results']['bindings']
    out = {}
    for r in rows:
        v = {k: r[k]['value'] for k in r}
        out.setdefault(v['ioc'], []).append(v)
    json.dump(out, open(path, 'w'), ensure_ascii=False, indent=0)
    print('nocs', len(out))

if __name__ == '__main__':
    nocs(); tables()
