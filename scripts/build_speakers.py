"""Odhad počtu rodilých mluvčích jazyků v čase (pro žebříček ve vrstvě Jazyky).

Každý jazyk = součet složek (dnešní země, podíl obyvatel, od roku, do roku); počty obyvatel zemí
jsou z data/popdensity.json (Gapminder, před rokem 1800 regionální odhady). Živé jazyky se nakonec
přepočítají tak, aby rok 2024 odpovídal dnešnímu počtu rodilých mluvčích (Ethnologue / Wikipedie).
Jde o hrubý odhad – před rokem 1800 velmi nejistý.

Použití: python3 scripts/build_speakers.py  → doplní "speakers" do data/layers/languages.json
"""
import json, math, os

ROOT = os.path.join(os.path.dirname(__file__), "..")
PD = json.load(open(os.path.join(ROOT, "data", "popdensity.json")))
CI = {c: i for i, c in enumerate(PD["codes"])}
NOW = 2024
INF = 99999

# název, dnešní počet rodilých mluvčích v milionech (None = vymřelý / bez kalibrace), složky "země:podíl@od-do"
L = [
    ("Čínština (všechny varianty)", 1340, "chn:.6@-1500..-200 chn:.92@-200 twn:.97@1650 hkg:.95@-200 sgp:.75@1850 mys:.23@1850 tha:.1@1800 idn:.012@1700 usa:.009@1970"),
    ("Španělština", 485, "esp:.75@900 mex:.2@1600..1800 mex:.9@1800 col:.3@1600..1800 col:.98@1800 arg:.3@1600..1800 arg:.97@1800 per:.2@1600..1800 per:.8@1800 ven:.3@1600..1800 ven:.97@1800 chl:.3@1600..1800 chl:.97@1800 ecu:.3@1600..1800 ecu:.9@1800 gtm:.2@1600..1800 gtm:.6@1800 cub:.9@1600 bol:.2@1600..1800 bol:.6@1800 dom:.95@1700 hnd:.95@1800 pry:.5@1800 slv:.95@1800 nic:.9@1800 cri:.95@1800 pan:.8@1800 ury:.95@1800 usa:.02@1850..1970 usa:.13@1970 gnq:.6@1900"),
    ("Angličtina", 380, "gbr:.6@600..1100 gbr:.9@1100 irl:.15@1600..1850 irl:.95@1850 usa:.5@1650..1800 usa:.8@1800 can:.55@1760 aus:.9@1800 nzl:.9@1850 zaf:.08@1820 jam:.9@1700"),
    ("Arabština", 380, "sau:.9@-500 yem:.95@-500 are:.9@600 kwt:.9@600 omn:.9@600 qat:.9@600 bhr:.9@600 jor:.95@700 syr:.85@700 irq:.75@700 lbn:.9@700 pse:.95@700 isr:.2@700 egy:.3@700..1200 egy:.9@1200 lby:.95@900 tun:.95@900 dza:.7@900 mar:.6@900 sdn:.6@900 mrt:.8@1500 tcd:.1@1700"),
    ("Hindština", 345, "ind:.44@1000"),
    ("Bengálština", 237, "bgd:.97@1000 ind:.08@1000"),
    ("Portugalština", 236, "prt:.95@1000 bra:.3@1600..1800 bra:.98@1800 ago:.4@1975 moz:.15@1975"),
    ("Ruština", 148, "rus:.6@1300..1700 rus:.8@1700 ukr:.25@1800 blr:.3@1900 kaz:.3@1900"),
    ("Japonština", 123, "jpn:.99@300"),
    ("Pandžábština", 150, "pak:.39@1000 ind:.025@1000"),
    ("Vietnamština", 86, "vnm:.4@900..1700 vnm:.86@1700"),
    ("Turečtina", 82, "tur:.3@1100..1453 tur:.8@1453 cyp:.2@1600"),
    ("Maráthština", 83, "ind:.068@1000"),
    ("Telugština", 83, "ind:.066@600"),
    ("Korejština", 81, "kor:.99@300 prk:.99@300"),
    ("Malajština a indonéština", 80, "idn:.15@700 mys:.5@700 brn:.66@700"),
    ("Tamilština", 79, "ind:.057@-300 lka:.18@-300 sgp:.03@1850 mys:.06@1850"),
    ("Němčina", 76, "deu:.95@800 aut:.95@900 che:.63@900 cze:.3@1300..1945 pol:.08@1300..1945"),
    ("Francouzština", 74, "fra:.5@900..1850 fra:.9@1850 bel:.4@900 che:.22@900 can:.22@1700 hti:.05@1800"),
    ("Perština", 72, "irn:.6@-550 afg:.35@-550 tjk:.8@-550"),
    ("Urdština", 70, "pak:.07@1600 ind:.04@1600"),
    ("Javánština", 68, "idn:.35@800"),
    ("Italština", 64, "ita:.95@600 che:.08@600"),
    ("Hauština", 58, "nga:.25@1000 ner:.5@1000"),
    ("Gudžarátština", 57, "ind:.045@1100"),
    ("Paštština", 50, "afg:.45@1000 pak:.15@1000"),
    ("Jorubština", 46, "nga:.2@1000 ben:.12@1000"),
    ("Kannadština", 44, "ind:.035@600"),
    ("Polština", 40, "pol:.9@1000"),
    ("Oromština", 37, "eth:.35@1500 ken:.01@1500"),
    ("Malajálamština", 37, "ind:.027@900"),
    ("Urijština", 37, "ind:.028@1100"),
    ("Amharština", 35, "eth:.3@1300"),
    ("Barmština", 33, "mmr:.65@1100"),
    ("Uzbečtina", 33, "uzb:.8@1500"),
    ("Sundánština", 32, "idn:.13@1000"),
    ("Igboština", 31, "nga:.16@1000"),
    ("Ukrajinština", 30, "ukr:.7@1300"),
    ("Tagalog (filipínština)", 29, "phl:.25@1000"),
    ("Berberské jazyky", 30, "mar:.9@-1000..700 dza:.8@-1000..700 tun:.6@-1000..700 lby:.7@-1000..700 mar:.35@700 dza:.25@700"),
    ("Kurdština", 26, "irq:.17@1000 tur:.17@1000 irn:.1@1000 syr:.09@1000"),
    ("Nizozemština", 25, "nld:.95@1200 bel:.58@1200 sur:.6@1900"),
    ("Malgaština", 25, "mdg:.95@800"),
    ("Rumunština", 24, "rou:.85@1000 mda:.75@1000"),
    ("Ázerbájdžánština", 24, "aze:.9@1100 irn:.18@1100"),
    ("Somálština", 22, "som:.85@1000 eth:.06@1000 dji:.6@1000 ken:.06@1000"),
    ("Thajština", 21, "tha:.4@1300"),
    ("Nepálština", 19, "npl:.45@1300 ind:.002@1300"),
    ("Sinhálština", 17, "lka:.75@-300"),
    ("Khmerština", 17, "khm:.95@600 tha:.02@600 vnm:.01@600"),
    ("Svahilština", 16, "tza:.05@1000 ken:.02@1000"),
    ("Srbochorvatština", 16, "srb:.85@700 hrv:.95@700 bih:.95@700 mne:.9@700"),
    ("Maďarština", 13, "hun:.97@900 rou:.06@1000 svk:.09@1000 srb:.03@1000"),
    ("Řečtina", 13, "grc:.95@-1500 cyp:.8@-1000 tur:.35@-300..1453 tur:.05@1453..1923 egy:.04@-300..640 ita:.06@-700..-100"),
    ("Kazaština", 13, "kaz:.6@1500"),
    ("Zulština", 13, "zaf:.24@1800"),
    ("Čeština", 10.7, "cze:.7@900..1945 cze:.96@1945"),
    ("Švédština", 10, "swe:.9@1100 fin:.05@1200"),
    ("Bulharština", 7.5, "bgr:.85@700"),
    ("Kečuánština", 7.2, "per:.5@600..1400 per:.8@1400..1600 per:.4@1600..1900 per:.13@1900 bol:.4@1400..1900 bol:.18@1900 ecu:.1@1400"),
    ("Guaraní", 6.5, "pry:.75@1000"),
    ("Mayské jazyky", 6, "gtm:.6@-1000 mex:.15@-500..1500 mex:.05@1500"),
    ("Dánština", 6, "dnk:.95@1100"),
    ("Mongolština", 6, "mng:.9@1100 chn:.004@1100"),
    ("Finština", 5, "fin:.9@1000"),
    ("Slovenština", 5, "svk:.85@1000"),
    ("Norština", 5, "nor:.95@1100"),
    ("Hebrejština", 5, "isr:.7@-1200..200 pse:.5@-1200..200 isr:.55@1930"),
    ("Katalánština", 4.1, "esp:.09@1000"),
    ("Nahuatl", 1.7, "mex:.5@1300..1550 mex:.2@1550..1800 mex:.02@1800"),
    ("Keltské jazyky", None, "fra:.8@-500..100 gbr:.9@-500..600 irl:.95@-500..1600 irl:.5@1600..1850 irl:.03@1850 gbr:.03@600"),
    ("Jidiš", None, "pol:.1@1500..1939 ukr:.05@1700..1939 blr:.1@1700..1939 ltu:.08@1700..1939 rou:.04@1700..1939 usa:.015@1900..1950 usa:.0005@1950 isr:.03@1950"),
    # vymřelé jazyky
    ("Latina", None, "ita:.8@-500..-200 ita:.95@-200..600 esp:.7@1..600 prt:.7@1..600 fra:.7@1..600 rou:.6@100..600"),
    ("Egyptština a koptština", None, "egy:.95@-3000..700 egy:.6@700..1200 egy:.1@1200..1400"),
    ("Aramejština", None, "syr:.5@-1100..-700 syr:.85@-700..800 irq:.6@-700..800 lbn:.7@-700..800 isr:.6@-700..800 pse:.6@-700..800 jor:.6@-700..800"),
    ("Akkadština", None, "irq:.85@-2400..-600"),
    ("Sumerština", None, "irq:.4@-3000..-1900"),
    ("Chetitština", None, "tur:.25@-1700..-1180"),
    ("Féničtina a punština", None, "lbn:.8@-1200..-100 tun:.4@-800..-146"),
    ("Etruština", None, "ita:.25@-800..-100"),
    ("Prákrty a sanskrt (staroindické jazyky)", None, "ind:.75@-1500..1000 pak:.6@-1500..1000 bgd:.6@-1500..1000"),
]


def parse(spec):
    out = []
    for part in spec.split():
        c, rest = part.split(":")
        sh, rng = rest.split("@")
        a, b = (rng.split("..") + [str(INF)])[:2]
        out.append((c, float(sh), int(a), int(b)))
    return out


def pop(c, y):  # v milionech
    Y = PD["years"]; s = PD["pop"][CI[c]] if isinstance(PD["pop"], list) else PD["pop"][c]
    if y <= Y[0]: return s[0] / 1000
    if y >= Y[-1]: return s[-1] / 1000
    lo = max(i for i in range(len(Y)) if Y[i] <= y); hi = lo + 1
    f = (y - Y[lo]) / (Y[hi] - Y[lo]); a, b = s[lo], s[hi]
    v = a * (b / a) ** f if a > 0 and b > 0 else a + (b - a) * f
    return v / 1000


def main():
    years = list(range(-3000, 1700, 50)) + list(range(1700, 2021, 10)) + [NOW]
    langs_path = os.path.join(ROOT, "data", "layers", "languages.json")
    lay = json.load(open(langs_path))
    items = lay["items"]
    out = []
    for name, target, spec in L:
        comps = parse(spec)
        bad = [c for c, *_ in comps if c not in CI]
        assert not bad, (name, bad)
        ser = [sum(sh * pop(c, y) for c, sh, a, b in comps if a <= y < b) for y in years]
        if target:
            k = target / ser[-1]
            ser = [v * k for v in ser]
        # odkaz na bod ve vrstvě: položka, jejíž název začíná prvním slovem jazyka
        key = name.split()[0].split("(")[0].lower()[:7]
        it = next((i["n"] for i in items if i["n"].lower().startswith(key)), None)
        out.append({"n": name, "it": it, "s": [round(v, 3) for v in ser]})
        print(f"{name:42s} 1:{ser[years.index(1)] if 1 in years else 0:7.1f}  1500:{ser[years.index(1500)]:7.1f}  1900:{ser[years.index(1900)]:7.1f}  2024:{ser[-1]:7.1f}  bod: {it}")
    lay["speakers"] = {"years": years, "langs": out,
                       "note": "Hrubý odhad rodilých mluvčích: podíl mluvčích v dnešních zemích × odhad počtu obyvatel; živé jazyky dorovnané na dnešní počty (Ethnologue, Wikipedie). Před rokem 1800 velmi nejisté."}
    json.dump(lay, open(langs_path, "w"), ensure_ascii=False, separators=(",", ":"))


if __name__ == "__main__":
    main()
