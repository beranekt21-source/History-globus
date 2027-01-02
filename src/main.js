// Globus dějin – interaktivní zeměkoule světových dějin.
import { geoOrthographic, geoPath, geoGraticule10, geoDistance, geoCentroid, geoArea, geoInterpolate, geoContains, geoCircle, geoLength } from 'd3-geo';
import { feature } from 'topojson-client';

const $ = (s) => document.querySelector(s);
/* ---------- jazyk (cs / en – Globe in Time) ---------- */
const LANG = (() => {
  const q = new URLSearchParams(location.search).get('lang');
  if (q === 'en' || q === 'cs') { try { localStorage.setItem('lang', q); } catch (e) { /* bez úložiště */ } return q; }
  try { const s = localStorage.getItem('lang'); if (s === 'en' || s === 'cs') return s; } catch (e) { /* bez úložiště */ }
  const h = location.hostname;
  if (/globeintime/i.test(h)) return 'en';
  return 'cs';
})();
const EN = LANG === 'en';
const tx = (cs, en) => (EN ? en : cs);
const LOC = EN ? 'en-US' : 'cs-CZ';
const WIKI = EN ? 'en' : 'cs';
const ordinal = (n) => { const s = ['th', 'st', 'nd', 'rd'], v = n % 100; return n + (s[(v - 20) % 10] || s[v] || s[0]); };
const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

/* ---------- konstanty ---------- */
const CATS = {
  war: { name: tx('Války a bitvy', 'Wars and battles'), color: '#d64541' },
  politics: { name: tx('Politika a revoluce', 'Politics and revolutions'), color: '#3b6fd6' },
  state: { name: tx('Vznik a zánik států', 'Rise and fall of states'), color: '#8e5cc8' },
  disaster: { name: tx('Katastrofy a epidemie', 'Disasters and epidemics'), color: '#e08e0b' },
  explore: { name: tx('Objevy a výpravy', 'Discoveries and expeditions'), color: '#17a37a' },
  culture: { name: tx('Kultura a stavby', 'Culture and buildings'), color: '#c2549d' },
  tech: { name: tx('Technika a vynálezy', 'Technology and inventions'), color: '#0e9fb3' },
};
const DIFF = ['languages', 'religions', 'writing', 'printing', 'currency', 'crops', 'epidemics', 'railways', 'electricity'];
const ROUTES = ['trade', 'voyages', 'roads'];
const POP = 'population';
const SPACE = 'space';
const ECO = 'economy';
const AUTO = 'automotive';
const OLY = 'olympics', OLY_COL = '#0a7cc4';
const LAYER_FILES = [...ROUTES, ...DIFF, POP, SPACE, ECO, AUTO, OLY];
const PPL = 'people', PPL_COL = '#8e5cc8'; // osobnosti: jeden soubor s oběma jazyky, načítá se na pozadí
// vrstvy, které barví státy – zapnutá může být vždy jen jedna
const COLOR_LAYERS = [POP, ECO, AUTO];
const SPACE_COL = '#5b2c83';
const ERAS = EN ? [
  ['Early civilisations', -2500, 500], ['Bronze Age', -1500, 500], ['Classical antiquity', -300, 250],
  ['Roman Empire', 100, 250], ['Early Middle Ages', 700, 250], ['High Middle Ages', 1150, 250],
  ['Hussite era', 1430, 25], ['Age of Discovery', 1500, 25], ['Thirty Years\' War', 1630, 25],
  ['Enlightenment', 1750, 100], ['Industrial Revolution', 1840, 100], ['World War I', 1916, 10],
  ['World War II', 1942, 10], ['Cold War', 1970, 25], ['Present day', 2015, 10],
] : [
  ['Rané civilizace', -2500, 500], ['Doba bronzová', -1500, 500], ['Klasická antika', -300, 250],
  ['Římské císařství', 100, 250], ['Raný středověk', 700, 250], ['Vrcholný středověk', 1150, 250],
  ['Husitství', 1430, 25], ['Objevitelské plavby', 1500, 25], ['Třicetiletá válka', 1630, 25],
  ['Osvícenství', 1750, 100], ['Průmyslová revoluce', 1840, 100], ['1. světová válka', 1916, 10],
  ['2. světová válka', 1942, 10], ['Studená válka', 1970, 25], ['Současnost', 2015, 10],
];
// nelineární posuvník: novější dějiny dostanou víc místa
const KNOTS = [[-3000, 0], [-500, 0.17], [500, 0.33], [1500, 0.6], [1800, 0.78], [1900, 0.88], [2026, 1]];
const MIN_Y = -3000, MAX_Y = 2026;
const R_EARTH = 6371;

/* ---------- stav ---------- */
const S = {
  year: 1450, span: 25,
  rot: [-15, -35], zoom: 1,
  layers: new Set(['borders', 'events']),
  cats: new Set(Object.keys(CATS)),
  selected: null, // {type:'event'|'item'|'route'|'polity', ...}
  playing: false,
  seenLayers: new Set(),
  closed: new Set(),
  sideHid: false, panelHid: false, legendHid: innerWidth <= 860,
};

/* ---------- data ---------- */
const D = {
  land50: null, land110: null, borderYears: [], borders: new Map(), names: {},
  events: [], layers: {}, extracts: {}, media: { ev: {}, oly: {} },
};

/* ---------- pomocné funkce ---------- */
function fmtYear(y) {
  y = Math.round(y);
  return y < 0 ? `${-y} ${tx('př. n. l.', 'BC')}` : `${y}`;
}
function fmtRange(a, b) {
  if (a === b) return fmtYear(a);
  if (a < 0 && b < 0) return `${-a}–${-b} ${tx('př. n. l.', 'BC')}`;
  return `${fmtYear(a)} – ${fmtYear(b)}`;
}
function win() {
  const h = S.span / 2;
  return S.span <= 1 ? [S.year, S.year] : [Math.round(S.year - h), Math.round(S.year + h)];
}
function yearToPos(y) {
  for (let i = 1; i < KNOTS.length; i++) {
    const [y0, p0] = KNOTS[i - 1], [y1, p1] = KNOTS[i];
    if (y <= y1) return p0 + ((y - y0) / (y1 - y0)) * (p1 - p0);
  }
  return 1;
}
function posToYear(p) {
  for (let i = 1; i < KNOTS.length; i++) {
    const [y0, p0] = KNOTS[i - 1], [y1, p1] = KNOTS[i];
    if (p <= p1) return y0 + ((p - p0) / (p1 - p0)) * (y1 - y0);
  }
  return MAX_Y;
}
function niceYear(y) {
  // zaokrouhlení podle hustoty posuvníku
  const step = y < -500 ? 50 : y < 500 ? 10 : y < 1500 ? 5 : 1;
  y = Math.round(y / step) * step;
  if (y === 0) y = 1;
  return Math.max(MIN_Y, Math.min(MAX_Y, y));
}
function hashStr(s) {
  let h = 2166136261;
  for (let i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 16777619); }
  return h >>> 0;
}
function polityColor(name, dark) {
  const h = hashStr(name || '?');
  const hue = h % 360, sat = 38 + (h >> 9) % 22, lig = dark ? 38 + (h >> 13) % 14 : 58 + (h >> 13) % 14;
  return `hsl(${hue} ${sat}% ${lig}%)`;
}
function region(lon, lat) {
  if (lon < -30) return lat < 12 && lon > -82 ? 'Jižní Amerika' : 'Severní a Střední Amerika';
  if ((lat < -10 && lon > 110) || lon > 165 || lon < -150) return 'Austrálie a Oceánie';
  const arabia = lon > 34.5 && lat > 12;
  if (lat < 37 && lon > -20 && lon < 52 && !arabia && !(lat > 34.8 && lon > 11)) return 'Afrika';
  if (lat > 35 && lon > -25 && lon < 60 && !(lon > 26.5 && lat < 42) && !(lon > 40 && lat < 46)) return 'Evropa';
  return 'Asie';
}
const REGION_EN = { 'Evropa': 'Europe', 'Asie': 'Asia', 'Afrika': 'Africa', 'Severní a Střední Amerika': 'North and Central America', 'Jižní Amerika': 'South America', 'Austrálie a Oceánie': 'Australia and Oceania' };
const regionName = (r) => (EN ? REGION_EN[r] || r : r);
const isDark = () => {
  const t = document.documentElement.dataset.theme;
  return t ? t === 'dark' : matchMedia('(prefers-color-scheme: dark)').matches;
};
const reduced = matchMedia('(prefers-reduced-motion: reduce)').matches;
const TOUCH = matchMedia('(pointer: coarse)').matches; // prst = větší plocha pro klepnutí

/* ---------- plátno a projekce ---------- */
const base = $('#base'), over = $('#over');
const bctx = base.getContext('2d'), octx = over.getContext('2d');
let W = 0, H = 0, DPR = 1, R0 = 300, MOB = null;
const proj = geoOrthographic().clipAngle(90).precision(0.4);
const pathB = geoPath(proj, bctx), pathO = geoPath(proj, octx);

/* ---------- plynulé přechody při změně roku ----------
   Před změnou se současný obraz (podklad + popředí) zkopíruje na horní plátno,
   pod ním se nakreslí nový stav a kopie se průhledností rozplyne. */
const fadeC = $('#fade'), fctx = fadeC.getContext('2d');
let fadeRAF = 0, fadeMs = 0;
function startFade(ms) {
  if (reduced || !W) return;
  cancelAnimationFrame(fadeRAF); fadeMs = ms;
  fadeC.style.transition = 'none';
  fctx.setTransform(1, 0, 0, 1, 0, 0);
  fctx.clearRect(0, 0, fadeC.width, fadeC.height);
  fctx.drawImage(base, 0, 0, fadeC.width, fadeC.height); fctx.drawImage(over, 0, 0);
  fadeC.style.opacity = '1';
}
// rozplynout až po vykreslení nového stavu (o dva snímky později)
function finishFade() {
  if (!fadeMs) return;
  const ms = fadeMs; fadeMs = 0;
  cancelAnimationFrame(fadeRAF);
  fadeRAF = requestAnimationFrame(() => { fadeRAF = requestAnimationFrame(() => {
    fadeC.style.transition = `opacity ${ms}ms ease-out`;
    fadeC.style.opacity = '0';
  }); });
}
function stopFade() {
  if (fadeC.style.opacity === '0' && fadeC.style.transition === 'none') return;
  cancelAnimationFrame(fadeRAF); fadeMs = 0;
  fadeC.style.transition = 'none'; fadeC.style.opacity = '0';
}

function resize() {
  DPR = Math.min(window.devicePixelRatio || 1, 2);
  W = innerWidth; H = innerHeight;
  for (const c of [base, over, fadeC]) { c.width = Math.round(W * DPR); c.height = Math.round(H * DPR); }
  requestAnimationFrame(() => drawTimeline());
  const timeH = (TIME_H = $('#time').offsetHeight);
  document.documentElement.style.setProperty('--timeH', timeH + 'px');
  if (W <= 860) {
    // telefon: glóbus co největší do volného místa mezi hlavičkou a dolními panely
    const top = $('#top').getBoundingClientRect().bottom + 6;
    const bottom = H - timeH - 8 - (W <= 600 ? 46 : 0); // sbalený panel podrobností
    // při rozbaleném panelu podrobností (46 % výšky) se glóbus posune nahoru do volného místa
    const panelTop = H - timeH - 4 - H * 0.46;
    MOB = { top, cy: (top + bottom) / 2, cyOpen: Math.max(top + 60, (top + panelTop) / 2), cur: MOB?.cur };
    R0 = Math.max(120, Math.min(W * 0.47, (bottom - top) * 0.5));
  } else {
    MOB = null;
    R0 = Math.min(W, H - timeH) * 0.42;
  }
  dirty = true;
}
let TIME_H = 0, VIEW_ANG = Math.PI / 2, VIEW_CTR = [0, 0];
// je území (bod c s úhlovým poloměrem cap) aspoň zčásti v záběru?
const inView = (c, cap) => geoDistance(c, VIEW_CTR) < VIEW_ANG + cap;
// pevnina rozdělená na jednotlivé ostrovy/kontinenty, ať se kreslí jen to, co je v záběru
function landParts(fc) {
  if (fc._parts) return fc._parts;
  const out = [];
  for (const f of fc.features) {
    const g = f.geometry, polys = g.type === 'Polygon' ? [g.coordinates] : g.type === 'MultiPolygon' ? g.coordinates : [];
    for (const p of polys) {
      const pf = { type: 'Feature', geometry: { type: 'Polygon', coordinates: p } };
      const c = geoCentroid(pf); let cap = 0;
      for (const pt of p[0]) { const dd = geoDistance(c, pt); if (dd > cap) cap = dd; }
      out.push({ f: pf, c, cap: cap + 0.01, a: geoArea(pf) });
    }
  }
  return (fc._parts = out);
}
function landPath(fc) {
  if (VIEW_ANG > 1.45 && !interacting) { pathB(fc); return; }
  const lv = simpLevel();
  for (const p of landParts(fc)) {
    if (!inView(p.c, p.cap)) continue;
    if (!interacting) { pathB(p.f); continue; }
    p.lo ||= [];
    if (p.lo[lv] === undefined) {
      // vnější obrys musí zůstat; zjednodušený tvar se použije, jen když má zhruba stejnou plochu
      // (jinak by se mohl „obrátit“ a pokrýt celý glóbus – moře by zhnědlo)
      const rs = p.f.geometry.coordinates.map((ring) => simplifyRing(ring, simpTol(lv)));
      if (!rs[0]) p.lo[lv] = null;
      else {
        const f = { type: 'Feature', geometry: { type: 'Polygon', coordinates: rs.filter(Boolean) } };
        const a = geoArea(f);
        p.lo[lv] = a < 2 * Math.PI && Math.abs(a - p.a) <= Math.max(p.a * 0.3, 2e-5) ? f : p.f;
      }
    }
    if (p.lo[lv]) pathB(p.lo[lv]);
  }
}
function updateProj() {
  const timeH = TIME_H;
  let cy = (H - timeH) / 2 + 10;
  if (MOB) {
    const target = MOB.cy; // glóbus zůstává na místě i při otevření panelu
    MOB.cur = MOB.cur == null ? target : MOB.cur + (target - MOB.cur) * 0.22;
    MOB.anim = Math.abs(target - MOB.cur) > 0.5;
    if (!MOB.anim) MOB.cur = target;
    cy = MOB.cur;
  }
  proj.rotate([S.rot[0], S.rot[1], 0]).scale(R0 * S.zoom).translate([W / 2, cy]).precision(interacting ? 2.5 : 0.7)
    .clipExtent([[-20, -20], [W + 20, H + 20]]); // co je mimo obrazovku, se ořízne už v projekci
  // úhlový poloměr viditelné části koule (při přiblížení je vidět jen malý výsek)
  const r = R0 * S.zoom, dx = W / 2 + 20, dy = Math.max(cy, H - cy) + 20, d = Math.hypot(dx, dy);
  VIEW_ANG = d >= r ? Math.PI / 2 : Math.asin(d / r);
  VIEW_CTR = [-S.rot[0], -S.rot[1]];
}
const center = () => [-S.rot[0], -S.rot[1]];
const visible = (lon, lat) => geoDistance([lon, lat], center()) < Math.PI / 2 - 0.02;
const kmToPx = (km) => (km / R_EARTH) * proj.scale();

/* ---------- výběr dat pro aktuální období ---------- */
// Od roku 1886 používáme přesné hranice CShapes 2.0 (platné k danému datu),
// pro starší dobu přibližné mapy historical-basemaps.
const CS_FROM = 1886, CS_TO = 2019;
function borderYearFor(y) {
  if (y >= CS_FROM) return 'cs' + Math.min(y, CS_TO);
  let best = D.borderYears[0];
  for (const by of D.borderYears) if (by <= y && by < CS_FROM) best = by;
  return best;
}
function mkBorder(f, name, ruler, prec) {
  let a = geoArea(f);
  if (a > 2 * Math.PI) { // obrácené pořadí bodů – d3 by vyplnil zbytek světa
    f.geometry = rewind(f.geometry);
    a = geoArea(f);
  }
  if (ruler === name) ruler = null;
  return { f, name, cs: D.names[name] || name, ruler, rulerCs: ruler ? (D.names[ruler] || ruler) : null,
    prec: prec || 1, area: a, c: labelPoint(f), colorKey: ruler || name, pk: f._k, pi: f._i };
}
// Názvy států, které se v čase měnily (CShapes je vede pod jedním jménem).
const CS_NAMES = EN ? {
  'Turkey (Ottoman Empire)': [[1923.8, 'Ottoman Empire'], [1e9, 'Turkey']],
  'Russia (Soviet Union)': [[1917.85, 'Russian Empire'], [1922.99, 'Soviet Russia'], [1991.98, 'Soviet Union'], [1e9, 'Russia']],
  'Yugoslavia/Serbia': [[1918.92, 'Serbia'], [1929.75, 'Kingdom of Serbs, Croats and Slovenes'], [1992.3, 'Yugoslavia'], [2003.1, 'Federal Republic of Yugoslavia'], [2006.4, 'Serbia and Montenegro'], [1e9, 'Serbia']],
  'Germany (Prussia)': [[1918.86, 'German Empire'], [1e9, 'Germany']],
  'Austria-Hungary': [[1e9, 'Austria-Hungary']],
  'Iran (Persia)': [[1935.22, 'Persia'], [1e9, 'Iran']],
  'Myanmar (Burma)': [[1989.47, 'Burma'], [1e9, 'Myanmar']],
  'Congo, Democratic Republic of (Zaire)': [[1971.82, 'Congo'], [1997.38, 'Zaire'], [1e9, 'Democratic Republic of the Congo']],
  'Zimbabwe (Rhodesia)': [[1980.3, 'Rhodesia'], [1e9, 'Zimbabwe']],
  'Sri Lanka (Ceylon)': [[1972.39, 'Ceylon'], [1e9, 'Sri Lanka']],
  'Burkina Faso (Upper Volta)': [[1984.6, 'Upper Volta'], [1e9, 'Burkina Faso']],
  'Swaziland (Eswatini)': [[2018.3, 'Swaziland'], [1e9, 'Eswatini']],
  'Tanzania (Tanganyika)': [[1964.32, 'Tanganyika'], [1e9, 'Tanzania']],
  'Macedonia (FYROM/North Macedonia)': [[2019.12, 'Macedonia'], [1e9, 'North Macedonia']],
  'Yemen (Arab Republic of Yemen)': [[1990.39, 'North Yemen'], [1e9, 'Yemen']],
  'Cambodia (Kampuchea)': [[1e9, 'Cambodia']],
} : {
  'Turkey (Ottoman Empire)': [[1923.8, 'Osmanská říše'], [1e9, 'Turecko']],
  'Russia (Soviet Union)': [[1917.85, 'Ruské impérium'], [1922.99, 'Sovětské Rusko'], [1991.98, 'Sovětský svaz'], [1e9, 'Rusko']],
  'Yugoslavia/Serbia': [[1918.92, 'Srbsko'], [1929.75, 'Království SHS'], [1992.3, 'Jugoslávie'], [2003.1, 'Svazová republika Jugoslávie'], [2006.4, 'Srbsko a Černá Hora'], [1e9, 'Srbsko']],
  'Germany (Prussia)': [[1918.86, 'Německé císařství'], [1e9, 'Německo']],
  'Austria-Hungary': [[1e9, 'Rakousko-Uhersko']],
  'Iran (Persia)': [[1935.22, 'Persie'], [1e9, 'Írán']],
  'Myanmar (Burma)': [[1989.47, 'Barma'], [1e9, 'Myanmar']],
  'Congo, Democratic Republic of (Zaire)': [[1971.82, 'Kongo'], [1997.38, 'Zair'], [1e9, 'Demokratická republika Kongo']],
  'Zimbabwe (Rhodesia)': [[1980.3, 'Rhodesie'], [1e9, 'Zimbabwe']],
  'Sri Lanka (Ceylon)': [[1972.39, 'Cejlon'], [1e9, 'Srí Lanka']],
  'Burkina Faso (Upper Volta)': [[1984.6, 'Horní Volta'], [1e9, 'Burkina Faso']],
  'Swaziland (Eswatini)': [[2018.3, 'Svazijsko'], [1e9, 'Eswatini']],
  'Tanzania (Tanganyika)': [[1964.32, 'Tanganika'], [1e9, 'Tanzanie']],
  'Macedonia (FYROM/North Macedonia)': [[2019.12, 'Makedonie'], [1e9, 'Severní Makedonie']],
  'Yemen (Arab Republic of Yemen)': [[1990.39, 'Severní Jemen'], [1e9, 'Jemen']],
  'Cambodia (Kampuchea)': [[1e9, 'Kambodža']],
};
const csName = (n, y) => { const l = CS_NAMES[n]; if (!l) return D.names[n] || n; for (const [to, cs] of l) if (y < to) return cs; return D.names[n] || n; };
let csAll = null;
async function loadCShapes() {
  if (!csAll) {
    const t = await (await fetch('data/borders/cshapes.json')).json();
    const k = Object.keys(t.objects)[0];
    csAll = feature(t, t.objects[k]).features.map((f, i) => Object.assign(f, { _i: i, _k: 'cshapes' })).filter((f) => f.geometry).map((f) => {
      const p = f.properties;
      return Object.assign(mkBorder(f, p.n, p.o || null, p.p), { s: p.s, e: p.e });
    });
  }
  return csAll;
}
async function loadBorders(by) {
  if (D.borders.has(by)) return D.borders.get(by);
  let feats;
  if (typeof by === 'string') {
    const mid = +by.slice(2) + (+by.slice(2) >= CS_TO ? 0.99 : 0.5); // stav k 1. červenci (u posledního roku ke konci roku)
    feats = (await loadCShapes()).filter((b) => b.s <= mid && b.e > mid).map((b) => {
      if (!CS_NAMES[b.name] && !CS_NAMES[b.ruler]) return b;
      return Object.assign({}, b, { cs: csName(b.name, mid), rulerCs: b.ruler ? csName(b.ruler, mid) : null });
    });
  } else {
    const t = await (await fetch(`data/borders/${by}.json`)).json();
    const k = Object.keys(t.objects)[0];
    feats = feature(t, t.objects[k]).features.map((f, i) => Object.assign(f, { _i: i, _k: String(by) })).filter((f) => f.geometry).map((f) => {
      const p = f.properties;
      return mkBorder(f, p.NAME, p.SUBJECTO || null, p.BORDERPRECISION);
    });
  }
  D.borders.set(by, feats);
  return feats;
}
// zjednodušená hranice pro otáčení (Douglas–Peucker ve stupních); když by se tvar pokazil, zůstane původní
function simplifyRing(r, tol) {
  if (r.length < 8) return r;
  const keep = new Uint8Array(r.length); keep[0] = keep[r.length - 1] = 1;
  const st = [[0, r.length - 1]];
  while (st.length) {
    const [a, b] = st.pop();
    let md = 0, mi = -1;
    const [ax, ay] = r[a], [bx, by] = r[b], dx = bx - ax, dy = by - ay, l2 = dx * dx + dy * dy || 1e-12;
    for (let i = a + 1; i < b; i++) {
      const t = Math.max(0, Math.min(1, ((r[i][0] - ax) * dx + (r[i][1] - ay) * dy) / l2));
      const ex = ax + t * dx - r[i][0], ey = ay + t * dy - r[i][1], d = ex * ex + ey * ey;
      if (d > md) { md = d; mi = i; }
    }
    if (md > tol * tol) { keep[mi] = 1; st.push([a, mi], [mi, b]); }
  }
  const out = r.filter((_, i) => keep[i]);
  return out.length >= 4 ? out : null;
}
// úroveň zjednodušení podle přiblížení: tolerance asi 1,5 pixelu
const simpLevel = () => Math.max(0, Math.min(6, Math.round(Math.log2(S.zoom) * 2)));
const simpTol = (lv) => (1.5 * 180) / Math.PI / (R0 * 2 ** (lv / 2));
function lowFeature(b) {
  const lv = simpLevel(), tol = simpTol(lv);
  b.fls ||= [];
  if (b.fls[lv] !== undefined) return b.fls[lv] || b.f;
  const g = b.f.geometry;
  const poly = (p) => { const rs = p.map((r) => simplifyRing(r, tol)); return rs[0] ? rs.filter(Boolean) : null; };
  let ng = null;
  if (g.type === 'Polygon') { const p = poly(g.coordinates); if (p) ng = { type: 'Polygon', coordinates: p }; }
  else if (g.type === 'MultiPolygon') { const ps = g.coordinates.map(poly).filter(Boolean); if (ps.length) ng = { type: 'MultiPolygon', coordinates: ps }; }
  const f = ng && { type: 'Feature', geometry: ng, properties: {} };
  const a = f ? geoArea(f) : 0;
  b.fls[lv] = f && a < 2 * Math.PI && Math.abs(a - b.area) <= Math.max(b.area * 0.3, 2e-5) ? f : null;
  return b.fls[lv] || b.f;
}
// úhlový poloměr území kolem bodu popisku (pro vynechání území na odvrácené straně)
function capOf(b) {
  if (b.cap != null) return b.cap;
  let m = 0;
  const g = b.f.geometry, polys = g.type === 'Polygon' ? [g.coordinates] : g.type === 'MultiPolygon' ? g.coordinates : [];
  for (const p of polys) for (const pt of p[0] || []) { const d = geoDistance(b.c, pt); if (d > m) m = d; }
  return (b.cap = polys.length ? m + 0.01 : Math.PI);
}
function rewind(g) {
  const rev = (ring) => ring.slice().reverse();
  if (g.type === 'Polygon') return { type: 'Polygon', coordinates: g.coordinates.map(rev) };
  if (g.type === 'MultiPolygon') return { type: 'MultiPolygon', coordinates: g.coordinates.map((p) => p.map(rev)) };
  return g;
}
function labelPoint(f) {
  // těžiště největší části (aby popisek neskončil v moři mezi ostrovy)
  const g = f.geometry;
  if (g.type === 'MultiPolygon') {
    let best = null, ba = -1;
    for (const c of g.coordinates) {
      const a = geoArea({ type: 'Polygon', coordinates: c });
      if (a < 2 * Math.PI && a > ba) { ba = a; best = c; }
    }
    if (best) return geoCentroid({ type: 'Polygon', coordinates: best });
  }
  return geoCentroid(f);
}

function eventVisibility(e, w0, w1) {
  // 1 = v období, 0..1 = za hranou období, ale v mezích nejistoty data
  const a = e.y0 - e.fz, b = e.y1 + e.fz;
  if (b < w0 || a > w1) return 0;
  if (e.y1 >= w0 && e.y0 <= w1) return 1;
  return 0.45;
}
let curEvents = [];
function computeEvents() {
  const [w0, w1] = win();
  curEvents = [];
  if (!S.layers.has('events')) return;
  for (const e of D.events) {
    if (!S.cats.has(e.cat)) continue;
    const v = eventVisibility(e, w0, w1);
    if (v > 0) curEvents.push({ e, v });
  }
}
function layerItems(layer) {
  const [w0, w1] = win();
  return (layer.items || []).filter((it) => it.y <= w1 && (it.e == null || it.e >= w0));
}
function routesNow() {
  const [w0, w1] = win();
  const out = [];
  for (const id of ROUTES) {
    const L = D.layers[id];
    if (!L || !S.layers.has(id)) continue;
    for (const r of L.routes) if (r.y <= w1 && (r.e == null || r.e >= w0)) { r.L = L; out.push(r); }
  }
  return out;
}
function railsNow() {
  const L = D.layers.railways;
  if (!L?.lines || !S.layers.has('railways')) return [];
  const [, w1] = win();
  return L.lines.filter((l) => l.y <= w1);
}
let railHits = [];
// kosmonautika: kosmodromy, které už v daném období existují, a mise z období
function spaceNow() {
  const L = D.layers[SPACE];
  if (!L || !S.layers.has(SPACE)) return [];
  const [w0, w1] = win();
  const out = [];
  for (const site of L.sites) {
    const all = L.missions.filter((m) => m.s === site.id && m.y <= w1);
    if (!all.length) continue;
    const cur = all.filter((m) => m.y >= w0 || (m.e != null && m.e >= w0));
    out.push({ site, all, cur });
  }
  return out;
}
let spaceHits = [];
// olympijské hry: pořadatelská města; „právě probíhající“ jsou hry z období
// nebo poslední hry dané sezóny, od kterých ještě neuplynuly čtyři roky
const olySeason = (s) => (s === 'L' ? tx('letní', 'Summer') : tx('zimní', 'Winter'));
const olyTitle = (g) => (EN ? `${g.y} ${g.s === 'L' ? 'Summer' : 'Winter'} Olympics` : `${g.s === 'L' ? 'Letní' : 'Zimní'} olympijské hry ${g.y}`);
function olyLast(s, y = S.year) { const G = D.layers[OLY]?.games || []; let r = null; for (const g of G) if (g.s === s && !g.x && g.y <= y) r = g; return r; }
function olyNow() {
  const L = D.layers[OLY];
  if (!L || !S.layers.has(OLY)) return [];
  const [w0, w1] = win(), by = new Map();
  // poslední hry každé sezóny ke zvolenému roku (i zrušené), pokud od nich neuplynuly 4 roky
  const last = {}; for (const g of L.games) if (g.y <= S.year) last[g.s] = g;
  for (const g of L.games) {
    if (g.y > w1) continue;
    let o = by.get(g.c); if (!o) by.set(g.c, (o = { id: g.c, city: L.cities[g.c], all: [], cur: [], win: false }));
    o.all.push(g);
    if (last[g.s] === g && S.year - g.y < 4) o.cur.push(g);
    if (g.y >= w0) o.win = true;
  }
  return [...by.values()].filter((o) => o.all.some((g) => !g.x) || o.cur.length);
}
let olyHits = [];
/* ---------- osobnosti ---------- */
const PPL_OFF = new Set(); // obory skryté v legendě
const pplOn = () => S.layers.has(PPL) && !!D.layers[PPL];
function loadPeople(L) {
  const ix = Object.fromEntries(L.cols.map((c, i) => [c, i]));
  L.key = PPL;
  L.list = L.people.map((r) => {
    const v = (k) => r[ix[k]];
    const p = { q: v('q'), n: EN ? v('n_en') : v('n'), b: v('b'), d: v('d'), lon: v('lon'), lat: v('lat'), sl: v('sl'), g: v('g'),
      desc: EN ? v('desc_en') : v('desc') || '', wiki: EN ? v('en') : v('cs'), wikiEn: v('en'), img: v('img'), imgh: v('imgh'),
      bp: EN ? v('bp_en') || v('bp') : v('bp'), dp: EN ? v('dp_en') || v('dp') : v('dp'), at: v('at') };
    p.e = p.d ?? (p.b < 1930 ? p.b + 70 : MAX_Y); // bez data úmrtí: žije, u starších odhad
    return p;
  });
  L.byQ = new Map(L.list.map((p) => [p.q, p]));
  for (const g of Object.values(L.groups)) if (EN) g.name = g.name_en;
  if (EN) { L.desc = L.desc_en; L.source = L.source_en; }
  delete L.people;
}
const pplAge = (p, y) => y - p.b - (p.b < 0 && y > 0 ? 1 : 0);
const pplLife = (p) => (p.d != null ? fmtRange(p.b, p.d).replace(' – ', '–') : `${tx('nar.', 'b.')} ${fmtYear(p.b)}`);
// rok, kdy byl člověk v nejlepších letech (pro skok na časové ose)
const pplYear = (p) => Math.min(MAX_Y, p.b + Math.max(20, Math.min(45, Math.round((p.e - p.b) * 0.65))));
let pplCache = { k: '' };
function pplNow() {
  if (!pplOn()) return [];
  const [w0, w1] = win(), k = `${w0}|${w1}|${[...PPL_OFF].join()}`;
  if (pplCache.k !== k) pplCache = { k, list: D.layers[PPL].list.filter((p) => p.b + 15 <= w1 && p.e >= w0 && !PPL_OFF.has(p.g)) };
  return pplCache.list;
}
let pplHits = [];
function commonsThumb(f, h, w = 240) {
  if (!f || /\.tiff?$/i.test(f)) return '';
  const F = f.replace(/ /g, '_'), e = encodeURIComponent(F);
  return `https://upload.wikimedia.org/wikipedia/commons/thumb/${h[0]}/${h}/${e}/${w}px-${e}${/\.svg$/i.test(F) ? '.png' : ''}`;
}
const pplRow = (p) => row(`data-ppl="${p.q}"`, pplLife(p), p.n, D.layers[PPL].groups[p.g].name);
/* ---------- sport: mistři nejvyšších lig, poháry a ocenění (fotbal, hokej) ---------- */
const SPORTS = { football: { col: '#2e8b3a', n: tx('Fotbal', 'Football') }, hockey: { col: '#2f6fd0', n: tx('Hokej', 'Ice hockey') } };
const SP_IDS = Object.keys(SPORTS);
const spOn = (k) => S.layers.has(k) && !!D.layers[k];
function loadSport(k, L) {
  L.key = k;
  L.byLeague = L.leagues.map(() => []);
  for (const c of L.champs) L.byLeague[c[0]].push(c);
  L.tabSet = new Set(L.withTab);
  L.desc = k === 'football'
    ? tx('Mistři nejvyšších evropských lig v daném roce, s tabulkou a nejlepším střelcem, kde jsou ve Wikidatech. K tomu Liga mistrů, Pohár UEFA, Zlatý míč a mistrovství světa a Evropy.', 'Champions of the top European leagues in the selected year, with the table and top scorer where Wikidata has them, plus the Champions League, UEFA Cup, Ballon d\'Or and the World and European Championships.')
    : tx('Mistři nejvyšších hokejových lig v Evropě a vítěz NHL, k tomu mistrovství světa, olympijské turnaje a Liga mistrů.', 'Champions of the top ice hockey leagues in Europe and the NHL winner, plus World Championships, Olympic tournaments and the Champions Hockey League.');
  L.source = tx('Wikidata (CC0): sezóny lig, vítězové, tabulky a střelci. U starších let a menších lig údaje chybějí.', 'Wikidata (CC0): league seasons, winners, tables and top scorers. Data are missing for early years and smaller leagues.');
}
const clubN = (L, q) => { const c = L.clubs[q] || L.people?.[q]; return c ? (EN ? c[1] : c[0]) : ''; };
/* ---------- stavby a díla ---------- */
const WRK = 'works', WRK_COL = '#b8860b';
const BEER = 'beer', BEER_COL = '#c98a1b', WINE = 'wine', WINE_COL = '#8e1f3f', COFFEE = 'coffee', COFFEE_COL = '#6f4e37';
const TOWNS = 'towns', TOWNS_COL = '#34495e', CAST = 'castles', CAST_COL = '#7b5e3b', HOUSES = 'houses', HOUSES_COL = '#8e44ad', NOBLES = 'nobles', NOBLES_COL = '#a93226';
const PTL = [WRK, BEER, WINE, COFFEE, TOWNS, CAST, HOUSES, NOBLES]; // vrstvy bodů ve stejném formátu: stavby a díla, gastronomie, sídla
const PT_LAZY = new Set([TOWNS, CAST, NOBLES]); // velké soubory: načíst až po zapnutí vrstvy
const PT_OFF = Object.fromEntries(PTL.map((k) => [k, new Set()]));
const PT_NAMES = { [WRK]: ['Stavby a díla', 'Buildings and works'], [BEER]: ['Pivo', 'Beer'], [WINE]: ['Víno', 'Wine'], [COFFEE]: ['Káva', 'Coffee'], [TOWNS]: ['Obce a města', 'Towns and villages'], [CAST]: ['Hrady a zámky', 'Castles and châteaux'], [HOUSES]: ['Vládnoucí rody', 'Ruling houses'], [NOBLES]: ['Šlechtické rody', 'Noble families'] };
const PT_NOW = { [WRK]: ['Stavby a díla doby', 'Buildings and works of the time'], [BEER]: ['Pivo v této době', 'Beer at this time'], [WINE]: ['Víno v této době', 'Wine at this time'], [COFFEE]: ['Káva v této době', 'Coffee at this time'], [TOWNS]: ['Obce a města: první zmínka v tomto období', 'Towns first recorded in this period'], [CAST]: ['Hrady a zámky: nově v tomto období', 'Castles new in this period'], [HOUSES]: ['Vládnoucí rody v této době', 'Ruling houses at this time'], [NOBLES]: ['Šlechtické rody: sídla nově získaná v tomto období', 'Noble families: seats acquired in this period'] };
const wrkOn = (k = WRK) => S.layers.has(k) && !!D.layers[k];
const ptName = (k) => tx(...PT_NAMES[k]);
const ptByQ = (q) => { for (const k of PTL) { const w = D.layers[k]?.byQ.get(q); if (w) return w; } return null; };
function loadWorks(L, key = WRK) {
  const ix = Object.fromEntries(L.cols.map((c, i) => [c, i]));
  L.key = key;
  L.list = L.works.map((r) => {
    const v = (k) => r[ix[k]];
    const g = v('g'), y = v('y');
    // před začátkem časové osy (3000 př. n. l.) se ukazuje v prvním období, s pravým rokem v popisku
    return { k: key, q: v('q'), n: (EN && v('n_en')) || v('n'), y, vy: Math.max(y, MIN_Y), e: v('e'), lon: v('lon'), lat: v('lat'), sl: v('sl'), g, b: !!L.groups[g].build, rg: !!L.groups[g].range,
      wq: ix.wq != null ? v('wq') : v('q'), c: !!(ix.c != null && v('c')), par: (ix.par != null && v('par')) || '',
      desc: (EN ? v('desc_en') : v('desc')) || '', wiki: EN ? v('en') : v('cs'), wikiEn: v('en'), wikiCs: v('cs'), img: v('img'), imgh: v('imgh'),
      au: v('au').map((a) => ({ q: a[0], n: EN ? a[2] : a[1] })), kind: EN ? v('kind_en') : v('kind'), pl: EN ? v('pl_en') : v('pl'), at: v('at'), bpl: v('bpl') };
  });
  L.byQ = new Map(L.list.map((w) => [w.q, w]));
  L.byAu = new Map();
  for (const w of L.list) for (const a of w.au) { if (!a.q) continue; if (!L.byAu.has(a.q)) L.byAu.set(a.q, []); L.byAu.get(a.q).push(w); }
  for (const g of Object.values(L.groups)) if (EN) g.name = g.name_en;
  if (EN) { L.desc = L.desc_en; L.source = L.source_en; L.legend = L.legend_en; }
  delete L.works;
}
// stavba stojí od vzniku do zániku; dílo se ukazuje v období, kdy vzniklo
// milník s rozsahem (prohibice) trvá od–do
const wrkVis = (w, w0, w1) => (w.b ? w.vy <= w1 && (w.e == null || w.e >= w0) : w.vy <= w1 && (w.rg && w.e != null ? w.e : w.vy) >= w0);
const wrkCache = {};
function wrkNow(lk = WRK) {
  if (!wrkOn(lk)) return [];
  const [w0, w1] = win(), k = `${w0}|${w1}|${[...PT_OFF[lk]].join()}`;
  if (wrkCache[lk]?.k !== k) {
    // nově postavené a nová díla mají přednost před stavbami, které už dávno stojí
    const sc = (w) => w.sl * (!w.b || w.vy >= w0 ? 2.2 : 1);
    wrkCache[lk] = { k, list: D.layers[lk].list.filter((w) => wrkVis(w, w0, w1) && !PT_OFF[lk].has(w.g)).sort((a, b) => sc(b) - sc(a)) };
  }
  return wrkCache[lk].list;
}
let wrkHits = [];
const wrkWhen = (w) => `${w.c ? tx('kol. ', 'c. ') : ''}${w.b ? `${fmtYear(w.y)}${w.e != null ? `–${fmtYear(w.e)}` : ''}` : w.rg && w.e != null ? fmtRange(w.y, w.e) : fmtYear(w.y)}`;
const wrkRow = (w) => row(`data-wrk="${w.q}"`, wrkWhen(w), w.n, w.au[0]?.n || D.layers[w.k].groups[w.g].name);
const spName = (L, c) => c[5] || clubN(L, c[2]); // u starších sezón historický název klubu
const shortClub = (n) => n.replace(/\s+(A\.?F\.?C\.?|F\.?C\.?|C\.?F\.?|S\.?C\.?|FK|SK|HC|HK|BK|IF|FF|SV)$/, '').replace(/^(1\.\s?FC|FC|FK|SK|AC|AS|SL|HC|HK|SV|VfB|VfL|SSC|RSC|PFK|NK|MŠK|ŠK|BSC|TSV|SC|CF|CD|KS|GNK|HNK)\s+/, '');
// mistr každé ligy ke zvolenému roku (sezóna skončila letos, nebo loni)
function spNow(k) {
  const L = D.layers[k], out = [];
  for (const arr of L.byLeague) { let best = null; for (const c of arr) { if (c[1] <= S.year) best = c; else break; } if (best && S.year - best[1] <= 1) out.push(best); }
  return out;
}
let spHits = [];
function spTabs(k) {
  const L = D.layers[k];
  if (!L.tabs && !L.tabLoading) { L.tabLoading = true; getJSON(`data/layers/${k}_tab.json`).then((t) => { L.tabs = t; if (CX.open && CX.kind === 'sport') renderCtx(); }).catch(() => { L.tabs = {}; }); }
  return L.tabs;
}
function openSport(k, c, tab) {
  const L = D.layers[k];
  if (c && L.tabSet.has(c[3])) spTabs(k);
  openCtx({ kind: 'sport', sk: k, c, y: c ? c[1] : S.year, tab: tab || (c ? (L.tabSet.has(c[3]) || L.scorers[c[3]] ? 't' : 'h') : 'g') });
  dirty = true;
}
const wdLink = (q, lang) => `https://www.wikidata.org/wiki/Special:GoToLinkedPage/${lang}wiki/${q}`;
// souhrn mezinárodních soutěží a ocenění za rok
function spGlobal(k, y) {
  const L = D.layers[k], out = [];
  for (const [ck, cu] of Object.entries(L.cups)) {
    const e = cu.ed.find((x) => x[0] === y); if (!e) continue;
    const nm = EN ? cu.n[1] : cu.n[0];
    const top4 = ck === 'wc' || ck === 'euro' || ck === 'wch' || ck === 'oh';
    out.push({ k: ck, nm, q: e[1], w: e[2], rest: e[3], top4 });
  }
  for (const a of Object.values(L.awards)) { const x = a.list.filter((r) => r[0] === y); if (x.length) out.push({ nm: EN ? a.n[1] : a.n[0], award: x.map((r) => clubN(L, r[1])).join(', ') }); }
  return out;
}
const MEDAL = ['🥇', '🥈', '🥉', '4.'];
function spGlobalHtml(k, y, full) {
  const L = D.layers[k], g = spGlobal(k, y);
  if (!g.length) return '';
  return `<ul class="spglob">${g.map((o) => {
    if (o.award) return `<li><span class="sk">${esc(o.nm)}</span><b>${esc(o.award)}</b></li>`;
    const link = full ? ` <a href="${wdLink(o.q, WIKI)}" target="_blank" rel="noopener" class="spa">${tx('Wikipedie', 'Wikipedia')} ›</a>` : '';
    if (o.top4 && full) return `<li><span class="sk">${esc(o.nm)} ${y}</span>${link}<ol class="sp4">${[o.w, ...o.rest].map((q, i) => `<li><span>${MEDAL[i]}</span>${esc(clubN(L, q))}</li>`).join('')}</ol></li>`;
    return `<li><span class="sk">${esc(o.nm)}${o.top4 ? ' ' + y : ''}</span><b>${esc(clubN(L, o.w))}</b>${o.rest.length && !o.top4 ? `<span class="sr"> · ${tx('finalista', 'runner-up')} ${esc(clubN(L, o.rest[0]))}</span>` : ''}${link}</li>`;
  }).join('')}</ul>`;
}
function spCtxHtml() {
  const k = CX.sk, L = D.layers[k], c = CX.c, y = CX.y;
  let h = `<div class="rkhead"><h2>${c ? esc(spName(L, c)) : `${esc(SPORTS[k].n)} ${esc(fmtYear(y))}`}<span>${c ? `${c[5] ? `${tx('dnes', 'now')} ${esc(clubN(L, c[2]))} · ` : ''}${tx('Mistr ligy', 'League champion')} · ${esc(EN ? L.leagues[c[0]].n[1] : L.leagues[c[0]].n[0])} ${esc(c[4])}` : tx('Mezinárodní soutěže a ocenění', 'International competitions and awards')}</span></h2><button class="rkx" data-cxclose aria-label="${tx('Zavřít', 'Close')}">×</button></div>`;
  const tabs = [];
  if (c) tabs.push(['t', tx('Sezóna', 'Season')], ['h', tx('Mistři ligy', 'League champions')]);
  tabs.push(['g', `${tx('Svět', 'World')} ${y}`]);
  h += `<div class="rktabs">${tabs.map(([id, n]) => `<button aria-selected="${CX.tab === id}" data-cxtab="${id}">${esc(n)}</button>`).join('')}</div>`;
  if (CX.tab === 't' && c) {
    const sc = L.scorers[c[3]];
    if (sc) h += `<p class="cxnow">⚽︎ ${tx('Nejlepší střelec', 'Top scorer')}: <b>${sc.map((x) => esc(clubN(L, x[0]))).join(', ')}</b>${sc[0][1] ? ` (${esc(shortClub(clubN(L, sc[0][1])))})` : ''} – ${sc[0][2]} ${EN ? 'goals' : sc[0][2] >= 5 ? 'gólů' : 'góly'}</p>`.replace('⚽︎', k === 'hockey' ? '🏒' : '⚽︎');
    if (L.tabSet.has(c[3])) {
      const T = spTabs(k);
      if (!T) h += `<p class="rknote">${tx('Načítám tabulku…', 'Loading the table…')}</p>`;
      else {
        const rows = T[c[3]] || [], foot = k === 'football';
        const p3 = c[1] >= 1995 || (L.leagues[c[0]].c === 'eng' && c[1] >= 1982);
        const hasD = rows.some((r) => r[4] != null);
        h += `<table class="sptab"><thead><tr><th>#</th><th>${tx('Klub', 'Club')}</th><th title="${tx('zápasy', 'played')}">${tx('Z', 'P')}</th><th title="${tx('výhry', 'won')}">${tx('V', 'W')}</th>${hasD ? `<th title="${tx('remízy', 'drawn')}">${tx('R', 'D')}</th>` : ''}<th title="${tx('prohry', 'lost')}">${tx('P', 'L')}</th><th>${tx('Skóre', 'Goals')}</th>${foot ? `<th title="${tx('body (dopočtené)', 'points (computed)')}">${tx('B', 'Pts')}</th>` : ''}</tr></thead><tbody>${rows.map((r) => {
          const cl = L.clubs[r[0]], pts = foot && r[3] != null && r[4] != null ? r[3] * (p3 ? 3 : 2) + r[4] : '';
          return `<tr class="${r[0] === c[2] ? 'cur' : ''}"><td>${r[1] ?? ''}</td><td>${cl?.[2] != null ? `<button class="link" data-cxfly="${cl[2]},${cl[3]}">${esc(clubN(L, r[0]))}</button>` : esc(clubN(L, r[0]))}</td><td>${r[2] ?? ''}</td><td>${r[3] ?? ''}</td>${hasD ? `<td>${r[4] ?? ''}</td>` : ''}<td>${r[5] ?? ''}</td><td>${r[6] != null && r[7] != null ? `${r[6]}:${r[7]}` : ''}</td>${foot ? `<td><b>${pts}</b></td>` : ''}</tr>`;
        }).join('')}</tbody></table>`;
        if (foot) h += `<p class="rknote">${tx('Body jsou dopočtené z výher a remíz (za výhru', 'Points are computed from wins and draws (')} ${p3 ? 3 : 2}${tx(' body), případné odečty bodů nejsou zahrnuté.', ' for a win); point deductions are not included.')}</p>`;
      }
    } else h += `<p class="rknote">${tx('Tabulka této sezóny ve Wikidatech zatím není.', 'Wikidata has no table for this season yet.')}</p>`;
    h += `<p class="rknote">${c[3].startsWith('wk:') ? tx('Mistr podle přehledu na české Wikipedii', 'Champion taken from the Czech Wikipedia list') : `<a href="${wdLink(c[3], WIKI)}" target="_blank" rel="noopener">${tx('Sezóna na Wikipedii', 'Season on Wikipedia')} ›</a>${EN ? '' : ` · <a href="${wdLink(c[3], 'en')}" target="_blank" rel="noopener">EN ›</a>`}`}${L.clubs[c[2]][EN ? 7 : 6] ? ` · <a href="https://${WIKI}.wikipedia.org/wiki/${encodeURIComponent(L.clubs[c[2]][EN ? 7 : 6].replace(/ /g, '_'))}" target="_blank" rel="noopener">${esc(shortClub(clubN(L, c[2])))} ›</a>` : ''}</p>`;
  } else if (CX.tab === 'h' && c) {
    const arr = L.byLeague[c[0]], cnt = {};
    for (const x of arr) if (x[1] <= c[1]) cnt[x[2]] = (cnt[x[2]] || 0) + 1;
    const most = Object.entries(cnt).sort((a, b) => b[1] - a[1]).slice(0, 5);
    h += `<p class="cxnow">${EN ? `Most titles up to ${c[4]}` : `Nejvíc titulů do sezóny ${c[4]}`}: ${most.map(([q, n]) => `<b>${esc(shortClub(clubN(L, q)))}</b> ${n}×`).join(', ')}</p>`;
    h += `<ul class="list splist">${arr.slice().reverse().map((x) => `<li${x === c ? ' class="here"' : ''}><button data-cxsp="${x[0]}|${x[1]}"><span class="y">${esc(x[4])}</span><span class="nm">${esc(spName(L, x))}</span></button></li>`).join('')}</ul>`;
  } else {
    const g = spGlobalHtml(k, y, true);
    h += g || `<p class="rknote">${EN ? `No international competition or award in our data for ${y}.` : `V roce ${y} v našich datech žádná mezinárodní soutěž ani ocenění nejsou.`}</p>`;
    const nx = Object.values(L.cups).flatMap((cu) => cu.ed.map((e) => e[0])).concat(Object.values(L.awards).flatMap((a) => a.list.map((r) => r[0])));
    const prev = Math.max(-Infinity, ...nx.filter((v) => v < y)), next = Math.min(Infinity, ...nx.filter((v) => v > y));
    h += `<p class="rknote">${isFinite(prev) ? `<button class="link" data-cxgy="${prev}">‹ ${prev}</button>` : ''}${isFinite(prev) && isFinite(next) ? ' · ' : ''}${isFinite(next) ? `<button class="link" data-cxgy="${next}">${next} ›</button>` : ''}</p>`;
  }
  h += `<p class="rknote">${tx('Zdroj', 'Source')}: ${esc(L.source)}</p>`;
  return h;
}
function globalNow() {
  const [w0, w1] = win();
  const out = D.events.filter((e) => e.glob && e.y0 <= w1 && e.y1 >= w0).map((e) => ({ name: e.name, ev: e }));
  const epi = D.layers.epidemics;
  if (epi) for (const g of epi.global) if (g.y <= w1 && g.e >= w0 && !out.some((o) => /covid/i.test(o.name) && /covid/i.test(g.n))) out.push({ name: g.n, item: g, layer: epi });
  return out;
}

// popisek vedle puntíku (kosmodromy, olympiády): napravo, a když se nevejde, nalevo
function pointLabel(ctx, x, y, r, lines, mainCol) {
  const dark = isDark();
  ctx.textBaseline = 'middle';
  const fonts = lines.map(([, main], i) => (main && i === 0 ? '600 12.5px Inter, sans-serif' : '500 11.5px Inter, sans-serif'));
  // dlouhé názvy zkrátit, ať se vejdou na displej
  const maxW = Math.min(320, W * 0.62);
  lines.forEach((ln, i) => {
    ctx.font = fonts[i];
    if (ctx.measureText(ln[0]).width > maxW) { let t = ln[0]; while (t.length > 8 && ctx.measureText(t + '…').width > maxW) t = t.slice(0, -1); ln[0] = t.trimEnd() + '…'; }
  });
  const ws = lines.map(([t], i) => { ctx.font = fonts[i]; return ctx.measureText(t).width; });
  const tw = Math.max(0, ...ws), h = lines.length * 15, top = y - h / 2;
  // napravo od puntíku, a když se nevejde, nalevo
  const right = x + r + 6 + tw + 3 <= W - 3;
  const lx = right ? x + r + 6 : x - r - 6;
  const box = right ? [lx - 2, top - 2, lx + tw + 3, top + h + 2] : [lx - tw - 3, top - 2, lx + 2, top + h + 2];
  // překryv jen s jinými popisky z popředí (ne s názvy států v podkladu)
  if (!lines.length || box[0] < 3 || box[2] > W - 3 || box[1] < (MOB ? MOB.top : 3) || labelBoxes.some((o) => !o.base && box[0] < o[2] && box[2] > o[0] && box[1] < o[3] && box[3] > o[1])) return;
  labelBoxes.push(box);
  ctx.textAlign = right ? 'left' : 'right';
  lines.forEach(([txt, main], i) => {
    const ly = top + 7.5 + i * 15;
    ctx.font = fonts[i];
    ctx.lineWidth = 3.5; ctx.strokeStyle = dark ? 'rgba(4,7,12,.9)' : 'rgba(255,255,255,.94)'; ctx.strokeText(txt, lx, ly);
    ctx.fillStyle = main ? mainCol : dark ? '#ccc' : '#444'; ctx.fillText(txt, lx, ly);
  });
  ctx.textAlign = 'left';
}

/* ---------- slité skvrny tematických vrstev ---------- */
const tcan = document.createElement('canvas'), tctx = tcan.getContext('2d'), pathT = geoPath(proj, tctx);
function shade(hex, f) {
  const n = parseInt(hex.slice(1), 16);
  const c = (v) => Math.round(v * f).toString(16).padStart(2, '0');
  return `#${c(n >> 16)}${c((n >> 8) & 255)}${c(n & 255)}`;
}
function drawMergedBlobs(ctx) {
  const [, w1] = win();
  const rot = proj.rotate(), center = [-rot[0], -rot[1]];
  const k = (180 / Math.PI) / proj.scale(); // px -> stupně na kouli
  const buckets = [];
  for (const id of DIFF) {
    const L = D.layers[id];
    if (!L || !S.layers.has(id)) continue;
    const by = new Map();
    for (const it of layerItems(L)) {
      const rr = Math.max(9, kmToPx(it.r * (id === 'railways' ? 0.8 : 1)));
      const deg = rr * k;
      // vynechat skvrny celé za obzorem
      if (!inView([it.lon, it.lat], (deg * Math.PI) / 180)) continue;
      const ending = it.e != null && it.e <= w1; // končící (vytlačené) jsou bledší
      const key = it.g + (ending ? '|e' : '');
      if (!by.has(key)) by.set(key, { col: L.groups[it.g]?.color || '#888', a: (id === 'epidemics' ? 0.78 : id === 'railways' ? 0.32 : 0.58) * (ending ? 0.5 : 1), list: [] });
      by.get(key).list.push({ c: [it.lon, it.lat], deg, rr });
    }
    buckets.push(...by.values());
  }
  if (!buckets.length) return;
  const pw = Math.round(W * DPR), ph = Math.round(H * DPR);
  if (tcan.width !== pw || tcan.height !== ph) { tcan.width = pw; tcan.height = ph; }
  const lo = interacting; // při otáčení hrubší kružnice a bez obrysu
  for (const bk of buckets) {
    // jen obdélník, který skupina skutečně zabírá (místo celé plochy)
    let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
    for (const o of bk.list) {
      if (!visible(o.c[0], o.c[1])) { x0 = 0; y0 = 0; x1 = W; y1 = H; break; }
      const [x, y] = proj(o.c);
      x0 = Math.min(x0, x - o.rr); y0 = Math.min(y0, y - o.rr); x1 = Math.max(x1, x + o.rr); y1 = Math.max(y1, y + o.rr);
    }
    const bx = Math.max(0, Math.floor((x0 - 4) * DPR)), by = Math.max(0, Math.floor((y0 - 4) * DPR));
    const bw = Math.min(pw, Math.ceil((x1 + 4) * DPR)) - bx, bh = Math.min(ph, Math.ceil((y1 + 4) * DPR)) - by;
    if (bw <= 0 || bh <= 0) continue;
    if (lo) {
      // při otáčení přímo jednou výplní (nenulové vinutí: překryvy se nesčítají)
      ctx.beginPath(); for (const o of bk.list) pathB(circleGeo(o.c, o.deg, true));
      ctx.globalAlpha = bk.a * 0.9; ctx.fillStyle = bk.col; ctx.fill(); ctx.globalAlpha = 1;
      continue;
    }
    tctx.setTransform(1, 0, 0, 1, 0, 0); tctx.clearRect(bx, by, bw, bh);
    tctx.setTransform(DPR, 0, 0, DPR, 0, 0);
    // 1) celé území tmavší barvou (z něj zbude obrys), 2) vnitřek o kousek menší
    tctx.beginPath();
    for (const o of bk.list) pathT(circleGeo(o.c, o.deg, lo));
    tctx.fillStyle = lo ? bk.col : shade(bk.col, 0.62); tctx.fill();
    if (!lo) {
      tctx.beginPath();
      for (const o of bk.list) pathT(circleGeo(o.c, Math.max(0.01, o.deg - 1.8 * k), false));
      tctx.fillStyle = bk.col; tctx.fill();
    }
    ctx.save(); ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.globalAlpha = bk.a; ctx.drawImage(tcan, bx, by, bw, bh, bx, by, bw, bh); ctx.restore();
  }
}
// kružnice na kouli se při otáčení nemění – ukládáme je (klíč: střed a poloměr)
const circleCache = new Map();
function circleGeo(c, deg, lo) {
  const prec = lo ? (deg > 6 ? 8 : 15) : deg > 6 ? 4 : 8;
  const key = `${c[0]},${c[1]},${deg.toFixed(3)},${prec}`;
  let g = circleCache.get(key);
  if (!g) {
    if (circleCache.size > 6000) circleCache.clear();
    g = geoCircle().center(c).radius(deg).precision(prec)();
    circleCache.set(key, g);
  }
  return g;
}

/* ---------- kreslení: podklad ---------- */
let dirty = true, interacting = false, curBorders = [], curBorderYear = null;

const PT = {};
const mark = (k, t0) => { if (PERF) PT[k] = (PT[k] || 0) + performance.now() - t0; return performance.now(); };
function drawBase() {
  let t0 = performance.now();
  updateProj();
  const dark = isDark();
  const ctx = bctx;
  // při otáčení kreslíme podklad v nižším rozlišení (4× méně pixelů na displeji s vysokou hustotou)
  const bd = interacting && DPR > 1.25 ? 1 : DPR;
  if (base.width !== Math.round(W * bd)) { base.width = Math.round(W * bd); base.height = Math.round(H * bd); }
  ctx.setTransform(bd, 0, 0, bd, 0, 0);
  ctx.clearRect(0, 0, W, H);
  const [cx, cy] = proj.translate(), r = proj.scale();

  // hvězdy a atmosféra
  if (dark) {
    ctx.fillStyle = 'rgba(255,255,255,.55)';
    for (let i = 0; i < 140; i++) {
      const x = (hashStr('x' + i) % 10000) / 10000 * W, y = (hashStr('y' + i) % 10000) / 10000 * H;
      ctx.fillRect(x, y, i % 7 === 0 ? 1.6 : 1, i % 7 === 0 ? 1.6 : 1);
    }
  }
  const atm = ctx.createRadialGradient(cx, cy, r * 0.95, cx, cy, r * 1.12);
  atm.addColorStop(0, dark ? 'rgba(90,160,255,.35)' : 'rgba(80,140,200,.35)');
  atm.addColorStop(1, 'rgba(0,0,0,0)');
  ctx.fillStyle = atm;
  ctx.beginPath(); ctx.arc(cx, cy, r * 1.3, 0, 2 * Math.PI); ctx.fill();

  // oceán se stínováním
  const oc = ctx.createRadialGradient(cx - r * 0.35, cy - r * 0.35, r * 0.1, cx, cy, r);
  oc.addColorStop(0, dark ? '#24618a' : '#3b82ad');
  oc.addColorStop(1, dark ? '#081a29' : '#163a57');
  ctx.fillStyle = oc;
  ctx.beginPath(); pathB({ type: 'Sphere' }); ctx.fill();

  ctx.beginPath(); pathB(geoGraticule10());
  ctx.strokeStyle = 'rgba(255,255,255,.07)'; ctx.lineWidth = 0.6; ctx.stroke();

  t0 = mark('sky', t0);
  // pevnina
  const land = interacting && S.zoom < 2.2 ? D.land110 : D.land50;
  ctx.beginPath(); landPath(land);
  ctx.fillStyle = dark ? '#7c735d' : '#e3d6b4'; ctx.fill();
  ctx.strokeStyle = dark ? '#4d4738' : '#b9a983'; ctx.lineWidth = 0.6; ctx.stroke();

  t0 = mark('land', t0);
  // říše (při vrstvě obyvatel obarvené podle hustoty zalidnění)
  const auto = autoOn(), eco = !auto && ecoOn(), dens = !auto && !eco && popDensOn();
  const SEC = eco ? D.layers[ECO].sectors : null;
  if (S.layers.has('borders') || dens || eco || auto) {
    // výplň i hranice ořízneme podle pevniny, aby pobřeží bylo hladké
    ctx.save();
    ctx.beginPath(); landPath(land); ctx.clip(); // výplně jen na pevnině (hranice států zasahují i do moře)
    // výplně stejné barvy kreslíme jednou cestou; při otáčení zjednodušené tvary
    const lo = interacting, geo = (b) => (lo ? lowFeature(b) : b.f);
    const minA = lo ? 3 / proj.scale() ** 2 : 1e-7; // při otáčení vynechat území menší než pár pixelů
    const shown = curBorders.filter((b) => b.area >= minA && inView(b.c, capOf(b)));
    const byCol = new Map();
    for (const b of shown) {
      const pp = dens ? polityPop(b) : null, ee = eco ? polityEco(b) : null, av = auto ? polityAuto(b) : 0;
      if ((dens && !pp) || (eco && !ee) || (auto && av < 500)) continue;
      const col = auto ? autoColor(av) : eco ? SEC[ee.s].color : dens ? densColor(pp.dens) : polityColor(b.colorKey, dark);
      if (!byCol.has(col)) byCol.set(col, []);
      byCol.get(col).push(b);
    }
    ctx.globalAlpha = auto ? (dark ? 0.8 : 0.85) : eco ? (dark ? 0.72 : 0.78) : dens ? (dark ? 0.78 : 0.86) : thematicOn() ? 0.38 : 0.62;
    for (const [col, list] of byCol) { ctx.beginPath(); for (const b of list) pathB(geo(b)); ctx.fillStyle = col; ctx.fill(); }
    ctx.globalAlpha = 1;
    if ((dens || eco || auto) && S.selected?.type === 'polity' && curBorders.includes(S.selected.b)) {
      ctx.beginPath(); pathB(S.selected.b.f); ctx.strokeStyle = dark ? '#fff' : '#2a1a10'; ctx.lineWidth = 2.2; ctx.stroke();
    }
    if (!S.layers.has('borders')) {
      ctx.beginPath(); for (const b of shown) pathB(geo(b)); ctx.strokeStyle = dark ? 'rgba(0,0,0,.35)' : 'rgba(70,40,20,.28)'; ctx.lineWidth = 0.6; ctx.stroke();
    } else if (lo) {
      // při otáčení všechny hranice jednou tenkou čarou
      ctx.beginPath(); for (const b of shown) pathB(geo(b)); ctx.strokeStyle = dark ? 'rgba(0,0,0,.45)' : 'rgba(60,45,30,.5)'; ctx.lineWidth = 0.8; ctx.stroke();
    } else {
      // hranice po skupinách přesnosti, každá skupina jednou cestou
      const path = (list) => { ctx.beginPath(); for (const b of list) pathB(b.f); };
      const sure = shown.filter((b) => b.prec >= 3), p2 = shown.filter((b) => b.prec === 2), p1 = shown.filter((b) => b.prec < 2);
      if (sure.length) { path(sure); ctx.strokeStyle = dark ? 'rgba(0,0,0,.55)' : 'rgba(60,45,30,.6)'; ctx.lineWidth = 0.9; ctx.stroke(); }
      // nejistá hranice = rozmazaná čára
      for (const [list, w] of [[p2, 3], [p1, 5]]) {
        if (!list.length) continue;
        path(list);
        ctx.strokeStyle = dark ? 'rgba(0,0,0,.18)' : 'rgba(60,45,30,.16)'; ctx.lineWidth = w; ctx.stroke();
        ctx.strokeStyle = dark ? 'rgba(0,0,0,.3)' : 'rgba(60,45,30,.3)'; ctx.lineWidth = 0.7; ctx.stroke();
      }
    }
    ctx.restore();
    // pobřeží znovu navrch
    ctx.beginPath(); landPath(land);
    ctx.strokeStyle = dark ? '#4d4738' : '#9c8c66'; ctx.lineWidth = 0.6; ctx.stroke();
  }

  // tematické vrstvy (skvrny): skvrny jedné skupiny se slijí do jednoho území
  // se společným obrysem – překryvy netmavnou a obrysy se nekříží
  t0 = mark('borders', t0);
  drawMergedBlobs(ctx);
  t0 = mark('blobs', t0);

  // počet obyvatel: velká města (státy jsou obarvené výše)
  const pn = popNow();
  if (pn) {
    for (const { c, v } of pn.cities) {
      if (!visible(c.lon, c.lat)) continue;
      const [x, y] = proj([c.lon, c.lat]);
      const rr = cityRadiusPx(v);
      ctx.beginPath(); ctx.arc(x, y, rr, 0, 2 * Math.PI);
      const sel = S.selected?.type === 'pop' && S.selected.x === c;
      ctx.fillStyle = hexA(dark ? '#9fc3ff' : CITY_COL, 0.85); ctx.fill();
      ctx.strokeStyle = sel ? (dark ? '#fff' : '#000') : dark ? '#0b1220' : '#fff'; ctx.lineWidth = sel ? 2.5 : 1.2; ctx.stroke();
    }
  }

  // rozsah velkých událostí (války bez přesného místa apod.)
  // jen u nejvýznamnějších, ať se překryvy nesčítají do souvislého nádechu
  let n = 0;
  for (const { e, v } of curEvents.slice().sort((a, b) => b.e.sl - a.e.sl)) {
    if (e.spread < 120 || e.glob || n >= 12) continue;
    if (!visible(e.lon, e.lat)) continue;
    n++;
    const [x, y] = proj([e.lon, e.lat]);
    const rr = Math.max(10, kmToPx(e.spread * 1.1));
    const g = ctx.createRadialGradient(x, y, 0, x, y, rr);
    const col = CATS[e.cat].color;
    g.addColorStop(0, hexA(col, 0.22 * v)); g.addColorStop(1, hexA(col, 0));
    ctx.fillStyle = g; ctx.beginPath(); ctx.arc(x, y, rr, 0, 2 * Math.PI); ctx.fill();
  }

  t0 = mark('popev', t0);
  // stín na odvrácené straně
  const sh = ctx.createRadialGradient(cx - r * 0.3, cy - r * 0.3, r * 0.5, cx, cy, r);
  sh.addColorStop(0, 'rgba(0,0,0,0)'); sh.addColorStop(1, dark ? 'rgba(0,0,0,.45)' : 'rgba(0,20,40,.25)');
  ctx.fillStyle = sh; ctx.beginPath(); pathB({ type: 'Sphere' }); ctx.fill();

  // popisky říší
  if (S.layers.has('borders') && !interacting) drawPolityLabels(ctx, dark);
  mark('rest', t0);
}
const thematicOn = () => DIFF.some((id) => S.layers.has(id));
function hexA(hex, a) {
  const n = parseInt(hex.slice(1), 16);
  return `rgba(${n >> 16},${(n >> 8) & 255},${n & 255},${a.toFixed(3)})`;
}
/* ---------- počet obyvatel ---------- */
// hodnota řady [[rok, hodnota], …] v daném roce; mezi body geometrická interpolace
function popAt(p, y, clamp = true) {
  if (y < p[0][0]) return clamp ? p[0][1] : null;
  const last = p[p.length - 1];
  if (y > last[0]) return clamp || last[0] >= MAX_Y - 2 ? last[1] : null;
  for (let i = 1; i < p.length; i++) {
    const [y0, v0] = p[i - 1], [y1, v1] = p[i];
    if (y <= y1) {
      const f = (y - y0) / (y1 - y0);
      return v0 > 0 && v1 > 0 ? v0 * (v1 / v0) ** f : v0 + (v1 - v0) * f;
    }
  }
  return last[1];
}
function fmtPop(mil) {
  if (mil >= 1000) return `${(mil / 1000).toLocaleString(LOC, { maximumFractionDigits: 2 })} ${tx('mld.', 'bn')}`;
  if (mil >= 10) return `${Math.round(mil).toLocaleString(LOC)} ${tx('mil.', 'M')}`;
  if (mil >= 1) return `${mil.toLocaleString(LOC, { maximumFractionDigits: 1 })} ${tx('mil.', 'M')}`;
  const k = mil * 1000;
  return `${(k >= 10 ? Math.round(k) : +k.toFixed(1)).toLocaleString(LOC)} ${tx('tis.', 'k')}`;
}
const POP_COL = '#c0392b', CITY_COL = '#1a3c6e';
function popNow() {
  const L = D.layers[POP];
  if (!L || !S.layers.has(POP)) return null;
  const y = S.year;
  const regions = L.regions.map((r) => ({ r, v: popAt(r.p, y) }));
  const cities = L.cities.map((c) => ({ c, v: popAt(c.p, y, false) / 1000 })).filter((c) => c.v > 0.004);
  const world = popAt(L.world, y);
  popScale = (world / 2000) ** -0.3;
  return { y, world, regions, cities };
}
let popScale = 1;
// hustota zalidnění států: dnešní země (Gapminder, od 1800; dříve dopočteno z regionálních
// odhadů) rozpočítané podle plochy na historická území z map hranic
let PD = null, pdLoading = false;
function needPD() {
  if (!PD && !pdLoading) {
    pdLoading = true;
    getJSON('data/popdensity.json').then((x) => { PD = x; dirty = true; renderSide(); renderPanel(); drawTimeline(); }).catch(() => { pdLoading = false; });
  }
  return PD;
}
function pdCountry(c, y) { // v tisících
  const Y = PD.years, s = PD.pop[c];
  if (y <= Y[0]) return s[0];
  if (y >= Y[Y.length - 1]) return s[s.length - 1];
  let lo = 0, hi = Y.length - 1;
  while (hi - lo > 1) { const m = (lo + hi) >> 1; if (Y[m] <= y) lo = m; else hi = m; }
  const f = (y - Y[lo]) / (Y[hi] - Y[lo]), a = s[lo], b = s[hi];
  return a > 0 && b > 0 ? a * (b / a) ** f : a + (b - a) * f;
}
// odhad obyvatel území b v roce y: { mil, km2, dens (ob./km²) }
function polityPop(b, y = S.year) {
  const e = PD?.borders[b.pk]?.[b.pi];
  if (!e || !e[0]) return null;
  if (b._py === y && b._pf === e) return b._pv;
  let k = 0;
  for (const [c, fr] of e[1]) k += fr * pdCountry(c, y);
  const v = { mil: k / 1000, km2: e[0], dens: (k * 1000) / e[0] };
  b._py = y; b._pf = e; b._pv = v;
  return v;
}
const popDensOn = () => S.layers.has(POP) && !!needPD();
const DENS = [[1, '#fff3cf'], [3, '#fde49a'], [8, '#fdc35e'], [20, '#f99a3a'], [50, '#e9682a'], [120, '#c63f22'], [300, '#93241f'], [800, '#5a1418']];
const DENS_RGB = DENS.map(([d, c]) => [Math.log(d), parseInt(c.slice(1, 3), 16), parseInt(c.slice(3, 5), 16), parseInt(c.slice(5, 7), 16)]);
function densColor(d) {
  const l = Math.log(Math.max(0.01, d));
  if (l <= DENS_RGB[0][0]) return `rgb(${DENS_RGB[0].slice(1)})`;
  for (let i = 1; i < DENS_RGB.length; i++) {
    const a = DENS_RGB[i - 1], b = DENS_RGB[i];
    if (l <= b[0]) { const f = (l - a[0]) / (b[0] - a[0]); return `rgb(${[1, 2, 3].map((j) => Math.round(a[j] + (b[j] - a[j]) * f))})`; }
  }
  return `rgb(${DENS_RGB[DENS_RGB.length - 1].slice(1)})`;
}
// ekonomika: převažující odvětví území (z dnešních zemí vážených počtem obyvatel)
const ecoOn = () => S.layers.has(ECO) && !!D.layers[ECO] && !!needPD();
// automobilový průmysl: výroba vozidel podle dnešních zemí, rozpočítaná na historická území
const autoOn = () => S.layers.has(AUTO) && !!D.layers[AUTO] && !!needPD();
function seriesAt(s, y, end) { // lineární interpolace řady [[rok, hodnota]…]; před začátkem a po zániku 0
  if (!s?.length || y < s[0][0]) return 0;
  for (let i = 1; i < s.length; i++) if (s[i][0] >= y) { const [a, va] = s[i - 1], [b, vb] = s[i]; return va + (vb - va) * (y - a) / (b - a); }
  return end != null && y > end ? 0 : s[s.length - 1][1];
}
// výroba dnešní země připadne celá tomu území, které z ní zabírá největší část
// (rozpočítání podle plochy by dalo např. Aljašce podíl na výrobě USA)
let _aoFor = null, _aoMap = null;
function autoOwners() {
  if (_aoFor === curBorders) return _aoMap;
  const best = new Map();
  for (const b of curBorders) {
    const e = PD?.borders[b.pk]?.[b.pi];
    if (e?.[0]) for (const [c, fr] of e[1]) if (!best.has(c) || fr > best.get(c).fr) best.set(c, { b, fr });
  }
  _aoMap = new Map();
  for (const [c, { b }] of best) { if (!_aoMap.has(b)) _aoMap.set(b, []); _aoMap.get(b).push(c); }
  _aoFor = curBorders;
  return _aoMap;
}
function polityAuto(b, y = S.year) { // vyrobená vozidla za rok
  if (!PD) return 0;
  const own = autoOwners().get(b);
  if (!own) return 0;
  if (b._ay === y && b._ab === curBorders) return b._av;
  const C = D.layers[AUTO].countries;
  let v = 0;
  for (const c of own) { const s = C[PD.codes[c]]; if (s) v += seriesAt(s, y); }
  b._ay = y; b._ab = curBorders; b._av = v;
  return v;
}
const AUTO_STOPS = [[1e3, '#e6edf3'], [1e4, '#c3d4e4'], [1e5, '#8fb3d3'], [1e6, '#4d82b8'], [5e6, '#255996'], [2e7, '#0d2c5c']];
const AUTO_RGB = AUTO_STOPS.map(([d, c]) => [Math.log(d), parseInt(c.slice(1, 3), 16), parseInt(c.slice(3, 5), 16), parseInt(c.slice(5, 7), 16)]);
function autoColor(v) {
  const l = Math.log(Math.max(1, v));
  if (l <= AUTO_RGB[0][0]) return `rgb(${AUTO_RGB[0].slice(1)})`;
  for (let i = 1; i < AUTO_RGB.length; i++) {
    const a = AUTO_RGB[i - 1], b = AUTO_RGB[i];
    if (l <= b[0]) { const f = (l - a[0]) / (b[0] - a[0]); return `rgb(${[1, 2, 3].map((j) => Math.round(a[j] + (b[j] - a[j]) * f))})`; }
  }
  return `rgb(${AUTO_RGB[AUTO_RGB.length - 1].slice(1)})`;
}
const fmtUnits = (n) => fmtPop(n / 1e6);
const RX_HUNT = /hunter|gatherer|forag|marine mammal|shellfish|fichers|Saami|Inuit|Khoisan|Paleo-Siberian|Ainu/i;
const RX_PAST = /pastoral|nomad|herder|Xiongnu|Scyth|Sarmat|Saka\b|\bHuns?\b|Kipchak|Cuman|Pecheneg|Oirat|Nogai|Kalmyk|Tuareg|Bedouin/i;
function ecoSeg(c, y) { // úsek časové osy dané dnešní země
  const seq = D.layers[ECO].countries[c];
  let cur = seq[0];
  for (const e of seq) if (e[0] <= y) cur = e;
  return cur;
}
function polityEco(b, y = S.year) {
  const e = PD?.borders[b.pk]?.[b.pi];
  if (!e) return null;
  if (b._ey === y && b._ef === e) return b._ev;
  let v;
  if (RX_HUNT.test(b.name)) v = { s: 'hunt', byName: true };
  else if (RX_PAST.test(b.name)) v = { s: 'pastoral', byName: true };
  else {
    const L = D.layers[ECO], score = {}, cw = [];
    let tot = 0;
    for (const [ci, fr] of e[1]) {
      const c = PD.codes[ci], w = fr * pdCountry(ci, y) + 1e-9;
      const seg = ecoSeg(c, y);
      score[seg[1]] = (score[seg[1]] || 0) + w; tot += w; cw.push([c, w, seg]);
    }
    if (!tot || !L) return null;
    const s0 = Object.keys(score).sort((a, c) => score[c] - score[a])[0];
    const main = cw.filter((x) => x[2][1] === s0).sort((a, c) => c[1] - a[1])[0];
    v = { s: s0, share: score[s0] / tot, c: main[0], seg: main[2], cw: main[1] / tot };
  }
  b._ey = y; b._ef = e; b._ev = v;
  return v;
}
const fmtDens = (d) => { const s = String((d >= 10 ? Math.round(d) : d >= 1 ? d.toFixed(1) : d.toFixed(2)).toLocaleString(LOC)); return EN ? s : s.replace('.', ','); };
const cityRadiusPx = (mil) => 2.2 + Math.sqrt(mil * 1000) / 11;
let popHits = [];

let labelBoxes = [];
function collide(b) {
  if (b[0] < 3 || b[2] > W - 3 || b[1] < (MOB ? MOB.top : 3) || b[3] > H - 3) return true; // popisek by přetekl přes okraj nebo pod hlavičku
  for (const o of labelBoxes) if (b[0] < o[2] && b[2] > o[0] && b[1] < o[3] && b[3] > o[1]) return true;
  labelBoxes.push(b); return false;
}
function drawPolityLabels(ctx, dark) {
  const k = proj.scale() ** 2;
  const list = curBorders.filter((b) => b.area * k > 1400 && visible(b.c[0], b.c[1])).sort((a, b) => b.area - a.area);
  ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
  for (const b of list.slice(0, 60)) {
    const [x, y] = proj(b.c);
    const size = Math.max(11, Math.min(17, Math.sqrt(b.area * k) / 9));
    ctx.font = `600 ${size}px Spectral, Georgia, serif`;
    const tw = ctx.measureText(b.cs).width;
    if (collide([x - tw / 2 - 2, y - size / 2 - 2, x + tw / 2 + 2, y + size / 2 + 2])) continue;
    ctx.lineWidth = 3; ctx.strokeStyle = dark ? 'rgba(0,0,0,.6)' : 'rgba(255,255,255,.7)';
    ctx.strokeText(b.cs, x, y);
    ctx.fillStyle = dark ? '#f1ead8' : '#2a2116';
    ctx.fillText(b.cs, x, y);
  }
}

/* ---------- kreslení: popředí (obchod, bubliny, popisky) ---------- */
let markers = []; // {x,y,r,items:[...]}
let routeHits = [];
let itemHits = [];

function layoutMarkers() {
  markers = [];
  const cell = 30;
  const sorted = curEvents.slice().sort((a, b) => b.e.sl - a.e.sl);
  // jen nejvýznamnější události jsou velké bubliny (při přiblížení víc), ostatní malé tečky
  const nMajor = Math.round(30 + 22 * Math.min(S.zoom, 8));
  const minors = [];
  let i = 0;
  for (const ce of sorted) {
    const e = ce.e;
    if (!visible(e.lon, e.lat)) continue;
    const [x, y] = proj([e.lon, e.lat]);
    if (i++ >= nMajor && !(S.selected?.type === 'event' && S.selected.e === e)) { minors.push({ x, y, items: [ce], minor: true, r: 3.2 }); continue; }
    let hit = null;
    for (const m of markers) if ((m.x - x) ** 2 + (m.y - y) ** 2 < cell * cell) { hit = m; break; }
    if (hit) hit.items.push(ce);
    else markers.push({ x, y, items: [ce] });
  }
  // tečky, které by ležely pod velkou bublinou, se nekreslí
  for (const d of minors) if (!markers.some((m) => (m.x - d.x) ** 2 + (m.y - d.y) ** 2 < 16 * 16)) markers.push(d);
  popHits = [];
  const pn = popNow();
  if (pn) {
    for (const { c, v } of pn.cities) {
      if (!visible(c.lon, c.lat)) continue;
      const [x, y] = proj([c.lon, c.lat]);
      popHits.push({ x, y, r: Math.max(7, cityRadiusPx(v) + 2), o: c, city: true, v });
    }
  }
  itemHits = [];
  for (const id of DIFF) {
    const L = D.layers[id];
    if (!L || !S.layers.has(id)) continue;
    for (const it of layerItems(L)) {
      if (!visible(it.lon, it.lat)) continue;
      const [x, y] = proj([it.lon, it.lat]);
      itemHits.push({ x, y, r: Math.max(10, Math.min(60, kmToPx(it.r) * 0.6)), it, L });
    }
  }
}

function drawOver(t) {
  const ctx = octx, dark = isDark();
  ctx.setTransform(DPR, 0, 0, DPR, 0, 0);
  ctx.clearRect(0, 0, W, H);
  labelBoxes = labelBoxes.filter((b) => b.base);
  // celosvětová událost: tenký pulzující prstenec kolem glóbu (v popředí, aby se podklad nemusel stále překreslovat)
  if (globalNow().length) {
    const [cx, cy] = proj.translate(), r = proj.scale(), pulse = reduced ? 0 : 0.5 + 0.5 * Math.sin(t / 600);
    ctx.beginPath(); ctx.arc(cx, cy, r + 4, 0, 2 * Math.PI);
    ctx.strokeStyle = `rgba(255,90,60,${(0.45 + 0.3 * pulse).toFixed(3)})`; ctx.lineWidth = 2.5; ctx.stroke();
    ctx.beginPath(); ctx.arc(cx, cy, r + 9, 0, 2 * Math.PI);
    ctx.strokeStyle = `rgba(255,90,60,${(0.12 + 0.1 * pulse).toFixed(3)})`; ctx.lineWidth = 5; ctx.stroke();
  }

  // obchodní cesty
  routeHits = [];
  {
    const routes = routesNow();
    const maxVol = Math.max(1, ...routes.map((r) => r.vol));
    for (const r of routes) {
      const line = { type: 'LineString', coordinates: r.path };
      const wdt = 1.2 + (r.vol / maxVol) * 4.5;
      const sel = S.selected?.type === 'route' && S.selected.r === r;
      ctx.beginPath(); pathO(line);
      if (r.L.id === 'roads') { // silnice: jen klidná čára se světlým lemem, bez šipek a pohybu
        const rw = 1 + r.vol * 0.8;
        ctx.lineCap = 'round'; ctx.lineJoin = 'round';
        ctx.strokeStyle = dark ? 'rgba(0,0,0,.45)' : 'rgba(255,255,255,.75)'; ctx.lineWidth = rw + (sel ? 4 : 2.2); ctx.stroke();
        ctx.strokeStyle = hexA(r.c, sel ? 1 : 0.85); ctx.lineWidth = rw + (sel ? 1 : 0); ctx.stroke();
        for (let i = 0; i < r.path.length - 1; i++) { const ip = geoInterpolate(r.path[i], r.path[i + 1]); for (let s2 = 0; s2 <= 8; s2++) { const p = ip(s2 / 8); if (visible(p[0], p[1])) routeHits.push({ p: proj(p), r }); } }
        continue;
      }
      ctx.strokeStyle = hexA(r.c, sel ? 0.6 : 0.32); ctx.lineWidth = wdt + (sel ? 3 : 2); ctx.lineCap = 'round'; ctx.lineJoin = 'round'; ctx.stroke();
      ctx.setLineDash([2, 14]);
      ctx.lineDashOffset = reduced ? 0 : -(t / 40) % 16;
      ctx.strokeStyle = dark ? '#fff' : hexA(r.c, 1); ctx.lineWidth = wdt; ctx.stroke();
      ctx.setLineDash([]);
      // šipky směru
      const pts = [];
      for (let i = 0; i < r.path.length - 1; i++) {
        const ip = geoInterpolate(r.path[i], r.path[i + 1]);
        for (const f of [0.5]) {
          const a = ip(f), b = ip(Math.min(1, f + 0.08));
          if (visible(a[0], a[1]) && visible(b[0], b[1])) pts.push([proj(a), proj(b)]);
        }
        for (let s = 0; s <= 8; s++) {
          const p = ip(s / 8);
          if (visible(p[0], p[1])) routeHits.push({ p: proj(p), r });
        }
      }
      ctx.fillStyle = hexA(r.c, 0.95);
      for (const [a, b] of pts) arrow(ctx, a, b, 4 + wdt);
    }
  }

  // železnice: hlavní tratě (čára se střídavými bílými úseky jako na mapách)
  railHits = [];
  {
    const [w0] = win();
    const L = D.layers.railways;
    for (const l of railsNow().sort((a, b) => (a.g === 'fast') - (b.g === 'fast'))) {
      const col = L.groups[l.g].color;
      const sel = S.selected?.type === 'rail' && S.selected.l === l;
      const fresh = l.y >= w0;
      const w = (l.g === 'main' ? 3 : 3.8) + (sel ? 2 : fresh ? 0.8 : 0);
      ctx.lineCap = 'round'; ctx.lineJoin = 'round';
      ctx.beginPath(); pathO({ type: 'LineString', coordinates: l.path });
      if (l.g === 'fast') {
        ctx.strokeStyle = dark ? 'rgba(4,7,12,.8)' : 'rgba(255,255,255,.9)'; ctx.lineWidth = w + 2.5; ctx.stroke();
        ctx.strokeStyle = col; ctx.lineWidth = w; ctx.stroke();
      } else {
        ctx.strokeStyle = dark ? 'rgba(255,255,255,.55)' : 'rgba(255,255,255,.75)'; ctx.lineWidth = w + 2; ctx.stroke();
        ctx.strokeStyle = col; ctx.lineWidth = w; ctx.stroke();
        ctx.setLineDash([5, 5]); ctx.lineCap = 'butt';
        ctx.strokeStyle = '#fff'; ctx.lineWidth = Math.max(1.2, w - 2); ctx.stroke();
        ctx.setLineDash([]);
      }
      for (let i = 0; i < l.path.length - 1; i++) {
        const ip = geoInterpolate(l.path[i], l.path[i + 1]);
        for (let k = 0; k <= 6; k++) {
          const p = ip(k / 6);
          if (visible(p[0], p[1])) railHits.push({ p: proj(p), l });
        }
      }
    }
  }

  // bubliny událostí
  const selId = S.selected?.type === 'event' ? S.selected.e.id : null;
  for (const m of markers) {
    if (!m.minor) continue;
    const e = m.items[0].e;
    ctx.globalAlpha = 0.75 * m.items[0].v;
    ctx.beginPath(); ctx.arc(m.x, m.y, m.r, 0, 2 * Math.PI);
    ctx.fillStyle = CATS[e.cat].color; ctx.fill();
    ctx.lineWidth = 1; ctx.strokeStyle = 'rgba(255,255,255,.8)'; ctx.stroke();
  }
  ctx.globalAlpha = 1;
  for (const m of markers) {
    if (m.minor) continue;
    const top = m.items[0].e;
    const n = m.items.length;
    const v = Math.max(...m.items.map((i) => i.v));
    const rad = n > 1 ? Math.min(22, 10 + Math.sqrt(n) * 2.2) : 5 + Math.min(8, Math.sqrt(top.sl) / 1.5);
    m.r = rad;
    ctx.globalAlpha = v;
    if (top.glob && !reduced) {
      ctx.beginPath(); ctx.arc(m.x, m.y, rad + 6 + 3 * Math.sin(t / 300), 0, 2 * Math.PI);
      ctx.fillStyle = 'rgba(255,90,60,.16)'; ctx.fill();
    }
    // průlomový vynález: zlatý prstenec kolem bubliny
    if (top.big) {
      ctx.beginPath(); ctx.arc(m.x, m.y, rad + 3.5, 0, 2 * Math.PI);
      ctx.lineWidth = 3; ctx.strokeStyle = '#f2b705'; ctx.stroke();
    }
    ctx.beginPath(); ctx.arc(m.x, m.y, rad, 0, 2 * Math.PI);
    ctx.fillStyle = CATS[top.cat].color; ctx.fill();
    ctx.lineWidth = m.items.some((i) => i.e.id === selId) ? 3.5 : 1.6;
    ctx.strokeStyle = m.items.some((i) => i.e.id === selId) ? '#fff' : 'rgba(255,255,255,.85)'; ctx.stroke();
    if (n > 1) {
      ctx.fillStyle = '#fff'; ctx.font = '600 12px Inter, sans-serif'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
      ctx.fillText(n > 99 ? '99+' : n, m.x, m.y + 0.5);
    }
    ctx.globalAlpha = 1;
  }
  // kosmonautika: puntík na kosmodromu, vedle něj mise nejbližší zvolenému roku
  // (kreslí se nad bublinami; texty mají přednost před popisky států)
  spaceHits = [];
  for (const { site, cur } of spaceNow()) {
    if (!visible(site.lon, site.lat)) continue;
    const [x, y] = proj([site.lon, site.lat]);
    const sel = S.selected?.type === 'space' && S.selected.site === site;
    const r = cur.length ? 7 : 5;
    if (cur.length) { ctx.beginPath(); ctx.arc(x, y, r + 5, 0, 2 * Math.PI); ctx.fillStyle = hexA(SPACE_COL, 0.3); ctx.fill(); }
    ctx.beginPath(); ctx.arc(x, y, r, 0, 2 * Math.PI);
    ctx.fillStyle = SPACE_COL; ctx.fill();
    ctx.lineWidth = sel ? 3 : 2; ctx.strokeStyle = '#fff'; ctx.stroke();
    spaceHits.push({ x, y, r: r + 4, site });
    const near = cur.slice().sort((a, b) => Math.abs(a.y - S.year) - Math.abs(b.y - S.year) || a.y - b.y);
    const shown = near.slice(0, S.zoom > 1.8 ? 2 : 1);
    const lines = shown.length ? shown.map((m) => [`${fmtYear(m.y)}  ${m.n}`, true]) : S.zoom > 1.6 ? [[site.n, false]] : [];
    if (cur.length > shown.length) lines.push([`+ ${tx('další mise', 'more missions')} (${cur.length - shown.length})`, false]);
    pointLabel(ctx, x, y, r, lines, dark ? '#e3d4ff' : SPACE_COL);
    ctx.textAlign = 'left';
  }

  // olympijské hry: puntík v pořadatelském městě, u probíhajících her popisek
  olyHits = [];
  for (const o of olyNow()) {
    const c = o.city;
    if (!visible(c.lon, c.lat)) continue;
    const [x, y] = proj([c.lon, c.lat]);
    const sel = S.selected?.type === 'oly' && S.selected.cid === o.id;
    const live = o.cur.filter((g) => !g.x), r = o.cur.length ? 7 : o.win ? 5 : 4;
    ctx.globalAlpha = o.cur.length || o.win ? 1 : 0.6;
    if (live.length) { ctx.beginPath(); ctx.arc(x, y, r + 5, 0, 2 * Math.PI); ctx.fillStyle = hexA(OLY_COL, 0.28); ctx.fill(); }
    ctx.beginPath(); ctx.arc(x, y, r, 0, 2 * Math.PI);
    ctx.fillStyle = o.cur.length && !live.length ? '#8a8f96' : OLY_COL; ctx.fill();
    ctx.lineWidth = sel ? 3 : 1.8; ctx.strokeStyle = '#fff'; ctx.stroke();
    ctx.globalAlpha = 1;
    olyHits.push({ x, y, r: r + 4, id: o.id });
    const cur = o.cur;
    const lines = cur.length ? cur.map((g) => [`${g.y} ${c.n}: ${g.x ? tx('hry zrušeny', 'Games cancelled') : olySeason(g.s) + tx(' OH', ' Olympics')}`, !g.x]) : S.zoom > 2.2 ? [[`${c.n} (${o.all.filter((g) => !g.x).map((g) => g.y).join(', ')})`, false]] : [];
    pointLabel(ctx, x, y, r, lines, dark ? '#9fd3ff' : OLY_COL);
  }

  // sport: mistr ligy jako dvoubarevný puntík v barvách klubu
  spHits = [];
  for (const k of SP_IDS) {
    if (!spOn(k)) continue;
    const L = D.layers[k];
    for (const c of spNow(k)) {
      const cl = L.clubs[c[2]];
      if (cl[2] == null || !visible(cl[2], cl[3])) continue;
      const [x, y] = proj([cl[2], cl[3]]), r = 6.5;
      const sel = CX.open && CX.kind === 'sport' && CX.c === c;
      ctx.beginPath(); ctx.arc(x, y, r + 2.2, 0, 2 * Math.PI); ctx.fillStyle = SPORTS[k].col; ctx.fill();
      ctx.beginPath(); ctx.arc(x, y, r, Math.PI / 2, Math.PI * 1.5); ctx.fillStyle = cl[4]; ctx.fill();
      ctx.beginPath(); ctx.arc(x, y, r, -Math.PI / 2, Math.PI / 2); ctx.fillStyle = cl[5] || cl[4]; ctx.fill();
      ctx.beginPath(); ctx.arc(x, y, r, 0, 2 * Math.PI); ctx.lineWidth = 1.2; ctx.strokeStyle = '#fff'; ctx.stroke();
      if (sel) { ctx.beginPath(); ctx.arc(x, y, r + 4.5, 0, 2 * Math.PI); ctx.lineWidth = 2.5; ctx.strokeStyle = dark ? '#fff' : '#111'; ctx.stroke(); }
      spHits.push({ x, y, r: r + 3, k, c });
    }
  }
  for (const h of spHits) pointLabel(ctx, h.x, h.y, h.r - 1, [[shortClub(spName(D.layers[h.k], h.c)), true]], dark ? '#bfe8c4' : shade(SPORTS[h.k].col, 0.8));

  // stavby a díla: stavby čtverečkem, díla kosočtvercem
  wrkHits = [];
  for (const lk of PTL) {
    if (!wrkOn(lk)) continue;
    const PL = D.layers[lk], G = PL.groups, N = Math.round(Math.min(PL.cap || 140, 20 + 12 * S.zoom * (PL.dense ? S.zoom / 2 : 1))), [ww0] = win(), mine = [];
    for (const w of wrkNow(lk)) {
      if (mine.length >= N) break;
      if (!visible(w.lon, w.lat)) continue;
      const [x, y] = proj([w.lon, w.lat]);
      if (x < -20 || x > W + 20 || y < -20 || y > H + 20) continue; // mimo obrazovku se do limitu nepočítá
      const sel = S.selected?.type === 'work' && S.selected.w === w, fresh = !w.b || w.vy >= ww0;
      const r = ((fresh ? 3.2 : 2.4) + Math.min(3.5, Math.max(0, (w.sl - 30) / 45))) * (PL.rs || 1);
      const shape = G[w.g].shape || (w.b ? 'sq' : 'dia');
      ctx.save(); ctx.translate(x, y); if (shape === 'dia') ctx.rotate(Math.PI / 4);
      ctx.globalAlpha = fresh ? 1 : 0.7;
      ctx.fillStyle = G[w.g].color; ctx.lineWidth = sel ? 3 : 1.2; ctx.strokeStyle = sel ? (dark ? '#fff' : '#111') : '#fff';
      if (shape === 'dot') { ctx.beginPath(); ctx.arc(0, 0, r * 1.1, 0, 2 * Math.PI); ctx.fill(); ctx.stroke(); }
      else { ctx.fillRect(-r, -r, 2 * r, 2 * r); ctx.strokeRect(-r, -r, 2 * r, 2 * r); }
      ctx.restore();
      const h = { x, y, r: r * 1.2, w, fresh };
      mine.push(h); wrkHits.push(h);
    }
    const sw = S.selected?.type === 'work' ? mine.find((h) => h.w === S.selected.w) : null;
    const lab = mine.filter((h) => h.fresh).slice(0, MOB ? 5 : 12); if (sw && !lab.includes(sw)) lab.unshift(sw);
    for (const h of lab) pointLabel(ctx, h.x, h.y, h.r, [[PL.labG ? G[h.w.g].name : h.w.n, true]], dark ? shade(G[h.w.g].color, 1.5) : shade(G[h.w.g].color, 0.85));
  }

  // osobnosti: puntík v místě narození po dobu dospělého života, nejznámější s popiskem
  pplHits = [];
  if (pplOn()) {
    const G = D.layers[PPL].groups, N = Math.round(Math.min(150, 24 + 14 * S.zoom));
    for (const p of pplNow()) {
      if (pplHits.length >= N) break;
      if (!visible(p.lon, p.lat)) continue;
      const [x, y] = proj([p.lon, p.lat]);
      const sel = S.selected?.type === 'person' && S.selected.p === p;
      const r = 2.4 + Math.min(4.2, Math.max(0, (p.sl - 60) / 60));
      ctx.beginPath(); ctx.arc(x, y, r, 0, 2 * Math.PI);
      ctx.fillStyle = G[p.g].color; ctx.fill();
      ctx.lineWidth = sel ? 3 : 1.3; ctx.strokeStyle = sel ? '#111' : '#fff'; ctx.stroke();
      pplHits.push({ x, y, r, p });
    }
    const sp = S.selected?.type === 'person' ? pplHits.find((h) => h.p === S.selected.p) : null;
    const lab = pplHits.slice(0, MOB ? 5 : 14); if (sp && !lab.includes(sp)) lab.unshift(sp);
    for (const h of lab) pointLabel(ctx, h.x, h.y, h.r, [[h.p.n, true]], dark ? shade(G[h.p.g].color, 1.5) : G[h.p.g].color);
  }

  // popisky nejvýznamnějších bublin
  ctx.textAlign = 'left'; ctx.textBaseline = 'middle';
  let shown = 0;
  const limit = Math.min(18, 6 + S.zoom * 3);
  for (const m of markers.filter((m) => !m.minor).sort((a, b) => b.items[0].e.sl - a.items[0].e.sl)) {
    if (shown >= limit) break;
    const e = m.items[0].e;
    const txt = e.name.length > 38 ? e.name.slice(0, 36) + '…' : e.name;
    ctx.font = '600 12.5px Inter, sans-serif';
    const tw = ctx.measureText(txt).width;
    const x = m.x + m.r + 5, y = m.y;
    if (x + tw > W - 8) continue;
    if (collide([x - 2, y - 9, x + tw + 4, y + 9])) continue;
    shown++;
    ctx.lineWidth = 3.5; ctx.strokeStyle = dark ? 'rgba(4,7,12,.85)' : 'rgba(255,255,255,.9)';
    ctx.strokeText(txt, x, y);
    ctx.fillStyle = dark ? '#fff' : '#14202b'; ctx.fillText(txt, x, y);
  }
  // počet obyvatel: popisky měst a oblastí
  if (popHits.length) {
    ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    const lab = (txt, x, y, font) => {
      ctx.font = font;
      const tw = ctx.measureText(txt).width;
      if (collide([x - tw / 2 - 2, y - 8, x + tw / 2 + 2, y + 8])) return;
      ctx.lineWidth = 3; ctx.strokeStyle = dark ? 'rgba(4,7,12,.85)' : 'rgba(255,255,255,.9)';
      ctx.strokeText(txt, x, y); ctx.fillStyle = dark ? '#fff' : '#1b1b1b'; ctx.fillText(txt, x, y);
    };
    const cities = popHits.filter((h) => h.city).sort((a, b) => b.v - a.v);
    cities.slice(0, S.zoom > 3 ? 60 : S.zoom > 1.8 ? 28 : TOUCH && W < 600 ? 8 : 14).forEach((h) => lab(`${h.o.n} ${fmtPop(h.v)}`, h.x, h.y - h.r - 7, '600 11px Inter, sans-serif'));
  }
  // popisky tematických skvrn při přiblížení
  if (S.zoom > 2.2) {
    ctx.font = '500 11.5px Inter, sans-serif'; ctx.textAlign = 'center';
    for (const h of itemHits.slice(0, 80)) {
      const tw = ctx.measureText(h.it.n).width;
      if (collide([h.x - tw / 2, h.y - 7, h.x + tw / 2, h.y + 7])) continue;
      ctx.lineWidth = 3; ctx.strokeStyle = dark ? 'rgba(4,7,12,.8)' : 'rgba(255,255,255,.85)';
      ctx.strokeText(h.it.n, h.x, h.y); ctx.fillStyle = dark ? '#eee' : '#222'; ctx.fillText(h.it.n, h.x, h.y);
    }
  }
}
function arrow(ctx, a, b, s) {
  const ang = Math.atan2(b[1] - a[1], b[0] - a[0]);
  ctx.save(); ctx.translate(a[0], a[1]); ctx.rotate(ang);
  ctx.beginPath(); ctx.moveTo(s * 0.9, 0); ctx.lineTo(-s * 0.6, s * 0.6); ctx.lineTo(-s * 0.6, -s * 0.6); ctx.closePath();
  ctx.fill(); ctx.restore();
}

/* ---------- hlavní smyčka ---------- */
const PERF = /[?&]perf/.test(location.search) ? (window.__perf = []) : null;
function frame(t) {
  const animating = ROUTES.some((id) => id !== 'roads' && S.layers.has(id)) || globalNow().length || flight;
  if (flight) stepFlight(t);
  if (dirty) {
    const p0 = performance.now();
    labelBoxes = [];
    drawBase();
    const p1 = performance.now();
    labelBoxes.forEach((b) => (b.base = true));
    layoutMarkers();
    const p2 = performance.now();
    dirty = !!MOB?.anim; // glóbus na telefonu ještě dojíždí nad/pod panel
    drawOver(t);
    if (PERF) { PERF.push([p1 - p0, p2 - p1, performance.now() - p2, interacting, { ...PT }]); for (const k in PT) PT[k] = 0; }
  } else if (animating && !reduced) {
    drawOver(t);
  }
  ovWatch();
  requestAnimationFrame(frame);
}

/* ---------- přelet na místo ---------- */
let flight = null;
function flyTo(lon, lat, zoom) {
  const r0 = S.rot.slice(), z0 = S.zoom;
  const r1 = [-lon, -lat];
  // nejkratší cesta kolem
  while (r1[0] - r0[0] > 180) r1[0] -= 360;
  while (r1[0] - r0[0] < -180) r1[0] += 360;
  const z1 = zoom ?? Math.max(S.zoom, 2.2);
  if (reduced) { S.rot = r1; S.zoom = z1; dirty = true; return; }
  flight = { t0: performance.now(), r0, r1, z0, z1, d: 900 };
}
function stepFlight(t) {
  stopFade();
  const f = flight, k = Math.min(1, (t - f.t0) / f.d), e = k < 0.5 ? 2 * k * k : 1 - (-2 * k + 2) ** 2 / 2;
  S.rot = [f.r0[0] + (f.r1[0] - f.r0[0]) * e, f.r0[1] + (f.r1[1] - f.r0[1]) * e];
  const mid = Math.min(f.z0, f.z1) * 0.8;
  S.zoom = k < 0.5 ? f.z0 + (mid - f.z0) * (e * 2) : mid + (f.z1 - mid) * ((e - 0.5) * 2);
  interacting = k < 1;
  dirty = true;
  if (k >= 1) { flight = null; interacting = false; }
}

/* ---------- ovládání myší a dotykem ---------- */
const ptrs = new Map();
let drag = null, moved = 0, pinch0 = null, tapZoom = null, lastTap = null, lastTouchZoom = -1e9;
over.addEventListener('pointerdown', (ev) => {
  if ($('#sideWrap').classList.contains('open')) { $('#sideWrap').classList.remove('open'); $('#btnLayers').setAttribute('aria-expanded', 'false'); }
  over.setPointerCapture(ev.pointerId);
  ptrs.set(ev.pointerId, [ev.clientX, ev.clientY]);
  flight = null;
  if (ptrs.size === 1) {
    drag = { x: ev.clientX, y: ev.clientY }; moved = 0; tapZoom = null;
    // druhé klepnutí hned po prvním: tažením dolů se přibližuje, nahoru oddaluje
    if (ev.pointerType !== 'mouse' && lastTap && ev.timeStamp - lastTap.t < 320 && Math.hypot(ev.clientX - lastTap.x, ev.clientY - lastTap.y) < 40) {
      tapZoom = { y: ev.clientY, z: S.zoom, x: ev.clientX }; drag = null;
    }
  }
  if (ptrs.size === 2) tapZoom = null;
  if (ptrs.size === 2) { const [a, b] = [...ptrs.values()]; pinch0 = { d: Math.hypot(a[0] - b[0], a[1] - b[1]), z: S.zoom }; }
});
over.addEventListener('pointermove', (ev) => {
  if (!ptrs.has(ev.pointerId)) { hover(ev); return; }
  ptrs.set(ev.pointerId, [ev.clientX, ev.clientY]);
  if (ptrs.size === 2 && pinch0) {
    const [a, b] = [...ptrs.values()];
    S.zoom = clampZoom(pinch0.z * Math.hypot(a[0] - b[0], a[1] - b[1]) / pinch0.d);
    interacting = true; dirty = true; moved = 99; stopFade(); return;
  }
  if (tapZoom && ptrs.size === 1) {
    const dy = ev.clientY - tapZoom.y;
    moved = Math.max(moved, Math.abs(dy));
    if (moved < 4) return;
    S.zoom = clampZoom(tapZoom.z * Math.exp(dy * 0.009));
    interacting = true; dirty = true; stopFade(); return;
  }
  if (!drag) return;
  const dx = ev.clientX - drag.x, dy = ev.clientY - drag.y;
  moved += Math.abs(dx) + Math.abs(dy);
  if (moved < 4) return;
  over.classList.add('drag');
  const k = 180 / Math.PI / proj.scale();
  S.rot = [S.rot[0] + dx * k, Math.max(-88, Math.min(88, S.rot[1] - dy * k))];
  drag = { x: ev.clientX, y: ev.clientY };
  interacting = true; dirty = true; stopFade();
});
function endPtr(ev) {
  ptrs.delete(ev.pointerId);
  if (ptrs.size < 2) pinch0 = null;
  if (ptrs.size === 0) {
    over.classList.remove('drag');
    if (tapZoom) {
      // dvojklepnutí bez tažení = přiblížit na místo
      if (moved < 4) { const p = proj.invert([tapZoom.x, tapZoom.y]); if (p) flyTo(p[0], p[1], clampZoom(S.zoom * 2)); }
      lastTap = null; lastTouchZoom = ev.timeStamp;
    } else if (moved < 4 && drag) {
      click(ev.clientX, ev.clientY);
      lastTap = ev.pointerType !== 'mouse' ? { t: ev.timeStamp, x: ev.clientX, y: ev.clientY } : null;
    } else lastTap = null;
    drag = null; tapZoom = null;
    if (interacting) { interacting = false; dirty = true; }
  }
}
over.addEventListener('pointerup', endPtr);
over.addEventListener('pointercancel', endPtr);
over.addEventListener('wheel', (ev) => {
  ev.preventDefault();
  S.zoom = clampZoom(S.zoom * Math.exp(-ev.deltaY * 0.0015));
  dirty = true;
  clearTimeout(wheelT); stopFade(); interacting = true; wheelT = setTimeout(() => { interacting = false; dirty = true; }, 160);
}, { passive: false });
let wheelT;
over.addEventListener('dblclick', (ev) => {
  if (ev.timeStamp - lastTouchZoom < 600) return; // dotykové dvojklepnutí už obslouženo výše
  const p = proj.invert([ev.clientX, ev.clientY]);
  if (p) flyTo(p[0], p[1], clampZoom(S.zoom * 2));
});
const clampZoom = (z) => Math.max(0.6, Math.min(40, z));

function pick(x, y) {
  const pad = TOUCH ? 12 : 4;
  for (const h of spaceHits) if (Math.hypot(h.x - x, h.y - y) <= h.r + (TOUCH ? 8 : 0)) return { kind: 'space', site: h.site };
  for (const h of olyHits) if (Math.hypot(h.x - x, h.y - y) <= h.r + (TOUCH ? 8 : 0)) return { kind: 'oly', id: h.id };
  { let pb = null, pd = Infinity;
    for (const h of pplHits) { const d = Math.hypot(h.x - x, h.y - y) - h.r; if (d <= (TOUCH ? 9 : 3) && d < pd) { pd = d; pb = h; } }
    if (pb) return { kind: 'person', p: pb.p }; }
  for (const h of spHits) if (Math.hypot(h.x - x, h.y - y) <= h.r + (TOUCH ? 8 : 0)) return { kind: 'sport', h };
  { let wb = null, wd = Infinity;
    for (const h of wrkHits) { const d = Math.hypot(h.x - x, h.y - y) - h.r; if (d <= (TOUCH ? 9 : 3) && d < wd) { wd = d; wb = h; } }
    if (wb) return { kind: 'work', w: wb.w }; }
  let mk = null, md = Infinity;
  for (const m of markers) { const d = Math.hypot(m.x - x, m.y - y) - m.r; if (d <= pad && d < md) { md = d; mk = m; } }
  if (mk) return { kind: 'marker', m: mk };
  let best = null, bd = TOUCH ? 18 : 10;
  for (const h of routeHits) { const d = Math.hypot(h.p[0] - x, h.p[1] - y); if (d < bd) { bd = d; best = h; } }
  if (best) return { kind: 'route', r: best.r };
  let rb = null, rd = TOUCH ? 16 : 8;
  for (const h of railHits) { const d = Math.hypot(h.p[0] - x, h.p[1] - y); if (d < rd) { rd = d; rb = h; } }
  if (rb) return { kind: 'rail', l: rb.l };
  for (const h of itemHits) if ((h.x - x) ** 2 + (h.y - y) ** 2 <= h.r * h.r) return { kind: 'item', h };
  for (const h of popHits) if ((h.x - x) ** 2 + (h.y - y) ** 2 <= h.r * h.r) return { kind: 'pop', h };
  if (S.layers.has('borders') || popDensOn() || ecoOn() || autoOn()) {
    const p = proj.invert([x, y]);
    if (p && visible(p[0], p[1])) {
      const b = curBorders.filter((b) => geoContainsFast(b.f, p)).sort((a, b) => a.area - b.area)[0];
      if (b) return { kind: 'polity', b };
    }
  }
  return null;
}
const geoContainsFast = (f, p) => geoContains(f, p);

function hover(ev) {
  const h = pick(ev.clientX, ev.clientY);
  over.classList.toggle('hot', !!h && h.kind !== 'polity');
}
function click(x, y) {
  const h = pick(x, y);
  if (!h) { if (S.selected) { S.selected = S.selected.type === 'theme' ? S.selected : S.themeBack || null; renderPanel(); dirty = true; } return; }
  if (h.kind === 'marker') {
    if (h.m.items.length === 1) selectEvent(h.m.items[0].e);
    else {
      // shluk: přiblížit, nebo při velkém přiblížení vypsat
      S.selected = { type: 'cluster', items: h.m.items.map((i) => i.e) };
      renderPanel();
      if (S.zoom < 12) { const p = proj.invert([h.m.x, h.m.y]); flyTo(p[0], p[1], clampZoom(S.zoom * 2.2)); }
    }
  } else if (h.kind === 'route') { S.selected = { type: 'route', r: h.r }; renderPanel(); }
  else if (h.kind === 'item') { S.selected = { type: 'item', it: h.h.it, L: h.h.L }; renderPanel(); }
  else if (h.kind === 'space') { S.selected = { type: 'space', site: h.site }; renderPanel(); openPanel(); dirty = true; }
  else if (h.kind === 'oly') { S.selected = { type: 'oly', cid: h.id }; renderPanel(); openPanel(); dirty = true; }
  else if (h.kind === 'person') { S.selected = { type: 'person', p: h.p }; renderPanel(); openPanel(); }
  else if (h.kind === 'sport') openSport(h.h.k, h.h.c);
  else if (h.kind === 'work') { S.selected = { type: 'work', w: h.w }; renderPanel(); openPanel(); }
  else if (h.kind === 'rail') { S.selected = { type: 'rail', l: h.l }; renderPanel(); dirty = true; }
  else if (h.kind === 'pop') { S.selected = { type: 'pop', x: h.h.o, city: !!h.h.city }; renderPanel(); dirty = true; }
  else if (h.kind === 'polity') { S.selected = { type: 'polity', b: h.b }; renderPanel(); }
  dirty = true;
}
function selectEvent(e, fly, zoom) {
  S.selected = { type: 'event', e };
  renderPanel();
  if (fly) flyTo(e.lon, e.lat, zoom);
  dirty = true;
  openPanel();
}

/* ---------- panel vpravo ---------- */
const panelBody = $('#panelBody');
function evRow(e, showCat) {
  const sub = showCat === true ? CATS[e.cat].name : regionName(e.region);
  return `<li><button data-ev="${esc(e.id)}"><span class="y">${esc(fmtRange(e.y0, e.y1).replace(' – ', '–'))}</span><span class="nm">${e.big ? `<b class="star" title="${tx('Průlomový vynález', 'Breakthrough invention')}">★</b> ` : ''}${esc(e.name)}</span><span class="rg">${esc(sub)}</span></button></li>`;
}
const evRowCat = (e) => evRow(e, true);
const backBtn = () => `<button class="back" data-back>‹ ${S.themeBack && S.selected?.type !== 'theme' ? tx('Zpět: ', 'Back: ') + esc(themeInfo(S.themeBack).name) : tx('Zpět na přehled', 'Back to overview')}</button>`;
// obecný řádek seznamu (vrstvy, mise, milníky)
const row = (attr, y, n, sub, cls) => `<li${cls ? ` class="${cls}"` : ''}><button ${attr}><span class="y">${esc(y)}</span><span class="nm">${esc(n)}</span>${sub ? `<span class="rg">${esc(sub)}</span>` : ''}</button></li>`;
const curRow = (y, n) => `<li class="here"><div><span class="y">${esc(y)}</span><span class="nm">${esc(n)}</span><span class="rg">${tx('právě vybráno', 'selected')}</span></div></li>`;

/* ---------- souvislosti: totéž v jiných dobách ---------- */
const EPOCHS = [[MIN_Y, 500, tx('Starověk', 'Antiquity')], [500, 1492, tx('Středověk', 'Middle Ages')], [1492, 1800, tx('Raný novověk', 'Early modern period')], [1800, 1914, tx('Dlouhé 19. století', 'Long 19th century')], [1914, MAX_Y + 1, tx('Moderní doba', 'Modern era')]];
// z kandidátů (seřazených podle významu) vybere n tak, aby byly rozložené v čase
function spreadPick(list, n, yOf) {
  if (!list.length) return [];
  const ys = list.map(yOf), gap = Math.max(25, (Math.max(...ys) - Math.min(...ys)) / (n * 1.6));
  const out = [];
  for (const o of list) { if (out.length >= n) break; if (out.every((p) => Math.abs(yOf(p) - yOf(o)) >= gap)) out.push(o); }
  for (const o of list) { if (out.length >= n) break; if (!out.includes(o)) out.push(o); }
  return out.sort((a, b) => yOf(a) - yOf(b));
}
function similarEvents(e, n = 6) {
  const pool = D.events.filter((o) => o !== e && (e.t >= 0 ? o.t === e.t : o.cat === e.cat) && (o.y1 < e.y0 - 40 || o.y0 > e.y1 + 40));
  const dist = (o) => geoDistance([o.lon, o.lat], [e.lon, e.lat]);
  const score = (o) => o.sl * (o.region === e.region ? 1.5 : 1) * (dist(o) < 0.25 ? 1.4 : 1);
  return spreadPick(pool.sort((a, b) => score(b) - score(a)), n, (o) => o.y0);
}
// u vrstev: jiné položky téže vrstvy z jiné doby (z každé skupiny jedna), u epidemií i události
const LAYER_TYPE = { epidemics: 'epidemic', voyages: 'expedition' };
function itemStart(L, it) { // u skupiny bereme její první výskyt
  if (!L.groups || !it.g) return it.y;
  return Math.min(...L.items.filter((x) => x.g === it.g).map((x) => x.y));
}
function similarLayer(L, cur, n = 6) {
  const y0 = cur.y, y1 = cur.e ?? cur.y, far = (y) => y < y0 - 40 || y > y1 + 40;
  let cands = [];
  if (L.items && cur.lon != null) {
    const seen = new Set();
    for (const it of L.items.slice().sort((a, b) => (b.r || 0) - (a.r || 0))) {
      if (it === cur || !far(it.y) || (cur.g && it.g === cur.g)) continue;
      const k = L.groups && it.g ? it.g : it.n;
      if (seen.has(k)) continue; seen.add(k);
      cands.push({ y: it.y, html: row(`data-item="${esc(L.key)}|${esc(it.n)}"`, fmtYear(it.y), L.groups?.[it.g]?.name || it.n, L.groups ? it.n : L.name) });
    }
  }
  if (L.lines && cur.path && L.groups) for (const l of L.lines) if (l !== cur && far(l.y)) cands.push({ y: l.y, w: l.g === cur.g ? 2 : 1, html: row(`data-rail="${esc(l.n)}"`, fmtYear(l.y), l.n, L.groups[l.g].name) });
  if (L.routes) for (const r of L.routes) if (r !== cur && far(r.y)) cands.push({ y: r.y, w: r.vol || 1, html: row(`data-rt="${esc(L.key)}|${esc(r.n)}"`, r.e ? fmtRange(r.y, r.e) : fmtYear(r.y), r.n, r.there || r.who || '') });
  const ty = LAYER_TYPE[L.key] && D.types ? D.types.findIndex((t) => t[0] === LAYER_TYPE[L.key]) : -1;
  if (ty >= 0) for (const e of D.events.filter((o) => o.t === ty && far(o.y0)).sort((a, b) => b.sl - a.sl).slice(0, 12)) cands.push({ y: e.y0, w: 0.5, html: evRow(e) });
  return spreadPick(cands.sort((a, b) => (b.w || 1) - (a.w || 1)), n, (c) => c.y);
}
function relBlock(title, rows, foot) {
  if (!rows.length) return '';
  return `<details class="rel"${innerWidth <= 600 ? '' : ' open'}><summary>${esc(title)}</summary><ul class="list">${rows.join('')}</ul>${foot || ''}</details>`;
}
// řádky seřazené podle roku i s právě vybranou položkou na svém místě
function withHere(list, y, label) {
  const out = list.map((c) => ({ y: c.y, html: c.html }));
  out.push({ y, html: curRow(fmtYear(y), label) });
  return out.sort((a, b) => a.y - b.y).map((c) => c.html);
}

// téma napříč dějinami: kategorie událostí, druh události nebo vrstva
function themeInfo(th) {
  if (th.kind === 'cat') return { name: CATS[th.id].name, color: CATS[th.id].color };
  if (th.kind === 'type') {
    const e = D.events.find((x) => x.t === th.id);
    return { name: D.types[th.id][1], color: e ? CATS[e.cat].color : 'var(--accent)' };
  }
  const ui = LAYER_UI.find((l) => l.id === th.id);
  return { name: ui.name, color: ui.color };
}
// položky tématu: { y, y1, w (význam), html }
function themeItems(th) {
  if (th.kind === 'cat' || th.kind === 'type') {
    return D.events.filter((e) => (th.kind === 'cat' ? e.cat === th.id : e.t === th.id)).map((e) => ({ y: e.y0, y1: e.y1, w: e.sl, html: evRow(e, th.kind === 'type' ? undefined : false) }));
  }
  const L = D.layers[th.id], out = [];
  if (th.id === POP) {
    for (const y of [-3000, -2000, -1000, -500, 1, 500, 1000, 1200, 1340, 1400, 1500, 1600, 1700, 1800, 1850, 1900, 1927, 1950, 1960, 1974, 1987, 2000, 2011, 2022, 2024]) {
      const big = L.cities.map((c) => ({ c, v: popAt(c.p, y, false) })).filter((x) => x.v > 0).sort((a, b) => b.v - a.v)[0];
      out.push({ y, y1: y, w: 1, html: row(`data-year="${y}"`, fmtYear(y), `${tx('Svět', 'World')}: ${fmtPop(popAt(L.world, y))}`, big ? `${tx('největší město', 'largest city')} ${big.c.n}` : '') });
    }
    return out;
  }
  if (th.id === ECO) {
    for (const [c, seq] of Object.entries(L.countries)) for (const e of seq) if (e[2] && e[0] > MIN_Y) out.push({ y: e[0], y1: e[0], w: (PD ? pdCountry(PD.codes.indexOf(c), e[0]) : 1) * (e[1] === 'agri' ? 0.3 : 1), html: row(`data-eco="${esc(c)}|${e[0]}"`, fmtYear(e[0]), `${L.names[c][0]}: ${EN ? L.sectors[e[1]].name : L.sectors[e[1]].name.toLowerCase()}`, e[2]) });
    return out;
  }
  if (PTL.includes(th.id)) {
    for (const w of L.list) out.push({ y: w.y, y1: w.y, w: w.sl, html: wrkRow(w) });
    return out;
  }
  if (SPORTS[th.id]) {
    for (const [ck, cu] of Object.entries(L.cups)) for (const e of cu.ed) out.push({ y: e[0], y1: e[0], w: ck === 'wc' || ck === 'wch' || ck === 'oh' ? 3 : ck === 'euro' || ck === 'ucl' ? 2 : 1, html: row(`data-spg="${th.id}|${e[0]}"`, String(e[0]), `${EN ? cu.n[1] : cu.n[0]}: ${clubN(L, e[2])}`, '') });
    return out;
  }
  if (th.id === PPL) {
    for (const p of L.list) out.push({ y: p.b, y1: p.e, w: p.sl, html: pplRow(p) });
    return out;
  }
  if (th.id === OLY) {
    for (const g of L.games) out.push({ y: g.y, y1: g.y, w: g.x ? 0.3 : 1, html: row(`data-olyg="${g.y}|${g.s}"`, String(g.y), `${L.cities[g.c].n}: ${g.x ? tx('zrušené hry', 'cancelled Games') : olySeason(g.s) + tx(' hry', ' Games')}`, g.m ? `${tx('vyhrálo', 'won by')} ${L.nocs[g.m[0][0]][0]}` : '') });
    return out;
  }
  if (th.id === SPACE) {
    const site = (id) => L.sites.find((x) => x.id === id);
    for (const m of L.missions) out.push({ y: m.y, y1: m.e ?? m.y, w: 1, html: row(`data-mis="${esc(m.s)}|${esc(m.n)}"`, fmtYear(m.y), m.n, site(m.s)?.n) });
    return out;
  }
  for (const it of L.items || []) out.push({ y: it.y, y1: it.e ?? it.y, w: it.r || 1, html: row(`data-item="${esc(L.key)}|${esc(it.n)}"`, fmtYear(it.y), it.n, L.groups?.[it.g]?.name || '') });
  for (const l of L.lines || []) out.push({ y: l.y, y1: l.y, w: 400, html: row(`data-rail="${esc(l.n)}"`, fmtYear(l.y), l.n, L.groups[l.g].name) });
  for (const r of L.routes || []) out.push({ y: r.y, y1: r.e ?? r.y, w: r.vol || 1, html: row(`data-rt="${esc(L.key)}|${esc(r.n)}"`, r.e ? fmtRange(r.y, r.e) : fmtYear(r.y), r.n, r.there || r.who || '') });
  return out;
}
const themeNow = () => (S.selected?.type === 'theme' ? S.selected : S.themeBack || null);
function openTheme(kind, id) {
  if (kind === 'layer' && !S.layers.has(id)) { S.layers.add(id); S.seenLayers.add(id); if (COLOR_LAYERS.includes(id)) for (const o of COLOR_LAYERS) if (o !== id) S.layers.delete(o); computeEvents(); renderSide(); }
  if (kind === 'cat' && !S.cats.has(id)) { S.cats.add(id); computeEvents(); renderSide(); }
  S.themeBack = null;
  S.selected = { type: 'theme', kind, id: kind === 'type' ? +id : id };
  renderPanel(); openPanel(); dirty = true;
  if (innerWidth <= 860) { $('#sideWrap').classList.remove('open'); $('#btnLayers').setAttribute('aria-expanded', 'false'); }
}
function themePanel(th) {
  const info = themeInfo(th), items = themeItems(th);
  const isEv = th.kind !== 'layer';
  let h = `${backBtn()}<h2>${tx('Napříč dějinami', 'Through history')}: ${esc(info.name)}</h2>`;
  h += `<span class="chip" style="background:${info.color}">${isEv ? (th.kind === 'cat' ? tx('Kategorie událostí', 'Event category') : tx('Druh události', 'Event type')) : tx('Vrstva', 'Layer')}</span>`;
  if (items.length) {
    const ys = items.map((x) => x.y);
    h += EN ? `<p class="lead">${isEv ? `${items.length.toLocaleString(LOC)} events` : th.id === POP ? 'Milestones of humankind' : `${items.length} items`} from ${esc(fmtYear(Math.min(...ys)))} to ${esc(fmtYear(Math.max(...ys)))}. Tap one to move the globe to that time.</p>`
      : `<p class="lead">${isEv ? `${items.length.toLocaleString(LOC)} událostí` : th.id === POP ? 'Milníky lidstva' : `${items.length} položek`} od ${esc(fmtYear(Math.min(...ys)))} do ${esc(fmtYear(Math.max(...ys)))}. Klepnutím se glóbus přesune do dané doby.</p>`;
    if (th.id !== POP) h += EN ? `<p class="desc">The bars above the timeline show when ${isEv ? 'such events happened most often' : 'most items were added'}.</p>` : `<p class="desc">Sloupce nad časovou osou ukazují, kdy ${isEv ? 'se takové události odehrávaly nejčastěji' : 'přibývalo nejvíc položek'}.</p>`;
    else h += `<p class="desc">${tx('Křivka nad časovou osou ukazuje růst počtu lidí na světě.', 'The curve above the timeline shows the growth of the world population.')}</p>`;
  }
  if (th.kind === 'cat' && D.types) {
    const cnt = new Map();
    for (const e of D.events) if (e.cat === th.id && e.t >= 0) cnt.set(e.t, (cnt.get(e.t) || 0) + 1);
    const ts = [...cnt].filter(([, c]) => c >= 3).sort((a, b) => b[1] - a[1]);
    if (ts.length > 1) h += `<div class="types">${ts.map(([t, c]) => `<button data-theme="type|${t}">${esc(D.types[t][1])} <span>${c}</span></button>`).join('')}</div>`;
  }
  for (const [a, b, name] of EPOCHS) {
    const list = items.filter((x) => x.y >= a && x.y < b);
    if (!list.length) continue;
    const pick = th.id === POP ? list : list.slice().sort((p, q) => q.w - p.w).slice(0, isEv ? 6 : 8).sort((p, q) => p.y - q.y);
    h += `<h3>${esc(name)} <span class="cnt">${th.id === POP ? '' : list.length}</span></h3><ul class="list">${pick.map((x) => x.html).join('')}</ul>`;
  }
  return h;
}
/* ---------- přehled jen pro to, co je právě vidět na mapě ---------- */
const OV_ZOOM = 2.2; // od tohoto přiblížení se přehled sám přepne na výřez
let ovMode = 'auto';
const viewMode = () => ovMode === 'view' || (ovMode === 'auto' && S.zoom >= OV_ZOOM);
let ovBox = null; // část obrazovky, kterou nezakrývají panely (na počítači)
function ovBounds() {
  let x0 = 0, x1 = W;
  if (innerWidth > 860) {
    const sd = $('#sideWrap')?.getBoundingClientRect(), pn = $('#panel')?.getBoundingClientRect();
    if (sd && sd.width && sd.right < W / 2) x0 = sd.right;
    if (pn && pn.width && !$('#panel').hidden && pn.left > W / 2) x1 = pn.left;
  }
  ovBox = [x0, x1];
}
function onScreen(lon, lat) {
  if (!visible(lon, lat)) return false;
  const [x, y] = proj([lon, lat]);
  return x >= ovBox[0] && x <= ovBox[1] && y >= (MOB ? MOB.top : 0) && y <= H;
}
let ovKey = '', ovT = 0;
function ovWatch() { // po posunu nebo přiblížení glóbu přepočítat přehled výřezu
  if (S.selected || interacting || flight) return;
  if (ovMode === 'world' && S.zoom < OV_ZOOM) ovMode = 'auto'; // „celý svět“ platí, dokud se glóbus zase neoddálí
  const k = viewMode() ? `${S.rot[0].toFixed(1)},${S.rot[1].toFixed(1)},${S.zoom.toFixed(2)}` : 'world';
  if (k === ovKey) return;
  ovKey = k; clearTimeout(ovT); ovT = setTimeout(() => { if (!S.selected) renderPanel(); }, 250);
}
function viewPanel(w0, w1) {
  ovBounds();
  let h = `<h2>${tx('V tomto výřezu', 'In this view')}: ${esc(fmtRange(w0, w1))}</h2><p class="lead">${tx('Jen to, co je právě vidět na mapě. Posunutím nebo přiblížením glóbu se seznam změní.', 'Only what is visible on the map right now. Move or zoom the globe to change the list.')}</p>`;
  let n = 0;
  const ev = curEvents.filter(({ e, v }) => v === 1 && onScreen(e.lon, e.lat)).map(({ e }) => e).sort((a, b) => b.sl - a.sl).slice(0, 15).sort((a, b) => a.y0 - b.y0);
  if (ev.length) { h += `<h3>${tx('Události', 'Events')}</h3><ul class="list">${ev.map(evRowCat).join('')}</ul>`; n++; }
  if (pplOn()) {
    const top = pplNow().filter((p) => onScreen(p.lon, p.lat)).slice(0, 10);
    if (top.length) { h += `<h3>${tx('Osobnosti', 'People')}</h3><ul class="list">${top.map(pplRow).join('')}</ul>`; n++; }
  }
  for (const lk of PTL) {
    if (!wrkOn(lk)) continue;
    const top = wrkNow(lk).filter((w) => onScreen(w.lon, w.lat)).slice(0, 10);
    if (top.length) { h += `<h3>${ptName(lk)}</h3><ul class="list">${top.map(wrkRow).join('')}</ul>`; n++; }
  }
  for (const k of SP_IDS) {
    if (!spOn(k)) continue;
    const L = D.layers[k], cs = spNow(k).filter((c) => { const cl = L.clubs[c[2]]; return cl[2] != null && onScreen(cl[2], cl[3]); });
    if (cs.length) { h += `<h3>${esc(SPORTS[k].n)}: ${tx('mistři lig', 'league champions')} <button class="link rk-inline" data-spg="${k}|${S.year}">${tx('svět ›', 'world ›')}</button></h3><ul class="list">${cs.map((c) => `<li><button data-spc="${k}|${c[0]}|${c[1]}"><span class="y">${esc(c[4])}</span><span class="nm">${esc(spName(L, c))}</span><span class="rg">${esc(EN ? L.leagues[c[0]].n[1] : L.leagues[c[0]].n[0])}</span></button></li>`).join('')}</ul>`; n++; }
  }
  const fresh = [];
  for (const id of DIFF) {
    const L = D.layers[id];
    if (!L || !S.layers.has(id)) continue;
    for (const it of L.items) if (it.y >= w0 && it.y <= w1 && it.lon != null && onScreen(it.lon, it.lat)) fresh.push({ it, L });
  }
  if (fresh.length) { h += `<h3>${tx('Nové v tomto období', 'New in this period')}</h3><ul class="list">${fresh.sort((a, b) => a.it.y - b.it.y).slice(0, 10).map(({ it, L }) => row(`data-item="${esc(L.key)}|${esc(it.n)}"`, fmtYear(it.y), it.n, L.name)).join('')}</ul>`; n++; }
  if (!n) h += `<p class="lead">${tx('V tomto výřezu a období nic nemáme. Zkuste glóbus oddálit, posunout nebo prodloužit období.', 'Nothing here for this view and period. Try zooming out, moving the globe or a longer period.')}</p>`;
  return h;
}
function renderPanel() {
  const sel = S.selected;
  const [w0, w1] = win();
  let h = '';
  if (!sel) h += `<div class="rktabs ovtabs"><button aria-selected="${!viewMode()}" data-ovm="world">${tx('Celý svět', 'Whole world')}</button><button aria-selected="${viewMode()}" data-ovm="view">${tx('V tomto výřezu', 'In this view')}</button></div>`;
  if (!sel && viewMode()) {
    h += viewPanel(w0, w1);
  } else if (!sel) {
    // přehled: co se dělo současně v různých částech světa
    const by = {};
    for (const { e, v } of curEvents) if (v === 1) (by[e.region] ||= []).push(e);
    const order = ['Evropa', 'Asie', 'Afrika', 'Severní a Střední Amerika', 'Jižní Amerika', 'Austrálie a Oceánie'];
    h += EN ? `<h2>The world in ${esc(fmtRange(w0, w1))}</h2><p class="lead">The most important events happening at the same time in different parts of the world.</p>`
      : `<h2>Svět v letech ${esc(fmtRange(w0, w1))}</h2><p class="lead">Nejvýznamnější události, které probíhaly současně v různých částech světa.</p>`;
    const pn = popNow();
    if (pn) {
      h += EN ? `<h3>Population in ${esc(fmtYear(pn.y))} <button class="link rk-inline" data-cxpop="w">growth chart ›</button></h3><p class="lead">About <b>${esc(fmtPop(pn.world))}</b> people lived in the world.</p>`
        : `<h3>Počet obyvatel v roce ${esc(fmtYear(pn.y))} <button class="link rk-inline" data-cxpop="w">graf růstu ›</button></h3><p class="lead">Na světě žilo asi <b>${esc(fmtPop(pn.world))}</b> lidí.</p>`;
      if (PD) {
        const top = rankStates().sort((a, b) => b.mil - a.mil).slice(0, 5);
        if (top.length) h += `<h3>${tx('Nejlidnatější státy (odhad)', 'Most populous states (estimate)')} <button class="link rk-inline" data-rkopen="states">${tx('celý žebříček ›', 'full ranking ›')}</button></h3><ul class="list">${top.map((o) => `<li><button data-pol="${curBorders.indexOf(o.b)}"><span class="y">${esc(fmtPop(o.mil))}</span><span class="nm">${esc(o.name)}</span><span class="rg">${fmtDens(o.dens)} ${tx('ob./km²', '/km²')}</span></button></li>`).join('')}</ul>`;
      }
      const tc = pn.cities.slice().sort((a, b) => b.v - a.v).slice(0, 5);
      if (tc.length) h += `<h3>${tx('Největší města', 'Largest cities')} <button class="link rk-inline" data-rkopen="cities">${tx('celý žebříček ›', 'full ranking ›')}</button></h3><ul class="list">${tc.map(({ c, v }) => `<li><button data-pop="c|${esc(c.n)}"><span class="y">${esc(fmtPop(v))}</span><span class="nm">${esc(c.n)}</span></button></li>`).join('')}</ul>`;
    }
    if (autoOn()) {
      const L = D.layers[AUTO], N = D.layers[ECO].names;
      const top = L.makers.map((m) => ({ m, v: seriesAt(m.s, S.year, m.e) })).filter((x) => x.v >= 50).sort((a, b) => b.v - a.v).slice(0, 5);
      const world = Object.values(L.countries).reduce((a, sr) => a + seriesAt(sr, S.year), 0);
      if (world > 0) h += EN ? `<h3>Car industry in ${esc(fmtYear(S.year))}</h3><p class="lead">About <b>${esc(fmtUnits(world))}</b> motor vehicles were made worldwide.</p>`
        : `<h3>Automobilový průmysl v roce ${esc(fmtYear(S.year))}</h3><p class="lead">Na světě se vyrobilo asi <b>${esc(fmtUnits(world))}</b> motorových vozidel.</p>`;
      if (top.length) h += `<h3>${tx('Největší automobilky', 'Largest carmakers')} <button class="link rk-inline" data-rkopen="makers">${tx('celý žebříček ›', 'full ranking ›')}</button></h3><ul class="list">${top.map(({ m, v }) => `<li><button data-fly="${m.lon},${m.lat}"><span class="y">${esc(fmtUnits(v))}</span><span class="nm">${esc(m.n)}</span><span class="rg">${esc(N[m.c]?.[0] || '')}</span></button></li>`).join('')}</ul>`;
    }
    for (const lk of PTL) {
      if (!wrkOn(lk)) continue;
      const [ow0] = win(), top = wrkNow(lk).filter((w) => !w.b || w.vy >= ow0).slice(0, 7);
      if (top.length) h += `<h3>${tx(...PT_NOW[lk])} <button class="link rk-inline" data-theme="layer|${lk}">${tx('napříč dějinami ›', 'through history ›')}</button></h3><ul class="list">${top.map(wrkRow).join('')}</ul>`;
    }
    for (const k of SP_IDS) {
      if (!spOn(k)) continue;
      const g = spGlobalHtml(k, S.year, false), n = spNow(k).length;
      if (g || n) h += `<h3>${esc(SPORTS[k].n)} ${esc(fmtYear(S.year))} <button class="link rk-inline" data-spg="${k}|${S.year}">${tx('podrobnosti ›', 'details ›')}</button></h3>${g}${n ? `<p class="desc">${EN ? `${n} league champions on the map – tap one for details.` : `Na mapě ${n} ligových mistrů – klepnutím zobrazíte podrobnosti.`}</p>` : ''}`;
    }
    if (pplOn()) {
      const top = pplNow().slice(0, 7);
      if (top.length) h += `<h3>${tx('Osobnosti doby', 'People of the time')} <button class="link rk-inline" data-theme="layer|${PPL}">${tx('napříč dějinami ›', 'through history ›')}</button></h3><ul class="list">${top.map(pplRow).join('')}</ul>`;
    }
    if (S.layers.has(OLY) && D.layers[OLY]) {
      const L = D.layers[OLY];
      for (const se of ['L', 'Z']) {
        const g = olyLast(se); if (!g || S.year - g.y > 8) continue;
        h += `<h3>${esc(olyTitle(g))}: ${esc(L.cities[g.c].n)} <button class="link rk-inline" data-rkopen="${se === 'L' ? 'olyS' : 'olyW'}">${tx('celé pořadí ›', 'full table ›')}</button></h3><ol class="medlist">${g.m.slice(0, 3).map((r, i) => `<li><button data-olyg="${g.y}|${g.s}"><span class="rkn">${i + 1}.</span><span class="nm">${esc(L.nocs[r[0]][0])}</span>${medals(r[1], r[2], r[3])}</button></li>`).join('')}</ol>`;
      }
    }
    if (ecoOn() && PD) {
      const L = D.layers[ECO], by = {};
      let tot = 0;
      for (const b of curBorders) { const e = polityEco(b), p = polityPop(b); if (e && p) { by[e.s] = (by[e.s] || 0) + p.mil; tot += p.mil; } }
      const list = Object.entries(by).sort((a, b) => b[1] - a[1]).filter(([, v]) => v / tot >= 0.005);
      if (list.length) h += `<h3>${tx('Čím se lidé živili v roce', 'How people made a living in')} ${esc(fmtYear(S.year))}</h3><p class="desc">${tx('Podíl obyvatel světa podle převažujícího odvětví jejich země (zjednodušeně).', 'Share of the world population by the dominant sector of their country (simplified).')}</p><table class="poptab">${list.map(([k, v]) => `<tr><td>${esc(L.sectors[k].name)}</td><td><i style="width:${(v / list[0][1]) * 100}%;background:${L.sectors[k].color}"></i></td><td>${Math.round((v / tot) * 100)} %</td></tr>`).join('')}</table>`;
    }
    let any = false;
    for (const r of order) {
      const list = (by[r] || []).sort((a, b) => b.sl - a.sl).slice(0, 5);
      if (!list.length) continue;
      any = true;
      h += `<h3>${esc(regionName(r))}</h3><ul class="list">${list.map(evRowCat).join('')}</ul>`;
    }
    const fresh = [];
    for (const id of DIFF) {
      const L = D.layers[id];
      if (!L || !S.layers.has(id)) continue;
      for (const it of L.items) if (it.y >= w0 && it.y <= w1) fresh.push({ it, L });
      if (L.lines) for (const it of L.lines) if (it.y >= w0 && it.y <= w1) fresh.push({ it, L, rail: true });
    }
    for (const { site, cur } of spaceNow()) for (const m of cur) if (m.y >= w0) fresh.push({ it: m, L: D.layers[SPACE], site });
    if (fresh.length) {
      fresh.sort((a, b) => a.it.y - b.it.y);
      h += `<h3>${tx('Nové v tomto období', 'New in this period')}</h3><ul class="list">${fresh.slice(0, 12).map(({ it, L, rail, site }) => `<li><button ${site ? `data-space="${esc(site.id)}"` : rail ? `data-rail="${esc(it.n)}"` : `data-item="${esc(L.key)}|${esc(it.n)}"`}><span class="y">${esc(fmtYear(it.y))}</span><span class="nm">${esc(it.n)}</span><span class="rg">${esc(L.name)}</span></button></li>`).join('')}</ul>`;
    }
    const routes = routesNow();
    if (routes.length) h += `<h3>${tx('Cesty a plavby', 'Routes and voyages')}</h3><ul class="list">${routes.map((r, i) => `<li><button data-route="${i}"><span class="y">${esc(fmtYear(r.y))}</span><span class="nm">${esc(r.n)}</span><span class="rg">${esc(r.there || r.who || '')}</span></button></li>`).join('')}</ul>`;
    if (!any) h += `<p class="lead">${tx('Pro toto období zatím nemáme žádné události. Zkuste delší období nebo jiné filtry.', 'We have no events for this period yet. Try a longer period or other filters.')}</p>`;
  } else if (sel.type === 'theme') {
    h += themePanel(sel);
  } else if (sel.type === 'event') {
    const e = sel.e, c = CATS[e.cat];
    const ex = D.extracts[e.id];
    h += `${backBtn()}`;
    h += `<h2>${esc(e.name)}</h2><div class="when">${esc(fmtRange(e.y0, e.y1))}${e.fz ? ` <span style="font-weight:400;color:var(--mute)">(${tx('datace přibližná', 'approximate date')}, ±${e.fz} ${tx('let', 'years')})</span>` : ''}</div>`;
    h += `<span class="chip" style="background:${c.color}">${esc(c.name)}</span>`;
    if (e.glob) h += `<span class="chip" style="background:var(--accent)">${tx('Celosvětová událost', 'Global event')}</span>`;
    if (e.big) h += `<span class="chip" style="background:#f2b705;color:#3a2b00">★ ${tx('Průlomový vynález', 'Breakthrough invention')}</span>`;
    if (e.desc) h += `<p class="desc">${esc(e.desc)}</p>`;
    if (D.media.ev[e.id]) h += `<button class="mediabtn" data-cxvid="e|${esc(e.id)}" data-title="${esc(e.name)}">▶ ${tx('Dobové video', 'Archive video')}${D.media.ev[e.id].length > 1 ? ` (${D.media.ev[e.id].length})` : ''}</button>`;
    if (EN) { if (ex) h += `<p class="extract">${esc(ex)}</p>`; }
    else if (ex && e.cs) h += `<p class="extract">${esc(ex)}</p>`;
    else if (ex && /[áčďéěíňóřšťúůýž]/i.test(ex)) h += `<p class="extract">${esc(ex)}</p><p class="extract-note after">Přeloženo z anglické Wikipedie (česká Wikipedie článek zatím nemá).</p>`;
    else if (ex) h += `<p class="extract-note">Česká Wikipedie o této události zatím článek nemá. Úryvek z anglické Wikipedie:</p><p class="extract" lang="en">${esc(ex)}</p>`;
    if (e.spread > 100) h += EN ? `<p class="desc">The location is approximate: the event took place over a larger area (about ${Math.round(e.spread)} km around the point).</p>`
      : `<p class="desc">Místo je přibližné: událost se odehrávala na větším území (asi ${Math.round(e.spread)} km kolem bodu).</p>`;
    if (EN) h += `<div class="links">${e.en ? `<a href="https://en.wikipedia.org/wiki/${encodeURIComponent(e.en.replace(/ /g, '_'))}" target="_blank" rel="noopener">Wikipedia</a>` : ''}<a href="https://www.wikidata.org/wiki/${esc(e.id)}" target="_blank" rel="noopener">Wikidata</a></div>`;
    else h += `<div class="links">${e.cs ? `<a href="https://cs.wikipedia.org/wiki/${encodeURIComponent(e.cs.replace(/ /g, '_'))}" target="_blank" rel="noopener">Česká Wikipedie</a>` : ''}${e.en ? `<a href="https://en.wikipedia.org/wiki/${encodeURIComponent(e.en.replace(/ /g, '_'))}" target="_blank" rel="noopener">Anglická Wikipedie</a>` : ''}<a href="https://www.wikidata.org/wiki/${esc(e.id)}" target="_blank" rel="noopener">Wikidata</a></div>`;
    // současně jinde ve světě
    const same = D.events.filter((o) => o !== e && S.cats.has(o.cat) && o.y0 <= e.y1 + 2 && o.y1 >= e.y0 - 2 && geoDistance([o.lon, o.lat], [e.lon, e.lat]) > 0.3).sort((a, b) => b.sl - a.sl).slice(0, 6);
    if (same.length) h += `<h3>${tx('Mezitím jinde ve světě', 'Meanwhile elsewhere in the world')}</h3><ul class="list">${same.map(evRow).join('')}</ul>`;
    const near = D.events.filter((o) => o !== e && Math.abs(o.y0 - e.y0) <= 30 && geoDistance([o.lon, o.lat], [e.lon, e.lat]) < 0.08).sort((a, b) => b.sl - a.sl).slice(0, 4);
    if (near.length) h += `<h3>${tx('Ve stejné oblasti ±30 let', 'In the same area ±30 years')}</h3><ul class="list">${near.map(evRow).join('')}</ul>`;
    // souvislosti: stejný druh události v jiných dobách
    const sim = similarEvents(e);
    const tname = e.t >= 0 ? D.types[e.t][1] : c.name;
    h += relBlock(tx('Podobné v jiných dobách', 'Similar in other times'), withHere(sim.map((o) => ({ y: o.y0, html: evRow(o) })), e.y0, e.name),
      `<p class="relfoot">${esc(tname)}: <button class="link" data-theme="${e.t >= 0 ? 'type|' + e.t : 'cat|' + e.cat}">${tx('napříč dějinami ›', 'through history ›')}</button></p>`);
  } else if (sel.type === 'cluster') {
    h += `${backBtn()}<h2>${sel.items.length} ${tx('událostí v této oblasti', 'events in this area')}</h2><ul class="list">${sel.items.sort((a, b) => b.sl - a.sl).slice(0, 40).map(evRow).join('')}</ul>`;
  } else if (sel.type === 'route') {
    const r = sel.r;
    h += `${backBtn()}<h2>${esc(r.n)}</h2><div class="when">${esc(r.e ? fmtRange(r.y, r.e) : tx('od ', 'from ') + fmtYear(r.y))}</div>`;
    h += `<span class="chip" style="background:${esc(r.c)}">${esc(r.L.name)}</span>`;
    if (r.who) h += `<p><b>${esc(r.who)}</b></p>`;
    if (r.there) h += `<h3>${tx('Směrem šipek putovalo', 'In the direction of the arrows')}</h3><p>${esc(r.there)}</p>`;
    if (r.back) h += `<h3>${tx('Zpět putovalo', 'In the opposite direction')}</h3><p>${esc(r.back)}</p>`;
    if (r.t) h += `<p class="extract">${esc(r.t)}</p>`;
    h += `<p class="desc">${tx('Zdroj', 'Source')}: ${esc(r.L.source)}</p>`;
    h += relBlock(tx('V jiných dobách', 'In other times'), withHere(similarLayer(r.L, r), r.y, r.n), `<p class="relfoot">${esc(r.L.name)}: <button class="link" data-theme="layer|${esc(r.L.key)}">${tx('napříč dějinami ›', 'through history ›')}</button></p>`);
  } else if (sel.type === 'item') {
    const { it, L } = sel, g = L.groups[it.g];
    h += `${backBtn()}<h2>${esc(it.n)}</h2><div class="when">${esc(it.e != null ? fmtRange(it.y, it.e) : tx('od ', 'from ') + fmtYear(it.y))}</div>`;
    h += `<span class="chip" style="background:${esc(g.color)}">${esc(L.name)}: ${esc(g.name)}</span>`;
    if (it.t) h += `<p class="extract">${esc(it.t)}</p>`;
    h += `<p class="desc">${EN ? `The coloured patch shows the approximate area (radius about ${it.r} km), not an exact boundary.` : `Barevná skvrna ukazuje přibližnou oblast (poloměr asi ${it.r} km), ne přesnou hranici.`} ${tx('Zdroj', 'Source')}: ${esc(L.source)}</p>`;
    h += relBlock(tx('V jiných dobách', 'In other times'), withHere(similarLayer(L, it), it.y, g.name), `<p class="relfoot">${esc(L.name)}: <button class="link" data-theme="layer|${esc(L.key)}">${tx('napříč dějinami ›', 'through history ›')}</button></p>`);
  } else if (sel.type === 'space') {
    const L = D.layers[SPACE], site = sel.site;
    const all = L.missions.filter((m) => m.s === site.id && m.y <= w1);
    h += `${backBtn()}<h2>${esc(site.n)}</h2>`;
    h += `<span class="chip" style="background:${SPACE_COL}">${tx('Kosmodrom', 'Spaceport')}</span><p class="desc">${esc(site.t)}</p>`;
    h += `<h3>${tx('Mise do roku', 'Missions up to')} ${esc(fmtYear(w1))}</h3>`;
    if (!all.length) h += `<p class="lead">${tx('Z tohoto místa zatím nic neodstartovalo.', 'Nothing has launched from here yet.')}</p>`;
    h += `<ul class="missions">${all.slice().reverse().map((m) => {
      const cur = m.y >= w0 || (m.e != null && m.e >= w0);
      const link = m.cs && !EN ? `https://cs.wikipedia.org/wiki/${encodeURIComponent(m.cs.replace(/ /g, '_'))}` : m.en ? `https://en.wikipedia.org/wiki/${encodeURIComponent(m.en.replace(/ /g, '_'))}` : '';
      return `<li${cur ? ' class="cur"' : ''}><span class="y">${esc(m.e ? fmtRange(m.y, m.e) : fmtYear(m.y))}</span><div><b>${esc(m.n)}</b><p>${esc(m.t)}</p>${link ? `<a href="${link}" target="_blank" rel="noopener">${EN ? 'Wikipedia' : m.cs ? 'Wikipedie' : 'Wikipedie (anglicky)'}</a>` : ''}</div></li>`;
    }).join('')}</ul>`;
    h += `<p class="desc">${tx('Puntík označuje místo startu.', 'The dot marks the launch site.')} ${tx('Zdroj', 'Source')}: ${esc(L.source)}</p>`;
    const firsts = L.sites.filter((x) => x !== site).map((x) => L.missions.find((m) => m.s === x.id)).filter(Boolean);
    h += relBlock(tx('První starty z jiných kosmodromů', 'First launches from other spaceports'), firsts.map((m) => row(`data-mis="${esc(m.s)}|${esc(m.n)}"`, fmtYear(m.y), m.n, L.sites.find((x) => x.id === m.s).n)),
      `<p class="relfoot">${tx('Kosmonautika', 'Spaceflight')}: <button class="link" data-theme="layer|space">${tx('napříč dějinami ›', 'through history ›')}</button></p>`);
  } else if (sel.type === 'person') {
    const p = sel.p, L = D.layers[PPL], g = L.groups[p.g];
    h += `${backBtn()}<h2>${esc(p.n)}</h2><div class="when">${esc(pplLife(p))}${p.d != null ? ` · ${EN ? `aged ${pplAge(p, p.d)}` : `${pplAge(p, p.d)} let`}` : ''}</div>`;
    h += `<span class="chip" style="background:${g.color}">${esc(g.name)}</span>`;
    const th = commonsThumb(p.img, p.imgh);
    if (th) h += `<img class="pimg" src="${esc(th)}" alt="${esc(p.n)}" loading="lazy">`;
    if (p.desc) h += `<p class="lead">${esc(p.desc[0].toUpperCase() + p.desc.slice(1))}</p>`;
    const pl = [];
    if (p.bp) pl.push(`${tx('Místo narození', 'Born in')}: <b>${esc(p.bp)}</b>`);
    if (p.dp && p.d != null) pl.push(`${tx('místo úmrtí', 'died in')}: <b>${esc(p.dp)}</b>`);
    if (pl.length) h += `<p>${pl.join(' · ')}</p>`;
    if (p.at) h += `<p class="desc">${tx('Místo narození není známé, puntík je v místě úmrtí nebo působení.', 'The birthplace is unknown; the dot marks where they died or worked.')}</p>`;
    const [pw0, pw1] = win();
    if (S.year >= p.b && S.year <= p.e) h += `<p>${EN ? `In ${esc(fmtYear(S.year))}: aged ${pplAge(p, S.year)}.` : `V roce ${esc(fmtYear(S.year))}: ${pplAge(p, S.year)} let.`}</p>`;
    else if (p.b + 15 > pw1 || p.e < pw0) h += `<p><button class="link" data-pplyr="${pplYear(p)}">${EN ? `Go to ${esc(fmtYear(pplYear(p)))} (during their lifetime) ›` : `Přejít do roku ${esc(fmtYear(pplYear(p)))} (za života) ›`}</button></p>`;
    const wl = p.wiki || p.wikiEn, wlang = p.wiki ? WIKI : 'en';
    h += `<p class="relfoot">${wl ? `<a href="https://${wlang}.wikipedia.org/wiki/${encodeURIComponent(wl.replace(/ /g, '_'))}" target="_blank" rel="noopener">${tx('Wikipedie', 'Wikipedia')}${wlang !== WIKI ? ' (EN)' : ''}</a> · ` : ''}<a href="https://www.wikidata.org/wiki/${p.q}" target="_blank" rel="noopener">Wikidata</a> · <a href="https://commons.wikimedia.org/wiki/Special:Search?search=${encodeURIComponent(p.n)}" target="_blank" rel="noopener">${tx('Obrázky na Commons', 'Images on Commons')}</a></p>`;
    const ov = (o) => Math.min(o.e, p.e) - Math.max(o.b + 15, p.b + 15);
    const cont = L.list.filter((o) => o !== p && ov(o) >= 10).slice(0, 8).sort((a, b) => a.b - b.b);
    const own = (D.layers[WRK]?.byAu.get(p.q) || []).slice().sort((a, b) => a.y - b.y);
    if (own.length) h += relBlock(tx('Díla a stavby', 'Works and buildings'), own.slice(0, 12).map(wrkRow));
    h += relBlock(tx('Současníci', 'Contemporaries'), cont.map((o) => pplRow(o)));
    const near = D.events.filter((e) => e.y0 >= p.b && e.y0 <= p.e && geoDistance([e.lon, e.lat], [p.lon, p.lat]) < 0.33).sort((a, b) => b.sl - a.sl).slice(0, 6).sort((a, b) => a.y0 - b.y0);
    h += relBlock(tx('Události v okolí za života', 'Nearby events during their lifetime'), near.map((e) => evRow(e)));
    const same = spreadPick(L.list.filter((o) => o.g === p.g && o !== p && (o.e < p.b - 30 || o.b > p.e + 30)), 6, (o) => o.b);
    h += relBlock(`${g.name}: ${tx('v jiných dobách', 'in other times')}`, withHere(same.map((o) => ({ y: o.b, html: pplRow(o) })), p.b, p.n),
      `<p class="relfoot">${tx('Osobnosti', 'People')}: <button class="link" data-theme="layer|${PPL}">${tx('napříč dějinami ›', 'through history ›')}</button></p>`);
    h += `<p class="desc">${tx('Zdroj', 'Source')}: ${esc(L.source)} ${EN ? `Articles in ${p.sl} languages.` : `Článek ve ${p.sl} jazycích.`}</p>`;
  } else if (sel.type === 'work') {
    const w = sel.w, L = D.layers[w.k], g = L.groups[w.g], isW = w.k === WRK;
    const verb = g.verb ? (EN ? g.verb[1] : g.verb[0]) : w.b ? tx('postaveno', 'built') : w.g === 'lit' || w.g === 'film' ? tx('vydáno', 'published') : tx('vzniklo', 'created');
    const endW = g.end ? (EN ? g.end[1] : g.end[0]) : tx('zaniklo', 'destroyed');
    h += `${backBtn()}<h2>${esc(w.n)}</h2><div class="when">${verb ? `${verb} ` : ''}${w.c ? tx('kolem ', 'around ') : ''}${esc(w.rg && w.e != null ? fmtRange(w.y, w.e) : fmtYear(w.y))}${w.e != null && !w.rg ? ` · ${endW} ${esc(fmtYear(w.e))}` : ''}</div>`;
    h += `<span class="chip" style="background:${g.color}">${esc(g.name)}</span>${w.kind && !/^(malba|painting|skulptura|socha|sculpture|statue|literární dílo|literary work|film|hudební dílo|musical work|písemné dílo|written work|dramatické dílo|dramatic work)/i.test(w.kind) ? ` <span class="desc">${esc(w.kind)}</span>` : ''}`;
    const th = commonsThumb(w.img, w.imgh);
    if (th) h += `<img class="pimg" src="${esc(th)}" alt="${esc(w.n)}" loading="lazy">`;
    if (w.desc) h += `<p class="lead">${esc(w.desc[0].toUpperCase() + w.desc.slice(1))}</p>`;
    if (w.au.length) {
      const P = D.layers[PPL];
      h += `<p>${g.aul ? (EN ? g.aul[1] : g.aul[0]) : w.b ? tx('Architekt', 'Architect') : w.g === 'mus' ? tx('Autor hudby', 'Composer') : w.g === 'film' ? tx('Režie', 'Director') : tx('Autor', 'Author')}: ${w.au.map((a) => (P?.byQ.has(a.q) ? `<button class="link" data-ppl="${a.q}">${esc(P.byQ.get(a.q).n)}</button>` : `<b>${esc(a.n)}</b>`)).join(', ')}</p>`;
    }
    if (w.pl) h += `<p>${g.pll ? (EN ? g.pll[1] : g.pll[0]) : tx('Dnes', 'Now at')}: <b>${esc(w.pl)}</b></p>`;
    const par = w.par && L.byQ.get(w.par), kids = L.list.filter((o) => o.par === w.q);
    if (par) h += `<p>${tx('Vychází z', 'Derived from')}: <button class="link" data-wrk="${par.q}">${esc(par.n)}</button></p>`;
    if (kids.length) h += `<p>${tx('Navazují', 'Led to')}: ${kids.map((o) => `<button class="link" data-wrk="${o.q}">${esc(o.n)}</button>`).join(', ')}</p>`;
    if (!isW) {} else if (!w.b && w.at === 1) h += `<p class="desc">${EN ? `The dot marks the author's birthplace${w.bpl ? ` (${esc(w.bpl)})` : ''}.` : `Puntík je v místě narození autora${w.bpl ? ` (${esc(w.bpl)})` : ''}.`}</p>`;
    else if (!w.b && w.at === 2) h += `<p class="desc">${tx('Puntík je v místě, kde je dílo dnes.', 'The dot marks where the work is today.')}</p>`;
    const [ww0, ww1] = win();
    if (!wrkVis(w, ww0, ww1)) h += `<p><button class="link" data-pplyr="${w.vy}">${EN ? `Go to ${esc(fmtYear(w.vy))} ›` : `Přejít do roku ${esc(fmtYear(w.vy))} ›`}</button></p>`;
    const wl = w.wiki || w.wikiEn || w.wikiCs, wlang = w.wiki ? WIKI : w.wikiEn ? 'en' : 'cs';
    h += `<p class="relfoot">${wl ? `<a href="https://${wlang}.wikipedia.org/wiki/${encodeURIComponent(wl.replace(/ /g, '_'))}" target="_blank" rel="noopener">${tx('Wikipedie', 'Wikipedia')}${wlang !== WIKI ? ` (${wlang.toUpperCase()})` : ''}</a> · ` : ''}${w.wq ? `<a href="https://www.wikidata.org/wiki/${w.wq}" target="_blank" rel="noopener">Wikidata</a> · ` : ''}<a href="https://commons.wikimedia.org/wiki/Special:Search?search=${encodeURIComponent(w.n)}" target="_blank" rel="noopener">${tx('Obrázky na Commons', 'Images on Commons')}</a></p>`;
    const byAu = w.au.flatMap((a) => (L.byAu.get(a.q) || []).filter((o) => o !== w));
    if (byAu.length) h += relBlock(tx('Další díla autora', 'More by the same author'), [...new Set(byAu)].sort((a, b) => a.y - b.y).slice(0, 8).map(wrkRow));
    if (L.hs) { // vládnoucí rod: kde všude rod zároveň vládl, kdo byl v zemi před ním a po něm
      const also = L.list.filter((o) => o.g === w.g && o.kind !== w.kind && o.y <= w.e && o.e >= w.y).sort((a, b) => a.y - b.y);
      h += relBlock(`${g.name}: ${tx('zároveň vládli i v', 'also ruled at the same time in')}`, also.map((o) => row(`data-wrk="${o.q}"`, fmtRange(o.y, o.e), o.kind, '')));
      const realm = L.list.filter((o) => o.kind === w.kind).sort((a, b) => a.y - b.y), i = realm.indexOf(w);
      h += relBlock(`${w.kind}: ${tx('rody před a po', 'houses before and after')}`, realm.slice(Math.max(0, i - 3), i + 4).map((o) => (o === w ? row(`data-wrk="${o.q}"`, fmtRange(o.y, o.e), `▸ ${L.groups[o.g].name}`, '') : row(`data-wrk="${o.q}"`, fmtRange(o.y, o.e), L.groups[o.g].name, ''))));
    }
    if ((w.k === CAST || w.k === TOWNS) && D.layers[NOBLES]) { // u hradu či města: kterým rodům patřilo (když je načtená vrstva šlechtických rodů)
      const NL = D.layers[NOBLES], own = NL.list.filter((o) => o.wq === w.q).sort((a, b) => a.y - b.y);
      h += relBlock(tx('Majitelé v čase', 'Owners over time'), own.map((o) => row(`data-wrk="${o.q}"`, `${o.c ? tx('kol. ', 'c. ') : ''}${fmtRange(o.y, o.e)}`, NL.groups[o.g].name, '')));
    }
    if (L.nb) { // šlechtický rod: majitelé sídla v čase a co dalšího rodu tehdy patřilo
      const own = L.list.filter((o) => o.wq === w.wq).sort((a, b) => a.y - b.y);
      h += relBlock(`${w.n}: ${tx('majitelé v čase', 'owners over time')}`, own.map((o) => row(`data-wrk="${o.q}"`, `${o.c ? tx('kol. ', 'c. ') : ''}${fmtRange(o.y, o.e)}`, `${o === w ? '▸ ' : ''}${L.groups[o.g].name}`, '')));
      const also = L.list.filter((o) => o.g === w.g && o.wq !== w.wq && o.y <= w.e && o.e >= w.y).sort((a, b) => b.sl - a.sl).slice(0, 12).sort((a, b) => a.y - b.y);
      h += relBlock(`${g.name}: ${tx('v téže době drželi i', 'at the same time also held')}`, also.map((o) => row(`data-wrk="${o.q}"`, fmtRange(o.y, o.e), o.n, o.kind)));
      if (g.art) h += `<p class="relfoot">${tx('O rodu', 'About the family')}: <a href="https://cs.wikipedia.org/wiki/${encodeURIComponent(g.art.replace(/ /g, '_'))}" target="_blank" rel="noopener">${esc(g.art)} (Wikipedie${EN ? ', CS' : ''})</a></p>`;
    }
    const same = L.hs || L.nb ? [] : L.list.filter((o) => o !== w && Math.abs(o.y - w.y) <= (isW ? 12 : 30) && !byAu.includes(o)).slice(0, 8).sort((a, b) => a.y - b.y);
    h += relBlock(isW ? tx('Vzniklo ve stejné době', 'Made around the same time') : tx('Ve stejné době', 'At the same time'), same.map(wrkRow));
    const near = D.events.filter((e) => Math.abs(e.y0 - w.y) <= 25 && geoDistance([e.lon, e.lat], [w.lon, w.lat]) < 0.2).sort((a, b) => b.sl - a.sl).slice(0, 5).sort((a, b) => a.y0 - b.y0);
    h += relBlock(tx('Co se dělo v okolí', 'What happened nearby'), near.map((e) => evRow(e)));
    const other = spreadPick(L.list.filter((o) => o.g === w.g && o !== w && Math.abs(o.y - w.y) > 40), 6, (o) => o.y);
    h += relBlock(`${g.name}: ${tx('v jiných dobách', 'in other times')}`, withHere(other.map((o) => ({ y: o.y, html: wrkRow(o) })), w.y, w.n),
      `<p class="relfoot">${ptName(w.k)}: <button class="link" data-theme="layer|${w.k}">${tx('napříč dějinami ›', 'through history ›')}</button></p>`);
    h += `<p class="desc">${tx('Zdroj', 'Source')}: ${esc(L.source)}${isW || w.g === 'brw' ? ` ${EN ? `Articles in ${w.sl} languages.` : `Článek ve ${w.sl} jazycích.`}` : ''}</p>`;
  } else if (sel.type === 'oly') {
    const L = D.layers[OLY], c = L.cities[sel.cid];
    const all = L.games.filter((g) => g.c === sel.cid && g.y <= w1).reverse();
    h += `${backBtn()}<h2>${esc(c.n)}</h2><span class="chip" style="background:${OLY_COL}">${tx('Pořadatel olympijských her', 'Olympic host city')}</span>`;
    if (!all.length) h += `<p class="lead">${EN ? `No Games had been held here by ${esc(fmtYear(w1))}.` : `Do roku ${esc(fmtYear(w1))} se tu žádné hry nekonaly.`}</p>`;
    for (const g of all) {
      h += `<h3>${esc(olyTitle(g))}${g.x ? tx(' – zrušeno', ' – cancelled') : ''}</h3><p class="extract">${esc(g.t)}</p>`;
      if (!g.x && D.media.oly.anthem) h += `<button class="mediabtn" data-cxvid="o|${g.y}${g.s}" data-title="${esc(olyTitle(g))}">${D.media.oly[g.y + g.s] ? `▶ ${tx('Video a olympijská hymna', 'Video and Olympic Hymn')}` : `♪ ${tx('Olympijská hymna', 'Olympic Hymn')}`}</button>`;
      if (g.m) {
        const cz = g.m.findIndex((r) => CZ_NOC.includes(r[0]));
        h += `<ol class="medlist">${g.m.slice(0, 5).map((r, i) => `<li><button ${L.nocs[r[0]][1] != null ? `data-fly="${L.nocs[r[0]][1]},${L.nocs[r[0]][2]}"` : 'data-none'}><span class="rkn">${i + 1}.</span><span class="nm">${esc(L.nocs[r[0]][0])}</span>${medals(r[1], r[2], r[3])}</button></li>`).join('')}</ol>`;
        if (cz >= 5) { const r = g.m[cz]; h += `<p class="desc">${esc(L.nocs[r[0]][0])}: ${EN ? `${ordinal(cz + 1)} place` : `${cz + 1}. místo`} ${medals(r[1], r[2], r[3])}</p>`; }
        h += `<p class="relfoot"><button class="link" data-olyrk="${g.y}|${g.s}">${EN ? `Full medal table (${g.m.length} nations) ›` : `Celé medailové pořadí (${g.m.length} zemí) ›`}</button> · <a href="https://${WIKI}.wikipedia.org/wiki/${encodeURIComponent(olyTitle(g).replace(/ /g, '_'))}" target="_blank" rel="noopener">${tx('Wikipedie', 'Wikipedia')}</a></p>`;
      }
    }
    h += `<p class="desc">${tx('Pořadí podle počtu zlatých, pak stříbrných a bronzových medailí.', 'Ranked by gold medals, then silver and bronze.')} ${tx('Zdroj', 'Source')}: ${esc(L.source)}</p>`;
    const other = L.games.filter((g) => g.c !== sel.cid && !g.x && g.y <= w1).slice(-8).reverse();
    h += relBlock(tx('Další olympijské hry', 'Other Olympic Games'), other.map((g) => row(`data-olyg="${g.y}|${g.s}"`, String(g.y), `${L.cities[g.c].n}: ${olySeason(g.s)}${tx(' hry', ' Games')}`, `${tx('vyhrálo', 'won by')} ${L.nocs[g.m[0][0]][0]}`)),
      `<p class="relfoot">${tx('Olympijské hry', 'Olympic Games')}: <button class="link" data-theme="layer|${OLY}">${tx('napříč dějinami ›', 'through history ›')}</button></p>`);
  } else if (sel.type === 'rail') {
    const l = sel.l, L = D.layers.railways, g = L.groups[l.g];
    const km = Math.round((geoLength({ type: 'LineString', coordinates: l.path }) * R_EARTH) / 10) * 10;
    h += `${backBtn()}<h2>${esc(l.n)}</h2><div class="when">${tx('otevřeno', 'opened')} ${esc(fmtYear(l.y))}</div>`;
    h += `<span class="chip" style="background:${esc(g.color)}">${tx('Železnice', 'Railways')}: ${esc(g.name)}</span>`;
    if (l.t) h += `<p class="extract">${esc(l.t)}</p>`;
    h += `<p>${tx('Délka zakreslené trasy asi', 'Length of the drawn route about')} <b>${km.toLocaleString(LOC)} km</b>.</p>`;
    h += `<p class="desc">${tx('Trasa je zakreslená zjednodušeně přes hlavní města a uzly, rok je otevření celé trati (dílčí úseky často jezdily dřív).', 'The route is drawn in simplified form through major cities and junctions; the year is when the whole line opened (sections often ran earlier).')} ${tx('Zdroj', 'Source')}: ${esc(L.source)}</p>`;
    h += relBlock(tx('V jiných dobách', 'In other times'), withHere(similarLayer(L, l), l.y, l.n), `<p class="relfoot">${esc(L.name)}: <button class="link" data-theme="layer|railways">${tx('napříč dějinami ›', 'through history ›')}</button></p>`);
  } else if (sel.type === 'pop') {
    const o = sel.x, L = D.layers[POP], k = sel.city ? 1 / 1000 : 1;
    const v = popAt(o.p, S.year, !sel.city);
    h += `${backBtn()}<h2>${esc(o.n)}</h2>`;
    h += `<span class="chip" style="background:${sel.city ? CITY_COL : POP_COL}">${sel.city ? tx('Město', 'City') : tx('Oblast', 'Region')}: ${tx('počet obyvatel', 'population')}</span>`;
    if (sel.city) {
      const rk = popNow()?.cities.slice().sort((a, b) => b.v - a.v).findIndex((x) => x.c === o);
      if (rk >= 0 && rk < 20) h += EN ? `<p class="desc">${rk === 0 ? '<b>The largest city in the world</b>' : `<b>${ordinal(rk + 1)}</b> largest city in the world`} in ${esc(fmtYear(S.year))} (among the cities tracked).</p>`
        : `<p class="desc">${rk === 0 ? '<b>Největší město světa</b>' : `<b>${rk + 1}.</b> největší město světa`} v roce ${esc(fmtYear(S.year))} (mezi sledovanými městy).</p>`;
    }
    if (EN) h += v != null && v > 0 ? `<p>In ${esc(fmtYear(S.year))} about <b>${esc(fmtPop(v * k))}</b> inhabitants${sel.city ? '' : ` (${(v / popAt(L.world, S.year) * 100).toLocaleString(LOC, { maximumFractionDigits: 1 })} % of the world)`}.</p>` : `<p>In ${esc(fmtYear(S.year))} the city did not exist or was abandoned.</p>`;
    else h += v != null && v > 0 ? `<p>V roce ${esc(fmtYear(S.year))} asi <b>${esc(fmtPop(v * k))}</b> obyvatel${sel.city ? '' : ` (${(v / popAt(L.world, S.year) * 100).toLocaleString(LOC, { maximumFractionDigits: 1 })} % světa)`}.</p>` : `<p>V roce ${esc(fmtYear(S.year))} město neexistovalo nebo bylo opuštěné.</p>`;
    if (o.t) h += `<p class="extract">${esc(o.t)}</p>`;
    const mx = Math.max(...o.p.map((q) => q[1]));
    h += `<h3>${tx('Vývoj', 'Over time')} <button class="link rk-inline" data-cxpop="${sel.city ? 'c' : 'r'}|${esc(o.n)}">${tx('graf ›', 'chart ›')}</button></h3><table class="poptab">${o.p.map(([y, q]) => `<tr${Math.abs(y - S.year) < 1 ? ' class="cur"' : ''}><td>${esc(fmtYear(y))}</td><td><i style="width:${(q / mx) * 100}%;background:${sel.city ? CITY_COL : POP_COL}"></i></td><td>${q > 0 ? esc(fmtPop(q * k)) : '–'}</td></tr>`).join('')}</table>`;
    h += `<p class="desc">${EN ? `Figures before 1800 are rough estimates by historians and demographers; values between the listed years are interpolated. ${sel.city ? 'For cities the figure covers the whole metropolitan area.' : 'Regions correspond to today\'s countries.'}` : `Údaje před rokem 1800 jsou hrubé odhady historiků a demografů; mezi uvedenými roky se hodnota dopočítává. ${sel.city ? 'U měst jde o obyvatele celé aglomerace.' : 'Oblasti odpovídají dnešním státům.'}`} ${tx('Zdroj', 'Source')}: ${esc(L.source)}</p>`;
    if (sel.city) {
      const rows = [];
      for (const y of [-2500, -1500, -500, 1, 500, 900, 1200, 1500, 1700, 1825, 1900, 1950, 2024]) {
        const big = L.cities.map((c) => ({ c, v: popAt(c.p, y, false) })).filter((x) => x.v > 0).sort((a, b) => b.v - a.v)[0];
        if (big && !(rows.length && rows[rows.length - 1].c === big.c)) rows.push({ y, c: big.c, v: big.v });
      }
      h += relBlock(tx('Největší město světa v jiných dobách', 'Largest city in the world in other times'), rows.map((r) => row(`data-pop="c|${esc(r.c.n)}|${r.y}"`, fmtYear(r.y), r.c.n, fmtPop(r.v / 1000), r.c === o ? 'mine' : '')),
        `<p class="relfoot">${tx('Počet obyvatel', 'Population')}: <button class="link" data-theme="layer|population">${tx('napříč dějinami ›', 'through history ›')}</button></p>`);
    }
  } else if (sel.type === 'polity') {
    const b = sel.b;
    h += `${backBtn()}<h2>${esc(b.cs)}</h2>`;
    if (b.cs !== b.name) h += `<p class="desc">${esc(b.name)}</p>`;
    if (b.rulerCs) h += `<p>${tx('Pod nadvládou', 'Under the rule of')}: <b>${esc(b.rulerCs)}</b></p>`;
    if (typeof curBorderYear === 'string') {
      const yy = +curBorderYear.slice(2);
      h += EN ? `<p class="desc">Borders ${yy >= CS_TO ? 'at the end of ' + CS_TO : 'on 1 July ' + yy} according to the CShapes 2.0 dataset${b.prec < 3 ? ' (the border was not precisely defined at the time)' : ''}.</p>`
        : `<p class="desc">Hranice ${yy >= CS_TO ? 'ke konci roku ' + CS_TO : 'k 1. červenci ' + yy} podle datové sady CShapes 2.0${b.prec < 3 ? ' (hranice tehdy nebyla přesně vymezená)' : ''}.</p>`;
    } else h += EN ? `<p class="desc">Borders from an approximate map for ${esc(fmtYear(curBorderYear))}. Border precision: ${['', 'approximate', 'moderately precise', 'precise (internationally recognised)'][b.prec] || 'approximate'}.</p>`
      : `<p class="desc">Hranice podle přibližné mapy pro rok ${esc(fmtYear(curBorderYear))}. Přesnost hranic: ${['', 'přibližná', 'středně přesná', 'přesná (mezinárodně uznaná)'][b.prec] || 'přibližná'}.</p>`;
    if (autoOn()) {
      const v = polityAuto(b), L = D.layers[AUTO], N = D.layers[ECO].names;
      const e = PD.borders[b.pk]?.[b.pi];
      h += `<h3>${tx('Automobilový průmysl v roce', 'Car industry in')} ${esc(fmtYear(S.year))}</h3>`;
      if (v >= 50) {
        const all = curBorders.map((o) => polityAuto(o)).filter((x) => x >= 50).sort((a, c) => c - a);
        h += `<p class="popfact"><span><i style="background:${autoColor(v)}"></i><b>${esc(fmtUnits(v))}</b> ${tx('vozidel za rok', 'vehicles a year')}</span><span>${EN ? `<b>${ordinal(all.indexOf(v) + 1)}</b> largest producer on the map` : `<b>${all.indexOf(v) + 1}.</b> největší výrobce na mapě`}</span></p>`;
      } else h += `<p class="desc">${tx('Na tomto území se v tomto roce auta (téměř) nevyráběla.', 'Hardly any cars were made in this territory this year.')}</p>`;
      const cs = new Set((e?.[1] || []).filter(([, fr]) => fr > 0.3).map(([c]) => PD.codes[c]));
      const mk = L.makers.map((m) => ({ m, v: seriesAt(m.s, S.year, m.e) })).filter((x) => x.v >= 50 && cs.has(x.m.c)).sort((a, c) => c.v - a.v);
      if (mk.length) h += `<h3>${tx('Automobilky se sídlem zde', 'Carmakers based here')}</h3><ul class="list">${mk.slice(0, 8).map(({ m, v }) => `<li><button data-fly="${m.lon},${m.lat}"><span class="y">${esc(fmtUnits(v))}</span><span class="nm">${esc(m.n)}</span><span class="rg">${esc(N[m.c]?.[0] || '')}</span></button></li>`).join('')}</ul>`;
      if (v >= 50) h += `<p class="desc">${tx('Výroba dnešních zemí (OICA), jejichž většinu toto území zabírá.', 'Production of today\'s countries (OICA) that make up most of this territory.')}</p>`;
      h += `<button class="thm-link link" data-rkopen="acountries">${tx('Žebříček zemí ›', 'Country ranking ›')}</button>`;
    }
    const ee = ecoOn() ? polityEco(b) : null;
    if (ee) {
      const L = D.layers[ECO], g = L.sectors[ee.s];
      h += `<h3>${tx('Hospodářství v roce', 'Economy in')} ${esc(fmtYear(S.year))}</h3><span class="chip" style="background:${g.color}">${esc(g.name)}</span>`;
      if (ee.byName) h += `<p class="desc">${esc(g.t)}</p>`;
      else {
        const nm = L.names[ee.c][0];
        h += `<p class="extract">${esc(ee.seg[2] || g.t)}</p>`;
        if (ee.cw < 0.85) h += EN ? `<p class="desc">Based on the largest part of the territory – today's ${esc(nm)}${ee.share < 0.75 ? '; other parts made a living differently too' : ''}.</p>` : `<p class="desc">Podle největší části území – dnešní země ${esc(nm)}${ee.share < 0.75 ? '; ostatní části se živily i jinak' : ''}.</p>`;
        const sh = L.shares[ee.c];
        const row0 = S.year >= 1958 && sh ? sh.filter((r) => r[0] <= S.year + 2).pop() : null;
        if (row0) h += EN ? `<p class="desc">Share of GDP (${esc(nm)}, ${row0[0]}): agriculture ${row0[1]} %, industry ${row0[2]} %, services ${row0[3]} %.</p>` : `<p class="desc">Podíl na HDP (${esc(nm)}, ${row0[0]}): zemědělství ${row0[1]} %, průmysl ${row0[2]} %, služby ${row0[3]} %.</p>`;
        // souvislosti: jak se hospodářství téže země měnilo
        const seq = L.countries[ee.c];
        if (seq.length > 1) h += relBlock(EN ? `Economy – ${nm} in other times` : `Hospodářství – ${nm} v jiných dobách`, seq.map((e2, i) => {
          const to = seq[i + 1]?.[0];
          const cur = S.year >= e2[0] && (to == null || S.year < to);
          const yy = e2[0] <= MIN_Y ? `${tx('do', 'until')} ${fmtYear(to)}` : to ? `${fmtYear(e2[0])}–${fmtYear(to)}` : `${tx('od', 'from')} ${fmtYear(e2[0])}`;
          return row(`data-eco="${esc(ee.c)}|${e2[0] <= MIN_Y ? Math.max(MIN_Y, to - 60) : e2[0]}"`, yy, L.sectors[e2[1]].name, e2[2] || '', cur ? 'mine' : '');
        }), `<p class="relfoot">${tx('Ekonomika', 'Economy')}: <button class="link" data-theme="layer|economy">${tx('napříč dějinami ›', 'through history ›')}</button></p>`);
      }
    }
    const pp = S.layers.has(POP) && PD ? polityPop(b) : null;
    if (pp) {
      const all = curBorders.map((x) => polityPop(x)?.mil || 0).sort((a, c) => c - a);
      const rank = all.indexOf(pp.mil) + 1;
      h += `<h3>${EN ? `Population in ${esc(fmtYear(S.year))} (estimate)` : `Obyvatelstvo v roce ${esc(fmtYear(S.year))} (odhad)`}</h3>`;
      h += EN ? `<p class="popfact"><span><b>${esc(fmtPop(pp.mil))}</b> inhabitants</span><span><i style="background:${densColor(pp.dens)}"></i><b>${fmtDens(pp.dens)}</b> /km²</span><span>area ${Math.round(pp.km2 / 1000).toLocaleString(LOC)}k km²</span><span><b>${ordinal(rank)}</b> most populous on the map</span></p>`
        : `<p class="popfact"><span><b>${esc(fmtPop(pp.mil))}</b> obyvatel</span><span><i style="background:${densColor(pp.dens)}"></i><b>${fmtDens(pp.dens)}</b> ob./km²</span><span>rozloha ${Math.round(pp.km2 / 1000).toLocaleString(LOC)} tis. km²</span><span><b>${rank}.</b> nejlidnatější na mapě</span></p>`;
      // vývoj odhadu pro totéž území v době, kdy hranice platily
      let a0, a1;
      if (b.pk === 'cshapes') { a0 = Math.max(CS_FROM, Math.floor(b.s)); a1 = Math.min(MAX_Y, Math.ceil(b.e)); }
      else { const i = D.borderYears.indexOf(curBorderYear); a0 = curBorderYear; a1 = Math.min(D.borderYears[i + 1] ?? MAX_Y, CS_FROM); }
      if (a1 - a0 >= 4) {
        const n = Math.min(8, Math.max(3, Math.round((a1 - a0) / 10)));
        const ys = [...new Set([...Array(n)].map((_, i) => Math.round(a0 + ((a1 - a0) * i) / (n - 1))).concat(S.year >= a0 && S.year <= a1 ? [S.year] : []))].sort((x, z) => x - z);
        const vs = ys.map((y) => polityPop(Object.assign({}, b, { _py: null }), y).mil), mx = Math.max(...vs);
        h += `<table class="poptab">${ys.map((y, i) => `<tr${y === S.year ? ' class="cur"' : ''}><td>${esc(fmtYear(y))}</td><td><i style="width:${(vs[i] / mx) * 100}%;background:${POP_COL}"></i></td><td>${esc(fmtPop(vs[i]))}</td></tr>`).join('')}</table>`;
      }
      h += EN ? `<p class="desc">Estimate: populations of today's countries (Gapminder) divided by area over this historical territory${S.year < 1800 ? '; before 1800 derived from historians\' regional estimates, so only a rough order of magnitude' : ''}. The actual distribution of people within the country may have differed.</p>`
        : `<p class="desc">Odhad: počty obyvatel dnešních zemí (Gapminder) rozpočítané podle plochy na toto historické území${S.year < 1800 ? '; před rokem 1800 dopočteno z regionálních odhadů historiků, takže jde jen o hrubý řád' : ''}. Skutečné rozložení obyvatel uvnitř země se mohlo lišit.</p>`;
    }
    const inside = D.events.filter((o) => S.cats.has(o.cat) && o.y0 <= w1 && o.y1 >= w0 && geoContains(b.f, [o.lon, o.lat])).sort((a, c) => c.sl - a.sl).slice(0, 8);
    if (inside.length) h += `<h3>${EN ? `Events in this territory in ${esc(fmtRange(w0, w1))}` : `Události na tomto území v letech ${esc(fmtRange(w0, w1))}`}</h3><ul class="list">${inside.map(evRow).join('')}</ul>`;
  }
  panelBody.innerHTML = h;
  // sbalený panel na telefonu ukazuje aspoň nadpis
  $('#panelToggle').dataset.label = panelBody.querySelector('h2')?.textContent || tx('Podrobnosti', 'Details');
  panelBody.scrollTop = 0;
  drawTimeline();
}
/* ---------- nad časovou osou: křivka lidstva nebo četnost tématu ---------- */
const tlC = $('#tl');
function drawTimeline() {
  const w = tlC.clientWidth, h = tlC.clientHeight;
  if (!w || !D.events) return;
  if (tlC.width !== Math.round(w * DPR) || tlC.height !== Math.round(h * DPR)) { tlC.width = Math.round(w * DPR); tlC.height = Math.round(h * DPR); }
  const x = tlC.getContext('2d');
  x.setTransform(DPR, 0, 0, DPR, 0, 0); x.clearRect(0, 0, w, h);
  const pad = 9, X = (p) => pad + p * (w - 2 * pad), base = h - 1;
  const th = themeNow(), dark = isDark();
  if (th && !(th.kind === 'layer' && th.id === POP)) {
    const info = themeInfo(th), items = themeItems(th);
    const nb = Math.max(20, Math.round((w - 2 * pad) / 5)), bins = new Array(nb).fill(0);
    for (const it of items) bins[Math.min(nb - 1, Math.max(0, Math.floor(yearToPos(Math.max(MIN_Y, Math.min(MAX_Y, it.y))) * nb)))]++;
    const mx = Math.max(...bins);
    const col = info.color.startsWith('#') ? info.color : '#3b6fd6';
    x.fillStyle = hexA(col, dark ? 0.8 : 0.65);
    bins.forEach((c, i) => { if (!c) return; const bh = Math.max(2, Math.sqrt(c / mx) * (h - 3)); x.fillRect(X(i / nb) + 0.5, base - bh, Math.max(1, (w - 2 * pad) / nb - 1), bh); });
    tlC.classList.add('on'); tlC.title = '';
    return;
  }
  const L = D.layers[POP];
  if (!S.layers.has(POP) || !L) { tlC.classList.remove('on'); return; }
  const mx = 8300, pts = [];
  for (let px = 0; px <= w - 2 * pad; px += 2) { const p = px / (w - 2 * pad); pts.push([X(p), base - (popAt(L.world, posToYear(p)) / mx) * (h - 4)]); }
  x.beginPath(); x.moveTo(X(0), base); for (const [a, b] of pts) x.lineTo(a, b); x.lineTo(X(1), base); x.closePath();
  x.fillStyle = hexA(POP_COL, dark ? 0.32 : 0.2); x.fill();
  x.beginPath(); pts.forEach(([a, b], i) => (i ? x.lineTo(a, b) : x.moveTo(a, b)));
  x.strokeStyle = POP_COL; x.lineWidth = 1.5; x.stroke();
  const v = popAt(L.world, S.year), cx = X(yearToPos(S.year)), cy = base - (v / mx) * (h - 4);
  x.beginPath(); x.arc(cx, cy, 3.5, 0, 2 * Math.PI); x.fillStyle = POP_COL; x.fill(); x.strokeStyle = '#fff'; x.lineWidth = 1.5; x.stroke();
  tlC.classList.add('on');
}
const byId = new Map();
// posune čas, jen když položka leží mimo zobrazené období
async function jumpTo(y0, y1) {
  const [w0, w1] = win();
  if (y1 < w0 || y0 > w1) await setYear(Math.round((y0 + y1) / 2));
}
panelBody.addEventListener('click', (ev) => { const b = ev.target.closest('button'); if (b) panelAction(b); });
// portrét / obrázek z Commons: ukázat až po načtení, a když ho prohlížeč nebo stránka zablokuje, zmizí
panelBody.addEventListener('load', (ev) => { if (ev.target.classList?.contains('pimg')) ev.target.classList.add('ok'); }, true);
panelBody.addEventListener('error', (ev) => { if (ev.target.classList?.contains('pimg')) ev.target.remove(); }, true);
async function panelAction(b) {
  if (b.dataset.rkopen) { openRank(b.dataset.rkopen); return; }
  if (b.dataset.cxvid) { const [k, id] = b.dataset.cxvid.split('|'); openCtx({ kind: 'video', list: k === 'o' ? [...(D.media.oly[id] || []), ...(D.media.oly.anthem || [])] : D.media.ev[id] || [], title: b.dataset.title || '' }); return; }
  if (b.dataset.cxpop != null) { const [k, n] = b.dataset.cxpop.split('|'); openCtx({ kind: 'pop', k: k || 'w', n: n || '' }); return; }
  if (b.dataset.fly) { const [lo, la] = b.dataset.fly.split(',').map(Number); flyTo(lo, la, Math.max(S.zoom, 2.2)); return; }
  if (b.dataset.back != null) {
    if (S.themeBack && S.selected?.type !== 'theme') S.selected = S.themeBack;
    else { S.selected = null; S.themeBack = null; }
    renderPanel(); dirty = true; return;
  }
  if (b.dataset.theme) { const [k, id] = b.dataset.theme.split('|'); openTheme(k, id); return; }
  // z přehledu tématu si pamatujeme cestu zpět
  if (S.selected?.type === 'theme') S.themeBack = S.selected;
  if (b.dataset.year) { await setYear(+b.dataset.year); return; }
  if (b.dataset.eco) {
    const [c, yy] = b.dataset.eco.split('|'), L = D.layers[ECO], n = L.names[c];
    S.layers.add(ECO); S.layers.delete(POP); S.seenLayers.add(ECO);
    await setYear(+yy);
    // vybrat území, které leží na místě dané země
    const pb = curBorders.filter((x) => geoContains(x.f, [n[1], n[2]])).sort((a, c2) => a.area - c2.area)[0];
    S.selected = pb ? { type: 'polity', b: pb } : null;
    renderSide(); renderPanel(); openPanel(); flyTo(n[1], n[2], Math.max(S.zoom, 1.4)); dirty = true;
    return;
  }
  if (b.dataset.mis) {
    const [sid, n] = b.dataset.mis.split('|'), L = D.layers[SPACE];
    const m = L.missions.find((x) => x.s === sid && x.n === n), site = L.sites.find((x) => x.id === sid);
    if (m && site) { S.layers.add(SPACE); S.seenLayers.add(SPACE); await setYear(m.y); S.selected = { type: 'space', site }; renderSide(); renderPanel(); openPanel(); flyTo(site.lon, site.lat, Math.max(S.zoom, 1.8)); dirty = true; }
    return;
  }
  if (b.dataset.rt) {
    const [lid, n] = b.dataset.rt.split('|'), L = D.layers[lid], r = L?.routes.find((x) => x.n === n);
    if (r) {
      S.layers.add(lid); S.seenLayers.add(lid);
      await jumpTo(r.y, r.e ?? r.y); r.L = L;
      S.selected = { type: 'route', r }; renderSide(); renderPanel(); const m = r.path[Math.floor(r.path.length / 2)]; flyTo(m[0], m[1], Math.min(S.zoom, 1.6)); dirty = true;
    }
    return;
  }
  if (b.dataset.ev) {
    const e = byId.get(b.dataset.ev);
    if (e) { ensureVisible(e); selectEvent(e, true); }
  }
  if (b.dataset.li) { // bod vrstvy bez změny roku (ze žebříčku)
    const [lid, n] = b.dataset.li.split('|');
    const L = D.layers[lid], it = L?.items.find((x) => x.n === n);
    if (it) { S.selected = { type: 'item', it, L }; renderPanel(); openPanel(); flyTo(it.lon, it.lat, Math.max(S.zoom, 1.6)); dirty = true; }
    return;
  }
  if (b.dataset.item) {
    const [lid, n] = b.dataset.item.split('|');
    const L = D.layers[lid], it = L?.items.find((x) => x.n === n);
    if (it) {
      if (!S.layers.has(lid)) { S.layers.add(lid); S.seenLayers.add(lid); renderSide(); }
      await jumpTo(it.y, it.e ?? it.y);
      S.selected = { type: 'item', it, L }; renderPanel(); openPanel(); flyTo(it.lon, it.lat, Math.max(S.zoom, 1.8)); dirty = true;
    }
  }
  if (b.dataset.wrk) {
    const w = ptByQ(b.dataset.wrk);
    if (!w) return;
    if (!S.layers.has(w.k)) { S.layers.add(w.k); S.seenLayers.add(w.k); renderSide(); }
    const [w0, w1] = win();
    if (!wrkVis(w, w0, w1)) await setYear(w.vy);
    S.selected = { type: 'work', w }; renderPanel(); openPanel(); flyTo(w.lon, w.lat, Math.max(S.zoom, 2.2)); dirty = true;
    return;
  }
  if (b.dataset.ovm) { ovMode = b.dataset.ovm; ovKey = ''; renderPanel(); return; }
  if (b.dataset.spc) {
    const [k, li, y] = b.dataset.spc.split('|'), L = D.layers[k], c = L?.byLeague[+li].find((x) => x[1] === +y);
    if (c) { openSport(k, c); const cl = L.clubs[c[2]]; flyTo(cl[2], cl[3], Math.max(S.zoom, 2.5)); }
    return;
  }
  if (b.dataset.spg) {
    const [k, y] = b.dataset.spg.split('|');
    if (!S.layers.has(k)) { S.layers.add(k); S.seenLayers.add(k); renderSide(); }
    if (+y !== S.year && S.selected?.type === 'theme') await setYear(+y);
    openSport(k, null, 'g'); CX.y = +y; renderCtx();
    return;
  }
  if (b.dataset.ppl) {
    const p = D.layers[PPL]?.byQ.get(b.dataset.ppl);
    if (!p) return;
    if (!S.layers.has(PPL)) { S.layers.add(PPL); S.seenLayers.add(PPL); renderSide(); }
    const [w0, w1] = win();
    if (p.b + 15 > w1 || p.e < w0) await setYear(pplYear(p));
    S.selected = { type: 'person', p }; renderPanel(); openPanel(); flyTo(p.lon, p.lat, Math.max(S.zoom, 2)); dirty = true;
    return;
  }
  if (b.dataset.pplyr) { const sp = S.selected; await setYear(+b.dataset.pplyr); if (sp?.type === 'person' || sp?.type === 'work') { S.selected = sp; renderPanel(); } return; }
  if (b.dataset.olyg || b.dataset.olyrk) {
    const [y, se] = (b.dataset.olyg || b.dataset.olyrk).split('|'), g = D.layers[OLY]?.games.find((x) => x.y === +y && x.s === se);
    if (!g) return;
    S.layers.add(OLY); S.seenLayers.add(OLY);
    await setYear(g.y);
    const c = D.layers[OLY].cities[g.c];
    S.selected = { type: 'oly', cid: g.c }; renderSide(); renderPanel(); openPanel(); flyTo(c.lon, c.lat, Math.max(S.zoom, 1.8)); dirty = true;
    if (b.dataset.olyrk) openRank(se === 'L' ? 'olyS' : 'olyW');
    return;
  }
  if (b.dataset.space) {
    const site = D.layers[SPACE].sites.find((x) => x.id === b.dataset.space);
    if (site) { S.selected = { type: 'space', site }; renderPanel(); flyTo(site.lon, site.lat, Math.max(S.zoom, 1.8)); dirty = true; }
  }
  if (b.dataset.rail) {
    const l = D.layers.railways.lines.find((x) => x.n === b.dataset.rail);
    if (l) {
      if (!S.layers.has('railways')) { S.layers.add('railways'); S.seenLayers.add('railways'); renderSide(); }
      if (l.y > win()[1]) await setYear(l.y);
      S.selected = { type: 'rail', l }; renderPanel(); openPanel(); const m = l.path[Math.floor(l.path.length / 2)]; flyTo(m[0], m[1], Math.max(S.zoom, 1.6)); dirty = true;
    }
  }
  if (b.dataset.pol) {
    const pb = curBorders[+b.dataset.pol];
    if (pb) { S.selected = { type: 'polity', b: pb }; renderPanel(); flyTo(pb.c[0], pb.c[1], Math.max(S.zoom, 1.3)); dirty = true; }
  }
  if (b.dataset.pop) {
    const [k, n, yy] = b.dataset.pop.split('|');
    const L = D.layers[POP], o = (k === 'c' ? L.cities : L.regions).find((x) => x.n === n);
    if (o && yy) await setYear(+yy);
    if (o) { S.selected = { type: 'pop', x: o, city: k === 'c' }; renderPanel(); flyTo(o.lon, o.lat, Math.max(S.zoom, k === 'c' ? 2.5 : 1.4)); dirty = true; }
  }
  if (b.dataset.route) {
    const r = routesNow()[+b.dataset.route];
    if (r) { S.selected = { type: 'route', r }; renderPanel(); const m = r.path[Math.floor(r.path.length / 2)]; flyTo(m[0], m[1], Math.min(S.zoom, 1.6)); }
  }
}

const medals = (g, sv, b) => `<span class="med"><i class="g">${g}</i><i class="s">${sv}</i><i class="b">${b}</i></span>`;
const CZ_NOC = ['CZE', 'TCH', 'BOH'];
/* ---------- žebříčky: samostatné okno s pořadím (města, státy, odvětví) ---------- */
const RANKS = {
  [POP]: [
    { id: 'cities', name: tx('Města', 'Cities'), note: tx('Největší města podle odhadovaného počtu obyvatel.', 'Largest cities by estimated population.') },
    { id: 'states', name: tx('Státy', 'States'), note: tx('Nejlidnatější státy a říše (odhad podle dnešních zemí; území kmenů a národů bez státu nejsou započtena).', 'Most populous states and empires (estimated from today\'s countries; areas of tribes and stateless peoples are not counted).') },
    { id: 'dens', name: tx('Hustota', 'Density'), note: tx('Nejhustěji zalidněné státy (obyvatel na km², odhad).', 'Most densely populated states (people per km², estimate).') },
    { id: 'area', name: tx('Rozloha', 'Area'), note: tx('Největší státy a říše podle rozlohy.', 'Largest states and empires by area.') },
  ],
  languages: [
    { id: 'speakers', name: tx('Mluvčí', 'Speakers'), note: tx('Jazyky podle odhadovaného počtu rodilých mluvčích. Hrubý odhad (podíl mluvčích v zemích × počet obyvatel), před rokem 1800 velmi nejistý.', 'Languages by estimated number of native speakers. A rough estimate (share of speakers in countries × population), very uncertain before 1800.') },
  ],
  religions: [
    { id: 'believers', name: tx('Věřící', 'Believers'), note: tx('Náboženství podle odhadovaného počtu věřících. Hrubý odhad (podíl věřících v zemích × počet obyvatel), dnešní hodnoty podle Pew Research Center; před rokem 1800 velmi nejistý.', 'Religions by estimated number of believers. A rough estimate (share of believers in countries × population), current values from the Pew Research Center; very uncertain before 1800.') },
  ],
  [AUTO]: [
    { id: 'makers', name: tx('Výrobci', 'Makers'), note: tx('Největší automobilky a koncerny podle počtu vyrobených (od 2018 prodaných) vozidel. Před rokem 2001 přibližně.', 'Largest carmakers and groups by vehicles produced (sold from 2018). Approximate before 2001.') },
    { id: 'acountries', name: tx('Země', 'Countries'), note: tx('Státy podle počtu vyrobených motorových vozidel (historickému státu se připíše výroba dnešních zemí, jejichž většinu zabíral).', 'States by motor vehicles produced (a historical state is credited with the production of today\'s countries that made up most of it).') },
  ],
  [OLY]: [
    { id: 'olyS', name: () => `${tx('Letní', 'Summer')} ${olyLast('L')?.y || ''}`, note: () => { const g = olyLast('L'); return g ? (EN ? `Medal table of the ${g.y} Summer Games (${D.layers[OLY].cities[g.c].n}): by gold, then silver and bronze medals.` : `Medailové pořadí letních her ${g.y} (${D.layers[OLY].cities[g.c].n}): podle zlatých, pak stříbrných a bronzových medailí.`) : tx('Zatím se nekonaly žádné letní hry.', 'No Summer Games have been held yet.'); } },
    { id: 'olyW', name: () => `${tx('Zimní', 'Winter')} ${olyLast('Z')?.y || ''}`, note: () => { const g = olyLast('Z'); return g ? (EN ? `Medal table of the ${g.y} Winter Games (${D.layers[OLY].cities[g.c].n}).` : `Medailové pořadí zimních her ${g.y} (${D.layers[OLY].cities[g.c].n}).`) : tx('Zimní hry se konají od roku 1924.', 'The Winter Games have been held since 1924.'); } },
    { id: 'olyAll', name: tx('Celkem', 'All-time'), note: () => (EN ? `Total medals from all Summer and Winter Games up to ${fmtYear(S.year)}. Defunct states (USSR, East Germany, Czechoslovakia…) are counted separately.` : `Součet medailí ze všech letních i zimních her do roku ${fmtYear(S.year)}. Zaniklé státy (SSSR, NDR, Československo…) se počítají zvlášť.`) },
  ],
  [ECO]: [
    { id: 'sectors', name: tx('Odvětví', 'Sectors'), note: tx('Kolik lidí na světě žilo v zemích, kde dané odvětví převažovalo (zjednodušeně).', 'How many people in the world lived in countries where the sector dominated (simplified).') },
  ],
};
const RK = { open: false, tab: null, n: 10, autoOpened: new Set() };
const rankTabs = () => Object.entries(RANKS).filter(([id]) => S.layers.has(id) && D.layers[id]).flatMap(([, t]) => t);
// státy: části téhož státu sečíst, odkaz vede na největší část
const RX_NONSTATE = /peoples|tribes|hunter|gatherer|nomad|cultures?\b|clans|forag|herders|fishers|fichers|farmers|chiefdoms|settlements|groups|pastoralists|(?:ans|ians|ese)$|^(?:Khoisan|Ainu|Saami|Samis|Guanches|Berbers|Magyars|Alans|Boii|Chuds|Kurs|Taino|Arawaks|Thule|Dorset|Innu|Athabaskan|Blemmyes|Sinic|Chinchoros|Peshemegs|Guanahatabeyes|Boethuk)$|^Paleo-|^Proto-/i;
function rankStates() {
  const m = new Map();
  for (const b of curBorders) {
    if (RX_NONSTATE.test(b.name || '')) continue; // oblasti kmenů a kultur nejsou státy
    const p = polityPop(b); if (!p) continue;
    const k = b.cs || b.name, o = m.get(k);
    if (!o) m.set(k, { name: k, b, mil: p.mil, km2: p.km2, big: p.km2 });
    else { o.mil += p.mil; o.km2 += p.km2; if (p.km2 > o.big) { o.big = p.km2; o.b = b; } }
  }
  return [...m.values()].map((o) => ({ ...o, dens: (o.mil * 1e6) / o.km2 }));
}
function rankRows(tab) {
  const pol = (o) => `data-pol="${curBorders.indexOf(o.b)}"`;
  if (tab === 'cities') {
    const pn = popNow(); if (!pn) return [];
    return pn.cities.slice().sort((a, b) => b.v - a.v).map(({ c, v }) => ({ attr: `data-pop="c|${esc(c.n)}"`, name: c.n, val: fmtPop(v), w: v }));
  }
  // odhadované řady (mluvčí jazyků, věřící): lineární interpolace mezi roky tabulky
  if (tab === 'speakers' || tab === 'believers') {
    const lid = tab === 'speakers' ? 'languages' : 'religions';
    const sp = tab === 'speakers' ? D.layers.languages?.speakers : D.layers.religions?.believers; if (!sp) return [];
    const Y = sp.years, y = S.year;
    let i = Y.findIndex((v) => v > y); if (i < 0) i = Y.length; // první rok za zvoleným
    const at = (s) => i === 0 ? s[0] : i === Y.length ? s[Y.length - 1] : s[i - 1] + (s[i] - s[i - 1]) * (y - Y[i - 1]) / (Y[i] - Y[i - 1]);
    return (sp.langs || sp.rels).map((l) => ({ l, v: at(l.s) })).filter((x) => x.v >= 0.01).sort((a, b) => b.v - a.v)
      .map(({ l, v }) => ({ attr: l.it ? `data-li="${lid}|${esc(l.it)}"` : 'data-none', name: l.n, val: fmtPop(v), w: v }));
  }
  if (tab === 'olyS' || tab === 'olyW' || tab === 'olyAll') {
    const L = D.layers[OLY]; let rows;
    if (tab === 'olyAll') {
      const m = new Map();
      for (const g of L.games) if (g.m && g.y <= S.year) for (const [k, a, b, c] of g.m) { const o = m.get(k) || [k, 0, 0, 0]; o[1] += a; o[2] += b; o[3] += c; m.set(k, o); }
      rows = [...m.values()].sort((a, b) => b[1] - a[1] || b[2] - a[2] || b[3] - a[3]);
    } else rows = olyLast(tab === 'olyS' ? 'L' : 'Z')?.m || [];
    return rows.map(([k, a, b, c]) => { const n = L.nocs[k]; return { attr: n[1] != null ? `data-fly="${n[1]},${n[2]}"` : 'data-none', name: n[0], vh: medals(a, b, c), sub: `${tx('celkem', 'total')} ${a + b + c}`, w: a + b + c, cls: CZ_NOC.includes(k) ? 'cz' : '' }; });
  }
  if (tab === 'makers') {
    const L = D.layers[AUTO], N = D.layers[ECO]?.names || {};
    return L.makers.map((m) => ({ m, v: seriesAt(m.s, S.year, m.e) })).filter((x) => x.v >= 50).sort((a, b) => b.v - a.v)
      .map(({ m, v }) => ({ attr: `data-fly="${m.lon},${m.lat}"`, name: m.n, sub: N[m.c]?.[0] || '', val: fmtUnits(v), w: v }));
  }
  if (!PD) { needPD(); return null; }
  if (tab === 'acountries') {
    const m = new Map();
    for (const b of curBorders) {
      const v = polityAuto(b); if (v < 50) continue;
      const k = b.cs || b.name, o = m.get(k);
      if (!o) m.set(k, { name: k, b, v, big: v }); else { o.v += v; if (v > o.big) { o.big = v; o.b = b; } }
    }
    return [...m.values()].sort((a, b) => b.v - a.v).map((o) => ({ attr: `data-pol="${curBorders.indexOf(o.b)}"`, name: o.name, val: fmtUnits(o.v), w: o.v }));
  }
  if (tab === 'states') return rankStates().sort((a, b) => b.mil - a.mil).map((o) => ({ attr: pol(o), name: o.name, val: fmtPop(o.mil), sub: `${fmtDens(o.dens)} ${tx('ob./km²', '/km²')}`, w: o.mil }));
  if (tab === 'dens') return rankStates().filter((o) => o.km2 >= 2000).sort((a, b) => b.dens - a.dens).map((o) => ({ attr: pol(o), name: o.name, val: `${fmtDens(o.dens)} /km²`, sub: fmtPop(o.mil), w: o.dens }));
  if (tab === 'area') return rankStates().sort((a, b) => b.km2 - a.km2).map((o) => ({ attr: pol(o), name: o.name, val: `${fmtArea(o.km2)}`, sub: fmtPop(o.mil), w: o.km2 }));
  if (tab === 'sectors') {
    const L = D.layers[ECO], by = {}; let tot = 0;
    for (const b of curBorders) { const e = polityEco(b), p = polityPop(b); if (e && p) { by[e.s] = (by[e.s] || 0) + p.mil; tot += p.mil; } }
    return Object.entries(by).sort((a, b) => b[1] - a[1]).map(([k, v]) => ({ attr: `data-theme="layer|${ECO}"`, name: L.sectors[k].name, val: `${Math.round((v / tot) * 100)} %`, sub: fmtPop(v), w: v, color: L.sectors[k].color }));
  }
  return [];
}
function fmtArea(km2) {
  if (km2 >= 1e6) return `${(km2 / 1e6).toLocaleString(LOC, { maximumFractionDigits: 1 })} ${tx('mil. km²', 'M km²')}`;
  return `${Math.round(km2 / 1000).toLocaleString(LOC)}${tx(' tis. km²', 'k km²')}`;
}
function renderRank() {
  const el = $('#rank'), tabs = rankTabs();
  document.body.classList.toggle('rk-open', RK.open && tabs.length > 0);
  if (!RK.open || !tabs.length) { el.hidden = true; return; }
  if (!tabs.some((t) => t.id === RK.tab)) { RK.tab = tabs[0].id; RK.n = 10; }
  const t = tabs.find((x) => x.id === RK.tab), rows = rankRows(t.id);
  let h = `<div class="rkhead"><h2>${tx('Žebříček', 'Ranking')} <span>${tx('v roce', 'in')} ${esc(fmtYear(S.year))}</span></h2><button class="rkx" data-rkclose aria-label="${tx('Zavřít žebříček', 'Close ranking')}">×</button></div>`;
  const val = (v) => (typeof v === 'function' ? v() : v);
  if (tabs.length > 1) h += `<div class="rktabs" role="tablist">${tabs.map((x) => `<button role="tab" aria-selected="${x.id === t.id}" data-rktab="${x.id}">${esc(val(x.name))}</button>`).join('')}</div>`;
  h += `<p class="rknote">${esc(val(t.note))}</p>`;
  if (rows === null) h += `<p class="rknote">${tx('Načítám odhady…', 'Loading estimates…')}</p>`;
  else if (!rows.length) h += `<p class="rknote">${tx('Pro tento rok nejsou k dispozici žádné údaje.', 'No data available for this year.')}</p>`;
  else {
    const max = Math.max(...rows.map((r) => r.w)) || 1;
    h += `<ol class="rklist">${rows.slice(0, RK.n).map((r, i) => `<li${r.cls ? ` class="${r.cls}"` : ''}><button ${r.attr}><span class="rkn">${i + 1}.</span><span class="rknm">${esc(r.name)}${r.sub ? `<small>${esc(r.sub)}</small>` : ''}</span><span class="rkv">${r.vh || esc(r.val)}</span><i style="width:${Math.max(2, (r.w / max) * 100)}%${r.color ? `;background:${r.color}` : ''}"></i></button></li>`).join('')}</ol>`;
    const rest = rows.length - RK.n;
    if (rest > 0) h += `<button class="rkmore" data-rkmore>${EN ? `Load more (${Math.min(10, rest)} of ${rest})` : `Načíst další (${Math.min(10, rest)} z ${rest})`}</button>`;
    else if (rows.length > 10) h += `<p class="rknote">${EN ? `Showing all ${rows.length}.` : `Zobrazeno všech ${rows.length}.`}</p>`;
  }
  $('#rankBody').innerHTML = h;
  el.hidden = false;
}
/* ---------- kontextové okno: dobové video nebo graf počtu obyvatel ---------- */
const CX = { open: false };
function openCtx(o) {
  Object.assign(CX, { log: false, i: 0 }, o, { open: true });
  if (innerWidth <= 860) { RK.open = false; renderRank(); $('#sideWrap').classList.remove('open'); }
  renderCtx();
}
// soubor z Wikimedia Commons: [název, md5 prefix "ab"]
const commonsUrl = (f, ab, tc) => {
  const e = encodeURIComponent(f.replace(/ /g, '_'));
  return ab ? `https://upload.wikimedia.org/wikipedia/commons/${tc ? 'transcoded/' : ''}${ab[0]}/${ab}/${e}${tc ? `/${e}.${tc}` : ''}` : `https://commons.wikimedia.org/wiki/Special:FilePath/${e}`;
};
const vidTitle = (f) => f.replace(/\.[a-z0-9]+$/i, '').replace(/_/g, ' ');
function renderCtx() {
  const el = $('#ctxw');
  el.hidden = !CX.open;
  document.body.classList.toggle('cx-open', CX.open);
  if (!CX.open) { el.innerHTML = ''; return; }
  let h = '';
  if (CX.kind === 'video') {
    const [f, ab] = CX.list[CX.i] || [];
    const page = `https://commons.wikimedia.org/wiki/File:${encodeURIComponent((f || '').replace(/ /g, '_'))}`;
    const isAud = (x) => x?.[2] === 'a';
    h += `<div class="rkhead"><h2>${esc(CX.title)}<span>${isAud(CX.list[CX.i]) ? tx('Nahrávka', 'Recording') : tx('Video', 'Video')} · Wikimedia Commons</span></h2><button class="rkx" data-cxclose aria-label="${tx('Zavřít', 'Close')}">×</button></div>`;
    if (CX.list.length > 1) h += `<div class="rktabs">${CX.list.map((x, i) => `<button aria-selected="${i === CX.i}" data-cxi="${i}">${isAud(x) ? (/anthem/i.test(x[0]) ? tx('Hymna', 'Hymn') : tx('Zvuk', 'Audio')) : `${tx('Video', 'Video')} ${i + 1}`}</button>`).join('')}</div>`;
    if (f && isAud(CX.list[CX.i])) {
      h += `<audio controls preload="metadata">${ab ? `<source src="${commonsUrl(f, ab, 'mp3')}" type="audio/mpeg">` : ''}<source src="${commonsUrl(f, ab)}"></audio>`;
      if (/anthem/i.test(f)) h += `<p class="rknote">${tx('Olympijská hymna (Spyros Samaras a Kostis Palamas, 1896) zní při zahájení a zakončení každých her.', 'The Olympic Hymn (Spyros Samaras and Kostis Palamas, 1896) is played at the opening and closing of every Games.')}</p>`;
    } else if (f) {
      const srcs = (ab && !/\.mp4$/i.test(f) ? [`<source src="${commonsUrl(f, ab, '480p.vp9.webm')}" type="video/webm">`, `<source src="${commonsUrl(f, ab, '360p.webm')}" type="video/webm">`] : []).concat(`<source src="${commonsUrl(f, ab)}">`);
      h += `<video controls preload="metadata" playsinline>${srcs.join('')}</video>`;
      h += `<p class="rknote">${esc(vidTitle(f))}. ${tx('Volně šiřitelné video, autor a licence na', 'Freely licensed video; author and licence on')} <a href="${page}" target="_blank" rel="noopener">${tx('stránce souboru', 'the file page')}</a>.</p>`;
    }
    if (f) h += `<p class="cxfail" hidden>${tx('Záznam se tady nepodařilo přehrát (některé prohlížeče a vložené stránky přehrávání z cizích webů blokují).', 'The recording could not be played here (some browsers and embedded pages block playback from other sites).')} <a href="${page}" target="_blank" rel="noopener">${tx('Přehrát na Wikimedia Commons ›', 'Play on Wikimedia Commons ›')}</a></p>`;
  } else if (CX.kind === 'sport') {
    h += spCtxHtml();
  } else {
    const L = D.layers[POP];
    const o = CX.k === 'w' ? null : (CX.k === 'c' ? L.cities : L.regions).find((x) => x.n === CX.n);
    const ser = o ? o.p.map(([y, v]) => [y, CX.k === 'c' ? v / 1000 : v]) : L.world;
    const name = o ? o.n : tx('Svět', 'World');
    h += `<div class="rkhead"><h2>${esc(name)}<span>${tx('Počet obyvatel v čase', 'Population over time')}${CX.k === 'c' ? tx(' (celá aglomerace)', ' (whole metro area)') : ''}</span></h2><button class="rkx" data-cxclose aria-label="${tx('Zavřít', 'Close')}">×</button></div>`;
    h += `<div class="rktabs"><button aria-selected="${!CX.log}" data-cxlog="0">${tx('Lineárně', 'Linear')}</button><button aria-selected="${CX.log}" data-cxlog="1">${tx('Logaritmicky', 'Logarithmic')}</button></div>`;
    const v = popAt(ser, S.year, false);
    h += `<p class="cxnow"><i></i>${esc(fmtYear(S.year))}: ${v != null && v > 0 ? `${tx('asi', 'about')} <b>${esc(fmtPop(v))}</b> ${o ? tx('obyvatel', 'inhabitants') : tx('lidí', 'people')}` : tx('bez údajů', 'no data')}</p>`;
    h += popChart(ser, CX.log, o ? (CX.k === 'c' ? CITY_COL : POP_COL) : POP_COL, !o);
    h += `<p class="rknote">${tx('Časová osa je jako u posuvníku – novější dějiny mají víc místa. Klepnutím do grafu se přesunete do daného roku.', 'The time axis matches the slider – recent history gets more room. Click the chart to jump to that year.')}</p>`;
  }
  el.innerHTML = h;
  const vid = el.querySelector('video, audio');
  if (vid) {
    const fail = () => { vid.hidden = true; el.querySelector('.cxfail').hidden = false; };
    const last = vid.querySelector('source:last-of-type');
    last.addEventListener('error', fail);
    vid.addEventListener('error', fail);
  }
}
function popChart(ser, log, col, world) {
  const W = 480, H = 230, l = 58, r = 12, t = 14, b = 26;
  const ys = ser.filter(([, v]) => v > 0);
  const y0 = Math.max(MIN_Y, ys[0][0]), y1 = MAX_Y;
  const p0 = yearToPos(y0), p1 = yearToPos(y1);
  const X = (y) => l + ((yearToPos(y) - p0) / (p1 - p0)) * (W - l - r);
  const mx = Math.max(...ys.map(([, v]) => v)), mn = Math.max(Math.min(...ys.map(([, v]) => v)), mx / 1e4);
  const Y = log ? (v) => t + (1 - (Math.log10(Math.max(v, mn)) - Math.log10(mn)) / (Math.log10(mx) - Math.log10(mn))) * (H - t - b) : (v) => t + (1 - v / mx) * (H - t - b);
  const pts = [];
  for (let i = 0; i <= 240; i++) { const y = posToYear(p0 + ((p1 - p0) * i) / 240), v = popAt(ser, y, false); if (v != null && v > 0) pts.push(`${X(y).toFixed(1)},${Y(v).toFixed(1)}`); }
  let s = `<svg class="cxchart" viewBox="0 0 ${W} ${H}" role="img" aria-label="${tx('Graf počtu obyvatel', 'Population chart')}" data-p0="${p0}" data-p1="${p1}" data-l="${l}" data-r="${r}" data-w="${W}">`;
  // osy a mřížka
  const st = (() => { const raw = mx / 4, k = 10 ** Math.floor(Math.log10(raw)); return [1, 2, 2.5, 5, 10].map((m) => m * k).find((m) => m >= raw); })();
  const gy = log ? [1e-3, 1e-2, 0.1, 1, 10, 100, 1000, 1e4].filter((v) => v >= mn * 0.99 && v <= mx * 1.01) : [...Array(Math.floor(mx / st) + 1)].map((_, i) => i * st);
  for (const v of gy) s += `<line x1="${l}" x2="${W - r}" y1="${Y(v)}" y2="${Y(v)}" class="grid"/><text x="${l - 5}" y="${Y(v) + 4}" text-anchor="end">${esc(v > 0 ? fmtPop(v) : '0')}</text>`;
  for (const y of [-3000, -1000, 1, 1000, 1500, 1800, 1900, 2000].filter((y) => y >= y0)) s += `<line x1="${X(y)}" x2="${X(y)}" y1="${t}" y2="${H - b}" class="grid"/><text x="${X(y)}" y="${H - b + 15}" text-anchor="middle">${y === 1 ? '0' : y < 0 ? -y + tx(' př.', ' BC') : y}</text>`;
  if (pts.length) s += `<polygon points="${pts[0].split(',')[0]},${H - b} ${pts.join(' ')} ${pts[pts.length - 1].split(',')[0]},${H - b}" fill="${col}" opacity=".13"/>`;
  s += `<polyline points="${pts.join(' ')}" fill="none" stroke="${col}" stroke-width="2.2" stroke-linejoin="round"/>`;
  // milníky: každá další miliarda lidí
  if (world) for (let bn = 1; bn * 1000 <= mx; bn++) {
    let yy = null; for (let y = 1500; y <= MAX_Y; y++) if (popAt(ser, y) >= bn * 1000) { yy = y; break; }
    if (yy != null) s += `<circle cx="${X(yy)}" cy="${Y(bn * 1000)}" r="2.6" fill="${col}"/>${!log && bn <= 8 && (bn < 3 || bn % 2 === 0 || bn === 8) ? `<text x="${X(yy) - 5}" y="${Y(bn * 1000) + 3}" text-anchor="end" class="ms">${bn} ${tx('mld.', 'bn')} ${yy}</text>` : ''}`;
  }
  // kde právě jsme
  const v = popAt(ser, S.year, false);
  if (S.year >= y0) {
    const x = X(S.year);
    s += `<line x1="${x}" x2="${x}" y1="${t}" y2="${H - b}" class="now"/>`;
    if (v != null && v > 0) s += `<circle cx="${x}" cy="${Y(v)}" r="5.5" fill="var(--accent)" stroke="#fff" stroke-width="2"/>`;
  }
  return s + '</svg>';
}
$('#ctxw').addEventListener('click', (ev) => {
  const b = ev.target.closest('button');
  if (b?.dataset.cxclose != null) { CX.open = false; renderCtx(); return; }
  if (b?.dataset.cxi) { CX.i = +b.dataset.cxi; renderCtx(); return; }
  if (b?.dataset.cxlog) { CX.log = b.dataset.cxlog === '1'; renderCtx(); return; }
  if (b?.dataset.cxtab) { CX.tab = b.dataset.cxtab; if (CX.tab === 't') spTabs(CX.sk); renderCtx(); return; }
  if (b?.dataset.cxgy) { CX.y = +b.dataset.cxgy; renderCtx(); return; }
  if (b?.dataset.cxfly) { const [lo, la] = b.dataset.cxfly.split(',').map(Number); flyTo(lo, la, Math.max(S.zoom, 3)); return; }
  if (b?.dataset.cxsp) {
    const [li, y] = b.dataset.cxsp.split('|').map(Number), L = D.layers[CX.sk], c = L.byLeague[li].find((x) => x[1] === y);
    if (c) { setYear(y).then(() => { openSport(CX.sk, c, 'h'); const cl = L.clubs[c[2]]; flyTo(cl[2], cl[3], Math.max(S.zoom, 2.5)); }); }
    return;
  }
  const svg = ev.target.closest('svg.cxchart');
  if (svg) {
    const rc = svg.getBoundingClientRect(), d = svg.dataset;
    const px = ((ev.clientX - rc.left) / rc.width) * +d.w;
    const f = (px - +d.l) / (+d.w - +d.l - +d.r);
    if (f >= 0 && f <= 1) setYear(niceYear(posToYear(+d.p0 + f * (+d.p1 - +d.p0))));
  }
});
function openRank(tab) {
  RK.open = true; if (tab) { RK.tab = tab; RK.n = 10; }
  if (innerWidth <= 860) { $('#sideWrap').classList.remove('open'); $('#btnLayers').setAttribute('aria-expanded', 'false'); }
  renderRank();
}
$('#rank').addEventListener('click', (ev) => {
  const b = ev.target.closest('button'); if (!b) return;
  if (b.dataset.rkclose != null) { RK.open = false; renderRank(); return; }
  if (b.dataset.rktab) { RK.tab = b.dataset.rktab; RK.n = 10; renderRank(); return; }
  if (b.dataset.rkmore != null) { RK.n += 10; renderRank(); return; }
  if (b.dataset.none != null) return; // jazyk bez bodu na mapě
  if (b.dataset.fly) { const [lo, la] = b.dataset.fly.split(',').map(Number); flyTo(lo, la, Math.max(S.zoom, 2.2)); return; }
  if (innerWidth <= 860) { RK.open = false; renderRank(); } // na mobilu uvolnit místo pro podrobnosti
  panelAction(b); openPanel();
});
function ensureVisible(e) {
  // když uživatel klikne na událost mimo aktuální období, posuneme čas
  const [w0, w1] = win();
  if (e.y1 < w0 || e.y0 > w1) setYear(Math.round((e.y0 + e.y1) / 2));
  if (!S.cats.has(e.cat)) { S.cats.add(e.cat); renderSide(); }
}
function openPanel() {
  $('#panel').classList.remove('min'); dirty = true;
  if (S.panelHid) { S.panelHid = false; setHidden($('#panel'), $('#panelTab'), false); }
}
let gripDragged = 0;
$('#panelToggle').addEventListener('click', () => {
  if (performance.now() - gripDragged < 400) return; // po stažení prstem už neklikat
  $('#panel').classList.toggle('min'); dirty = true;
});
/* mobil: panel podrobností jde stáhnout dolů / vytáhnout nahoru prstem (za úchyt, nebo za obsah, když je odscrollovaný nahoru) */
(() => {
  const panel = $('#panel'), body = $('#panelBody'), grip = $('#panelToggle');
  let sw = null;
  const start = (y, fromBody) => {
    if (innerWidth > 860) return;
    const open = !panel.classList.contains('min');
    if (fromBody && (!open || body.scrollTop > 0)) return;
    body.style.transition = 'none';
    if (!open) { panel.classList.remove('min'); body.style.maxHeight = '0px'; body.style.overflow = 'hidden'; }
    const full = body.scrollHeight, h = Math.min(full, open ? body.offsetHeight : innerHeight * 0.46 - grip.offsetHeight);
    sw = { y, open, h, cur: open ? h : 0, last: y, t: performance.now(), v: 0, act: !fromBody, moved: 0 };
  };
  const move = (y, ev) => {
    if (!sw) return;
    const dy = y - sw.y;
    if (!sw.act) { if (dy > 8) { sw.act = true; sw.y = y; } else if (dy < -4) { cancel(); return; } else return; }
    ev?.cancelable && ev.preventDefault();
    const now = performance.now();
    sw.v = (y - sw.last) / Math.max(1, now - sw.t); sw.last = y; sw.t = now;
    sw.moved = Math.max(sw.moved, Math.abs(dy));
    sw.cur = Math.max(0, Math.min(sw.h, (sw.open ? sw.h : 0) - (y - sw.y)));
    body.style.maxHeight = sw.cur + 'px'; body.style.overflow = 'hidden';
  };
  const cancel = () => { if (!sw) return; const o = sw.open; sw = null; body.style.cssText = ''; panel.classList.toggle('min', !o); };
  const end = () => {
    if (!sw) return;
    const s = sw; sw = null;
    if (s.moved < 6) { body.style.cssText = ''; panel.classList.toggle('min', !s.open); return; }
    gripDragged = performance.now();
    // rozhodne směr tahu (rychlé švihnutí) nebo to, jestli je panel víc než z poloviny venku
    const open = Math.abs(s.v) > 0.3 ? s.v < 0 : s.cur > s.h / 2;
    body.style.transition = 'max-height .2s ease-out';
    body.style.maxHeight = (open ? s.h : 0) + 'px';
    setTimeout(() => { body.style.cssText = ''; panel.classList.toggle('min', !open); dirty = true; }, 210);
  };
  grip.addEventListener('touchstart', (e) => start(e.touches[0].clientY, false), { passive: true });
  body.addEventListener('touchstart', (e) => start(e.touches[0].clientY, true), { passive: true });
  for (const el of [grip, body]) {
    el.addEventListener('touchmove', (e) => move(e.touches[0].clientY, e), { passive: false });
    el.addEventListener('touchend', end); el.addEventListener('touchcancel', end);
  }
})();

/* ---------- levý panel: vrstvy a kategorie ---------- */
const LAYER_UI = [
  { id: 'borders', name: tx('Říše a státy', 'Empires and states'), color: '#b08d57', from: MIN_Y },
  { id: 'events', name: tx('Události (bubliny)', 'Events (bubbles)'), color: '#ff5a3c', from: MIN_Y },
  { id: 'trade', name: tx('Obchod', 'Trade'), color: '#d4442a' },
  { id: 'voyages', name: tx('Objevitelské plavby', 'Voyages of discovery'), color: '#1f6fb2' },
  { id: 'roads', name: tx('Hlavní cesty', 'Main roads'), color: '#b03a2e' },
  { id: 'languages', name: tx('Jazyky', 'Languages'), color: '#16a085' },
  { id: 'automotive', name: tx('Automobilový průmysl', 'Car industry'), color: '#2f6aa3' },
  { id: 'religions', name: tx('Náboženství', 'Religions'), color: '#8e44ad' },
  { id: 'writing', name: tx('Písmo', 'Writing'), color: '#6b4f2a' },
  { id: 'printing', name: tx('Knihtisk', 'Printing'), color: '#34495e' },
  { id: 'currency', name: tx('Měna', 'Currency'), color: '#d4a017' },
  { id: 'population', name: tx('Počet obyvatel', 'Population'), color: '#c0392b' },
  { id: 'crops', name: tx('Výměna plodin', 'Crop exchange'), color: '#3f9a3a' },
  { id: 'epidemics', name: tx('Epidemie', 'Epidemics'), color: '#2b2b2b' },
  { id: 'railways', name: tx('Železnice', 'Railways'), color: '#0f8b8d' },
  { id: 'electricity', name: tx('Elektřina', 'Electricity'), color: '#f2b705' },
  { id: 'space', name: tx('Kosmonautika', 'Spaceflight'), color: '#5b2c83' },
  { id: 'economy', name: tx('Ekonomika (hlavní odvětví)', 'Economy (main sector)'), color: '#e07b28' },
  { id: 'olympics', name: tx('Olympijské hry', 'Olympic Games'), color: OLY_COL },
  { id: PPL, name: tx('Osobnosti', 'People'), color: PPL_COL },
  { id: WRK, name: tx('Stavby a díla', 'Buildings and works'), color: WRK_COL },
  { id: BEER, name: tx('Pivo', 'Beer'), color: BEER_COL },
  { id: WINE, name: tx('Víno', 'Wine'), color: WINE_COL },
  { id: COFFEE, name: tx('Káva', 'Coffee'), color: COFFEE_COL },
  { id: TOWNS, name: tx('Obce a města', 'Towns and villages'), color: TOWNS_COL },
  { id: CAST, name: tx('Hrady a zámky', 'Castles and châteaux'), color: CAST_COL },
  { id: HOUSES, name: tx('Vládnoucí rody', 'Ruling houses'), color: HOUSES_COL },
  { id: NOBLES, name: tx('Šlechtické rody', 'Noble families'), color: NOBLES_COL },
  { id: 'football', name: tx('Fotbal', 'Football'), color: SPORTS.football.col },
  { id: 'hockey', name: tx('Hokej', 'Ice hockey'), color: SPORTS.hockey.col },
];
const GROUPS = [
  { id: 'map', name: tx('Mapa', 'Map'), layers: ['borders', 'events'] },
  { id: 'cats', name: tx('Události', 'Events'), cats: true },
  { id: 'ppl', name: tx('Osobnosti, stavby a díla', 'People, buildings and works'), layers: [PPL, WRK] },
  { id: 'places', name: tx('Města, hrady, rody a cesty', 'Towns, castles, houses and roads'), layers: [TOWNS, CAST, HOUSES, NOBLES, 'roads'] },
  { id: 'culture', name: tx('Jazyky, víra, písmo a vzdělanost', 'Languages, faith, writing and learning'), layers: ['languages', 'religions', 'writing', 'printing'] },
  { id: 'money', name: tx('Obchod, peníze a ekonomika', 'Trade, money and economy'), layers: ['economy', 'automotive', 'trade', 'currency'] },
  { id: 'tech', name: tx('Objevy a technika', 'Discovery and technology'), layers: ['voyages', 'railways', 'electricity', 'space'] },
  { id: 'life', name: tx('Lidé a příroda', 'People and nature'), layers: ['population', 'crops', 'epidemics'] },
  { id: 'sport', name: 'Sport', layers: ['olympics', 'football', 'hockey'] },
  { id: 'gastro', name: tx('Gastronomie', 'Food and drink'), layers: [BEER, WINE, COFFEE] },
];
function layerRow(l) {
  const L = D.layers[l.id];
  const from = l.from ?? L?.from ?? MIN_Y;
  const [, w1] = win();
  const later = w1 < from; // vrstva zatím nemá co ukázat – v nabídce zůstává, jen ztlumená
  const isNew = from > MIN_Y && !later && !S.seenLayers.has(l.id);
  // na počítači se po najetí myší ukáže, od kdy se vrstva zobrazuje
  const fromTxt = from > MIN_Y ? `<span class="from">${tx('od', 'from')} ${esc(fmtYear(from))}</span>` : '';
  const thm = l.id !== 'borders' && l.id !== 'events' ? `<button class="thm" data-theme="layer|${l.id}" title="${esc(l.name)} ${tx('napříč dějinami', 'through history')}" aria-label="${esc(l.name)} ${tx('napříč dějinami', 'through history')}">⇄</button>` : '';
  return `<div class="optrow"><label class="opt${later ? ' later' : ''}"><input type="checkbox" data-layer="${l.id}" ${S.layers.has(l.id) ? 'checked' : ''}><span class="dot" style="background:${l.color}"></span>${esc(l.name)}${isNew ? `<span class="new">${tx('nové', 'new')}</span>` : ''}${fromTxt}</label>${thm}</div>`;
}
/* ---------- legenda: jen to, co je zaškrtnuté ve filtrech a zároveň právě vidět na mapě ---------- */
function legendItems() {
  const out = [];
  const sw = (color, name, ring) => `<span><i style="background:${color}${ring ? ';box-shadow:0 0 0 2px #fff,0 0 0 4px #f2b705' : ''}"></i>${esc(name)}</span>`;
  if (S.layers.has('events') && curEvents.length) {
    const cats = new Set(curEvents.map((c) => c.e.cat));
    let h = Object.entries(CATS).filter(([k]) => cats.has(k)).map(([, c]) => sw(c.color, c.name)).join('');
    if (curEvents.some((c) => c.e.big)) h += sw(CATS.tech.color, tx('Průlomový vynález (zlatý kroužek)', 'Breakthrough invention (gold ring)'), true);
    out.push({ name: tx('Události', 'Events'), html: h });
  }
  for (const l of LAYER_UI) {
    if (l.id === 'events' || l.id === 'borders' || !S.layers.has(l.id)) continue;
    const L = D.layers[l.id];
    if (!L) continue;
    let h = '';
    if (l.id === ECO) {
      const used = new Set();
      if (PD) for (const b of curBorders) { const e = polityEco(b); if (e) used.add(e.s); }
      if (!used.size) continue;
      h = Object.entries(L.sectors).filter(([k]) => used.has(k)).map(([, g]) => `<span><i style="background:${g.color};border-radius:2px"></i>${esc(g.name)}</span>`).join('');
    } else if (l.id === AUTO) {
      h = `<div class="densbar" role="img" aria-label="${tx('Barevná stupnice výroby vozidel od tisíce do 20 milionů ročně', 'Colour scale of vehicle production from a thousand to 20 million a year')}"><i style="background:linear-gradient(90deg,${AUTO_STOPS.map(([, c]) => c).join(',')})"></i>${EN ? '<span>1k</span><span>100k</span><span>1M</span><span>20M</span>' : '<span>1 tis.</span><span>100 tis.</span><span>1 mil.</span><span>20 mil.</span>'}</div><span class="dlab">${tx('vyrobených vozidel za rok (osobní i nákladní)', 'vehicles made per year (cars and commercial)')}</span>`;
      if (!PD) h += `<span class="dlab">${tx('Načítám…', 'Loading…')}</span>`;
    } else if (l.id === POP) {
      h = `<div class="densbar" role="img" aria-label="${tx('Barevná stupnice hustoty zalidnění od 1 do 800 obyvatel na km²', 'Colour scale of population density from 1 to 800 people per km²')}"><i style="background:linear-gradient(90deg,${DENS.map(([, c]) => c).join(',')})"></i><span>1</span><span>8</span><span>50</span><span>300+</span></div>`;
      h += `<span class="dlab">${tx('obyvatel na km² (odhad)', 'people per km² (estimate)')}</span>${sw(CITY_COL, tx('Velká města (velikost = počet obyvatel)', 'Large cities (size = population)'))}`;
      if (!PD) h += `<span class="dlab">${tx('Načítám odhady pro státy…', 'Loading estimates for states…')}</span>`;
    } else if (ROUTES.includes(l.id)) {
      if (!routesNow().some((r) => r.L === L)) continue;
    } else if (PTL.includes(l.id)) {
      const O = PT_OFF[l.id], shp = (g) => { const s = g.shape || (g.build ? 'sq' : 'dia'); return s === 'dot' ? '50%' : s === 'sq' ? '1px' : '1px;transform:rotate(45deg) scale(.85)'; };
      const here = L.legendNow ? new Map() : null; // jen skupiny, které jsou teď na mapě
      if (here) for (const w of wrkNow(l.id)) here.set(w.g, (here.get(w.g) || 0) + 1);
      const gl = Object.entries(L.groups).filter(([k]) => !here || here.has(k) || O.has(k)).sort((a, b) => (here ? (here.get(b[0]) || 0) - (here.get(a[0]) || 0) : 0)), more = here ? Math.max(0, gl.length - 16) : 0;
      h = gl.slice(0, here ? 16 : undefined).map(([k, g]) => `<button type="button" class="lgt${O.has(k) ? ' off' : ''}" data-wrkg="${l.id}|${k}" aria-pressed="${!O.has(k)}"><i style="background:${g.color};border-radius:${shp(g)}"></i>${esc(g.name)}</button>`).join('')
        + (more ? `<span class="dlab">${EN ? `+ ${more} more` : `+ dalších ${more}`}</span>` : '') + `<span class="dlab">${L.legend ? esc(L.legend) : l.id !== WRK ? (EN ? `Circle = milestone (at the time it happened), diamond = ${L.groups.sty.name.toLowerCase()}, square = ${L.groups.brw.name.toLowerCase()} (both from when they began). Tap a type to hide it.` : `Kroužek = milník (v době, kdy se stal), kosočtverec = ${L.groups.sty.name.toLowerCase()}, čtvereček = ${L.groups.brw.name.toLowerCase()} (oba od vzniku). Klepnutím druh skryjete.`) : tx('Čtvereček = stavba (stojí od vzniku), kosočtverec = dílo (v době vzniku). Klepnutím druh skryjete.', 'Square = building (stands from when it was built), diamond = work (at the time it was made). Tap a type to hide it.')}</span>`;
    } else if (SPORTS[l.id]) {
      if (!spNow(l.id).length && !spGlobal(l.id, S.year).length) continue;
      h = `<span><i style="background:linear-gradient(90deg,#c00 50%,#fff 50%);box-shadow:0 0 0 2px ${l.color}"></i>${tx('Mistr nejvyšší ligy (v barvách klubu)', 'Top-league champion (in club colours)')}</span><span class="dlab">${tx('Klepnutím tabulka, střelec a mezinárodní soutěže.', 'Tap for the table, top scorer and international competitions.')}</span>`;
    } else if (l.id === PPL) {
      h = Object.entries(L.groups).map(([k, g]) => `<button type="button" class="lgt${PPL_OFF.has(k) ? ' off' : ''}" data-pplg="${k}" aria-pressed="${!PPL_OFF.has(k)}"><i style="background:${g.color}"></i>${esc(g.name)}</button>`).join('')
        + `<span class="dlab">${tx('Velikost puntíku = známost (v kolika jazycích má článek). Klepnutím obor skryjete.', 'Dot size = fame (number of Wikipedia languages). Tap a field to hide it.')}</span>`;
    } else if (l.id === OLY) {
      const on = olyNow(); if (!on.length) continue;
      h = sw(OLY_COL, tx('Pořadatelské město; s popiskem poslední letní a zimní hry ke zvolenému roku', 'Host city; labelled with the latest Summer and Winter Games for the selected year'));
      if (on.some((o) => o.cur.length && o.cur.every((g) => g.x))) h += sw('#8a8f96', tx('Hry zrušené kvůli válce', 'Games cancelled because of war'));
    } else if (l.id === SPACE) {
      if (!spaceNow().length) continue;
      h = sw(SPACE_COL, tx('Kosmodrom; vedle něj mise z daného období', 'Spaceport; next to it the missions of the period'));
    } else {
      const used = new Set(layerItems(L).map((i) => i.g));
      if (l.id === 'railways') for (const x of railsNow()) used.add(x.g);
      if (!used.size) continue;
      if (L.groups) h = Object.entries(L.groups).filter(([k]) => used.has(k)).map(([, g]) => sw(g.color, g.name)).join('');
    }
    if (RANKS[l.id]) h += `<button class="rk-link" data-rkopen="${RANKS[l.id][0].id}">${tx('Žebříček ›', 'Ranking ›')}</button>`;
    out.push({ name: l.name, color: l.color, desc: L.desc, html: h });
  }
  return out;
}
function renderLegend() {
  const el = $('#legend'), items = legendItems();
  el.hidden = !items.length;
  if (!items.length) return;
  $('#legendBody').innerHTML = items.map((g) =>
    `<div class="lgrp"><div class="lhd"${g.desc ? ` title="${esc(g.desc)}"` : ''}>${g.color ? `<span class="dot" style="background:${g.color}"></span>` : ''}${esc(g.name)}</div>${g.html ? `<div class="legend">${g.html}</div>` : ''}</div>`).join('');
  el.classList.toggle('min', S.legendHid);
  $('#legendHead').setAttribute('aria-expanded', String(!S.legendHid));
}
$('#legendHead').addEventListener('click', () => { S.legendHid = !S.legendHid; renderLegend(); save(); });
$('#legendBody').addEventListener('click', (ev) => {
  const g = ev.target.closest('[data-pplg]');
  const wg = ev.target.closest('[data-wrkg]');
  if (wg) { const [lk, k] = wg.dataset.wrkg.split('|'), O = PT_OFF[lk]; O.has(k) ? O.delete(k) : O.add(k); renderLegend(); if (!S.selected) renderPanel(); dirty = true; return; }
  if (g) { const k = g.dataset.pplg; PPL_OFF.has(k) ? PPL_OFF.delete(k) : PPL_OFF.add(k); renderLegend(); if (!S.selected) renderPanel(); dirty = true; return; }
  const b = ev.target.closest('[data-rkopen]'); if (b) openRank(b.dataset.rkopen);
});
function renderSide() {
  const [w0, w1] = win();
  const cnt = {};
  for (const e of D.events) if (eventVisibility(e, w0, w1) > 0) cnt[e.cat] = (cnt[e.cat] || 0) + 1;
  let h = '';
  for (const g of GROUPS) {
    let body = '';
    if (g.cats) {
      body = Object.entries(CATS).filter(([k]) => D.events.some((e) => e.cat === k)).map(([k, c]) =>
        `<div class="optrow"><label class="opt"><input type="checkbox" data-cat="${k}" ${S.cats.has(k) ? 'checked' : ''}><span class="dot" style="background:${c.color}"></span>${esc(c.name)}<span class="cnt">${cnt[k] || 0}</span></label><button class="thm" data-theme="cat|${k}" title="${esc(c.name)} ${tx('napříč dějinami', 'through history')}" aria-label="${esc(c.name)} ${tx('napříč dějinami', 'through history')}">⇄</button></div>`).join('');
    } else {
      body = g.layers.map((id) => layerRow(LAYER_UI.find((l) => l.id === id))).join('');
    }
    if (!body) continue;
    if (g.cats) body = `<p class="thmhint">${tx('⇄ = vybraná kategorie napříč dějinami', '⇄ = the category through history')}</p>` + body;
    h += `<details class="grp" data-grp="${g.id}" ${S.closed.has(g.id) ? '' : 'open'}><summary>${esc(g.name)}</summary>${body}</details>`;
  }
  $('#groups').innerHTML = h;
  renderLegend(); renderRank(); if (CX.open && CX.kind === 'pop') renderCtx();
}
$('#groups').addEventListener('toggle', (ev) => {
  const d = ev.target.closest('details'); if (!d) return;
  d.open ? S.closed.delete(d.dataset.grp) : S.closed.add(d.dataset.grp);
  save();
}, true);
$('#side').addEventListener('change', (ev) => {
  const t = ev.target;
  if (t.dataset.layer) {
    t.checked ? S.layers.add(t.dataset.layer) : S.layers.delete(t.dataset.layer);
    if (t.checked && PT_LAZY.has(t.dataset.layer)) ptLoad(t.dataset.layer);
    // ekonomika a hustota zalidnění barví státy – zapnutá může být jen jedna
    if (t.checked && COLOR_LAYERS.includes(t.dataset.layer)) for (const o of COLOR_LAYERS) if (o !== t.dataset.layer) S.layers.delete(o);
    // žebříček se na počítači otevře sám při zapnutí vrstvy, která má pořadí
    if (t.checked && RANKS[t.dataset.layer] && innerWidth > 860) { RK.open = true; RK.tab = RANKS[t.dataset.layer][0].id; RK.n = 10; }
    S.seenLayers.add(t.dataset.layer);
  }
  if (t.dataset.cat) t.checked ? S.cats.add(t.dataset.cat) : S.cats.delete(t.dataset.cat);
  computeEvents(); renderSide(); renderPanel(); dirty = true; save();
});
$('#side').addEventListener('click', (ev) => {
  const b = ev.target.closest('button[data-theme]');
  if (!b) return;
  ev.preventDefault();
  const [k, id] = b.dataset.theme.split('|'); openTheme(k, id);
});
$('#btnLayers').addEventListener('click', () => {
  const s = $('#sideWrap'); s.classList.toggle('open');
  $('#btnLayers').setAttribute('aria-expanded', s.classList.contains('open'));
});
// zasouvání panelů do boku
function setHidden(el, tab, hid) {
  el.classList.toggle('hid', hid);
  tab.setAttribute('aria-expanded', String(!hid));
  tab.title = hid ? tx('Zobrazit', 'Show') : tx('Skrýt', 'Hide');
}
$('#sideTab').addEventListener('click', () => { S.sideHid = !S.sideHid; setHidden($('#sideWrap'), $('#sideTab'), S.sideHid); save(); });
$('#panelTab').addEventListener('click', () => { S.panelHid = !S.panelHid; setHidden($('#panel'), $('#panelTab'), S.panelHid); save(); });

/* ---------- čas ---------- */
const slider = $('#slider');
async function setYear(y, fromSlider) {
  let ny = Math.max(MIN_Y, Math.min(MAX_Y, Math.round(y)));
  if (ny === 0) ny = 1;
  if (ny !== S.year && D.events) startFade(S.playing ? 180 : fromSlider ? 260 : 480);
  S.year = ny;
  if (!fromSlider) slider.value = Math.round(yearToPos(S.year) * 10000);
  $('#yearLabel').textContent = fmtYear(S.year);
  const [w0, w1] = win();
  $('#rangeLabel').textContent = S.span > 1 ? `${innerWidth <= 600 ? '' : tx('období ', 'period ')}${fmtRange(w0, w1)}` : '';
  for (const b of document.querySelectorAll('#eras button')) b.setAttribute('aria-pressed', +b.dataset.y === S.year && +b.dataset.s === S.span);
  const by = borderYearFor(S.year);
  if (by !== curBorderYear) {
    const feats = await loadBorders(by);
    curBorders = feats; curBorderYear = by;
  }
  computeEvents();
  if (S.selected && !['event', 'space', 'oly', 'theme', 'person', 'work'].includes(S.selected.type)) S.selected = null; // u kosmodromu se seznam misí jen aktualizuje, přehled tématu zůstává
  if (!S.selected) S.themeBack = null;
  renderSide(); renderPanel();
  if (CX.open && CX.kind === 'sport' && D.layers[CX.sk]) {
    if (CX.c) { const nc = spNow(CX.sk).find((x) => x[0] === CX.c[0]); if (nc && nc !== CX.c) { CX.c = nc; CX.y = nc[1]; if (D.layers[CX.sk].tabSet.has(nc[3])) spTabs(CX.sk); } }
    else CX.y = S.year;
    renderCtx();
  }
  dirty = true;
  writeHash();
  finishFade();
}
slider.addEventListener('input', () => setYear(niceYear(posToYear(slider.value / 10000)), true));
$('#span').addEventListener('change', (ev) => { S.span = +ev.target.value; setYear(S.year); save(); });
function stepSize() { return Math.max(1, S.span >= 100 ? S.span / 2 : S.span); }
$('#btnPrev').addEventListener('click', () => setYear(S.year - stepSize()));
$('#btnNext').addEventListener('click', () => setYear(S.year + stepSize()));
let playT = null;
$('#btnPlay').addEventListener('click', () => {
  S.playing = !S.playing;
  $('#btnPlay').textContent = S.playing ? '❚❚' : '▶';
  $('#btnPlay').setAttribute('aria-label', S.playing ? tx('Zastavit', 'Pause') : tx('Přehrát', 'Play'));
  clearInterval(playT);
  if (S.playing) playT = setInterval(() => {
    const p = yearToPos(S.year) + 0.0025;
    if (p >= 1) { $('#btnPlay').click(); return; }
    let ny = Math.round(posToYear(p));
    if (ny <= S.year) ny = S.year + 1;
    setYear(ny);
  }, 140);
});
document.addEventListener('keydown', (ev) => {
  if (ev.target.matches('input,select,textarea') && ev.target !== slider) return;
  if (ev.key === 'ArrowLeft' && ev.target !== slider) { setYear(S.year - stepSize()); ev.preventDefault(); }
  if (ev.key === 'ArrowRight' && ev.target !== slider) { setYear(S.year + stepSize()); ev.preventDefault(); }
  if (ev.key === '+' || ev.key === '=') { S.zoom = clampZoom(S.zoom * 1.3); dirty = true; }
  if (ev.key === '-') { S.zoom = clampZoom(S.zoom / 1.3); dirty = true; }
});
function renderEras() {
  $('#eras').innerHTML = ERAS.map(([n, y, s]) => `<button data-y="${y}" data-s="${s}">${esc(n)}</button>`).join('');
  $('#ticks').innerHTML = [-3000, -1000, 1, 1000, 1500, 1800, 1900, 2000].map((y) => `<span style="left:${(yearToPos(y) * 100).toFixed(2)}%">${y === 1 ? '0' : y < 0 ? -y + tx(' př.', ' BC') : y}</span>`).join('').replace('<span style="left:0.00%"', '<span style="left:0;transform:none"').replace('<span style="left:100.00%"', '<span style="right:0;transform:none"');
}
$('#eras').addEventListener('click', (ev) => {
  const b = ev.target.closest('button'); if (!b) return;
  S.span = +b.dataset.s; $('#span').value = String(S.span);
  setYear(+b.dataset.y);
});

/* ---------- celosvětové události nahoře ---------- */
function renderGlobal() {
  const g = globalNow();
  $('#global').innerHTML = g.map((x, i) => `<button data-g="${i}">${tx('Celosvětově', 'Worldwide')}: ${esc(x.name)}</button>`).join('');
}
$('#global').addEventListener('click', (ev) => {
  const b = ev.target.closest('button'); if (!b) return;
  const x = globalNow()[+b.dataset.g];
  if (x.ev) selectEvent(x.ev, true);
  else { S.selected = { type: 'item', it: { ...x.item, r: 20000 }, L: x.layer }; renderPanel(); openPanel(); }
});

/* ---------- vyhledávání ---------- */
// bez diakritiky a velkých písmen: „slavkov“ najde „Bitva u Slavkova“
const norm = (t) => String(t || '').toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '');
let searchIndex = [];
function buildSearch() {
  searchIndex = D.events.map((e) => ({ kind: 'event', e, name: e.name, y0: e.y0, y1: e.y1, color: CATS[e.cat].color, sub: CATS[e.cat].name,
    hay: norm([e.name, e.desc, e.cs, e.en].join(' ')), nameN: norm(e.name), score: e.sl }));
  for (const id of DIFF) {
    const L = D.layers[id];
    for (const it of L.items) searchIndex.push({ kind: 'item', it, L, name: it.n, y0: it.y, y1: it.e ?? it.y, color: L.groups[it.g].color, sub: `${L.name}: ${L.groups[it.g].name}`,
      hay: norm([it.n, it.t, L.name, L.groups[it.g].name].join(' ')), nameN: norm(it.n), score: 40 });
  }
  { const L = D.layers[SPACE];
    for (const m of L.missions) searchIndex.push({ kind: 'space', m, site: L.sites.find((x) => x.id === m.s), L, name: m.n, y0: m.y, y1: m.e ?? m.y, color: SPACE_COL, sub: tx('Kosmonautika', 'Spaceflight'),
      hay: norm([m.n, m.t, m.cs, m.en, 'vesmír kosmos kosmonautika let do vesmíru space spaceflight rocket launch'].join(' ')), nameN: norm(m.n), score: 46 }); }
  { const L = D.layers[OLY];
    if (L) for (const g of L.games) searchIndex.push({ kind: 'oly', g, name: `${olyTitle(g)} (${L.cities[g.c].n})`, y0: g.y, y1: g.y, color: OLY_COL, sub: tx('Olympijské hry', 'Olympic Games'),
      hay: norm([olyTitle(g), L.cities[g.c].n, g.t, 'olympiáda olympijské hry oh sport medaile olympics olympiad medals', g.s === 'L' ? 'loh summer' : 'zoh winter'].join(' ')), nameN: norm(olyTitle(g) + ' ' + L.cities[g.c].n), score: 44 }); }
  { const L = D.layers.railways;
    for (const l of L.lines || []) searchIndex.push({ kind: 'rail', l, L, name: l.n, y0: l.y, y1: l.y, color: L.groups[l.g].color, sub: `${tx('Železnice', 'Railways')}: ${L.groups[l.g].name}`,
      hay: norm([l.n, l.t, 'železnice trať dráha vlak railway railroad train', L.groups[l.g].name].join(' ')), nameN: norm(l.n), score: 42 }); }
  { const L = D.layers[POP];
    for (const [k, arr] of [['r', L.regions], ['c', L.cities]]) for (const o of arr) {
      const y0 = k === 'c' ? o.p[0][0] : MIN_Y, last = o.p[o.p.length - 1][0];
      searchIndex.push({ kind: 'pop', o, city: k === 'c', L, name: `${o.n} – ${tx('počet obyvatel', 'population')}`, y0, y1: last, color: k === 'c' ? CITY_COL : POP_COL, sub: k === 'c' ? tx('Velké město', 'Large city') : tx('Počet obyvatel oblasti', 'Regional population'),
        hay: norm([o.n, o.t, 'počet obyvatel populace obyvatelstvo lidnatost population inhabitants', k === 'c' ? 'město city' : ''].join(' ')), nameN: norm(o.n), score: 30 });
    } }
  for (const id of ROUTES) {
    const L = D.layers[id];
    for (const r of L.routes) { r.L = L; searchIndex.push({ kind: 'route', r, L, name: r.n, y0: r.y, y1: r.e ?? r.y, color: r.c, sub: L.name + (r.who ? ` – ${r.who}` : ''),
      hay: norm([r.n, r.t, r.who, r.there, r.back, L.name].join(' ')), nameN: norm(r.n), score: 45 }); }
  }
}
function search(q) {
  const toks = norm(q).split(/\s+/).filter((t) => t.length > 0);
  if (!toks.length) return [];
  const out = [];
  for (const x of searchIndex) {
    if (!toks.every((t) => x.hay.includes(t))) continue;
    let sc = x.score;
    // shoda v názvu a na začátku slova má přednost
    for (const t of toks) {
      if (x.nameN.includes(t)) sc += 60;
      if (x.nameN.startsWith(t) || x.nameN.includes(' ' + t)) sc += 40;
    }
    if (x.nameN === norm(q)) sc += 200;
    out.push([sc, x]);
  }
  return out.sort((a, b) => b[0] - a[0]).slice(0, 14).map((a) => a[1]);
}
function hl(text, q) {
  // zvýraznění hledaných slov (porovnává se bez diakritiky, znaky zůstávají)
  const n = norm(text);
  const marks = new Array(text.length).fill(false);
  for (const t of norm(q).split(/\s+/).filter(Boolean)) {
    let i = n.indexOf(t);
    while (i >= 0) { for (let k = i; k < i + t.length; k++) marks[k] = true; i = n.indexOf(t, i + 1); }
  }
  let h = '', open = false;
  for (let i = 0; i < text.length; i++) {
    if (marks[i] && !open) { h += '<mark>'; open = true; }
    if (!marks[i] && open) { h += '</mark>'; open = false; }
    h += esc(text[i]);
  }
  return h + (open ? '</mark>' : '');
}
const qIn = $('#q'), resEl = $('#results');
let hits = [], cur = -1;
function showResults() {
  const q = qIn.value.trim();
  hits = q.length >= 2 ? search(q) : [];
  cur = hits.length ? 0 : -1;
  if (q.length < 2) { resEl.hidden = true; qIn.setAttribute('aria-expanded', 'false'); return; }
  resEl.innerHTML = hits.length ? hits.map((x, i) => `<li role="option" id="r${i}" data-i="${i}" aria-selected="${i === cur}"><span class="dot" style="background:${esc(x.color)}"></span><span class="nm">${hl(x.name, q)}</span><span class="y">${esc(fmtRange(x.y0, x.y1))}</span><span class="kind">${esc(x.sub)}</span></li>`).join('')
    : `<li class="empty">${tx('Nic nenalezeno. Zkuste jiné slovo, třeba jen část názvu.', 'Nothing found. Try another word, or just part of a name.')}</li>`;
  resEl.hidden = false;
  qIn.setAttribute('aria-expanded', 'true');
}
function markCur() {
  for (const li of resEl.querySelectorAll('li[data-i]')) li.setAttribute('aria-selected', String(+li.dataset.i === cur));
  resEl.querySelector(`[data-i="${cur}"]`)?.scrollIntoView({ block: 'nearest' });
}
async function goTo(x) {
  resEl.hidden = true; qIn.setAttribute('aria-expanded', 'false'); qIn.blur();
  if (S.playing) $('#btnPlay').click();
  const short = x.y1 - x.y0 <= 30;
  if (x.kind === 'event') {
    const e = x.e;
    S.layers.add('events'); S.cats.add(e.cat);
    // krátká událost: přesný rok; dlouhá: období, které ji pokryje
    if (!short && S.span < 25) { S.span = 25; $('#span').value = '25'; }
    await setYear(short ? e.y0 : Math.round((e.y0 + e.y1) / 2));
    const z = e.spread < 60 ? 7 : e.spread < 300 ? 4.5 : e.spread < 900 ? 2.8 : 1.6;
    selectEvent(e, true, z);
  } else if (x.kind === 'item') {
    S.layers.add(x.L.key); S.seenLayers.add(x.L.key);
    await setYear(x.it.y);
    S.selected = { type: 'item', it: x.it, L: x.L }; renderPanel(); openPanel();
    flyTo(x.it.lon, x.it.lat, x.it.r < 300 ? 4 : x.it.r < 800 ? 2.6 : 1.6);
  } else if (x.kind === 'oly') {
    S.layers.add(OLY); S.seenLayers.add(OLY);
    await setYear(x.g.y);
    const c = D.layers[OLY].cities[x.g.c];
    S.selected = { type: 'oly', cid: x.g.c }; renderPanel(); openPanel();
    flyTo(c.lon, c.lat, 2.2);
  } else if (x.kind === 'work') {
    const w = x.w;
    S.layers.add(w.k); S.seenLayers.add(w.k);
    const [w0, w1] = win();
    if (!wrkVis(w, w0, w1) || (w.b && w.vy < w0 - 200)) await setYear(w.vy);
    S.selected = { type: 'work', w }; renderSide(); renderPanel(); openPanel();
    flyTo(w.lon, w.lat, 3);
  } else if (x.kind === 'sport' || x.kind === 'spg') {
    S.layers.add(x.k); S.seenLayers.add(x.k);
    await setYear(x.kind === 'sport' ? x.c[1] : x.y); renderSide();
    if (x.kind === 'sport') { const cl = D.layers[x.k].clubs[x.c[2]]; openSport(x.k, x.c); flyTo(cl[2], cl[3], 3); } else openSport(x.k, null, 'g');
  } else if (x.kind === 'person') {
    const p = x.p;
    S.layers.add(PPL); S.seenLayers.add(PPL);
    const [w0, w1] = win();
    if (p.b + 15 > w1 || p.e < w0) await setYear(pplYear(p));
    S.selected = { type: 'person', p }; renderSide(); renderPanel(); openPanel();
    flyTo(p.lon, p.lat, 2.6);
  } else if (x.kind === 'space') {
    S.layers.add(SPACE); S.seenLayers.add(SPACE);
    await setYear(x.m.y);
    S.selected = { type: 'space', site: x.site }; renderPanel(); openPanel();
    flyTo(x.site.lon, x.site.lat, 2.2);
  } else if (x.kind === 'rail') {
    S.layers.add('railways'); S.seenLayers.add('railways');
    if (S.year < x.l.y) await setYear(x.l.y);
    S.selected = { type: 'rail', l: x.l }; renderPanel(); openPanel();
    const m = x.l.path[Math.floor(x.l.path.length / 2)];
    flyTo(m[0], m[1], 2);
  } else if (x.kind === 'pop') {
    S.layers.add(POP); S.seenLayers.add(POP);
    if (x.city && (S.year < x.y0 || S.year > x.y1)) await setYear(x.o.p.reduce((a, b) => (b[1] > a[1] ? b : a))[0]);
    S.selected = { type: 'pop', x: x.o, city: x.city }; renderPanel(); openPanel();
    flyTo(x.o.lon, x.o.lat, x.city ? 3 : 1.6);
  } else {
    S.layers.add(x.L.key); S.seenLayers.add(x.L.key);
    await setYear(x.r.y);
    S.selected = { type: 'route', r: x.r }; renderPanel(); openPanel();
    const m = x.r.path[Math.floor(x.r.path.length / 2)];
    flyTo(m[0], m[1], 1.4);
  }
  computeEvents(); renderSide(); save(); dirty = true;
}
qIn.addEventListener('input', showResults);
qIn.addEventListener('focus', () => { if (qIn.value.trim().length >= 2) showResults(); });
qIn.addEventListener('keydown', (ev) => {
  if (ev.key === 'ArrowDown' && hits.length) { cur = (cur + 1) % hits.length; markCur(); ev.preventDefault(); }
  else if (ev.key === 'ArrowUp' && hits.length) { cur = (cur - 1 + hits.length) % hits.length; markCur(); ev.preventDefault(); }
  else if (ev.key === 'Enter' && cur >= 0) { goTo(hits[cur]); ev.preventDefault(); }
  else if (ev.key === 'Escape') { resEl.hidden = true; qIn.setAttribute('aria-expanded', 'false'); }
});
resEl.addEventListener('mousedown', (ev) => ev.preventDefault()); // aby výběr neukradl fokus dřív než klik
resEl.addEventListener('click', (ev) => {
  const li = ev.target.closest('li[data-i]');
  if (li) goTo(hits[+li.dataset.i]);
});
document.addEventListener('pointerdown', (ev) => { if (!ev.target.closest('#search')) resEl.hidden = true; });

/* ---------- adresa a uložené nastavení ---------- */
function writeHash() {
  const h = S.year < 0 ? `rok-pr-${-S.year}` : `rok-${S.year}`;
  if (location.hash.slice(1) !== h) history.replaceState(null, '', '#' + h);
  renderGlobal();
}
function readHash() {
  const m = location.hash.match(/^#rok-(pr-)?(\d+)$/);
  return m ? (m[1] ? -m[2] : +m[2]) : null;
}
function save() {
  try { localStorage.setItem('globus', JSON.stringify({ span: S.span, layers: [...S.layers], cats: [...S.cats], allCats: Object.keys(CATS), seen: [...S.seenLayers], closed: [...S.closed], sideHid: S.sideHid, panelHid: S.panelHid, legendHid: S.legendHid })); } catch (e) { /* bez úložiště */ }
}
function restore() {
  try {
    const s = JSON.parse(localStorage.getItem('globus') || 'null');
    if (!s) return;
    S.span = s.span || S.span;
    S.layers = new Set(s.layers || S.layers);
    S.cats = new Set(s.cats || S.cats);
    // nově přidané kategorie (které uložený stav ještě nezná) zapnout
    if (s.cats) for (const k of Object.keys(CATS)) if (!(s.allCats || ['war', 'politics', 'state', 'disaster', 'explore', 'culture']).includes(k)) S.cats.add(k);
    S.seenLayers = new Set(s.seen || []);
    S.closed = new Set(s.closed || []);
    S.sideHid = !!s.sideHid; S.panelHid = !!s.panelHid;
    if (s.legendHid != null && innerWidth > 860) S.legendHid = !!s.legendHid; // na mobilu začíná legenda sbalená
  } catch (e) { /* bez úložiště */ }
}
addEventListener('hashchange', () => { const y = readHash(); if (y != null && y !== S.year) setYear(y); });

/* ---------- O datech ---------- */
$('#btnAbout').addEventListener('click', () => $('#about').showModal());
matchMedia('(prefers-color-scheme: dark)').addEventListener('change', () => { dirty = true; });
new MutationObserver(() => { dirty = true; }).observe(document.documentElement, { attributes: true, attributeFilter: ['data-theme'] });

/* ---------- načtení ---------- */
async function getJSON(url, track) {
  const res = await fetch(url);
  if (!track || !res.body) return res.json();
  const reader = res.body.getReader(); const chunks = []; let got = 0;
  for (;;) {
    const { done, value } = await reader.read();
    if (done) break;
    chunks.push(value); got += value.length; track(got);
  }
  const all = new Uint8Array(got); let o = 0;
  for (const c of chunks) { all.set(c, o); o += c.length; }
  return JSON.parse(new TextDecoder().decode(all));
}
/* ---------- jazyk: statické texty stránky a přepínač ---------- */
const ABOUT_EN = `<h2>About the data</h2>
    <p><b>Events</b> come from <a href="https://www.wikidata.org">Wikidata</a> (CC0): battles, wars, treaties, revolutions, disasters, epidemics, expeditions and more. Descriptions and excerpts are from the English <a href="https://en.wikipedia.org">Wikipedia</a> (CC BY-SA 4.0). The size of a bubble reflects how many language editions of Wikipedia have an article about the event.</p>
    <p><b>Borders of empires</b> up to 1885 come from the <a href="https://github.com/aourednik/historical-basemaps">historical-basemaps</a> project (André Ourednik and contributors, GPL-3.0). These are approximate maps for about 40 points in time; the nearest earlier map is always shown. <b>From 1886</b> the borders of states and colonies are exact for the given date, from the <a href="https://icr.ethz.ch/data/cshapes/">CShapes 2.0</a> dataset (Schvitz, Girardin, Rüegger, Weidmann, Cederman, Gleditsch 2022, CC BY-NC-SA 4.0). Territory colours are clipped to the coastlines from <a href="https://www.naturalearthdata.com">Natural Earth</a>.</p>
    <p><b>Thematic layers</b> (trade, languages, religions, currency, epidemics, railways, spaceflight) were compiled by hand from Wikipedia articles. <b>Population</b> is based on estimates by McEvedy and Jones, T. Chandler, the UN (World Population Prospects 2024) and Gapminder; population density of states is an estimate in which the populations of today's countries are divided by area over the borders of the time, and figures before 1800 are only rough. <b>Economy</b> (dominant sector) was compiled by hand from Wikipedia articles on the economy and economic history of individual countries; shares of GDP from 1960 are from the World Bank. It is carried over to historical territories according to today's countries, so it is a simplification. <b>Olympic Games</b>: host cities and medal tables of all Summer (from 1896) and Winter Games (from 1924) according to the IOC, taken from Wikipedia. <b>Car industry</b>: vehicle production by country from 1950 and by manufacturer from 2001 comes from OICA data (via Wikipedia, sales from 2018); older figures are approximate. <b>Numbers of speakers and believers</b> (rankings) are rough estimates: the share of speakers in today's countries × estimated population, current values from Ethnologue, Wikipedia and the Pew Research Center. <b>Technology and inventions</b> are hand-picked milestones (gold ring = breakthrough invention), placed where the invention was made or first demonstrated. <b>Connections</b> (similar events in other times) are found by event type in Wikidata. This is a simplification: a patch marks an area, not an exact border.</p>
    <p><b>Beer</b> (Food and drink group) combines hand-compiled milestones of beer history and beer styles where and when they originated (based on Wikipedia) with about 180 of the oldest and best-known breweries from Wikidata. The earliest milestones (before 3000 BC) appear in the first period of the timeline.</p>
    <p><b>Wine</b> and <b>Coffee</b> are built the same way: milestones, wine styles and regions or coffee drinks where and when they originated, and famous wineries, coffee houses and coffee companies from Wikidata.</p>
    <p><b>Towns and villages</b> shows the towns and villages of Czechia and Slovakia from their first written record, and major European cities from their earliest recorded date. <b>Castles and châteaux</b> appear from their founding or first record: all dated ones in Czechia, the better-known ones elsewhere in Europe. A place may be older than its first record. <b>Main roads</b> sketch Roman roads, pilgrimage routes and trade paths as a line between their main stops.</p>
    <p><b>Ruling houses</b> shows, at the ruler's seat, the house ruling each country at the time; the same colour reveals everywhere a house ruled at once (compiled from Wikipedia's lists of monarchs). <b>Noble families</b> shows which family held the castles, châteaux and towns of Bohemia and Moravia: the data is machine-extracted from Czech Wikipedia articles, so treat it as approximate. The dates of Czech castles are checked and completed against the Czech Wikipedia.</p>
    <p><b>Buildings and works</b> are about 2,300 of the best-known buildings, paintings, sculptures, books, music and films from Wikidata (by the number of Wikipedia language editions). A building stays on the map from when it was built; a work appears at the time it was made – where it was made, for books and music usually at the author's birthplace.</p>
    <p><b>Football and ice hockey</b> show top-league champions from Wikidata (seasons, winners, tables and top scorers), plus the World and European Championships, Olympic tournaments, European cups and the Ballon d'Or. Table points are computed from wins and draws. Club crests are copyrighted, so clubs are shown in their colours.</p>
    <p><b>People</b> are those with an article in at least 60 Wikipedia language editions (about 6,700 people), with dates and birthplaces from Wikidata. The field is assigned in a simplified way from their description and occupation.</p>
    <p><b>Videos and the hymn</b> are freely licensed files from <a href="https://commons.wikimedia.org">Wikimedia Commons</a>, linked to events in Wikidata; the author and licence are given on each file's page. Some browsers and embedded pages block playback from other sites; a link then leads straight to Commons.</p>
    <p><b>Land map:</b> Natural Earth (public domain).</p>
    <p>The data are incomplete and cover Europe better than other parts of the world. Blurred edges mean uncertainty in place or time. The original version of this globe is Czech (Globus dějin); English translations of the layers were made for Globe in Time.</p>
    <form method="dialog"><button class="btn">Close</button></form>`;
function applyLang() {
  document.documentElement.lang = LANG;
  const b = $('#btnLang');
  b.textContent = EN ? 'CZ' : 'EN';
  b.title = EN ? 'Česká verze (Globus dějin)' : 'English version (Globe in Time)';
  b.setAttribute('aria-label', b.title);
  b.lang = EN ? 'cs' : 'en';
  b.addEventListener('click', () => {
    const to = EN ? 'cs' : 'en';
    try { localStorage.setItem('lang', to); } catch (e) { /* bez úložiště */ }
    const u = new URL(location.href); u.searchParams.set('lang', to);
    location.replace(u.href);
  });
  if (!EN) return;
  document.title = 'Globe in Time';
  const set = (sel, prop, v) => { const el = $(sel); if (el) el[prop] = v; };
  set('#ttl', 'textContent', 'Globe in Time');
  set('.brand .sub', 'textContent', 'See the world in context');
  set('#q', 'placeholder', 'Search: Battle of Austerlitz, printing, Hus…');
  $('#q').setAttribute('aria-label', 'Search events, places and layers');
  set('#btnLayers', 'textContent', 'Filters');
  $('#side').setAttribute('aria-label', 'Display filters');
  set('#side .ttl', 'textContent', 'Display filters');
  set('#btnAbout', 'textContent', 'About the data and sources');
  $('#sideTab').title = 'Hide filters';
  $('#panel').setAttribute('aria-label', 'Details');
  $('#panelToggle').setAttribute('aria-label', 'Collapse or expand the panel');
  $('#panelTab').title = 'Hide panel';
  $('#rank').setAttribute('aria-label', 'Ranking');
  $('#ctxw').setAttribute('aria-label', 'Context window');
  $('#legend').setAttribute('aria-label', 'Legend');
  set('#legendHead', 'textContent', 'Legend');
  $('#btnPrev').setAttribute('aria-label', 'Step back');
  $('#btnNext').setAttribute('aria-label', 'Step forward');
  $('#btnPlay').setAttribute('aria-label', 'Play');
  const sp = $('#span').closest('label');
  if (sp?.firstChild?.nodeType === 3) sp.firstChild.textContent = 'Period ';
  const opts = ['year', 'decade', '25 years', 'century', '250 years', '500 years'];
  [...$('#span').options].forEach((o, i) => { o.textContent = opts[i] || o.textContent; });
  $('#slider').setAttribute('aria-label', 'Year');
  set('#loading > div', 'innerHTML', 'Loading the globe… <span id="loadPct"></span>');
  set('#about', 'innerHTML', ABOUT_EN);
}
async function init() {
  applyLang();
  restore();
  if (innerWidth <= 860) $('#panel').classList.add('min');
  else { setHidden($('#sideWrap'), $('#sideTab'), S.sideHid); setHidden($('#panel'), $('#panelTab'), S.panelHid); }
  $('#span').value = String(S.span);
  renderEras();
  const ro = new ResizeObserver(resize); ro.observe(document.body); ro.observe($('#time'));
  resize();
  const pct = $('#loadPct');
  const [manifest, l110, l50, names] = await Promise.all([
    getJSON('data/manifest.json'), getJSON('data/base/land-110m.json'), getJSON('data/base/land-50m.json'), EN ? {} : getJSON('data/names_cs.json')]);
  D.land110 = feature(l110, l110.objects.land);
  D.land50 = feature(l50, l50.objects.land);
  D.names = names;
  D.borderYears = manifest.borders;
  const evs = await getJSON('data/events.json', (n) => { pct.textContent = `${(n / 1048576).toFixed(1)} MB`; });
  D.events = evs.map((a) => ({ id: a[0], cat: a[1], name: a[2], y0: a[3], y1: a[4], fz: a[5], lon: a[6], lat: a[7], spread: a[8], sl: a[9], desc: a[10], cs: a[11], en: a[12], glob: a[13], t: a[14] ?? -1, big: a[15] || 0, region: region(a[6], a[7]) }));
  if (EN) {
    const en = await getJSON('data/en/events.json');
    for (const e of D.events) { const x = en[e.id]; if (x) { e.name = x[0] || e.name; e.desc = x[1] || ''; } e.cs = ''; }
  }
  for (const e of D.events) byId.set(e.id, e);
  getJSON('data/media.json').then((x) => { D.media = x; if (S.selected) renderPanel(); }).catch(() => {});
  const [ls, types] = await Promise.all([Promise.all(LAYER_FILES.map((f) => getJSON(`data/${EN ? 'en/' : ''}layers/${f}.json`))), getJSON(`data/${EN ? 'en/' : ''}types.json`).catch(() => null)]);
  D.types = types;
  LAYER_FILES.forEach((f, i) => { D.layers[f] = ls[i]; ls[i].key = f; });
  buildSearch();
  for (const lk of PTL) if (!PT_LAZY.has(lk) || S.layers.has(lk)) ptLoad(lk);
  for (const k of SP_IDS) getJSON(`data/layers/${k}.json`).then((L) => {
    loadSport(k, L); D.layers[k] = L;
    const last = new Map(); for (const c of L.champs) last.set(c[2], c);
    for (const [q, c] of last) {
      const n = clubN(L, q), lg = L.leagues[c[0]], tit = L.champs.filter((x) => x[2] === q).length;
      searchIndex.push({ kind: 'sport', k, c, name: n, y0: c[1], y1: c[1], color: SPORTS[k].col, sub: `${SPORTS[k].n}: ${EN ? `${tit}× champion of ${lg.n[1]}` : `${tit}× mistr – ${lg.n[0]}`}`,
        hay: norm([n, L.clubs[q][1], lg.n[0], lg.n[1], k === 'football' ? 'fotbal football klub mistr liga' : 'hokej hockey klub mistr liga'].join(' ')), nameN: norm(n), score: 30 + Math.min(10, tit) });
    }
    for (const [ck, cu] of Object.entries(L.cups)) for (const e of cu.ed) {
      const n = `${EN ? cu.n[1] : cu.n[0]} ${e[0]}`;
      searchIndex.push({ kind: 'spg', k, y: e[0], name: n, y0: e[0], y1: e[0], color: SPORTS[k].col, sub: `${SPORTS[k].n}: ${tx('vítěz', 'winner')} ${clubN(L, e[2])}`,
        hay: norm([n, cu.n[0], cu.n[1], clubN(L, e[2]), k === 'football' ? 'fotbal football ms me mistrovství' : 'hokej hockey ms mistrovství'].join(' ')), nameN: norm(n), score: ck === 'wc' || ck === 'wch' ? 44 : 38 });
    }
    renderSide(); dirty = true;
  }).catch(() => {});
  getJSON('data/layers/people.json').then((L) => {
    loadPeople(L); D.layers[PPL] = L;
    for (const p of L.list) searchIndex.push({ kind: 'person', p, name: p.n, y0: p.b, y1: p.e, color: L.groups[p.g].color, sub: `${tx('Osobnost', 'Person')}: ${L.groups[p.g].name}`,
      hay: norm([p.n, p.desc, L.groups[p.g].name, p.bp, EN ? 'person biography' : 'osobnost člověk životopis'].join(' ')), nameN: norm(p.n), score: 36 + Math.min(12, p.sl / 25) });
    renderSide(); if (!S.selected) renderPanel(); dirty = true;
  }).catch(() => {});
  const y0 = readHash();
  await setYear(y0 ?? S.year);
  $('#loading').classList.add('done');
  requestAnimationFrame(frame);
  // úryvky z Wikipedie se načtou na pozadí
  getJSON(EN ? 'data/en/extracts.json' : 'data/extracts.json').then((x) => { D.extracts = x; if (S.selected?.type === 'event') renderPanel(); }).catch(() => {});
}
init().catch((err) => { $('#loading').firstElementChild.textContent = tx('Nepodařilo se načíst data: ', 'Could not load the data: ') + err.message; });
// vrstva bodů (stavby, gastronomie, sídla): načtení dat a zařazení do hledání
function ptLoad(lk) {
  if (D.layers[lk] || ptLoad[lk]) return;
  ptLoad[lk] = true;
  getJSON(`data/layers/${lk}.json`).then((L) => {
    loadWorks(L, lk); D.layers[lk] = L;
    for (const w of L.list) searchIndex.push({ kind: 'work', w, name: w.n, y0: w.y, y1: w.rg && w.e != null ? w.e : w.y, color: L.groups[w.g].color, sub: `${lk !== WRK ? ptName(lk) + ' · ' : ''}${L.groups[w.g].name}${w.au[0] ? ': ' + w.au[0].n : ''}`,
      hay: norm([w.n, w.desc, w.kind, L.groups[w.g].name, ...w.au.map((a) => a.n), w.pl, lk !== WRK ? ptName(lk) : ''].join(' ')), nameN: norm(w.n), score: 34 + Math.min(12, w.sl / 20) });
    renderSide(); if (!S.selected) renderPanel(); dirty = true;
  }).catch(() => {});
}
