import re, json, sys
t = open(sys.argv[1]).read()
def clean(s):
    s = re.sub(r'<ref[^>]*/>', '', s); s = re.sub(r'<ref[^>]*>.*?</ref>', '', s, flags=re.S)
    s = re.sub(r'\{\{nobr\|([^}]*)\}\}', r'\1', s)
    return s
t = clean(t)
data = {}
for tab in re.findall(r'\{\|.*?\n\|\}', t, flags=re.S):
    head, _, body = tab.partition('\n|-\n|')
    # roky v záhlaví
    hdr = tab.split('{{Noflag}}')[0] if '{{Noflag}}' in tab else tab[:3000]
    years = [int(y) for y in re.findall(r'[!|]\s*((?:18|19|20)\d\d)\b', hdr.split('\n|-\n| {{')[0])]
    rows = re.split(r'\n\|-\s*\n', tab)
    for r in rows:
        m = re.match(r'\|\s*\{\{(?:flag|flagcountry|Noflag)\|?([^}|]*)[^}]*\}\}(.*)', r.strip(), flags=re.S)
        if not m: continue
        name = m.group(1).strip() or 'World'
        cells = re.split(r'\|\||\n\|', m.group(2))
        vals = []
        for c in cells:
            c = c.replace("'", '').replace(',', '').strip()
            mm = re.search(r'\d{3,}', c)
            if c.startswith('–') or c in ('-', '—', ''): vals.append(None)
            elif mm: vals.append(int(mm.group()))
            else: vals.append(None)
        while vals and vals[0] is None and len(vals) > len(years): vals.pop(0)
        for y, v in zip(years, vals):
            if v: data.setdefault(name, {})[y] = v
    print('table years', years, file=sys.stderr)
json.dump(data, open('countries_prod.json', 'w'), indent=0)
print(len(data), sorted(data)[:200])
print(data.get('World')); print(data.get('Czech Republic')); print(data.get('Soviet Union'))
