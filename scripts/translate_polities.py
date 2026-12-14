"""Doplní české názvy států a území z historical-basemaps do data/names_cs.json.

Ruční slovník je v scripts/preklady/staty.tsv. Navíc se překládají přípony
typu "(UK)", "(France)" a "X culture". Názvy původních národů a kmenů
zůstávají v původním znění.
Použití: python3 scripts/translate_polities.py
"""
import glob, json, os, re

ROOT = os.path.join(os.path.dirname(__file__), "..")
NAMES = os.path.join(ROOT, "data", "names_cs.json")
names = json.load(open(NAMES, encoding="utf-8"))
manual = {}
for line in open(os.path.join(os.path.dirname(__file__), "preklady", "staty.tsv"), encoding="utf-8"):
    if "\t" in line:
        a, b = line.rstrip("\n").split("\t", 1)
        manual[a] = b

SUFFIX = {
    "UK": "Spojené království", "GB": "Spojené království", "Britain": "Spojené království",
    "British Raj": "Britská Indie", "France": "Francie", "FR": "Francie",
    "Portugal": "Portugalsko", "Spain": "Španělsko", "Italy": "Itálie", "IT": "Itálie",
    "Belgium": "Belgie", "Netherlands": "Nizozemsko", "Dutch": "Nizozemsko",
    "USA": "USA", "USSR": "SSSR", "Soviet": "SSSR", "RU": "Rusko", "Russia": "Rusko",
    "Danemark": "Dánsko", "Denmark": "Dánsko", "Austria": "Rakousko", "Germany": "Německo",
    "Japan": "Japonsko", "China": "Čína", "Egypt": "Egypt", "Sweden": "Švédsko",
    "Indian princely state": "indický knížecí stát", "Ottoman": "Osmanská říše",
    "Frech Lybia": "Francouzská Libye", "UK Lybia": "britská Libye",
}

found = set()
for f in glob.glob(os.path.join(ROOT, "data", "borders", "*.json")):
    t = json.load(open(f, encoding="utf-8"))
    for o in t["objects"].values():
        for g in o["geometries"]:
            pr = g.get("properties") or {}
            for key in ("NAME", "SUBJECTO", "n", "o"):  # n, o = cshapes.json
                if pr.get(key):
                    found.add(pr[key])


def tr(n):
    n = n.strip()
    if n in names:
        return names[n]
    if n in manual:
        return manual[n]
    m = re.match(r"^(.*?) \(([^()]+)\)$", n)
    if m and m.group(2) in SUFFIX:
        base = tr(m.group(1))
        if base:
            return f"{base} ({SUFFIX[m.group(2)]})"
        return f"{m.group(1)} ({SUFFIX[m.group(2)]})"
    m = re.match(r"^(.*) [Cc]ulture$", n)
    if m:
        return f"kultura {m.group(1)}"
    m = re.match(r"^(.*) [Cc]omplex$", n)
    if m:
        return f"komplex {m.group(1)}"
    return None


added = 0
for n in sorted(found):
    if n in names:
        continue
    t = tr(n)
    if t and t != n:
        names[n] = t
        added += 1
json.dump(names, open(NAMES, "w", encoding="utf-8"), ensure_ascii=False, indent=0, sort_keys=True)
print(f"přidáno {added}, celkem {len(names)}, beze změny {len(found) - len([n for n in found if n in names])}")
