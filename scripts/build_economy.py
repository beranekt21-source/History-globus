"""Vrstva Ekonomika: převažující (nejtypičtější) odvětví hospodářství podle dnešních zemí v čase.

Ručně sestavené z článků Wikipedie „Economy of …“ a „Economic history of …“; od roku 1960
doplněné podíly zemědělství, průmyslu a služeb na HDP (Světová banka přes Gapminder,
open-numbers/ddf--gapminder--systema_globalis). Na historická území se odvětví přenáší
v aplikaci podle podílu obyvatel dnešních zemí (data/popdensity.json).

Použití: python3 scripts/build_economy.py <složka systema_globalis>
"""
import json, csv, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

SECTORS = {
    'hunt': ('Lov, sběr a rybolov', '#93b48b', 'Lidé se živili lovem, sběrem a rybolovem; trvalá pole a města tu (zatím) nebyla.'),
    'pastoral': ('Pastevectví a kočovníci', '#c8a464', 'Hlavním bohatstvím byla stáda dobytka, ovcí, koní nebo velbloudů; mnoho lidí kočovalo za pastvinami.'),
    'agri': ('Zemědělství', '#76a74a', 'Většina lidí pracovala na polích a živila se tím, co vypěstovala; průmysl a služby byly malé.'),
    'cash': ('Plantáže a vývozní plodiny', '#8b5a2b', 'Hospodářství stálo na pěstování plodin na vývoz – cukrové třtiny, kávy, kakaa, bavlny, čaje nebo kaučuku – často na plantážích a nuceně.'),
    'trade': ('Obchod, finance a služby', '#3f6fb5', 'Bohatství plynulo z obchodu, dopravy, bankovnictví a dalších služeb.'),
    'mining': ('Těžba nerostů', '#7a6aa8', 'Rozhodující byla těžba a vývoz kovů, drahokamů nebo jiných nerostů.'),
    'oil': ('Ropa a zemní plyn', '#262626', 'Většinu vývozu a příjmů státu tvoří ropa a zemní plyn.'),
    'industry': ('Průmysl a výroba', '#e07b28', 'Zemi táhl průmysl – textilky, uhlí, ocel, strojírenství nebo levná tovární výroba.'),
    'auto': ('Automobilový průmysl', '#b3123e', 'Nejdůležitějším odvětvím a vývozem je výroba aut a jejich dílů.'),
    'tech': ('Elektronika a technologie', '#0aa2c0', 'Hospodářství táhne výroba elektroniky, čipů a vyspělé technologie.'),
    'tourism': ('Cestovní ruch', '#f2c230', 'Velkou část příjmů přinášejí turisté.'),
}

# kód Gapminder: "rok:odvětví:poznámka | …" (do prvního roku platí zemědělství)
T = {
 # Evropa
 'gbr': '1600:trade:Námořní obchod a kolonie dělaly z Anglie obchodní velmoc.|1760:industry:Kolébka průmyslové revoluce – textilky, uhlí, železo a pára.|1975:trade:Londýnská City je jedním z finančních center světa; průmysl ustoupil službám.',
 'nld': '1580:trade:Zlatý věk: Amsterodam byl centrem světového obchodu, loďstva a bankovnictví.|1800:agri|1880:industry|1970:trade:Rotterdam je největší přístav Evropy, silné jsou služby a obchod.',
 'bel': '1820:industry:První průmyslová země kontinentu – uhlí, železo a textil Valonska a Flander.|1975:trade',
 'deu': '1860:industry:Uhlí a ocel Porúří, chemie a strojírenství.|1960:auto:Volkswagen, Mercedes-Benz, BMW: auta jsou největším vývozem Německa.',
 'fra': '1870:industry|1975:trade:Služby, turistika (nejnavštěvovanější země světa) a letecký průmysl.',
 'ita': '1950:industry:Hospodářský zázrak – strojírenství, móda, auta (Fiat).',
 'esp': '1960:tourism:Od 60. let jedna z turistických velmocí světa.',
 'prt': '1500:trade:Námořní obchod s kořením a zlatem z Afriky, Indie a Brazílie.|1650:agri|2005:tourism',
 'che': '1850:industry:Hodinky, textil, strojírenství a chemie.|1950:trade:Švýcarské banky a pojišťovny patří ke světové špičce.',
 'aut': '1880:industry',
 'lux': '1870:industry:Ocelárny (Arbed).|1980:trade:Jedno z největších finančních center Evropy.',
 'cze': '1860:industry:České země byly průmyslovým srdcem Rakousko-Uherska – textil, cukrovary, sklo, Škodovy závody.|1995:auto:Škoda Auto, Hyundai a Toyota – auta jsou největším českým vývozem.',
 'svk': '1950:industry|2000:auto:Na obyvatele vyrábí Slovensko nejvíc aut na světě (VW, Kia, Stellantis, Jaguar Land Rover).',
 'pol': '1950:industry:Uhlí ze Slezska, ocelárny a loděnice.',
 'hun': '1950:industry|2000:auto:Audi, Mercedes-Benz, Suzuki a BMW.',
 'rou': '1950:industry|2005:auto:Dacia a Ford; auta a jejich díly jsou hlavním vývozem.',
 'bgr': '1950:industry',
 'svn': '1950:industry',
 'srb': '1950:industry',
 'hrv': '1950:industry|1995:tourism:Jaderské pobřeží patří k nejnavštěvovanějším v Evropě.',
 'mne': '2006:tourism',
 'grc': '1970:tourism:Ostrovy a antické památky; turistika tvoří asi pětinu hospodářství.',
 'cyp': '-2500:mining:Měď z Kypru se vyvážela po celém Středomoří; latinské cuprum (měď) je odvozeno od jména ostrova.|300:agri|1975:tourism',
 'mlt': '1980:tourism',
 'nor': '1975:oil:Ropa ze Severního moře udělala z Norska jednu z nejbohatších zemí světa.',
 'swe': '1880:industry:Železná ruda, dřevo a strojírenství (Volvo, Ericsson, SKF).',
 'fin': '1950:industry:Dřevo, papír a strojírenství.|1995:tech:Nokia byla největším výrobcem mobilů na světě.|2012:industry',
 'dnk': '1975:trade',
 'isl': '1900:hunt:Rybolov byl dlouho hlavní obživou ostrova.|2010:tourism',
 'irl': '1995:tech:„Keltský tygr“: evropská centrála Applu, Googlu, Intelu a farmaceutik.',
 'est': '1950:industry|2000:trade', 'lva': '1950:industry|2000:trade', 'ltu': '1950:industry|2000:trade',
 'blr': '1950:industry',
 'ukr': '1930:industry:Uhlí a ocel Donbasu.|1995:agri:Obilnice Evropy – pšenice, kukuřice, slunečnice.',
 'mda': '', 'alb': '', 'mkd': '1960:industry', 'bih': '1960:industry',
 'rus': '1930:industry:Sovětská industrializace – uhlí, ocel, zbraně a těžké strojírenství.|1992:oil:Ropa a plyn tvoří většinu ruského vývozu.',
 'aze': '1880:oil:Kolem roku 1900 se v Baku těžila polovina ropy světa.|1945:agri|1997:oil',
 'geo': '2012:tourism', 'arm': '',
 'tur': '1985:industry:Textil, auta, spotřebiče a stavebnictví.',
 # Asie
 'chn': '1980:industry:„Továrna světa“ – od 80. let nejrychleji rostoucí průmysl světa.',
 'hkg': '1842:trade:Svobodný přístav, přes který šel obchod s Čínou.|1950:industry:Textil, hračky a elektronika.|1985:trade:Jedno z největších finančních center Asie.',
 'twn': '1900:cash:Cukrová třtina a rýže pro Japonsko.|1960:industry|1985:tech:TSMC vyrábí většinu nejvyspělejších čipů na světě.',
 'jpn': '1890:industry:Rychlá industrializace období Meidži – hedvábí, textil, loděnice.|1965:auto:Toyota, Honda, Nissan – Japonsko je největším vývozcem aut na světě.',
 'kor': '1965:industry:Loděnice, ocel a chemie.|1995:tech:Samsung, SK Hynix, LG – čipy, displeje a telefony.',
 'prk': '1950:industry',
 'mng': '-3000:pastoral:Stepní kočovníci – koně, ovce a jaci.|2010:mining:Uhlí a měď (Ojú Tolgoj).',
 'kaz': '-3000:pastoral|1930:industry|2000:oil',
 'kgz': '-3000:pastoral|1930:agri', 'tjk': '',
 'tkm': '-3000:pastoral|1925:cash:Bavlna pro Sovětský svaz.|1995:oil:Zemní plyn – čtvrté největší zásoby světa.',
 'uzb': '1870:cash:Bavlna – „bílé zlato“ Střední Asie, pěstovaná na úkor Aralského jezera.',
 'afg': '',
 'ind': '2000:trade:IT služby a outsourcing (Bengalúru), dnes největší složka hospodářství.',
 'pak': '1990:industry:Bavlněný textil.', 'bgd': '1995:industry:Šití oděvů – po Číně druhý největší vývozce oblečení.',
 'lka': '1830:cash:Káva a od roku 1870 cejlonský čaj.|1990:industry:Šití oděvů.',
 'npl': '', 'btn': '', 'mdv': '1980:tourism',
 'mmr': '', 'khm': '2000:industry', 'lao': '',
 'tha': '1990:industry:Auta (Toyota, Isuzu) a elektronika – „Detroit Asie“.',
 'vnm': '2010:tech:Samsung tu vyrábí polovinu svých telefonů.',
 'mys': '1880:cash:Kaučuk a cín z britské Malajsie.|1990:tech:Polovodiče a elektronika.',
 'sgp': '1819:trade:Britský přístav na křižovatce obchodních cest.|1970:tech:Elektronika a petrochemie.|2000:trade:Finanční a dopravní centrum jihovýchodní Asie.',
 'idn': '1600:cash:Koření z Moluk – nizozemská VOC; později cukr, káva a kaučuk.|1970:oil|1990:industry|2005:mining:Uhlí, nikl a palmový olej.',
 'phl': '1850:cash:Cukr a abaka.|1950:agri|2000:trade:Call centra a peníze od pracovníků v zahraničí.',
 'brn': '1930:oil', 'tls': '2005:oil',
 'irn': '1950:oil', 'irq': '1950:oil',
 'sau': '-3000:pastoral:Beduíni a karavanní obchod.|1950:oil:Největší vývozce ropy na světě.',
 'kwt': '-3000:pastoral|1750:trade:Přístav, perly a karavanní obchod.|1946:oil',
 'qat': '-3000:pastoral|1800:trade:Lov perel.|1950:oil',
 'are': '-3000:pastoral|1800:trade:Lov perel.|1962:oil',
 'bhr': '1800:trade:Lov perel.|1932:oil:První ropa v Perském zálivu.|2000:trade:Bankovnictví.',
 'omn': '1650:trade:Ománská námořní říše ovládala obchod v Indickém oceánu až po Zanzibar.|1850:agri|1967:oil',
 'yem': '1500:trade:Přístav Moka vyvážel kávu do celého světa.|1720:agri',
 'syr': '', 'lbn': '-1200:trade:Féničané – mořeplavci a obchodníci Středomoří.|-300:agri|1950:trade:Bejrút byl bankovním centrem Blízkého východu.',
 'isr': '1995:tech:„Startupový národ“ – software, kyberbezpečnost, čipy.', 'pse': '', 'jor': '1990:trade',
 # Afrika
 'egy': '1860:cash:Dlouhovláknitá bavlna pro britské textilky.|1955:agri|1990:tourism:Pyramidy a Rudé moře; k příjmům patří i Suezský průplav.',
 'lby': '-3000:pastoral|1961:oil', 'dza': '1958:oil', 'tun': '1975:tourism',
 'mar': '1930:mining:Fosfáty – Maroko má většinu světových zásob.|2015:auto:Renault a Stellantis; auta jsou největším vývozem.',
 'mrt': '-3000:pastoral|1963:mining:Železná ruda.',
 'mli': '1000:mining:Zlato říší Ghana a Mali – Mansa Músa byl nejbohatším člověkem své doby.|1600:agri|1990:mining:Zlato.',
 'ner': '1971:mining:Uran pro francouzské elektrárny.|2000:agri',
 'tcd': '2003:oil', 'sdn': '1925:cash:Bavlna z Gezíry.|1990:agri|2000:oil|2011:agri', 'ssd': '2011:oil',
 'eth': '', 'eri': '', 'dji': '1990:trade', 'som': '-3000:pastoral',
 'ken': '1920:cash:Čaj a káva z bílé vysočiny.', 'uga': '1920:cash:Káva a bavlna.',
 'tza': '1830:trade:Zanzibar – hřebíček a obchod v Indickém oceánu.|1890:cash:Sisal, káva, bavlna.|1990:agri', 'rwa': '', 'bdi': '',
 'cod': '1885:cash:Kaučuk ze Svobodného státu Kongo – sběr vynucovaný brutálním násilím.|1910:mining:Měď, kobalt, diamanty.',
 'cog': '1975:oil', 'gab': '1970:oil', 'cmr': '', 'caf': '1975:mining:Diamanty.',
 'gnq': '1900:cash:Kakao z Bioko.|1970:agri|1996:oil', 'stp': '1850:cash:Kakao.',
 'ago': '1950:cash:Káva.|1975:oil',
 'zmb': '1930:mining:Měděný pás – měď tvoří většinu vývozu.',
 'zwe': '1920:cash:Tabák.|2005:mining',
 'bwa': '-3000:pastoral|1970:mining:Diamanty změnily jednu z nejchudších zemí v bohatou.',
 'nam': '-3000:pastoral|1910:mining:Diamanty a uran.',
 'zaf': '1870:mining:Diamanty z Kimberley a zlato z Witwatersrandu.',
 'lso': '', 'swz': '',
 'moz': '2010:mining:Uhlí a hliník.', 'mwi': '1920:cash:Tabák.', 'mdg': '',
 'mus': '1830:cash:Cukrová třtina.|1985:industry|2000:tourism',
 'syc': '1975:tourism', 'com': '',
 'gha': '1400:mining:Zlaté pobřeží – zlato Akanů lákalo Portugalce i Brity.|1910:cash:Největší vývozce kakaa na světě.|2010:mining:Zlato a ropa.',
 'civ': '1950:cash:Největší pěstitel kakaa na světě.',
 'lbr': '1926:cash:Kaučukové plantáže Firestone.', 'sle': '1935:mining:Diamanty.', 'gin': '1960:mining:Bauxit.',
 'nga': '1840:cash:Palmový olej.|1970:oil', 'ben': '1850:cash:Palmový olej.|1960:agri',
 'sen': '1850:cash:Podzemnice olejná (arašídy).|1980:agri', 'gmb': '1850:cash:Arašídy.|1980:tourism',
 'tgo': '', 'bfa': '2010:mining:Zlato.', 'gnb': '', 'cpv': '2000:tourism',
 # Amerika
 'usa': '1880:industry:Ocel, ropa, auta a pásová výroba – od 90. let 19. století největší průmysl světa.|1990:tech:Silicon Valley – počítače, software a internet; obří je i finanční sektor.',
 'can': '1650:hunt:Obchod s kožešinami (bobři) pro Evropu.|1850:agri|1950:industry|2005:oil:Ropné písky Alberty.',
 'mex': '1550:mining:Stříbro ze Zacatecas a Guanajuata.|1810:agri|1975:oil|1994:auto:Po vzniku NAFTA velká výroba aut pro USA.',
 'gtm': '1870:cash:Káva.|1990:agri', 'hnd': '1900:cash:Banány (United Fruit Company).|1990:agri',
 'slv': '1870:cash:Káva.|1990:trade', 'nic': '1870:cash:Káva.|1990:agri',
 'cri': '1850:cash:Káva a banány.|2000:tourism', 'pan': '1914:trade:Panamský průplav.', 'blz': '2000:tourism',
 'cub': '1780:cash:Cukrová třtina – Kuba byla největším producentem cukru na světě.|1995:tourism',
 'hti': '1700:cash:Saint-Domingue – nejbohatší kolonie světa (cukr a káva) díky práci otroků.|1804:agri',
 'dom': '1880:cash:Cukr.|1990:tourism', 'jam': '1670:cash:Cukr.|1900:agri|1960:mining:Bauxit.|1985:tourism',
 'bhs': '1950:tourism', 'brb': '1640:cash:Cukrová třtina.|1960:tourism', 'tto': '1800:cash:Cukr.|1910:oil',
 'lca': '1990:tourism', 'atg': '1700:cash:Cukr.|1970:tourism', 'grd': '1990:tourism', 'kna': '1700:cash:Cukr.|1990:tourism',
 'vct': '', 'dma': '',
 'col': '1880:cash:Káva.|1995:oil', 'ven': '1700:cash:Kakao.|1925:oil:Kolem roku 1930 největší vývozce ropy na světě.',
 'ecu': '1880:cash:Kakao a od 50. let banány.|1972:oil',
 'per': '1545:mining:Stříbro z Potosí a Andské doly.|1840:mining:Guáno – ptačí trus jako hnojivo pro Evropu.|1880:agri|1990:mining:Měď a zlato.',
 'bol': '1545:mining:Potosí – největší stříbrný důl světa.|1800:agri|1900:mining:Cín.|1985:agri|2006:oil:Zemní plyn.',
 'chl': '1880:mining:Ledek a pak měď – Chile je největším těžařem mědi na světě.',
 'arg': '1600:pastoral:Skot na pampě.|1880:agri:Hovězí a pšenice pro Evropu.',
 'ury': '1600:pastoral', 'pry': '',
 'bra': '1550:cash:Cukrová třtina z otrocké práce.|1700:mining:Zlatá horečka v Minas Gerais.|1780:agri|1830:cash:Káva – Brazílie pěstovala většinu kávy světa.|1950:industry|1990:agri:Sója, hovězí, káva a železná ruda.',
 'guy': '1800:cash:Cukr.|1960:mining:Bauxit.|2020:oil', 'sur': '1700:cash:Cukr.|1940:mining:Bauxit a zlato.',
 # Oceánie
 'aus': '-3000:hunt|1788:agri|1820:pastoral:Ovce a vlna.|1851:mining:Zlatá horečka.|1890:pastoral|2000:mining:Železná ruda, uhlí a plyn pro Asii.',
 'nzl': '1840:pastoral:Ovce a později mléčné výrobky.',
 'png': '1972:mining:Měď, zlato a zkapalněný plyn.',
 'fji': '1880:cash:Cukrová třtina.|1990:tourism', 'vut': '2000:tourism', 'wsm': '', 'ton': '', 'slb': '', 'kir': '', 'fsm': '', 'mhl': '', 'plw': '2000:tourism', 'nru': '1906:mining:Fosfáty.',
 'and': '1960:tourism', 'mco': '1870:tourism', 'smr': '1960:tourism', 'lie': '1950:trade', 'hos': '',
}

def build(sg):
    pd = json.load(open(os.path.join(ROOT, 'data/popdensity.json')))
    codes = pd['codes']
    countries = {}
    for c in codes:
        seq = [[-3000, 'agri']]
        for part in filter(None, T.get(c, '').split('|')):
            y, s, *note = part.split(':', 2)
            y = int(y)
            assert s in SECTORS, (c, s)
            entry = [y, s] + ([note[0]] if note and note[0] else [])
            if y <= -3000: seq[0] = [-3000] + entry[1:]
            else: seq.append(entry)
        countries[c] = seq
    missing = [c for c in codes if c not in T]
    if missing: print('bez záznamu (jen zemědělství):', missing)
    # podíly na HDP (zemědělství, průmysl, služby) po 5 letech od 1960
    sh = {}
    for k in ('agriculture', 'industry', 'services'):
        for r in csv.DictReader(open(os.path.join(sg, f'countries-etc-datapoints/ddf--datapoints--{k}_percent_of_gdp--by--geo--time.csv'))):
            sh.setdefault(r['geo'], {}).setdefault(int(r['time']), {})[k] = float(r[f'{k}_percent_of_gdp'])
    shares = {}
    for c in codes:
        rows = []
        for y in list(range(1960, 2021, 5)) + [2024]:
            # nejbližší rok s úplnými údaji (±2 roky)
            for yy in (y, y - 1, y + 1, y - 2, y + 2):
                v = sh.get(c, {}).get(yy)
                if v and len(v) == 3:
                    rows.append([y, round(v['agriculture']), round(v['industry']), round(v['services'])]); break
        if rows: shares[c] = rows
    out = {
        'id': 'economy', 'name': 'Ekonomika', 'from': -3000,
        'desc': 'Čím se země převážně živila: barva státu ukazuje nejtypičtější odvětví hospodářství. Jde o zjednodušení – hospodářství má vždy víc složek.',
        'source': 'Wikipedie: Economy of …, Economic history of …; podíly na HDP od 1960: Světová banka (přes Gapminder)',
        'sectors': {k: {'name': n, 'color': col, 't': t} for k, (n, col, t) in SECTORS.items()},
        'countries': countries, 'shares': shares,
        'names': json.load(open(os.path.join(ROOT, 'scripts/cache/countries_cs.json'))),
    }
    json.dump(out, open(os.path.join(ROOT, 'data/layers/economy.json'), 'w'), ensure_ascii=False, separators=(',', ':'))
    print('ok', len(countries), 'zemí,', len(shares), 's podíly HDP')

build(sys.argv[1])
