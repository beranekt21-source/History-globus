"""Stáhne historické události z Wikidat (SPARQL) a uloží surová data.

Použití: python3 scripts/fetch_events.py <výstupní_adresář>
Každá kategorie se ukládá zvlášť do raw_<klíč>.json.
"""
import json, sys, time, urllib.parse, urllib.request, os

ENDPOINT = "https://query.wikidata.org/sparql"
UA = "HistoryGlobus/0.1 (educational globe of history; github.com/beranekt21-source/History-globus)"

# klíč: (kategorie v aplikaci, třída Wikidat, min. počet jazykových verzí, vlastnost data)
CLASSES = {
    "battle":     ("war",      "Q178561",  12, "event"),
    "siege":      ("war",      "Q188055",  12, "event"),
    "war":        ("war",      "Q198",     12, "event"),
    "conflict":   ("war",      "Q180684",  15, "event"),
    "rebellion":  ("politics", "Q124734",  10, "event"),
    "revolution": ("politics", "Q10931",   10, "event"),
    "treaty":     ("politics", "Q131569",  12, "event"),
    "assassin":   ("politics", "Q3882219", 12, "event"),
    # u širokých tříd hledáme jen přímé instance (strom podtříd je příliš velký)
    "state":      ("politics", "=Q3024240 Q48349 Q417175 Q1250464 Q28171280", 25, "state"),
    "epidemic":   ("disaster", "Q3241045", 8,  "event"),
    "earthquake": ("disaster", "Q7944",    12, "event"),
    "eruption":   ("disaster", "Q7692360", 8,  "event"),
    "famine":     ("disaster", "Q168247",  8,  "event"),
    "massacre":   ("disaster", "Q3199915", 15, "event"),
    "expedition": ("explore",  "Q2401485", 10, "event"),
    "council":    ("culture",  "Q51041800",8,  "event"),
    "university": ("culture",  "=Q3918 Q875538 Q902104 Q62078547", 40, "inception"),
    "structure":  ("culture",  "=Q2977 Q16560 Q23413 Q44539 Q12516 Q32815 Q16970 Q12518 Q839954 Q4989906 Q1081138 Q570116 Q12280 Q57821 Q842402", 60, "inception"),
}

DATE_PATTERNS = {
    "event": """
      OPTIONAL { ?item p:P585/psv:P585 [ wikibase:timeValue ?date ; wikibase:timePrecision ?prec ] }
      OPTIONAL { ?item p:P580/psv:P580 [ wikibase:timeValue ?start ; wikibase:timePrecision ?sprec ] }
      OPTIONAL { ?item wdt:P582 ?end }
      FILTER(BOUND(?date) || BOUND(?start))
    """,
    "state": """
      ?item p:P571/psv:P571 [ wikibase:timeValue ?start ; wikibase:timePrecision ?sprec ] .
      OPTIONAL { ?item wdt:P576 ?end }
    """,
    "inception": """
      ?item p:P571/psv:P571 [ wikibase:timeValue ?date ; wikibase:timePrecision ?prec ] .
    """,
}

def run(q):
    data = urllib.parse.urlencode({"query": q}).encode()
    req = urllib.request.Request(ENDPOINT, data=data, headers={
        "Accept": "application/sparql-results+json", "User-Agent": UA,
        "Content-Type": "application/x-www-form-urlencoded"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.load(r)["results"]["bindings"]


def query_split(cls, minsl, kind):
    """Pro široké třídy: nejdřív najde položky (po jednotlivých třídách), pak dotáhne podrobnosti."""
    ids = set()
    for c in cls[1:].split():
        rows = run(f"SELECT ?item WHERE {{ ?item wdt:P31 wd:{c} ; wikibase:sitelinks ?sl . FILTER(?sl >= {minsl}) }}")
        ids |= {r["item"]["value"].rsplit("/", 1)[1] for r in rows}
        time.sleep(1)
    ids = sorted(ids)
    out = []
    for i in range(0, len(ids), 150):
        vals = " ".join("wd:" + x for x in ids[i:i + 150])
        out += query(f"={' '.join(ids[i:i + 150])}", minsl, kind, items=vals)
        time.sleep(1)
    return out


def query(cls, minsl, kind, items=None):
    if items:
        match = None
    elif cls.startswith("="):
        vals = " ".join("wd:" + c for c in cls[1:].split())
        match = f"VALUES ?c {{ {vals} }} ?item wdt:P31 ?c ; wikibase:sitelinks ?sl ."
    else:
        match = f"?item wdt:P31/wdt:P279* wd:{cls} ; wikibase:sitelinks ?sl ."
    if kind == "state":  # u států stačí hlavní město; víc vazeb dotaz zahltí
        extra = "OPTIONAL { ?item wdt:P36/wdt:P625 ?capCoord }"
    else:
        extra = ("OPTIONAL { ?item wdt:P276/wdt:P625 ?locCoord }\n"
                 "  OPTIONAL { ?item wdt:P17/wdt:P625 ?ctyCoord }")
    if match is None:
        head = f"VALUES ?item {{ {items} }} ?item wikibase:sitelinks ?sl ."
    else:
        head = f"{{ SELECT DISTINCT ?item ?sl WHERE {{ {match} FILTER(?sl >= {minsl}) }} }}"
    q = f"""
SELECT ?item ?sl ?date ?prec ?start ?sprec ?end ?coord ?locCoord ?capCoord ?ctyCoord ?csLabel ?enLabel ?csDesc ?enDesc ?csTitle ?enTitle WHERE {{
  {head}
  {DATE_PATTERNS[kind]}
  OPTIONAL {{ ?item wdt:P625 ?coord }}
  {extra}
  OPTIONAL {{ ?item rdfs:label ?csLabel FILTER(LANG(?csLabel)="cs") }}
  OPTIONAL {{ ?item rdfs:label ?enLabel FILTER(LANG(?enLabel)="en") }}
  OPTIONAL {{ ?item schema:description ?csDesc FILTER(LANG(?csDesc)="cs") }}
  OPTIONAL {{ ?item schema:description ?enDesc FILTER(LANG(?enDesc)="en") }}
  OPTIONAL {{ ?cs schema:about ?item ; schema:isPartOf <https://cs.wikipedia.org/> ; schema:name ?csTitle }}
  OPTIONAL {{ ?en schema:about ?item ; schema:isPartOf <https://en.wikipedia.org/> ; schema:name ?enTitle }}
}}"""
    return run(q)

if __name__ == "__main__":
    out = sys.argv[1]
    only = sys.argv[2:] or list(CLASSES)
    os.makedirs(out, exist_ok=True)
    for key in only:
        cat, cls, minsl, kind = CLASSES[key]
        for attempt in range(3):
            try:
                t = time.time()
                rows = (query_split if cls.startswith("=") else query)(cls, minsl, kind)
                json.dump({"cat": cat, "key": key, "rows": rows},
                          open(f"{out}/raw_{key}.json", "w"))
                print(f"{key}: {len(rows)} řádků za {time.time()-t:.0f} s", flush=True)
                break
            except Exception as e:
                print(f"{key}: chyba {e}", flush=True)
                time.sleep(10)
        time.sleep(2)
