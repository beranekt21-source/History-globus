"""Sestaví data/layers/olympics.json: pořadatelská města, popisy her a medailová pořadí.
Medaile z anglické Wikipedie (scripts/fetch_olympics.py), kódy MOV a hlavní města z Wikidat."""
import json, os
HERE = os.path.dirname(__file__)
T = json.load(open(os.path.join(HERE, 'cache', 'oly_tables.json')))
N = json.load(open(os.path.join(HERE, 'cache', 'oly_nocs.json')))

CITIES = {
 'ath': ('Athény', 23.73, 37.98), 'par': ('Paříž', 2.35, 48.86), 'stl': ('St. Louis', -90.20, 38.63),
 'lon': ('Londýn', -0.13, 51.51), 'sto': ('Stockholm', 18.07, 59.33), 'ber': ('Berlín', 13.40, 52.52),
 'ant': ('Antverpy', 4.40, 51.22), 'ams': ('Amsterdam', 4.90, 52.37), 'la': ('Los Angeles', -118.24, 34.05),
 'tok': ('Tokio', 139.69, 35.69), 'hel': ('Helsinky', 24.94, 60.17), 'mel': ('Melbourne', 144.96, -37.81),
 'rom': ('Řím', 12.50, 41.90), 'mex': ('Ciudad de México', -99.13, 19.43), 'mun': ('Mnichov', 11.58, 48.14),
 'mtl': ('Montréal', -73.57, 45.50), 'mos': ('Moskva', 37.62, 55.76), 'seo': ('Soul', 126.98, 37.57),
 'bcn': ('Barcelona', 2.17, 41.39), 'atl': ('Atlanta', -84.39, 33.75), 'syd': ('Sydney', 151.21, -33.87),
 'pek': ('Peking', 116.40, 39.90), 'rio': ('Rio de Janeiro', -43.17, -22.91),
 'cha': ('Chamonix', 6.87, 45.92), 'stm': ('Svatý Mořic', 9.84, 46.50), 'lpl': ('Lake Placid', -73.98, 44.28),
 'gap': ('Garmisch-Partenkirchen', 11.10, 47.49), 'osl': ('Oslo', 10.75, 59.91), 'cor': ("Cortina d'Ampezzo", 12.14, 46.54),
 'squ': ('Squaw Valley', -120.24, 39.20), 'inn': ('Innsbruck', 11.40, 47.27), 'gre': ('Grenoble', 5.72, 45.19),
 'sap': ('Sapporo', 141.35, 43.06), 'sar': ('Sarajevo', 18.41, 43.86), 'cal': ('Calgary', -114.07, 51.05),
 'alb': ('Albertville', 6.39, 45.68), 'lil': ('Lillehammer', 10.47, 61.12), 'nag': ('Nagano', 138.19, 36.65),
 'slc': ('Salt Lake City', -111.89, 40.76), 'tur': ('Turín', 7.69, 45.07), 'van': ('Vancouver', -123.12, 49.28),
 'soc': ('Soči', 39.73, 43.60), 'pye': ('Pchjongčchang', 128.39, 37.37), 'mil': ('Milán a Cortina', 9.19, 45.46),
}
# (rok, L/Z, město, pořadatel, popis, zrušeno)
GAMES = [
 (1896, 'L', 'ath', 'GRE', 'První novodobé olympijské hry, které obnovil Pierre de Coubertin. Přijelo 241 sportovců ze 14 zemí, samí muži; maraton vyhrál řecký pastevec Spyridon Luis.'),
 (1900, 'L', 'par', 'FRA', 'Hry byly součástí světové výstavy a táhly se pět měsíců. Poprvé startovaly ženy; první olympijskou vítězkou se stala tenistka Charlotte Cooperová.'),
 (1904, 'L', 'stl', 'USA', 'První hry v Americe, spojené se světovou výstavou. Kvůli dlouhé cestě přes oceán soutěžili skoro jen Američané. Poprvé se rozdávaly zlaté, stříbrné a bronzové medaile.'),
 (1908, 'L', 'lon', 'GBR', 'Londýn hry převzal za Řím po výbuchu Vesuvu. Maraton měl poprvé 42,195 km, aby začínal pod okny Windsorského hradu. Čechy startovaly pod vlastním jménem.'),
 (1912, 'L', 'sto', 'SWE', 'Poprvé elektronické měření času a fotofiniš. Jim Thorpe vyhrál pětiboj i desetiboj. Naposledy se udělovaly zlaté medaile z ryzího zlata.'),
 (1916, 'L', 'ber', 'GER', 'Hry v Berlíně se kvůli první světové válce nekonaly.', True),
 (1920, 'L', 'ant', 'BEL', 'První hry po první světové válce, poražené státy nebyly pozvány. Poprvé zavlála olympijská vlajka s pěti kruhy a sportovci skládali slib. Poprvé startovalo Československo.'),
 (1924, 'L', 'par', 'FRA', 'Poslední hry, které řídil Coubertin. Poprvé olympijská vesnice a heslo Citius, altius, fortius. Finský běžec Paavo Nurmi získal pět zlatých, Bedřich Šupčík první zlato pro Československo (šplh).'),
 (1928, 'L', 'ams', 'NED', 'Poprvé hořel olympijský oheň. Ženy mohly poprvé závodit v atletice a gymnastice.'),
 (1932, 'L', 'la', 'USA', 'Za hospodářské krize přijela jen polovina sportovců než v roce 1928. Poprvé stupně vítězů a vztyčování vlajek, poprvé olympijská vesnice pro muže.'),
 (1936, 'L', 'ber', 'GER', 'Nacistický režim hry využil k propagandě. Poprvé štafeta s ohněm z Olympie a televizní přenos. Černošský atlet Jesse Owens získal čtyři zlaté.'),
 (1940, 'L', 'tok', 'JPN', 'Hry měly být v Tokiu, po japonské invazi do Číny je dostaly Helsinky; kvůli druhé světové válce se nekonaly.', True),
 (1944, 'L', 'lon', 'GBR', 'Hry v Londýně se kvůli druhé světové válce nekonaly.', True),
 (1948, 'L', 'lon', 'GBR', '„Hry úsporných opatření“ po válce: výpravy si vezly vlastní jídlo, Německo a Japonsko nebyly pozvány. Emil Zátopek vyhrál běh na 10 000 m, Nizozemka Fanny Blankersová-Koenová čtyři zlaté.'),
 (1952, 'L', 'hel', 'FIN', 'Poprvé startoval Sovětský svaz. Emil Zátopek vyhrál 5 000 m, 10 000 m i svůj první maraton, jeho žena Dana Zátopková hod oštěpem – ve stejný den.'),
 (1956, 'L', 'mel', 'AUS', 'První hry na jižní polokouli. Jezdecké soutěže se kvůli karanténě koní konaly ve Stockholmu. Část zemí hry bojkotovala kvůli Suezské krizi a sovětské invazi do Maďarska.'),
 (1960, 'L', 'rom', 'ITA', 'První hry vysílané televizí do celé Evropy. Etiopan Abebe Bikila vyhrál bos maraton, zlato v boxu získal mladý Cassius Clay (Muhammad Ali).'),
 (1964, 'L', 'tok', 'JPN', 'První hry v Asii, přenos přes satelit do Ameriky. Věra Čáslavská vyhrála tři zlaté. Japonsko kvůli hrám otevřelo rychlovlak šinkansen.'),
 (1968, 'L', 'mex', 'MEX', 'Hry ve vysoké nadmořské výšce: Bob Beamon skočil do dálky 890 cm. Tommie Smith a John Carlos protestovali na stupních zdviženou pěstí. Věra Čáslavská po invazi do ČSSR vyhrála čtyři zlaté.'),
 (1972, 'L', 'mun', 'FRG', 'Palestinští teroristé přepadli izraelskou výpravu, zahynulo 11 sportovců. Plavec Mark Spitz vyhrál sedm zlatých.'),
 (1976, 'L', 'mtl', 'CAN', 'Čtrnáctiletá Nadia Comăneciová dostala první „desítku“ v gymnastice. Většina afrických zemí hry bojkotovala, město splácelo dluh za stadion 30 let.'),
 (1980, 'L', 'mos', 'URS', 'První hry ve východním bloku. USA a desítky dalších zemí je bojkotovaly kvůli sovětské invazi do Afghánistánu.'),
 (1984, 'L', 'la', 'USA', 'Odvetný bojkot Sovětského svazu a jeho spojenců včetně Československa. První komerčně ziskové hry; Carl Lewis vyhrál čtyři zlaté.'),
 (1988, 'L', 'seo', 'KOR', 'Konec velkých bojkotů. Sprinter Ben Johnson přišel o zlato kvůli dopingu. Naposledy startovaly Sovětský svaz a NDR.'),
 (1992, 'L', 'bcn', 'ESP', 'Poprvé sjednocené Německo, bývalý SSSR jako Společný tým a americký basketbalový Dream Team. Naposledy startovalo Československo.'),
 (1996, 'L', 'atl', 'USA', 'Hry ke stému výročí novodobé olympiády, zastíněné bombovým útokem v olympijském parku. Česko poprvé samostatně: zlato mj. Jan Železný a Štěpánka Hilgertová.'),
 (2000, 'L', 'syd', 'AUS', 'Domorodá atletka Cathy Freemanová zapálila oheň a vyhrála běh na 400 m. Obě Koreje nastoupily na zahájení společně.'),
 (2004, 'L', 'ath', 'GRE', 'Návrat her do Řecka; koulaři soutěžili ve starověké Olympii. Roman Šebrle vyhrál desetiboj světovým olympijským rekordem.'),
 (2008, 'L', 'pek', 'CHN', 'Čína poprvé získala nejvíc zlatých. Michael Phelps vyhrál osm zlatých, Usain Bolt sprinty se světovými rekordy. Zlato pro Česko získali Barbora Špotáková, Kateřina Emmons a David Kostelecký.'),
 (2012, 'L', 'lon', 'GBR', 'Londýn jako první město pořádal letní hry potřetí. Poprvé měly všechny výpravy v týmu i ženy.'),
 (2016, 'L', 'rio', 'BRA', 'První hry v Jižní Americe a první start Uprchlického olympijského týmu. Zastínil je ruský státní dopingový skandál.'),
 (2020, 'L', 'tok', 'JPN', 'Kvůli pandemii covidu-19 se hry konaly až v létě 2021 a skoro bez diváků. Rusko startovalo kvůli dopingu jako ROC.'),
 (2024, 'L', 'par', 'FRA', 'Zahájení se konalo na lodích na Seině. Poprvé startovalo stejně mužů jako žen, novým sportem byl breaking.'),
 (1924, 'Z', 'cha', 'FRA', '„Týden zimních sportů“ v Alpách, zpětně uznaný za první zimní olympijské hry. Nejúspěšnější byli Norové a Finové.'),
 (1928, 'Z', 'stm', 'SUI', 'První samostatně pořádané zimní hry. Patnáctiletá krasobruslařka Sonja Henie získala první ze tří zlatých.'),
 (1932, 'Z', 'lpl', 'USA', 'Za hospodářské krize přijelo jen 17 zemí, většina sportovců byla z USA a Kanady.'),
 (1936, 'Z', 'gap', 'GER', 'Poprvé alpské lyžování. Hry se konaly pod dohledem nacistického režimu.'),
 (1940, 'Z', 'sap', 'JPN', 'Hry měly být v Sapporu, pak v Garmisch-Partenkirchenu; kvůli druhé světové válce se nekonaly.', True),
 (1944, 'Z', 'cor', 'ITA', "Hry v Cortině d'Ampezzo se kvůli válce nekonaly.", True),
 (1948, 'Z', 'stm', 'SUI', 'První zimní hry po válce, v neutrálním Švýcarsku. Německo a Japonsko nebyly pozvány, československý hokej získal stříbro.'),
 (1952, 'Z', 'osl', 'NOR', 'Poprvé hořel olympijský oheň i na zimních hrách (zapálený v Morgedalu, kolébce lyžování). Domácí Norsko vyhrálo pořadí.'),
 (1956, 'Z', 'cor', 'ITA', 'Poprvé startoval Sovětský svaz a hry poprvé přenášela televize. Rakouský lyžař Toni Sailer vyhrál všechny tři alpské disciplíny.'),
 (1960, 'Z', 'squ', 'USA', 'Poprvé biatlon a rychlobruslení žen. Američtí hokejisté nečekaně vyhráli turnaj.'),
 (1964, 'Z', 'inn', 'AUT', 'Poprvé saně. Kvůli nedostatku sněhu ho na tratě sváželo rakouské vojsko.'),
 (1968, 'Z', 'gre', 'FRA', 'Jean-Claude Killy vyhrál všechny tři alpské disciplíny. Jiří Raška získal zlato na středním můstku, první zimní zlato pro Československo.'),
 (1972, 'Z', 'sap', 'JPN', 'První zimní hry v Asii. Ondrej Nepela vyhrál krasobruslení.'),
 (1976, 'Z', 'inn', 'AUT', 'Innsbruck převzal hry od Denveru, jehož obyvatelé je v referendu odmítli.'),
 (1980, 'Z', 'lpl', 'USA', '„Zázrak na ledě“: američtí univerzitní hokejisté porazili sovětský tým. Rychlobruslař Eric Heiden vyhrál pět zlatých.'),
 (1984, 'Z', 'sar', 'YUG', 'Zimní hry v socialistické Jugoslávii; o osm let později byla olympijská sportoviště zničena ve válce.'),
 (1988, 'Z', 'cal', 'CAN', 'Proslavil je jamajský bob a britský skokan Eddie „Orel“ Edwards. Naposledy startovaly na zimních hrách SSSR a NDR.'),
 (1992, 'Z', 'alb', 'FRA', 'Poslední zimní hry ve stejném roce jako letní. Poprvé sjednocené Německo, bývalý SSSR jako Společný tým.'),
 (1994, 'Z', 'lil', 'NOR', 'Zimní hry se posunuly o dva roky mimo letní. Česko a Slovensko startovaly poprvé samostatně.'),
 (1998, 'Z', 'nag', 'JPN', 'Poprvé hráli v hokeji hráči NHL; čeští hokejisté s Dominikem Haškem a Jaromírem Jágrem vyhráli „turnaj století“.'),
 (2002, 'Z', 'slc', 'USA', 'Hry provázel korupční skandál při volbě pořadatele a spor o rozhodování v krasobruslení.'),
 (2006, 'Z', 'tur', 'ITA', 'Kateřina Neumannová vyhrála závod na 30 km a ukončila kariéru zlatem.'),
 (2010, 'Z', 'van', 'CAN', 'Domácí Kanada získala nejvíc zlatých. Martina Sáblíková vyhrála rychlobruslení na 3 000 a 5 000 m.'),
 (2014, 'Z', 'soc', 'RUS', 'Nejdražší olympijské hry v historii. Později vyšel najevo ruský státní dopingový program.'),
 (2018, 'Z', 'pye', 'KOR', 'Ester Ledecká jako první vyhrála na jedněch hrách v lyžování i na snowboardu. Rusové startovali jako „olympijští sportovci z Ruska“.'),
 (2022, 'Z', 'pek', 'CHN', 'Peking se stal prvním městem s letními i zimními hrami. Konaly se bez zahraničních diváků kvůli covidu.'),
 (2026, 'Z', 'mil', 'ITA', 'Zimní hry rozložené mezi Milán, Cortinu d’Ampezzo a další střediska severní Itálie.'),
]
NAMES = {  # kratší nebo historické české názvy
 'USA': 'USA', 'GBR': 'Velká Británie', 'FRG': 'SRN (Západní Německo)', 'GDR': 'NDR (Východní Německo)', 'URS': 'SSSR',
 'EUN': 'Společný tým (bývalý SSSR)', 'ANZ': 'Australasie', 'AIN': 'Neutrální sportovci', 'EOR': 'Uprchlický tým',
 'EUA': 'Společné německé družstvo', 'IOA': 'Nezávislí sportovci', 'IOP': 'Nezávislí účastníci (Jugoslávie)',
 'OAR': 'Olympijští sportovci z Ruska', 'ROC': 'Rusko (ROC)', 'LIB': 'Libanon', 'RAU': 'Sjednocená arabská republika',
 'SIN': 'Singapur', 'TRI': 'Trinidad a Tobago', 'CEY': 'Cejlon', 'ZZX': 'Smíšené týmy', 'BOH': 'Čechy',
 'BWI': 'Západní Indie', 'TPE': 'Tchaj-wan', 'CHN': 'Čína', 'KOR': 'Jižní Korea', 'PRK': 'Severní Korea',
 'MKD': 'Severní Makedonie', 'SCG': 'Srbsko a Černá Hora', 'YUG': 'Jugoslávie', 'TCH': 'Československo', 'IRL': 'Irsko',
 'AHO': 'Nizozemské Antily', 'BAH': 'Bahamy', 'GER': 'Německo', 'HKG': 'Hongkong', 'ISV': 'Americké Panenské ostrovy',
}
COORD = {  # kde chybí hlavní město ve Wikidatech
 'ANZ': (151.21, -33.87), 'EUN': (37.62, 55.76), 'EUA': (13.40, 52.52), 'OAR': (37.62, 55.76), 'ROC': (37.62, 55.76),
 'IOA': (21.43, 42.0), 'IOP': (20.46, 44.82), 'LIB': (35.50, 33.89), 'RAU': (31.24, 30.04), 'SIN': (103.82, 1.35),
 'TRI': (-61.51, 10.66), 'CEY': (79.86, 6.93), 'GER': (13.40, 52.52), 'CHN': (116.40, 39.90), 'TPE': (121.56, 25.04),
 'BOH': (14.42, 50.09), 'HKG': (114.17, 22.32),
}
def pt(s):
    lo, la = s.replace('Point(', '').rstrip(')').split()
    return round(float(lo), 2), round(float(la), 2)
codes = sorted({c for v in T.values() for c in v['medals']} | {g[3] for g in GAMES})
nocs = {}
for c in codes:
    rows = N.get(c, [])
    r = next((x for x in rows if x.get('coord')), None) or next((x for x in rows if x.get('ccoord')), None)
    name = NAMES.get(c) or (r or {}).get('cs') or c
    if c in COORD: lo, la = COORD[c]
    elif r: lo, la = pt(r.get('coord') or r['ccoord'])
    else: lo = la = None
    nocs[c] = [name] + ([lo, la] if lo is not None else [])
    if c not in NAMES and not (r or {}).get('cs'): print('no name', c)
games = []
for g in GAMES:
    y, s, city, host, t = g[:5]
    x = len(g) > 5
    o = {'y': y, 's': s, 'c': city, 'h': host, 't': t}
    if x: o['x'] = 1
    else:
        tb = T[f"{y} {'Summer' if s == 'L' else 'Winter'}"]['medals']
        o['m'] = sorted(([k] + v for k, v in tb.items() if sum(v)), key=lambda r: (-r[1], -r[2], -r[3], nocs[r[0]][0]))
    games.append(o)
games.sort(key=lambda o: (o['y'], o['s']))
out = {
 'id': 'olympics', 'name': 'Olympijské hry', 'from': 1896,
 'desc': 'Pořadatelská města letních a zimních olympijských her s nejdůležitějšími okamžiky a medailovým pořadím zemí.',
 'source': 'Medailová pořadí podle MOV z Wikipedie (Medals table jednotlivých her), kódy zemí z Wikidat',
 'cities': {k: {'n': v[0], 'lon': v[1], 'lat': v[2]} for k, v in CITIES.items()},
 'nocs': nocs, 'games': games,
}
json.dump(out, open(os.path.join(HERE, '..', 'data', 'layers', 'olympics.json'), 'w'), ensure_ascii=False, separators=(',', ':'))
print(len(games), 'games,', len(nocs), 'nocs')
