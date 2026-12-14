"""Stáhne krátké úryvky (první 2–3 věty) z Wikipedie pro nejvýznamnější události.

Použití: python3 scripts/fetch_extracts.py [počet] [výstupní_soubor]
Výstup: data/extracts.json  {"Q123": "text", ...}
"""
import json, os, sys, time, urllib.parse, urllib.request

UA = "HistoryGlobus/0.1 (educational globe of history; github.com/beranekt21-source/History-globus)"
ROOT = os.path.join(os.path.dirname(__file__), "..")
N = int(sys.argv[1]) if len(sys.argv) > 1 else 4000
events = json.load(open(os.path.join(ROOT, "data", "events.json")))[:N]


def fetch(lang, titles):
    q = {"action": "query", "prop": "extracts", "exintro": 1, "explaintext": 1,
         "exsentences": 3, "exlimit": "max", "redirects": 1, "format": "json",
         "titles": "|".join(titles)}
    url = f"https://{lang}.wikipedia.org/w/api.php?" + urllib.parse.urlencode(q)
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=60) as r:
        d = json.load(r)["query"]
    back = {}
    for n in d.get("normalized", []) + d.get("redirects", []):
        back[n["to"]] = back.get(n["from"], n["from"])
    out = {}
    for p in d.get("pages", {}).values():
        t = p.get("title"); ex = (p.get("extract") or "").strip()
        if ex:
            out[back.get(t, t)] = ex[:600]
    return out


OUT = sys.argv[2] if len(sys.argv) > 2 else os.path.join(ROOT, "data", "extracts.json")
try:
    res = json.load(open(OUT))  # pokračuje tam, kde minule skončil
except Exception:
    res = {}
for lang, idx in (("cs", 11), ("en", 12)):
    todo = [e for e in events if e[idx] and e[0] not in res]
    for i in range(0, len(todo), 20):
        chunk = todo[i:i + 20]
        got = {}
        for attempt in range(6):
            try:
                got = fetch(lang, [e[idx] for e in chunk]); break
            except Exception as ex:
                print("chyba", ex, "– čekám", flush=True); time.sleep(20 * (attempt + 1))
        for e in chunk:
            if e[idx] in got:
                res[e[0]] = got[e[idx]]
        if (i // 20) % 10 == 0:
            json.dump(res, open(OUT, "w"), ensure_ascii=False)
            print(lang, i, "/", len(todo), "celkem", len(res), flush=True)
        time.sleep(2)
    print(lang, "hotovo, celkem", len(res), flush=True)
json.dump(res, open(OUT, "w"), ensure_ascii=False)
