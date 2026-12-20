"""Sestaví anglická data pro verzi Globe in Time do data/en/:
- layers/<vrstva>.json a types.json: kopie vrstev s texty přeloženými podle
  scripts/preklady/en/<vrstva>.txt + .en.txt (řádek "číslo TAB text", "=" = beze změny),
- events.json: {id: [anglický název, anglický popis]} z Wikidat (cache/en_wd.json),
- extracts.json: úvodní úryvky z anglické Wikipedie (cache/en_ex.json)."""
import json, glob, os, re, sys
sys.path.insert(0, os.path.dirname(__file__))
HERE = os.path.dirname(os.path.abspath(__file__)); DATA = os.path.join(HERE, '..', 'data')
P = os.path.join(HERE, 'preklady', 'en'); OUT = os.path.join(DATA, 'en')
os.makedirs(os.path.join(OUT, 'layers'), exist_ok=True)
SKIP_KEYS = {'id', 'key', 'g', 'c', 's', 'h', 'cs', 'en', 'src'}

def table(name):
    src = dict(l.rstrip('\n').split('\t', 1) for l in open(os.path.join(P, name + '.txt')) if '\t' in l)
    dst = dict(l.rstrip('\n').split('\t', 1) for l in open(os.path.join(P, name + '.en.txt')) if '\t' in l)
    if src.keys() != dst.keys(): raise SystemExit(f'{name}: počty řádků nesedí')
    return {s: (s if dst[i].strip() == '=' else dst[i].strip()) for i, s in src.items()}

def tr(x, m, k=''):
    if isinstance(x, dict): return {kk: (v if kk in SKIP_KEYS else tr(v, m, kk)) for kk, v in x.items()}
    if isinstance(x, list): return [tr(v, m, k) for v in x]
    if isinstance(x, str): return m.get(x, x)
    return x

def dump(o, p): json.dump(o, open(p, 'w'), ensure_ascii=False, separators=(',', ':'))

for f in sorted(glob.glob(os.path.join(DATA, 'layers', '*.json'))) + [os.path.join(DATA, 'types.json')]:
    name = os.path.basename(f)[:-5]
    m = table(name)
    if name == 'olympics': m['SSSR'] = 'Soviet Union'  # kód-like zkratka, kterou en_strings.py přeskočil
    dump(tr(json.load(open(f)), m), os.path.join(OUT, 'layers' if name != 'types' else '', name + '.json'))

def load(p): return json.load(open(p)) if os.path.exists(p) else {}
ev = json.load(open(os.path.join(DATA, 'events.json')))
wd = load(os.path.join(HERE, 'cache', 'en_wd.json'))
OWN = {'tech:Radiojournal': ['Radiojournal – broadcasting in Czechoslovakia', 'regular broadcasts from a tent in Kbely, one of the first in Europe']}
E = {}
for r in ev:
    q = r[0]
    if q in OWN: E[q] = OWN[q]; continue
    lab, desc = wd.get(q, ['', ''])
    if not lab or re.fullmatch(r'Q\d+', lab): lab = r[12] or r[2]
    lab = lab[:1].upper() + lab[1:]
    E[q] = [lab, desc]
dump(E, os.path.join(OUT, 'events.json'))

def trim(t, n=600):
    t = re.sub(r'\s*\([^()]*\)', lambda m: '' if re.search(r'[/ˈ]|pronounced|listen|born|died|lit\.', m.group(0)) else m.group(0), t)
    t = re.sub(r'\s+', ' ', t.split('\n')[0]).strip()
    if len(t) <= n: return t
    cut = t[:n]; i = max(cut.rfind('. '), cut.rfind('! '), cut.rfind('? '))
    return cut[:i + 1] if i > 150 else cut.rsplit(' ', 1)[0] + '…'
ex = load(os.path.join(HERE, 'cache', 'en_ex.json'))
X = {q: trim(t) for q, t in ex.items() if t and len(t) > 40}
dump(X, os.path.join(OUT, 'extracts.json'))
print('events', len(E), 'extracts', len(X))
