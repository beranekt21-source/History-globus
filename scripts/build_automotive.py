"""Vrstva „Automobilový průmysl“: výroba motorových vozidel podle zemí a podle výrobců (koncernů).

Zdroje:
- země 1950–2025: Wikipedie „List of countries by motor vehicle production“ (data OICA a Ward's),
  rozparsováno skriptem auto_parse_countries.py → scripts/cache/auto_countries_wiki.json
- výrobci 2001–2025: Wikipedie „List of automotive manufacturers by production“ (OICA; od 2018 prodeje),
  rozparsováno auto_parse_makers.py → scripts/cache/auto_makers_wiki.json
- před rokem 1950 (země) a 2001 (výrobci): přibližné historické údaje doplněné ručně (níže).

Použití: python3 scripts/build_automotive.py → data/layers/automotive.json
"""
import json, os

ROOT = os.path.join(os.path.dirname(__file__), "..")
C = os.path.join(ROOT, "scripts", "cache")
codes = set(json.load(open(os.path.join(ROOT, "data", "popdensity.json")))["codes"])

NAME2CODE = {
    "Algeria": "dza", "Argentina": "arg", "Australia": "aus", "Austria": "aut", "Azerbaijan": "aze", "Bangladesh": "bgd",
    "Belarus": "blr", "Belgium": "bel", "Brazil": "bra", "Bulgaria": "bgr", "Canada": "can", "Chile": "chl", "China": "chn",
    "Colombia": "col", "Czech Republic": "cze", "Ecuador": "ecu", "Egypt": "egy", "Finland": "fin", "France": "fra",
    "Germany": "deu", "Greece": "grc", "Hungary": "hun", "India": "ind", "Indonesia": "idn", "Iran": "irn", "Ireland": "irl",
    "Italy": "ita", "Japan": "jpn", "Kazakhstan": "kaz", "Kenya": "ken", "Malaysia": "mys", "Mexico": "mex", "Morocco": "mar",
    "Myanmar": "mmr", "Netherlands": "nld", "New Zealand": "nzl", "Nigeria": "nga", "North Korea": "prk", "Pakistan": "pak",
    "Peru": "per", "Philippines": "phl", "Poland": "pol", "Portugal": "prt", "Romania": "rou", "Russia": "rus", "Serbia": "srb",
    "Slovakia": "svk", "Slovenia": "svn", "South Africa": "zaf", "South Korea": "kor", "Spain": "esp", "Sweden": "swe",
    "Taiwan": "twn", "Thailand": "tha", "Tunisia": "tun", "Turkey": "tur", "Ukraine": "ukr", "United Kingdom": "gbr",
    "United States": "usa", "Uruguay": "ury", "Uzbekistan": "uzb", "Venezuela": "ven", "Vietnam": "vnm", "Zimbabwe": "zwe",
}
# přibližné údaje před rokem 1950 a státy, které už neexistují (SSSR → Rusko, ČSSR → Česko, NDR → přičteno k Německu, Jugoslávie → Srbsko)
EXTRA = {
    "usa": {1900: 4192, 1905: 24250, 1910: 187000, 1915: 970000, 1920: 2227000, 1925: 4266000, 1929: 5337000, 1932: 1371000, 1937: 4809000, 1940: 4472000, 1943: 700000, 1946: 3090000},
    "fra": {1900: 4800, 1905: 20000, 1910: 38000, 1913: 45000, 1920: 40000, 1925: 177000, 1929: 254000, 1935: 165000, 1938: 227000, 1945: 35000},
    "deu": {1900: 800, 1910: 13000, 1925: 55000, 1929: 128000, 1932: 52000, 1938: 342000, 1945: 10000, 1960: 2056149 + 100000, 1970: 3842247 + 200000, 1980: 3878553 + 230000, 1990: 4976552 + 150000},
    "gbr": {1900: 500, 1910: 14000, 1913: 34000, 1920: 60000, 1925: 167000, 1929: 239000, 1937: 507000, 1945: 140000},
    "ita": {1905: 1300, 1913: 9000, 1925: 49000, 1929: 55000, 1938: 71000, 1945: 10000},
    "can": {1910: 6000, 1920: 94000, 1929: 263000, 1932: 61000, 1940: 158000},
    "jpn": {1935: 5000, 1941: 46000, 1945: 7000},
    "rus": {1930: 4000, 1935: 97000, 1938: 211000, 1945: 75000, 1950: 363000, 1960: 524000, 1970: 916000, 1980: 2199000, 1990: 2000000},
    "cze": {1930: 15000, 1938: 13000, 1950: 30000, 1960: 120000, 1970: 200000, 1980: 230000, 1990: 250000},
    "srb": {1960: 30000, 1970: 130000, 1980: 250000, 1990: 300000},
    "swe": {1930: 5000, 1950: 30000},
    "aus": {1950: 40000},
}

def to_series(d):
    return sorted((int(y), int(v)) for y, v in d.items() if v)

countries = {}
wiki = json.load(open(os.path.join(C, "auto_countries_wiki.json")))
for name, d in wiki.items():
    if name == "World":
        continue
    c = NAME2CODE.get(name)
    assert c in codes, name
    countries[c] = {int(y): v for y, v in d.items()}
for c, d in EXTRA.items():
    countries.setdefault(c, {}).update(d)

# ---------------- výrobci ----------------
MK = json.load(open(os.path.join(C, "auto_makers_wiki.json")))["data"]
ALIAS = {"Fiat Chrysler": "FCA", "Fiat-Chrysler": "FCA", "Groupe PSA": "PSA", "PSA Group": "PSA", "PSA Peugeot Citroën": "PSA",
         "SAIC Motor": "SAIC", "Dongfeng Motor": "Dongfeng", "Hyundai-Kia": "Hyundai Motor Group", "Mercedes": "Daimler", "BYD Auto": "BYD"}
# název v žebříčku, země sídla, sídlo (délka, šířka), konec (rok, kdy skupina zanikla/přejmenovala se)
META = {
    "Toyota": ("Toyota", "jpn", 137.15, 35.08), "Volkswagen Group": ("Volkswagen (koncern)", "deu", 10.79, 52.43),
    "General Motors": ("General Motors", "usa", -83.04, 42.33), "Hyundai Motor Group": ("Hyundai a Kia", "kor", 127.03, 37.47),
    "Ford": ("Ford", "usa", -83.21, 42.31), "Stellantis": ("Stellantis (Peugeot, Fiat, Jeep…)", "nld", 4.48, 52.16),
    "Nissan": ("Nissan", "jpn", 139.63, 35.46), "Honda": ("Honda", "jpn", 139.73, 35.67), "SAIC": ("SAIC (Šanghaj)", "chn", 121.47, 31.23),
    "FCA": ("Fiat Chrysler (FCA)", "ita", 7.68, 45.07), "DaimlerChrysler": ("DaimlerChrysler", "deu", 9.18, 48.78),
    "BYD": ("BYD", "chn", 114.06, 22.54), "Renault": ("Renault", "fra", 2.24, 48.83), "Geely": ("Geely (vč. Volva)", "chn", 120.15, 30.27),
    "FAW Group": ("FAW", "chn", 125.32, 43.82), "PSA": ("PSA (Peugeot, Citroën)", "fra", 2.31, 48.87), "Suzuki": ("Suzuki", "jpn", 137.73, 34.71),
    "Changan": ("Čchang-an (Changan)", "chn", 106.55, 29.56), "Chery": ("Chery", "chn", 118.38, 31.33), "Fiat": ("Fiat", "ita", 7.68, 45.04),
    "Daimler": ("Daimler / Mercedes-Benz", "deu", 9.18, 48.78), "Chrysler": ("Chrysler", "usa", -83.24, 42.65), "BMW": ("BMW", "deu", 11.56, 48.18),
    "Mitsubishi": ("Mitsubishi", "jpn", 139.74, 35.63), "Mazda": ("Mazda", "jpn", 132.49, 34.37), "Dongfeng": ("Dongfeng", "chn", 114.3, 30.59),
    "BAIC": ("BAIC (Peking)", "chn", 116.41, 39.9), "Tata": ("Tata Motors", "ind", 72.88, 19.07), "Great Wall": ("Great Wall", "chn", 115.47, 38.87),
    "AvtoVAZ": ("AvtoVAZ (Lada)", "rus", 49.42, 53.51), "Subaru": ("Subaru", "jpn", 139.7, 35.69), "Tesla": ("Tesla", "usa", -97.62, 30.22),
    "Maruti Suzuki": ("Maruti Suzuki", "ind", 77.03, 28.46),
    # jen historicky
    "Citroën": ("Citroën", "fra", 2.28, 48.84), "Peugeot": ("Peugeot", "fra", 6.8, 47.51), "BMC": ("Austin, Morris, BMC a British Leyland", "gbr", -1.99, 52.4),
    "Daimler-Benz": ("Daimler-Benz (Mercedes)", "deu", 9.18, 48.78), "Oldsmobile": ("Oldsmobile", "usa", -84.55, 42.73),
    "Skoda": ("Škoda (Mladá Boleslav)", "cze", 14.9, 50.41), "Opel": ("Opel", "deu", 8.41, 50.0),
}
END = {"FCA": 2020, "PSA": 2020, "DaimlerChrysler": 2006, "Chrysler": 2012, "Fiat": 2012, "Citroën": 1975, "Peugeot": 1975, "BMC": 1993,
       "Daimler-Benz": 1997, "Oldsmobile": 1907, "Skoda": 1990, "Opel": 1928, "Maruti Suzuki": 2020, "Mitsubishi": 2016, "Great Wall": 2015,
       "Tata": 2015, "Subaru": 2008, "AvtoVAZ": 2008, "BAIC": 2017, "Dongfeng": 2017}
# přibližné historické údaje (motorová vozidla za rok) a doplnění let, kde tabulky chybějí
HIST = {
    "Ford": {1903: 1700, 1906: 8700, 1908: 10200, 1910: 32000, 1913: 200000, 1916: 580000, 1921: 1000000, 1923: 2000000, 1927: 400000, 1929: 1900000, 1932: 400000, 1941: 1000000, 1945: 200000, 1950: 1900000, 1960: 2500000, 1970: 4800000, 1980: 4300000, 1990: 5800000, 2000: 7300000, 2001: 6700000},
    "General Motors": {1908: 25000, 1910: 40000, 1920: 390000, 1925: 840000, 1929: 1900000, 1932: 560000, 1941: 2000000, 1945: 300000, 1950: 3800000, 1960: 4000000, 1970: 5300000, 1980: 6900000, 1990: 7500000, 2000: 8100000},
    "Chrysler": {1925: 140000, 1929: 450000, 1937: 1200000, 1945: 200000, 1950: 1300000, 1960: 1000000, 1970: 1600000, 1979: 1200000, 1985: 2000000, 1990: 1600000, 1997: 2900000},
    "Volkswagen Group": {1946: 10000, 1950: 90000, 1955: 330000, 1960: 870000, 1970: 2200000, 1980: 2500000, 1990: 3000000, 2000: 5100000},
    "Toyota": {1937: 5000, 1950: 12000, 1960: 150000, 1970: 1600000, 1980: 3300000, 1990: 4900000, 2000: 5900000, 2001: 6000000, 2005: 7300000, 2010: 8600000},
    "Nissan": {1935: 4000, 1950: 12000, 1960: 120000, 1970: 1400000, 1980: 2600000, 1990: 3000000, 2000: 2600000},
    "Honda": {1965: 50000, 1970: 390000, 1980: 1000000, 1990: 1900000, 2000: 2500000},
    "Renault": {1900: 180, 1910: 4000, 1920: 10000, 1929: 54000, 1939: 70000, 1945: 12000, 1950: 150000, 1960: 500000, 1970: 1100000, 1980: 2000000, 1990: 1800000, 2000: 2500000, 2021: 2700000, 2022: 2050000, 2023: 2240000, 2024: 2260000, 2025: 2300000},
    "Peugeot": {1900: 500, 1910: 5000, 1925: 20000, 1929: 43000, 1950: 110000, 1960: 200000, 1970: 600000, 1975: 650000},
    "PSA": {1976: 1500000, 1980: 2200000, 1990: 2200000, 2000: 2900000},
    "Citroën": {1919: 2800, 1925: 61000, 1929: 100000, 1939: 70000, 1950: 100000, 1960: 300000, 1970: 500000, 1975: 600000},
    "Fiat": {1910: 2000, 1920: 20000, 1929: 50000, 1939: 60000, 1950: 130000, 1960: 600000, 1970: 1600000, 1980: 1500000, 1990: 2200000, 2000: 2600000},
    "BMC": {1925: 100000, 1929: 110000, 1937: 200000, 1952: 300000, 1960: 600000, 1970: 1000000, 1980: 500000, 1990: 450000},
    "Daimler-Benz": {1926: 8000, 1938: 30000, 1950: 33000, 1960: 170000, 1970: 400000, 1980: 600000, 1990: 900000, 1997: 900000},
    "DaimlerChrysler": {1998: 4500000, 2000: 4700000},
    "BMW": {1960: 50000, 1970: 160000, 1980: 340000, 1990: 520000, 2000: 830000, 2021: 2520000, 2022: 2400000, 2023: 2550000, 2024: 2450000, 2025: 2460000},
    "Daimler": {2021: 2100000, 2022: 2040000, 2023: 2040000, 2024: 1980000, 2025: 1800000},
    "Mazda": {1970: 430000, 1980: 1100000, 1990: 1400000, 2000: 900000},
    "Mitsubishi": {1970: 400000, 1980: 1100000, 1990: 1400000, 2000: 1600000},
    "Hyundai Motor Group": {1976: 10000, 1980: 60000, 1990: 700000, 2000: 2500000},
    "AvtoVAZ": {1971: 170000, 1975: 700000, 1980: 730000, 1990: 730000, 2000: 700000},
    "Suzuki": {1980: 500000, 1990: 900000, 2000: 1500000, 2018: 3300000, 2019: 3000000, 2020: 2600000, 2021: 2800000},
    "Skoda": {1930: 6000, 1950: 30000, 1970: 130000, 1990: 190000},
    "Oldsmobile": {1901: 425, 1903: 4000, 1905: 6500, 1907: 1200},
    "Opel": {1910: 4000, 1924: 20000, 1928: 43000},
    "Tesla": {2012: 3000, 2015: 51000, 2018: 245000, 2019: 367000, 2020: 500000, 2021: 936000, 2022: 1314000, 2023: 1809000, 2024: 1789000, 2025: 1640000},
    "Geely": {2010: 400000},
}
makers = {}
for n, d in MK.items():
    k = ALIAS.get(n, n)
    if k not in META:
        continue
    for y, v in d.items():
        makers.setdefault(k, {})[int(y)] = max(v, makers.get(k, {}).get(int(y), 0))
for k, d in HIST.items():
    makers.setdefault(k, {}).update(d)

out_m = []
for k, d in makers.items():
    name, c, lon, lat = META[k]
    s = to_series(d)
    if END.get(k):
        s = [p for p in s if p[0] <= END[k]]
    out_m.append({"n": name, "c": c, "lon": lon, "lat": lat, "s": s, "e": END.get(k)})
out_m.sort(key=lambda m: -max(v for _, v in m["s"]))

lay = {
    "id": "automotive", "name": "Automobilový průmysl", "from": 1895,
    "desc": "Kolik motorových vozidel (osobní i nákladní) se v daném roce vyrobilo v jednotlivých zemích; barva státu podle objemu výroby. Žebříček výrobců a zemí.",
    "source": "OICA a Ward's přes Wikipedii (země od 1950, výrobci od 2001; od 2018 prodeje), dříve přibližné historické údaje.",
    "countries": {c: to_series(d) for c, d in countries.items()},
    "makers": out_m,
}
json.dump(lay, open(os.path.join(ROOT, "data", "layers", "automotive.json"), "w"), ensure_ascii=False, separators=(",", ":"))
print(len(lay["countries"]), "zemí,", len(out_m), "výrobců")
for y in [1910, 1929, 1955, 1975, 1995, 2010, 2024]:
    def at(s):
        prev = None
        for yy, v in s:
            if yy == y: return v
            if yy > y:
                if prev is None: return 0
                return prev[1] + (v - prev[1]) * (y - prev[0]) / (yy - prev[0])
            prev = (yy, v)
        return prev[1] if prev and y - prev[0] <= 1 else 0
    tc = sorted(((at(s), c) for c, s in lay["countries"].items()), reverse=True)[:5]
    tm = sorted(((at(m["s"]), m["n"]) for m in out_m), reverse=True)[:5]
    print(y, "země:", ", ".join(f"{c} {v/1e6:.2f}" for v, c in tc), "| výrobci:", ", ".join(f"{n} {v/1e6:.2f}" for v, n in tm))
