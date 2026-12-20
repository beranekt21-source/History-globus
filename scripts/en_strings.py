"""Vypíše texty z datových vrstev, které je potřeba přeložit do angličtiny
(scripts/preklady/en/<vrstva>.txt: číslo TAB český text)."""
import json, glob, os, re, sys
HERE = os.path.dirname(__file__)
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, 'preklady', 'en')
os.makedirs(OUT, exist_ok=True)
SKIP_KEYS = {'id', 'key', 'g', 'c', 's', 'h', 'cs', 'en', 'src'}
def want(s):
    if len(s) < 2 or not re.search(r'[A-Za-zÀ-ž]', s): return False
    if re.fullmatch(r'[a-z0-9_\-]+', s): return False  # identifikátory
    if re.fullmatch(r'[A-Z0-9]{2,4}', s): return False  # kódy zemí
    if s.startswith(('#', 'http')): return False  # barvy a odkazy
    return True
def strings(d):
    out = []
    def walk(x, k=''):
        if isinstance(x, dict):
            for kk, v in x.items():
                if kk not in SKIP_KEYS: walk(v, kk)
        elif isinstance(x, list):
            for v in x: walk(v, k)
        elif isinstance(x, str) and want(x) and x not in seen: seen.add(x); out.append(x)
    seen = set(); walk(d); return out
files = sorted(glob.glob(os.path.join(HERE, '..', 'data', 'layers', '*.json'))) + [os.path.join(HERE, '..', 'data', 'types.json')]
for f in files:
    name = os.path.basename(f)[:-5]
    S = strings(json.load(open(f)))
    with open(os.path.join(OUT, name + '.txt'), 'w') as o:
        for i, s in enumerate(S): o.write(f'{i}\t{s}\n')
    print(name, len(S), sum(map(len, S)))
