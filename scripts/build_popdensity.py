# Hustota zalidnění: rasterizace hranic (data/borders, převedených do GeoJSON v geo/) proti dnešním zemím (world-atlas countries-50m)
# a výpočet podílů území; vstupy: gm/ (open-numbers/ddf--gapminder--population_historic), geo/countries.json, geo/b_*.json
import json, csv, math, os, numpy as np
from rasterio.features import rasterize
from rasterio.transform import from_origin
from shapely.geometry import shape
R = 0.1; W, H = int(360/R), int(180/R)
T = from_origin(-180, 90, R, R)
lat = 90 - (np.arange(H) + 0.5) * R
cellkm2 = (R*111.32)**2 * np.cos(np.radians(lat))  # per row
WROW = np.repeat(cellkm2[:, None], W, axis=1).ravel()

gm = list(csv.DictReader(open('gm/ddf--entities--geo--country.csv')))
num = {r['iso3166_1_numeric'].zfill(3): r['country'] for r in gm if r['iso3166_1_numeric']}
merge = {'Somaliland': 'som', 'Kosovo': 'srb', 'N. Cyprus': 'cyp', 'Siachen Glacier': 'ind'}
pop = {}
for r in csv.DictReader(open('gm/ddf--datapoints--population_total--by--geo--time.csv')):
    pop.setdefault(r['geo'], {})[int(r['time'])] = float(r['population_total'])
cfc = json.load(open('geo/countries.json'))
codes = []; shapes = []
for f in cfc['features']:
    g = num.get(str(f.get('id'))) or merge.get(f['properties']['name'])
    if not g or g not in pop or not f['geometry']: continue
    if g not in codes: codes.append(g)
    shapes.append((f['geometry'], codes.index(g) + 1))
C = rasterize(shapes, out_shape=(H, W), transform=T, fill=0, dtype='uint16', all_touched=False).ravel()
NC = len(codes) + 1
carea = np.bincount(C, weights=WROW, minlength=NC)
print('countries', len(codes), 'zero-area', [codes[i-1] for i in range(1, NC) if carea[i] == 0])

def fracs(fc):
    feats = fc['features']; out = []
    sh = [(f['geometry'], i + 1) for i, f in enumerate(feats) if f['geometry'] and f['geometry']['coordinates']]
    F = rasterize(sh, out_shape=(H, W), transform=T, fill=0, dtype='uint32').ravel() if sh else np.zeros(H*W, 'uint32')
    NF = len(feats) + 1
    joint = np.bincount(F.astype(np.int64) * NC + C, weights=WROW, minlength=NF * NC).reshape(NF, NC)
    farea = joint.sum(1)
    for i, f in enumerate(feats):
        row = joint[i + 1]; a = farea[i + 1]
        if not f['geometry']: out.append(None); continue
        pairs = [[int(c) - 1, round(float(row[c] / carea[c]), 4)] for c in np.nonzero(row[1:])[0] + 1 if carea[c] > 0 and row[c] / carea[c] >= 0.0005]
        if not f['geometry']['coordinates']: out.append([0, []]); continue
        if a == 0 or not pairs:
            s = shape(f['geometry']); p = s.representative_point()
            col = int((p.x + 180) / R); rw = int((90 - p.y) / R)
            c = int(C[min(rw, H-1) * W + min(col, W-1)])
            akm = s.area * (111.32**2) * math.cos(math.radians(p.y))
            if a == 0: a = akm
            if c and carea[c] > 0: pairs = [[c - 1, round(min(1, akm / carea[c]), 5)]]
        out.append([round(float(a)), pairs])
    return out

res = {'codes': codes, 'borders': {}}
for fn in sorted(os.listdir('geo')):
    if not fn.startswith('b_'): continue
    key = fn[2:-5]
    res['borders'][key] = fracs(json.load(open('geo/' + fn)))
    print(key, len(res['borders'][key]))
json.dump(res, open('fracs.json', 'w'))
json.dump({'codes': codes, 'pop': {c: pop[c] for c in codes}}, open('gmpop.json', 'w'))

# CShapes: features se v čase překrývají -> rasterizovat každý zvlášť v jeho okně
from rasterio.windows import from_bounds
C2 = C.reshape(H, W); W2 = WROW.reshape(H, W)
fc = json.load(open('geo/b_cshapes.json')); out = []
for f in fc['features']:
    g = f['geometry']
    if not g or not g['coordinates']: out.append([0, []] if g else None); continue
    s = shape(g); x0, y0, x1, y1 = s.bounds
    c0 = max(0, int((x0 + 180) / R) - 1); c1 = min(W, int((x1 + 180) / R) + 2)
    r0 = max(0, int((90 - y1) / R) - 1); r1 = min(H, int((90 - y0) / R) + 2)
    tr = from_origin(-180 + c0 * R, 90 - r0 * R, R, R)
    m = rasterize([(g, 1)], out_shape=(r1 - r0, c1 - c0), transform=tr, fill=0, dtype='uint8').astype(bool)
    cc = C2[r0:r1, c0:c1][m]; ww = W2[r0:r1, c0:c1][m]
    row = np.bincount(cc, weights=ww, minlength=NC); a = ww.sum()
    pairs = [[int(c) - 1, round(float(row[c] / carea[c]), 4)] for c in np.nonzero(row[1:])[0] + 1 if carea[c] > 0 and row[c] / carea[c] >= 0.0005]
    if a == 0 or not pairs:
        p = s.representative_point(); akm = s.area * (111.32**2) * math.cos(math.radians(p.y))
        c = int(C2[min(int((90 - p.y) / R), H-1), min(int((p.x + 180) / R), W-1)])
        if a == 0: a = akm
        if c and carea[c] > 0: pairs = [[c - 1, round(min(1, akm / carea[c]), 5)]]
    out.append([round(float(a)), pairs])
res['borders']['cshapes'] = out
json.dump(res, open('fracs.json', 'w'))
print('cshapes per-feature done')
