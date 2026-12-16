# Řady obyvatel dnešních zemí (Gapminder od 1800, dříve dopočteno z regionů v data/layers/population.json) -> data/popdensity.json
import json, math, csv
P = json.load(open('/home/user/history-globus/data/layers/population.json'))
reg = {r['n']: r for r in P['regions']}
RN = list(reg)
M = {
 'Čína': 'chn twn hkg mac mng', 'Indický subkontinent': 'ind pak bgd npl btn lka mdv', 'Japonsko': 'jpn', 'Korea': 'kor prk',
 'Pevninská jihovýchodní Asie': 'mmr tha lao khm vnm', 'Ostrovní jihovýchodní Asie': 'idn phl mys sgp brn tls',
 'Střední Asie a Afghánistán': 'kaz uzb tkm kgz tjk afg', 'Írán': 'irn', 'Mezopotámie a Levanta': 'irq syr lbn isr pse jor',
 'Arabský poloostrov': 'sau yem omn are qat bhr kwt', 'Anatolie (Turecko)': 'tur cyp', 'Kavkaz': 'geo arm aze', 'Egypt': 'egy',
 'Maghreb a Libye': 'mar dza tun lby esh', 'Súdán a Čad': 'sdn ssd tcd',
 'Západní Afrika': 'nga gha civ sen mli bfa ner gin sle lbr tgo ben gmb gnb mrt cpv',
 'Etiopie a Africký roh': 'eth eri dji som', 'Střední Afrika': 'cod cog caf cmr gab gnq stp ago',
 'Východní Afrika': 'ken uga tza rwa bdi', 'Jižní Afrika a Madagaskar': 'zaf nam bwa zwe zmb moz mwi lso swz mdg mus com syc',
 'Itálie': 'ita mlt smr', 'Francie': 'fra mco and', 'Pyrenejský poloostrov': 'esp prt', 'Britské ostrovy': 'gbr irl',
 'Německo, Rakousko, Švýcarsko a Benelux': 'deu aut che bel nld lux lie', 'České země': 'cze', 'Polsko': 'pol',
 'Uhersko (Maďarsko a Slovensko)': 'hun svk', 'Balkán a Řecko': 'grc bgr rou srb hrv bih mne mkd alb svn',
 'Skandinávie a Finsko': 'swe nor dnk fin isl', 'Evropské Rusko, Ukrajina, Bělorusko a Pobaltí': 'ukr blr est lva ltu mda',
 'Severní Amerika (USA a Kanada)': 'usa can grl', 'Mexiko, Střední Amerika a Karibik': 'mex gtm blz hnd slv nic cri pan cub hti dom jam bhs pri tto brb lca vct grd atg dma kna',
 'Andy': 'per bol ecu col chl ven', 'Brazílie a východ Jižní Ameriky': 'bra arg ury pry guy sur', 'Austrálie a Oceánie': 'aus nzl png fji slb vut ncl wsm ton kir fsm mhl plw nru tuv',
}
cmap = {}
for r, s in M.items():
    assert r in reg, r
    for c in s.split(): cmap[c] = [r]
cmap['rus'] = ['Evropské Rusko, Ukrajina, Bělorusko a Pobaltí', 'Sibiř a ruský Dálný východ']
G = json.load(open('gmpop.json')); codes = G['codes']
ent = {r['country']: r for r in csv.DictReader(open('gm/ddf--entities--geo--country.csv'))}
def nearest(c):
    e = ent[c]; la, lo = float(e['latitude'] or 0), float(e['longitude'] or 0)
    return [min(RN, key=lambda n: (reg[n]['lat']-la)**2 + (reg[n]['lon']-lo)**2)]
for c in codes:
    if c not in cmap: cmap[c] = nearest(c); print('nearest', c, ent[c]['name'], cmap[c][0])
def interp(series, y):
    s = series
    if y <= s[0][0]: return s[0][1]
    for (a, va), (b, vb) in zip(s, s[1:]):
        if a <= y <= b:
            t = (y - a) / (b - a); return math.exp(math.log(max(va,1e-6)) * (1-t) + math.log(max(vb,1e-6)) * t)
    return s[-1][1]
ry = sorted({y for r in P['regions'] for y, _ in r['p'] if y < 1800})
Y = ry + list(range(1800, 2021, 10)) + [2024]
out = []
for c in codes:
    rs = cmap[c]; R = lambda y: sum(interp(reg[n]['p'], y) for n in rs)
    p18 = G['pop'][c]['1800']
    row = []
    for y in Y:
        v = p18 * R(y) / R(1800) if y < 1800 else G['pop'][c][str(y)]
        row.append(round(v / 1000))  # v tisících
    out.append(row)
F = json.load(open('fracs.json'))
assert F['codes'] == codes
# kontrola: součet světa
for i, y in enumerate(Y):
    if y in (-3000, -1000, 1, 1000, 1500, 1700, 1800, 1900, 2024): print(y, round(sum(r[i] for r in out) / 1000), 'mil.')
json.dump({'years': Y, 'codes': codes, 'pop': out, 'borders': F['borders']}, open('density.json', 'w'), separators=(',', ':'))
