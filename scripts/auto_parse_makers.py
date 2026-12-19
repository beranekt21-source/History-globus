import re, json
t = open('manuf.txt').read()
t = re.sub(r'<ref[^>]*/>', '', t); t = re.sub(r'<ref[^>]*>.*?</ref>', '', t, flags=re.S)
t = re.sub(r'\{\{efn[^{}]*(\{\{[^{}]*\}\}[^{}]*)*\}\}', '', t)
data = {}; country = {}
secs = re.split(r'\n(===?[^=\n]+===?)\n', t)
cur = None
for part in secs:
    if part.startswith('=='): cur = part.strip('= '); continue
    for tab in re.findall(r'\{\|.*?\n\|\}', part, flags=re.S):
        rows = re.split(r'\n\|-[^\n]*\n', tab)
        hdr = rows[0] + ('\n' + rows[1] if len(rows) > 1 and rows[1].lstrip().startswith('!') else '')
        hy = [int(y) for y in re.findall(r'\((\d{4})\)', hdr)] or [int(y) for y in re.findall(r'\b((?:19|20)\d\d)\b', hdr)]
        sy = [int(y) for y in re.findall(r'(?:19|20)\d\d', cur or '')]
        years = hy if len(hy) >= 2 else (hy or sy[:1])
        for r in rows[1:]:
            if r.lstrip().startswith('!'): continue
            links = re.findall(r'\[\[([^\]|]+)(?:\|([^\]]+))?\]\]', r)
            if not links: continue
            name = (links[0][1] or links[0][0]).strip()
            cells = [c for c in re.split(r'\|\||\n\|', r)]
            nums = []
            for c in cells:
                c2 = re.sub(r'style="[^"]*"\s*\|', '', c).replace(',', '').replace("'", '').strip()
                if re.fullmatch(r'\d{5,}', c2): nums.append(int(c2))
            if not nums: continue
            cn = re.search(r'text-align:left;"\s*\|\s*([A-Z][A-Za-z .]+?)\s*(?:\n|$|\|)', r.split(']]', 1)[-1])
            if cn: country[name] = cn.group(1)
            if len(years) >= 2:
                for y, v in zip(years, nums): data.setdefault(name, {})[y] = max(v, data.get(name, {}).get(y, 0))
            elif years:
                data.setdefault(name, {})[years[0]] = nums[0]
json.dump({'data': data, 'country': country}, open('makers.json', 'w'), indent=0, ensure_ascii=False)
for n in sorted(data, key=lambda n: -max(data[n].values()))[:40]:
    print(n, '|', country.get(n), '|', dict(sorted(data[n].items())))
