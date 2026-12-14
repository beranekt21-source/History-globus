"""Doplní české překlady do data/events.json a data/extracts.json.

Wikidata u mnoha událostí nemají český název ani popis, proto je překládáme
ručně. Překlady jsou v adresáři scripts/preklady/ jako TSV (anglicky<TAB>česky);
"-" místo překladu znamená, že položka do aplikace nepatří a vyřadí se.
Úryvky z anglické Wikipedie (u událostí bez českého článku) překládá
uryvky.tsv ve tvaru QID<TAB>český text.

Použití: python3 scripts/apply_translations.py   (spouštět po build_events.py)
"""
import json, os, re

ROOT = os.path.join(os.path.dirname(__file__), "..")
P = os.path.join(os.path.dirname(__file__), "preklady")


def load(name):
    out = {}
    path = os.path.join(P, name)
    if not os.path.exists(path):
        return out
    for line in open(path, encoding="utf-8"):
        line = line.rstrip("\n")
        if "\t" in line:
            a, b = line.split("\t", 1)
            out[a] = b
    return out


# Popisy, které prozrazují, že položka není historická událost.
NOT_EVENT = re.compile(r"^(seznam|kategorie) na projektech Wikimedia", re.I)

names = load("nazvy_udalosti.tsv")
descs = load("popisy_udalosti.tsv")

path = os.path.join(ROOT, "data", "events.json")
evs = json.load(open(path, encoding="utf-8"))
out, n_name, n_desc, dropped = [], 0, 0, 0
for e in evs:
    m = re.match(r"^(Vznik: |Zánik: )?(.*)$", e[2])
    pre, base = m.group(1) or "", m.group(2)
    if base in names:
        if names[base] == "-":
            dropped += 1
            continue
        e[2] = pre + names[base]
        n_name += 1
    if e[10] in descs:
        if descs[e[10]] == "-":
            dropped += 1
            continue
        e[10] = descs[e[10]]
        n_desc += 1
    if NOT_EVENT.match(e[10]):
        dropped += 1
        continue
    out.append(e)

with open(path, "w", encoding="utf-8") as f:
    f.write("[\n" + ",\n".join(json.dumps(e, ensure_ascii=False) for e in out) + "\n]\n")
print(f"názvy {n_name}, popisy {n_desc}, vyřazeno {dropped}, celkem {len(out)}")

# Přeložené úryvky z anglické Wikipedie
ex_path = os.path.join(ROOT, "data", "extracts.json")
if os.path.exists(ex_path):
    exs = json.load(open(ex_path, encoding="utf-8"))
    tr = load("uryvky.tsv")
    n_ex = 0
    for qid, text in tr.items():
        if qid in exs and exs[qid] != text:
            exs[qid] = text
            n_ex += 1
    with open(ex_path, "w", encoding="utf-8") as f:
        json.dump(exs, f, ensure_ascii=False)
    print(f"úryvky přeloženy: {n_ex} (v souboru {len(tr)})")
