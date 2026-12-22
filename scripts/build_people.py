"""Vrstva Osobnosti: z scripts/cache/people_raw.json (fetch_people.py) sestaví
data/layers/people.json. Obor se určí z povolání (P106) podle nadtříd ve Wikidatech."""
import hashlib, json, os, re, time, urllib.parse, urllib.request
UA = {'User-Agent': 'history-globe-builder/1.0'}
HERE = os.path.dirname(os.path.abspath(__file__)); DATA = os.path.join(HERE, '..', 'data')
RAW = json.load(open(os.path.join(HERE, 'cache', 'people_raw.json')))
OCC = os.path.join(HERE, 'cache', 'people_occ.json'); PLC = os.path.join(HERE, 'cache', 'people_places_en.json')
def sp(q):
    for k in range(8):
        try:
            req = urllib.request.Request('https://query.wikidata.org/sparql', data=urllib.parse.urlencode({'query': q, 'format': 'json'}).encode(), headers=UA)
            with urllib.request.urlopen(req, timeout=120) as r: return json.loads(r.read().decode())['results']['bindings']
        except Exception as e: print('retry', e, flush=True); time.sleep(10 * (k + 1))
    raise SystemExit('failed')
Q = lambda u: u.rsplit('/', 1)[1]
# obory: klíčové třídy povolání (pořadí = přednost při shodě)
GROUPS = {
    'pol':  ('Vládci a politici', 'Rulers and politicians', '#8e5cc8', ['Q82955', 'Q116', 'Q2304859', 'Q30461', 'Q48352', 'Q372436', 'Q193391', 'Q1097498', 'Q16533', 'Q40348']),
    'mil':  ('Vojevůdci', 'Military leaders', '#d64541', ['Q47064', 'Q189290', 'Q1402561', 'Q4991371']),
    'sci':  ('Věda a vynálezy', 'Science and invention', '#0e9fb3', ['Q901', 'Q170790', 'Q205375', 'Q81096', 'Q39631', 'Q169470', 'Q593644', 'Q864503', 'Q11063']),
    'phi':  ('Filozofie a víra', 'Philosophy and faith', '#b8860b', ['Q4964182', 'Q1234713', 'Q42603', 'Q432386', 'Q15995642', 'Q250867', 'Q611644', 'Q19546', 'Q2259532']),
    'exp':  ('Objevitelé a cestovatelé', 'Explorers and travellers', '#17a37a', ['Q11900058', 'Q11631', 'Q2095549', 'Q1107149', 'Q19274']),
    'lit':  ('Literatura', 'Literature', '#c2549d', ['Q36180', 'Q49757', 'Q6625963', 'Q214917', 'Q4853732', 'Q1930187']),
    'art':  ('Výtvarné umění a architektura', 'Visual arts and architecture', '#e07b28', ['Q1028181', 'Q1281618', 'Q42973', 'Q33231']),
    'mus':  ('Hudba', 'Music', '#3b6fd6', ['Q639669', 'Q36834', 'Q177220', 'Q158852', 'Q488205', 'Q753110']),
    'film': ('Film a zábava', 'Film and entertainment', '#6b4f2a', ['Q33999', 'Q2526255', 'Q245068', 'Q3282637', 'Q947873', 'Q2405480']),
    'spo':  ('Sport', 'Sport', '#0a7cc4', ['Q2066131', 'Q937857', 'Q50995749']),
    'bus':  ('Podnikání', 'Business', '#2b2b2b', ['Q43845', 'Q131524', 'Q806798']),
}
occ = json.load(open(OCC)) if os.path.exists(OCC) else {}
allocc = sorted({o for v in RAW.values() for o in v['occ']} - set(occ))
for i in range(0, len(allocc), 150):
    b = ' '.join('wd:' + o for o in allocc[i:i + 150])
    keys = ' '.join('wd:' + k for g in GROUPS.values() for k in g[3])
    for o in allocc[i:i + 150]: occ.setdefault(o, [])
    for r in sp('SELECT ?o ?k WHERE { VALUES ?o { %s } VALUES ?k { %s } ?o wdt:P279* ?k }' % (b, keys)):
        occ[Q(r['o']['value'])].append(Q(r['k']['value']))
    json.dump(occ, open(OCC, 'w'))
    print('occ', i, len(allocc), flush=True)
# obor podle anglického popisu ve Wikidatech (první nalezené klíčové slovo), povolání jsou až záloha
KW = {
 'pol': 'politician president prime minister king queen emperor empress monarch pharaoh sultan statesman stateswoman ruler chancellor dictator revolutionary activist tsar czar tsarina shah caliph khan duke duchess prince princess diplomat consort regent leader governor senator first lady royal noble nobleman noblewoman lawyer jurist count countess',
 'mil': 'general military admiral commander soldier conqueror warlord samurai marshal warrior officer',
 'sci': 'scientist physicist chemist mathematician astronomer biologist inventor engineer physician economist naturalist botanist geologist psychologist psychoanalyst sociologist programmer historian geographer linguist polymath anthropologist archaeologist zoologist geneticist neurologist surgeon computer',
 'phi': 'philosopher theologian saint pope prophet religious nun monk priest bishop archbishop cardinal preacher mystic rabbi apostle martyr guru imam reformer deity god goddess patriarch',
 'exp': 'explorer navigator astronaut cosmonaut aviator aviatrix traveler traveller circumnavigator',
 'lit': 'writer novelist poet poetess playwright dramatist author essayist journalist screenwriter',
 'art': 'painter sculptor architect artist photographer illustrator cartoonist designer animator printmaker',
 'mus': 'composer singer musician rapper pianist guitarist violinist conductor band songwriter drummer',
 'film': 'actor actress filmmaker director comedian model television youtuber presenter entertainer',
 'spo': 'footballer player athlete boxer tennis cyclist racing swimmer sprinter skier gymnast wrestler runner golfer coach racer jockey',
 'bus': 'businessman businesswoman entrepreneur merchant industrialist investor banker magnate businessperson',
}
KWR = sorted(((w, g) for g, ws in KW.items() for w in ws.split()), key=lambda x: -len(x[0]))
KWRE = re.compile(r'\b(' + '|'.join(re.escape(w) for w, _ in KWR) + r')s?\b', re.I)
KWG = {w: g for w, g in KWR}
def group_desc(de):
    de = re.sub(r'secretary[- ]general|general secretary|attorney general|governor[- ]general', 'politician', de or '', flags=re.I)
    m = KWRE.search(de)
    return KWG[m.group(1).lower()] if m else None
OVR = {'Q9458': 'phi', 'Q5816': 'pol', 'Q1254': 'pol', 'Q15031': 'pol', 'Q36812': 'pol'}
DROP = {'Q44220'}  # nezařazovat  # ruční opravy oboru: Q -> skupina
K2G = {k: g for g, v in GROUPS.items() for k in v[3]}
ORDER = list(GROUPS)
def group(p):
    votes = {}
    for o in set(p['occ']):
        for g in {K2G[k] for k in occ.get(o, []) if k in K2G}: votes[g] = votes.get(g, 0) + 1
    if not votes: return None
    # obor s větší vahou vyhrává i s menším počtem povolání (politik, který psal, zůstane politikem)
    return max(votes, key=lambda g: (W.get(g, 1) * votes[g] ** 0.5, -ORDER.index(g)))
W = {'pol': 2, 'mil': 1.7, 'phi': 1.8, 'exp': 1.6, 'sci': 1.1, 'art': 1.5, 'mus': 1.2, 'lit': 0.9, 'film': 0.8, 'spo': 1.6, 'bus': 0.6}
def year(t, pr):
    if not t: return None
    m = re.match(r'([+-]?)(\d+)-', t.lstrip('+'))
    y = int(re.match(r'-?\d+', t.lstrip('+')).group(0))
    return y if y != 0 else 1
def coord(c):
    m = re.match(r'Point\(([-\d.e]+) ([-\d.e]+)\)', c or '')
    return (round(float(m.group(1)), 3), round(float(m.group(2)), 3)) if m else None
# anglické názvy míst
plc = json.load(open(PLC)) if os.path.exists(PLC) else {}
places = sorted({x[0] for v in RAW.values() for x in [v.get('bp'), v.get('dp')] if x} - set(plc))
for i in range(0, len(places), 300):
    for q in places[i:i + 300]: plc.setdefault(q, '')
    for r in sp('SELECT ?p ?l WHERE { VALUES ?p { %s } ?p rdfs:label ?l FILTER(lang(?l)="en") }' % ' '.join('wd:' + q for q in places[i:i + 300])):
        plc[Q(r['p']['value'])] = r['l']['value']
    json.dump(plc, open(PLC, 'w'), ensure_ascii=False)
MUL = os.path.join(HERE, 'cache', 'people_mul.json')
mul = json.load(open(MUL)) if os.path.exists(MUL) else {}
need = [q for q, p in RAW.items() if not (p.get('lc') and p.get('le')) and q not in mul]
for i in range(0, len(need), 300):
    for q in need[i:i + 300]: mul[q] = ''
    for r in sp('SELECT ?p ?l WHERE { VALUES ?p { %s } ?p rdfs:label ?l FILTER(lang(?l)="mul") }' % ' '.join('wd:' + q for q in need[i:i + 300])):
        mul[Q(r['p']['value'])] = r['l']['value']
    json.dump(mul, open(MUL, 'w'), ensure_ascii=False)
md5 = lambda f: hashlib.md5(f.replace(' ', '_').encode()).hexdigest()[:2]
items, skipped = [], 0
for q, p in RAW.items():
    b, d = year(p.get('b'), p.get('bpr')), year(p.get('d'), p.get('dpr'))
    place = p.get('bp') or p.get('dp') or (p['wp'][0] if p.get('wp') else None)
    c = coord(place[2]) if place else None
    g = group_desc(p.get('de')) or group(p)
    if q in DROP: skipped += 1; continue
    if b is None or not c or not g or b > 2008 or (d is not None and d < b): skipped += 1; continue
    lc, le = p.get('lc') or mul.get(q) or p.get('le'), p.get('le') or mul.get(q) or p.get('lc')
    if not lc: skipped += 1; continue
    g = OVR.get(q, g)
    img = urllib.parse.unquote(p['img'].rsplit('/', 1)[1]) if p.get('img') else ''
    bp, dp = p.get('bp'), p.get('dp')
    items.append([q, lc, le, b, d, c[0], c[1], p['sl'], g, p.get('dc') or '', p.get('de') or '', p.get('ac') or '', p.get('ae') or '',
                  img, md5(img) if img else '', bp[1] or plc.get(bp[0], '') if bp else '', plc.get(bp[0], '') if bp else '',
                  dp[1] or plc.get(dp[0], '') if dp else '', plc.get(dp[0], '') if dp else '', 0 if place is bp else 1])
items.sort(key=lambda x: -x[7])
L = {'id': 'people', 'name': 'Osobnosti', 'from': -3000,
     'desc': 'Nejznámější lidé dějin podle počtu jazykových verzí Wikipedie, které o nich mají článek. Puntík je v místě narození a svítí po dobu dospělého života.',
     'desc_en': 'The best-known people in history by the number of Wikipedia language editions with an article about them. The dot is at the birthplace and shows during their adult life.',
     'source': 'Wikidata (CC0): lidé s články alespoň v 60 jazycích, data narození a úmrtí, místo narození, povolání.',
     'source_en': 'Wikidata (CC0): people with articles in at least 60 languages, dates of birth and death, birthplace, occupation.',
     'groups': {g: {'name': v[0], 'name_en': v[1], 'color': v[2]} for g, v in GROUPS.items()},
     'cols': ['q', 'n', 'n_en', 'b', 'd', 'lon', 'lat', 'sl', 'g', 'desc', 'desc_en', 'cs', 'en', 'img', 'imgh', 'bp', 'bp_en', 'dp', 'dp_en', 'at'],
     'people': items}
json.dump(L, open(os.path.join(DATA, 'layers', 'people.json'), 'w'), ensure_ascii=False, separators=(',', ':'))
from collections import Counter
print('people', len(items), 'skipped', skipped, Counter(x[8] for x in items))
