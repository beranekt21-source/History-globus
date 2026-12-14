"""Převede CShapes 2.0 (hranice států a kolonií 1886–2019) do formátu aplikace.

Vstup: cshapes_2_cow.topojson z balíčku cshapes (https://github.com/cran/cshapes,
inst/extdata/cshapes_2_cow.topojson.xz, rozbalit pomocí xz -d).
Výstup: GeoJSON s vlastnostmi
  n  název státu/území (anglicky, přeloží se přes data/names_cs.json)
  o  název vládnoucího státu u kolonií, protektorátů a okupací (jinak chybí)
  s, e  platnost jako desetinný rok (1886.0 … 2020.0)
  p  přesnost hranice: 3 = vymezená, 2 = nevymezená/sporná
Výsledek je potřeba zjednodušit nástrojem mapshaper (viz README):
  npx mapshaper out.geojson -simplify 10% keep-shapes -o format=topojson quantization=100000 data/borders/cshapes.json

Použití: python3 scripts/build_cshapes.py cshapes_2_cow.topojson out.geojson
"""
import datetime, json, sys


def decode(topo):
    arcs = []
    tr = topo.get("transform")
    for a in topo["arcs"]:
        if tr:
            x = y = 0
            pts = []
            for dx, dy in a:
                x += dx; y += dy
                pts.append([x * tr["scale"][0] + tr["translate"][0], y * tr["scale"][1] + tr["translate"][1]])
            arcs.append(pts)
        else:
            arcs.append(a)

    def ring(idx):
        out = []
        for i in idx:
            pts = arcs[i] if i >= 0 else arcs[~i][::-1]
            out.extend(pts if not out else pts[1:])
        return out

    def geom(g):
        if g["type"] == "Polygon":
            return {"type": "Polygon", "coordinates": [ring(r) for r in g["arcs"]]}
        if g["type"] == "MultiPolygon":
            return {"type": "MultiPolygon", "coordinates": [[ring(r) for r in p] for p in g["arcs"]]}
        return None
    return geom


def year(d, end=False):
    t = datetime.date.fromisoformat(d)
    if end:
        t += datetime.timedelta(days=1)
    y0 = datetime.date(t.year, 1, 1)
    return round(t.year + (t - y0).days / 365.25, 3)


topo = json.load(open(sys.argv[1], encoding="utf-8"))
obj = next(iter(topo["objects"].values()))
geom = decode(topo)
props = [g["properties"] for g in obj["geometries"]]
# kód COW -> název nezávislého státu (pro vlastníky kolonií)
code2name = {}
for p in sorted(props, key=lambda p: p["start"]):
    if p["status"] == "independent":
        code2name[str(p["cowcode"])] = p["country_name"]

feats = []
for g in obj["geometries"]:
    p = g["properties"]
    gm = geom(g)
    if not gm:
        continue
    pr = {"n": p["country_name"], "s": year(p["start"]), "e": year(p["end"], True), "p": 3 if p.get("b_def") == 1 else 2}
    owner = code2name.get(str(p.get("owner")))
    if p["status"] != "independent" and owner and owner != p["country_name"]:
        pr["o"] = owner
    feats.append({"type": "Feature", "properties": pr, "geometry": gm})
json.dump({"type": "FeatureCollection", "features": feats}, open(sys.argv[2], "w", encoding="utf-8"), ensure_ascii=False)
print(len(feats), "útvarů")
