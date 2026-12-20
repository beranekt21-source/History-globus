"""Videa k událostem a olympijským hrám z Wikidat (vlastnost P10 = video).
Jen soubory z Wikimedia Commons (svobodné licence). Výsledek: data/media.json
{"ev": {Q: [[soubor, md5 prefix], ...]}, "oly": {"anthem": [[soubor, md5 prefix]], "2012L": [...]}}.
Syrová data z Wikidat jsou v scripts/cache/media_raw.json (znovu stáhnout: --refresh).
Některá videa ve Wikidatech k události nepatří nebo jsou příliš drastická – ta vyřazuje BLOCK."""
import hashlib, json, os, sys, time, urllib.parse, urllib.request
UA = {'User-Agent': 'history-globe-builder/1.0'}
HERE = os.path.dirname(os.path.abspath(__file__)); DATA = os.path.join(HERE, '..', 'data')
def sparql(q):
    for k in range(8):
        try:
            req = urllib.request.Request('https://query.wikidata.org/sparql', data=urllib.parse.urlencode({'query': q, 'format': 'json'}).encode(), headers=UA)
            with urllib.request.urlopen(req, timeout=120) as r: return json.loads(r.read().decode())['results']['bindings']
        except Exception as e: print('retry', e, flush=True); time.sleep(15 * (k + 1))
    raise SystemExit('failed')
def fname(url): return urllib.parse.unquote(url.rsplit('/', 1)[1])
ok = lambda f: f.lower().endswith(('.webm', '.ogv', '.ogg', '.mp4'))
RAW = os.path.join(HERE, 'cache', 'media_raw.json')
ev = json.load(open(os.path.join(DATA, 'events.json')))
ids = [r[0] for r in ev if r[0].startswith('Q')]
if os.path.exists(RAW) and '--refresh' not in sys.argv:
    E = json.load(open(RAW))['ev']
else:
  E = {}
  for i in range(0, len(ids), 400):
      b = ids[i:i + 400]
      for r in sparql('SELECT ?i ?v WHERE { VALUES ?i { %s } ?i wdt:P10 ?v }' % ' '.join('wd:' + x for x in b)):
          q, f = r['i']['value'].rsplit('/', 1)[1], fname(r['v']['value'])
          if ok(f) and f not in E.setdefault(q, []): E[q].append(f)
      print('ev', i, len(E), flush=True); time.sleep(1)
  json.dump({'ev': E}, open(RAW, 'w'), ensure_ascii=False)
BLOCK = ['tortoises', 'Apache-killing', 'attacking civilians', 'Brian Thompson', 'Vegas Shooting', 'CollateralMurder', 'pager explosion',
         'Latarnie', 'Естердов', 'MOESM1', 'Poulpevolant', 'Yamas snipers', 'Lethal Kinetic Strike', 'Ukrainian police enters Bucha',
         'Shajareh Tayyebeh', 'SoI-War 24-02-29']
BLOCK_PAIR = {('Q164348', '1956-11-01 War in Egypt.ogv'), ('Q192055', '1937-12-12 Bombing of USS Panay.ogv'), ('Q748780', '1947-01-16 New Head Of Church Installed.ogv')}
md5 = lambda f: hashlib.md5(f.replace(' ', '_').encode()).hexdigest()[:2]
E = {q: [[f, md5(f)] for f in v if not any(b in f for b in BLOCK) and (q, f) not in BLOCK_PAIR][:3] for q, v in E.items()}
E = {q: v for q, v in E.items() if v}
# olympijské hry: ve Wikidatech k jednotlivým ročníkům skoro žádná vhodná videa nejsou,
# proto ke všem hrám olympijská hymna (Spyros Samaras, 1896, volné dílo) a k 2012 štafeta s ohněm
O = {'anthem': [['Olympic Anthem.ogg', md5('Olympic Anthem.ogg'), 'a']],  # 'a' = zvuk
     '2012L': [['Olympic torch crossing Monnow Bridge, Monmouth.ogv', md5('Olympic torch crossing Monnow Bridge, Monmouth.ogv')]]}
json.dump({'ev': E, 'oly': O}, open(os.path.join(DATA, 'media.json'), 'w'), ensure_ascii=False, separators=(',', ':'))
print('events with video', len(E), 'olympics', len(O), sorted(O))
