"""Zpracuje surová data z Wikidat do data/events.json.

Použití: python3 scripts/build_events.py <adresář_se_surovými_daty>

Výstup: jeden záznam na událost, v kompaktním tvaru (pole):
  [id, kategorie, název, rok_od, rok_do, nejistota_let, lon, lat, rozptyl_km,
   významnost, popis, cs_titul, en_titul, globální]
"""
import json, math, os, re, sys

RAW = sys.argv[1]
OUT = os.path.join(os.path.dirname(__file__), "..", "data", "events.json")

# pořadí rozhoduje, do které kategorie událost spadne, když je ve více souborech
ORDER = ["state", "war", "battle", "siege", "revolution", "rebellion", "treaty",
         "assassin", "epidemic", "earthquake", "eruption", "famine", "massacre",
         "expedition", "council", "university", "structure", "conflict"]

CATS = {"war": "war", "battle": "war", "siege": "war", "conflict": "war",
        "revolution": "politics", "rebellion": "politics", "treaty": "politics",
        "assassin": "politics", "state": "state",
        "epidemic": "disaster", "earthquake": "disaster", "eruption": "disaster",
        "famine": "disaster", "massacre": "disaster",
        "expedition": "explore", "council": "culture", "university": "culture",
        "structure": "culture"}

# události, které zasáhly celý svět – v aplikaci se zvýrazní září kolem zeměkoule
GLOBAL = {"Q361", "Q362", "Q8683", "Q81068910", "Q160649", "Q2251"}

# chybná data vzniku ve Wikidatech
BAD_STATES = {"Saúdská Arábie"}

FUZZ = {11: 0, 10: 0, 9: 0, 8: 5, 7: 50, 6: 500}


def year(v):
    m = re.match(r"^(-?)(\d+)-", v)
    if not m:
        return None
    y = int(m.group(2)) * (-1 if m.group(1) else 1)
    return y - 1 if y <= 0 else y  # RDF používá astronomické letopočty (rok 0 = 1 př. n. l.)


def point(v):
    m = re.match(r"Point\(([-\d.eE]+) ([-\d.eE]+)\)", v)
    if not m:
        return None
    lon, lat = float(m.group(1)), float(m.group(2))
    if abs(lat) > 90 or abs(lon) > 180:
        return None
    return (lon, lat)


def dist_km(a, b):
    la1, la2 = math.radians(a[1]), math.radians(b[1])
    dl = math.radians(b[0] - a[0])
    c = math.sin(la1) * math.sin(la2) + math.cos(la1) * math.cos(la2) * math.cos(dl)
    return 6371 * math.acos(max(-1, min(1, c)))


def centroid(pts):
    x = y = z = 0
    for lon, lat in pts:
        la, lo = math.radians(lat), math.radians(lon)
        x += math.cos(la) * math.cos(lo); y += math.cos(la) * math.sin(lo); z += math.sin(la)
    n = len(pts)
    x, y, z = x / n, y / n, z / n
    return (math.degrees(math.atan2(y, x)), math.degrees(math.atan2(z, math.hypot(x, y))))


items = {}
for key in ORDER:
    p = os.path.join(RAW, f"raw_{key}.json")
    if not os.path.exists(p):
        print("chybí", key)
        continue
    for r in json.load(open(p))["rows"]:
        v = {k: x["value"] for k, x in r.items()}
        qid = v["item"].rsplit("/", 1)[1]
        it = items.get(qid)
        if it is None:
            it = items[qid] = {"key": key, "sl": 0, "dates": [], "starts": [], "ends": [],
                               "coord": set(), "loc": set(), "cap": set(), "cty": set(), "v": {}}
        elif it["key"] != key:
            continue
        it["sl"] = max(it["sl"], int(v.get("sl", 0)))
        if "date" in v and year(v["date"]) is not None:
            it["dates"].append((year(v["date"]), int(v.get("prec", 9))))
        if "start" in v and year(v["start"]) is not None:
            it["starts"].append((year(v["start"]), int(v.get("sprec", 9))))
        if "end" in v and year(v["end"]) is not None:
            it["ends"].append(year(v["end"]))
        for f, s in (("coord", "coord"), ("locCoord", "loc"), ("capCoord", "cap"), ("ctyCoord", "cty")):
            if f in v and point(v[f]):
                it[s].add(point(v[f]))
        for f in ("csLabel", "enLabel", "csDesc", "enDesc", "csTitle", "enTitle"):
            if f in v and f not in it["v"]:
                it["v"][f] = v[f]

out = []
for qid, it in items.items():
    if it["dates"]:
        y0, prec = min(it["dates"])
    elif it["starts"]:
        y0, prec = min(it["starts"])
    else:
        continue
    y1 = max([y0] + it["ends"])
    if it["dates"] and not it["ends"]:
        y1 = max(d[0] for d in it["dates"])
    if y0 < -3500 or y0 > 2026 or y1 - y0 > 3000:
        continue
    fz = FUZZ.get(prec, 0 if prec > 11 else 1000)
    # místo: přesné souřadnice > místo konání > hlavní město > stát (nejméně přesné)
    spread = 0
    if it["coord"]:
        pts = list(it["coord"])
    elif it["loc"]:
        pts = list(it["loc"])
    elif it["cap"]:
        pts = list(it["cap"]); spread = 150
    elif it["cty"]:
        pts = list(it["cty"]); spread = 400
    else:
        continue
    c = centroid(pts) if len(pts) > 1 else pts[0]
    if len(pts) > 1:
        spread = max(spread, max(dist_km(c, p) for p in pts))
    spread = min(int(spread), 3000)
    v = it["v"]
    name = v.get("csLabel") or v.get("enLabel")
    if not name or re.match(r"^Q\d+$", name):
        continue
    name = name[0].upper() + name[1:]
    desc = v.get("csDesc") or v.get("enDesc") or ""
    cat = CATS[it["key"]]
    row = [qid, cat, name, y0, y1, fz, round(c[0], 3), round(c[1], 3), spread,
           it["sl"], desc, v.get("csTitle", ""), v.get("enTitle", ""),
           1 if qid in GLOBAL else 0]
    if cat == "culture":
        row[9] = max(1, it["sl"] // 2)  # univerzity a stavby mají články hlavně o dnešku
    if name in BAD_STATES:
        continue
    if cat == "state":
        # stát není bublina na celá staletí: vznik a zánik jsou dvě události
        row[9] = max(1, it["sl"] // 3)  # články o zemích mají přehnaně mnoho jazykových verzí
        out.append(row[:2] + [f"Vznik: {name}", y0, y0] + row[5:])
        if it["ends"] and y1 > y0:
            out.append([qid + "z", cat, f"Zánik: {name}", y1, y1] + row[5:])
        continue
    out.append(row)

out.sort(key=lambda e: -e[9])
with open(OUT, "w") as f:
    f.write("[\n" + ",\n".join(json.dumps(e, ensure_ascii=False) for e in out) + "\n]\n")
from collections import Counter
print(len(out), "událostí;", Counter(e[1] for e in out))
print("s českým článkem:", sum(1 for e in out if e[11]))
print("globální:", [e[2] for e in out if e[13]])
print("nejvýznamnější:", [e[2] for e in out[:15]])
