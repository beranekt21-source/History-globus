"""Vrstva Stavby a díla: z scripts/cache/works_raw.json (fetch_works.py) sestaví data/layers/works.json."""
import hashlib, json, os, re, urllib.parse
HERE = os.path.dirname(os.path.abspath(__file__)); DATA = os.path.join(HERE, '..', 'data')
R = json.load(open(os.path.join(HERE, 'cache', 'works_raw.json')))
GROUPS = {
    'sac': ('Chrámy a kláštery', 'Temples, churches and monasteries', '#b8860b'),
    'cas': ('Hrady, zámky a pevnosti', 'Castles, palaces and fortresses', '#8e5cc8'),
    'anc': ('Památky a archeologická místa', 'Monuments and archaeological sites', '#a0522d'),
    'eng': ('Mosty, věže a stavby techniky', 'Bridges, towers and engineering', '#0e9fb3'),
    'bld': ('Další stavby', 'Other buildings', '#6b7b8c'),
    'paint': ('Obrazy', 'Paintings', '#e07b28'),
    'sculp': ('Sochy', 'Sculptures', '#7a6a58'),
    'lit': ('Literatura', 'Literature', '#c2549d'),
    'mus': ('Hudba', 'Music', '#3b6fd6'),
    'film': ('Film', 'Film', '#2b2b2b'),
}
BUILD = {'sac', 'cas', 'anc', 'eng', 'bld'}
def year(t):
    if not t: return None
    y = int(re.match(r'[+-]?\d+', t[0]).group(0))
    return y if y != 0 else 1
def coord(c):
    m = re.match(r'Point\(([-\d.e]+) ([-\d.e]+)\)', c or '')
    return (round(float(m.group(1)), 3), round(float(m.group(2)), 3)) if m else None
BAD = set(['Q103377', 'Q1190403', 'Q131301', 'Q134528', 'Q134735', 'Q134762', 'Q13498', 'Q13666', 'Q13670', 'Q13678', 'Q1524', 'Q152449', 'Q158491', 'Q167677', 'Q16869', 'Q170244', 'Q170456', 'Q200441', 'Q29962', 'Q3138', 'Q3766', 'Q37819', 'Q39971', 'Q4120832', 'Q5687', 'Q650981', 'Q71719', 'Q844930', 'Q85', 'Q87', 'Q924174'])  # ruční vyřazení: dnešní města, příroda a omyly třídění
md5 = lambda f: hashlib.md5(f.replace(' ', '_').encode()).hexdigest()[:2]
items, skip = [], 0
for q, (g, sl) in R['sel'].items():
    if q in BAD: skip += 1; continue
    o = R['items'].get(q)
    if not o: skip += 1; continue
    if g in BUILD: y = year(o.get('d')) or year(o.get('open'))
    else: y = year(o.get('pub')) or year(o.get('d'))
    if y is None or y > 2026: skip += 1; continue
    if g == 'mus' and y > 1950 and sl < 45: skip += 1; continue  # písní je moc, jen nejznámější
    au = list(o.get('au', {}).items())
    # u děl autor (ne architekt); u staveb architekt
    au = [a for a in au if (a[1][4] == 'P84') == (g in BUILD)] or ([] if g in BUILD else au)
    c, at = None, 0
    if g in BUILD: c = coord(o.get('c'))
    else:
        for k, v in ((0, (o.get('made') or [None, None])[1]), (1, next((a[1][2] for a in au if a[1][2]), None)), (2, (o.get('coll') or [None, None])[1]), (2, (o.get('loc') or [None, None])[1]), (0, o.get('c'))):
            c = coord(v)
            if c: at = k; break
    if not c: skip += 1; continue
    lc, le = o.get('lc') or o.get('le'), o.get('le') or o.get('lc')
    if not lc: skip += 1; continue
    end = year(o.get('end')) if g in BUILD else None
    img = urllib.parse.unquote(o['img'].rsplit('/', 1)[1]) if o.get('img') else ''
    place = o.get('coll') or o.get('loc') if g not in BUILD else None
    kind = o.get('kind') or [None, None]
    authors = [[a, v[0] or v[1] or '', v[1] or v[0] or ''] for a, v in au[:3]]
    bpl = next((a[1][3] for a in au if a[1][3]), '') if at == 1 else ''
    items.append([q, lc, le, y, end, c[0], c[1], sl, g, o.get('dc') or '', o.get('de') or '', o.get('ac') or '', o.get('ae') or '',
                  img, md5(img) if img else '', authors, kind[0] or kind[1] or '', kind[1] or kind[0] or '',
                  (place[2] or place[3] or '') if place else '', (place[3] or place[2] or '') if place else '', at, bpl])
items.sort(key=lambda x: -x[7])
L = {'id': 'works', 'from': min(x[3] for x in items),
     'desc': 'Slavné stavby a umělecká díla podle počtu jazykových verzí Wikipedie. Stavby jsou na svém místě od roku vzniku (do zániku), díla se ukazují v době, kdy vznikla.',
     'desc_en': 'Famous buildings and works of art by the number of Wikipedia language editions. Buildings stand at their site from when they were built (until destroyed); works appear at the time they were made.',
     'source': 'Wikidata (CC0): stavby se souřadnicemi a datem vzniku (článek alespoň ve 35 jazycích), obrazy, sochy, literatura, hudba a filmy.',
     'source_en': 'Wikidata (CC0): buildings with coordinates and an inception date (articles in at least 35 languages), paintings, sculptures, literature, music and films.',
     'groups': {g: {'name': v[0], 'name_en': v[1], 'color': v[2], 'build': g in BUILD} for g, v in GROUPS.items()},
     'cols': ['q', 'n', 'n_en', 'y', 'e', 'lon', 'lat', 'sl', 'g', 'desc', 'desc_en', 'cs', 'en', 'img', 'imgh', 'au', 'kind', 'kind_en', 'pl', 'pl_en', 'at', 'bpl'],
     'works': items}
json.dump(L, open(os.path.join(DATA, 'layers', 'works.json'), 'w'), ensure_ascii=False, separators=(',', ':'))
from collections import Counter
print('works', len(items), 'skip', skip, Counter(x[8] for x in items))
