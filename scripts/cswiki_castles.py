"""Vytěžení článků o hradech a zámcích z české Wikipedie (scripts/cache/castles_cswiki.json):
rok výstavby / první zmínky, rok zániku a události „rod X získal hrad v roce Y“ pro vrstvu šlechtických rodů."""
import re

def infobox(w):
    m = re.search(r'\{\{\s*[Ii]nfobox[^\n]*\n(.*?)\n\s*\}\}', w, re.S)
    if not m: return {}
    body = m.group(1)
    # parametry odděluje „|“ na začátku řádku nebo „ | klíč =“ uprostřed řádku; svislítka uvnitř [[…]] a {{…}} se nepočítají
    out, depth, cur, i = {}, 0, '', 0
    parts = []
    while i < len(body):
        two = body[i:i + 2]
        if two in ('[[', '{{'): depth += 1; cur += two; i += 2; continue
        if two in (']]', '}}'): depth = max(0, depth - 1); cur += two; i += 2; continue
        if body[i] == '|' and depth == 0: parts.append(cur); cur = ''; i += 1; continue
        cur += body[i]; i += 1
    parts.append(cur)
    for p in parts:
        if '=' in p:
            k, v = p.split('=', 1); out[k.strip()] = v.strip()
    return out

def clean(s):
    s = re.sub(r'<ref[^>]*/>', '', s); s = re.sub(r'<ref[^>]*>.*?</ref>', '', s, flags=re.S)
    s = re.sub(r'\{\{[^{}]*\}\}', '', s); s = re.sub(r'\{\{[^{}]*\}\}', '', s)
    s = s.replace('&nbsp;', ' ').replace('\u00a0', ' ')
    return s

def plain(s):
    return re.sub(r'\[\[(?:[^|\]]*\|)?([^\]]*)\]\]', r'\1', clean(s))

ORD = {'první': 1, 'druhé': 2, 'druhá': 2, 'třetí': 3, 'čtvrté': 4}
def century(s):
    """„2. polovina 13. století“ → (1275, přibližně)"""
    m = re.search(r'(\d{1,2})\.\s*(?:\[\[)?\s*stol', s)
    if not m: return None
    c = int(m.group(1))
    if not 8 <= c <= 20: return None
    base, off, pre = (c - 1) * 100, 50, s[:m.start()].lower()
    if re.search(r'(1\.|první|počát|začát|poč\.)\s*(polovin|čtvrt|tře)?', pre[-25:]):
        off = 25 if 'polovin' in pre[-25:] else 10
    if re.search(r'(2\.|druh)\w*\s*polovin', pre[-25:]): off = 75
    if re.search(r'(konec|konci|závěr|sklon)', pre[-25:]): off = 90
    if re.search(r'polovin', pre[-12:]) and not re.search(r'(1\.|2\.|první|druh)', pre[-25:]): off = 50
    dec = re.search(r'(\d0)\.\s*lét', pre[-20:])
    if dec: off = int(dec.group(1))
    return base + off

def year_of(s, lo=800, hi=1950):
    """nejdřívější rok ve výrazu; (rok, přibližně?)"""
    s = plain(s)
    ys = [int(y) for y in re.findall(r'(?<![\d.])(\d{3,4})(?![\d.]|\.\s*stol|\s*stol)', s) if lo <= int(y) <= hi]
    if ys: return min(ys), bool(re.search(r'(před|kolem|okolo|asi|snad|nejspíš|po roce|cca|kol\.)', s))
    c = century(s)
    return (c, True) if c else (None, None)

SENT = re.compile(r'(?<=[.!?])\s+(?=[A-ZÁČĎÉĚÍŇÓŘŠŤÚŮÝŽ\[])')
def history(w):
    """text oddílu Historie (nebo celý článek bez infoboxu, když oddíl chybí)"""
    m = re.search(r'\n==\s*(Historie|Dějiny)[^=]*==\n(.*?)(?=\n==[^=])', w, re.S)
    txt = m.group(2) if m else re.sub(r'\{\{\s*[Ii]nfobox.*?\n\s*\}\}', '', w, count=1, flags=re.S)[:6000]
    txt = re.sub(r'\[\[(Soubor|File|Kategorie|Image):[^\n]*?\]\]\s*', '', clean(txt))
    return txt

def first_record(w):
    """první písemná zmínka / založení z textu článku: (rok, přibližně?, druh)"""
    txt = history(w)
    best = None
    for s in SENT.split(txt):
        p = plain(s)
        for kind, rx in (('zm', r'(první|nejstarší)\w*\s+(písemn\w+\s+|hodnověrn\w+\s+|dochovan\w+\s+|doložen\w+\s+)?(zmínk|zpráv)'),
                         ('zal', r'\b(založ|postav|vybudov|vystavě|vznikl)')):
            if re.search(rx, p, re.I):
                y, c = year_of(p)
                if y and (best is None or y < best[0]): best = (y, c, kind)
    return best

OWN_V = re.compile(r'\b(drže?l|drželi|získal|získali|koupil|koupili|zakoupil|prodal|prodali|zdědil|zdědili|připadl|připadlo|připadly|patřil|patřilo|patřili|vlastnil|vlastnili|majitel|majetk|zastav|vyženil|sídlil|sídlili|seděl|seděli|píše|psal|postavil|založil|vystavěl|nechal|přestavěl|dostal|dostali|obdržel|daroval|odkázal|přešel|přešlo|převzal|převzali|panství|v\s+držení|v\s+rukou)', re.I)
SELL_V = re.compile(r'\b(prodal|prodali|postoupil|odkázal|daroval|zastavil|zastavili|směnil)', re.I)
LINK = re.compile(r'\[\[([^|\]#]+)(?:#[^|\]]*)?(?:\|([^\]]*))?\]\]')

ROYAL_SKIP = re.compile(r'\b(udělil|udělila|potvrdil|daroval|zastavil|zastavila|obléh|dobyl|dobyt|vyplen|zniči|zbořit|rozbořit|nařídil|povolil|svolil|tažení|vojsk|za vlády|v době vlády|král\w* dal)', re.I)
ROYAL_OK = re.compile(r'\b(založil|postavil|vystavěl|nechal\s+(postavit|vystavět|zbudovat)|koupil|získal|vykoupil|sídlil|pobýval)', re.I)
STRICT_V = re.compile(r'\b(drže?l|drželi|získal|získali|koupil|koupili|zakoupil|prodal|prodali|zdědil|zdědili|připadl|připadlo|patřil|patřilo|vlastnil|vlastnili|majitel|majitelé|zastav|vyženil|přešl[ao]?\s+(do\s+)?(rukou|majetku|držení))', re.I)
def owner_events(w, fam_of, royal=frozenset(), allowed=None, strict=False):
    """[(rok, rod, přibližně?)] podle vět s rokem, odkazem na rod/člena rodu a slovesem držení.
    fam_of(název článku) → id rodu nebo None"""
    ev = []
    txt = history(w)
    last_y = None
    for s in SENT.split(txt):
        p = plain(s)
        y, c = year_of(p)
        fams = []
        for m in LINK.finditer(s):
            f = fam_of(m.group(1).strip())
            if f and f not in fams: fams.append(f)
        if y: last_y = y
        if not fams or not (STRICT_V if strict else OWN_V).search(p): continue
        if not y and len(fams) > 2: continue  # výčet po sobě jdoucích majitelů bez let
        # „drželi až do roku 1596“: rok je konec držení, ne začátek
        until = re.search(r'\b(až\s+)?do\s+(roku|r\.)\s+(\d{3,4})', p)
        if until and y == int(until.group(3)):
            other = [int(v) for v in re.findall(r'(?<![\d.])(\d{3,4})(?![\d.])', p) if int(v) != y and 800 <= int(v) <= 1950]
            if not other:
                cand = [f for f in fams if f not in royal and (not allowed or f in allowed)]
                if cand: ev.append((y, cand[0], 'until'))
                continue
            y = min(other)
        yy = y or last_y
        if not yy: continue
        # panovnické rody bývají v textu jako ti, kdo hrad udělili, zastavili nebo obléhali – počítat je jen jako stavitele či kupce
        cand = [f for f in fams if f not in royal or (ROYAL_OK.search(p) and not ROYAL_SKIP.search(p) and len(fams) == 1)]
        if allowed: cand = [f for f in cand if f in allowed]
        if not cand: continue
        f = cand[-1] if SELL_V.search(p) and len(cand) > 1 else cand[0]
        ev.append((yy, f, bool(c) or not y))
    return ev

def links_all(w):
    return {m.group(1).strip() for m in LINK.finditer(w)}
