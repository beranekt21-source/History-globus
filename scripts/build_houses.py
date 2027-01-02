"""Vrstva Vládnoucí rody (data/layers/houses.json) z houses_curated.py, ve formátu vrstvy bodů.
Každý úsek vlády rodu v jedné zemi je bod v sídle panovníka, vidět po dobu vlády; barva = rod."""
import json, os
from houses_curated import DYN, REALMS, RULE
HERE = os.path.dirname(os.path.abspath(__file__)); DATA = os.path.join(HERE, '..', 'data')
COLS = ['q', 'n', 'n_en', 'y', 'e', 'lon', 'lat', 'sl', 'g', 'desc', 'desc_en', 'cs', 'en', 'img', 'imgh', 'au', 'kind', 'kind_en', 'pl', 'pl_en', 'at', 'bpl', 'wq', 'c', 'par']
# váha bodu: čím víc zemí rod v dějinách držel, tím výš v seznamech a popiscích
spread = {}
for r in RULE: spread.setdefault(r[1], set()).add(r[0])
items = []
for realm, dyn, y0, y1, t, t_en in RULE:
    rc, re_, seats = REALMS[realm]
    d = DYN[dyn]
    # rozdělit úsek podle změn sídla panovníka
    cuts = [s for s in seats if y0 < s[0] < y1]
    start = max([s for s in seats if s[0] <= y0] or [seats[0]], key=lambda s: s[0])
    segs, cur = [], (y0, start)
    for s in cuts: segs.append((cur[0], s[0] - 1, cur[1])); cur = (s[0], s)
    segs.append((cur[0], y1, cur[1]))
    for a, b, s in segs:
        items.append([f'{realm}-{dyn}-{a}', f'{rc}: {d[0]}', f'{re_}: {d[1]}', a, b, s[1], s[2], 50 + 12 * len(spread[dyn]) + min(30, (b - a) / 10), dyn,
                      t, t_en, d[3], d[4], '', '', [], rc, re_, '', '', 0, '', '', 0, ''])
# stejná barva u rodů, které vládly ve stejné době, by se pletla: druhému posunout odstín
import colorsys
span = {}
for r in RULE: a0, b0 = span.get(r[1], (9999, -9999)); span[r[1]] = (min(a0, r[2]), max(b0, r[3]))
used = []
for k in [k for k in DYN if k in spread]:
    c = DYN[k][2]
    while any(c == uc and span[k][0] <= span[uk][1] and span[uk][0] <= span[k][1] for uk, uc in used):
        h, l, s_ = colorsys.rgb_to_hls(*(int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)))
        c = '#' + ''.join(f'{round(v * 255):02x}' for v in colorsys.hls_to_rgb((h + 0.07) % 1, l, s_))
    used.append((k, c)); DYN[k] = DYN[k][:2] + (c,) + DYN[k][3:]
groups = {k: {'name': v[0], 'name_en': v[1], 'color': v[2], 'shape': 'dot', 'range': True, 'verb': ['vládli', 'ruled'], 'aul': ['', ''], 'pll': ['', '']} for k, v in DYN.items() if k in spread}
L = {'id': 'houses', 'from': min(i[3] for i in items), 'cols': COLS, 'works': sorted(items, key=lambda x: -x[7]), 'groups': groups, 'legendNow': True, 'labG': True, 'hs': True, 'rs': 1.25,
     'name': 'Vládnoucí rody', 'name_en': 'Ruling houses',
     'legend': 'Puntík v sídle panovníka = rod, který v zemi právě vládne. Stejná barva = stejný rod v různých zemích. V legendě jsou rody, které vládnou v tomto období.',
     'legend_en': 'Dot at the ruler\'s seat = the house ruling the country at the time. The same colour = the same house in different countries. The legend lists the houses ruling in this period.',
     'desc': 'Které rody vládly hlavním zemím Evropy a Asie: stejná barva ukazuje, kde všude rod zároveň vládl (Habsburkové, Jagellonci, Lucemburkové…).',
     'desc_en': 'Which houses ruled the main countries of Europe and Asia: the same colour shows everywhere a house ruled at once (Habsburgs, Jagiellonians, Luxembourgs…).',
     'source': 'Sestaveno podle Wikipedie (seznamy panovníků jednotlivých zemí). Krátká mezivládí a sporní vzdorokrálové vynecháni.',
     'source_en': 'Compiled from Wikipedia (lists of monarchs of each country). Short interregna and disputed rival kings are left out.'}
json.dump(L, open(os.path.join(DATA, 'layers', 'houses.json'), 'w'), ensure_ascii=False, separators=(',', ':'))
print('houses', len(items), 'dynasties', len(groups))
