"""Odhad počtu věřících náboženství v čase (pro žebříček ve vrstvě Náboženství).

Stejný postup jako build_speakers.py: náboženství = součet složek (dnešní země, podíl obyvatel,
od roku..do roku) × odhad počtu obyvatel země; dnešní hodnoty dorovnané na odhady Pew Research
Center (2020, přepočteno na 2024). Hrubý odhad, před rokem 1800 velmi nejistý.

Použití: python3 scripts/build_believers.py  → doplní "believers" do data/layers/religions.json
"""
import json, os, sys

sys.path.insert(0, os.path.dirname(__file__))
from build_speakers import parse, pop, CI, NOW, ROOT  # noqa: E402

AFR = "nga cod eth tza ken uga gha moz mdg cmr civ ago zmb mwi zwe bfa mli ner sen tcd gin rwa bdi ben tgo sle lbr caf cog gab ssd som".split()
LATAM = "mex bra col per arg ven chl ecu gtm cub bol dom hnd pry slv nic cri pan ury".split()

def each(codes, spec):
    return " ".join(f"{c}:{spec}" for c in codes)

# název, dnešní počet v milionech (None = bez kalibrace), položka ve vrstvě, složky
R = [
    ("Křesťanství", 2380, "Jeruzalém – první křesťané",
     "isr:.1@50..300 isr:.5@300..700 isr:.02@700 syr:.1@100..300 syr:.8@300..700 syr:.4@700..1200 syr:.1@1200 lbn:.8@300..700 lbn:.4@700 "
     "tur:.1@100..300 tur:.9@300..1100 tur:.5@1100..1453 tur:.1@1453..1923 grc:.1@60..300 grc:.95@300 ita:.1@100..300 ita:.95@300 "
     "egy:.1@100..300 egy:.9@300..700 egy:.4@700..1200 egy:.1@1200 tun:.5@200..700 dza:.4@200..700 irq:.1@300..1300 "
     "esp:.9@400..711 esp:.3@711..1250 esp:.95@1250 prt:.9@400..711 prt:.3@711..1250 prt:.95@1250 fra:.9@450..1950 fra:.6@1950 "
     "gbr:.9@600..1990 gbr:.5@1990 irl:.95@450 bel:.9@600 che:.9@600 deu:.9@800..1990 deu:.55@1990 aut:.9@800 nld:.9@800..1980 nld:.45@1980 "
     "cze:.9@950..1950 cze:.25@1950 svk:.9@950 hun:.9@1000 pol:.9@1000 hrv:.9@900 srb:.9@900 bgr:.9@870 rou:.9@900 mda:.9@900 "
     "dnk:.9@1050..1990 dnk:.75@1990 nor:.9@1050..1990 nor:.7@1990 swe:.9@1100..1990 swe:.6@1990 fin:.9@1200 ltu:.9@1400 lva:.9@1250 est:.9@1250..1950 est:.3@1950 "
     "rus:.85@1000..1917 rus:.2@1917..1991 rus:.7@1991 ukr:.9@1000..1917 ukr:.2@1917..1991 ukr:.85@1991 blr:.9@1000..1917 blr:.2@1917..1991 blr:.75@1991 "
     "arm:.9@301 geo:.9@330 eth:.6@350 cyp:.8@100 "
     + each(LATAM, ".9@1560") + " usa:.8@1650..1990 usa:.68@1990 can:.7@1700 aus:.9@1800..1990 aus:.55@1990 nzl:.9@1850..1990 nzl:.5@1990 phl:.9@1600 "
     "nga:.1@1900..1950 nga:.45@1950 cod:.2@1900..1950 cod:.9@1950 zaf:.6@1850..1950 zaf:.8@1950 ago:.5@1900..1950 ago:.9@1950 "
     + each("ken uga gha cmr mdg zmb mwi zwe tza moz rwa bdi caf cog gab ssd".split(), ".7@1950") +
     " kor:.3@1950 chn:.05@1990 ind:.023@1500 idn:.1@1950 lbn:.4@1200 png:.9@1950"),
    ("Islám", 2000, "Mekka – počátek islámu",
     "sau:.9@630 yem:.95@630 are:.95@640 kwt:.95@640 omn:.95@640 qat:.95@640 bhr:.95@640 irq:.7@640..1300 irq:.95@1300 "
     "syr:.5@640..1200 syr:.9@1200 jor:.8@700..1200 jor:.95@1200 pse:.8@700 egy:.5@700..1200 egy:.9@1200 "
     "lby:.6@700..900 lby:.98@900 tun:.6@700..900 tun:.98@900 dza:.6@700..900 dza:.98@900 mar:.6@700..900 mar:.98@900 "
     "irn:.4@650..900 irn:.98@900 afg:.9@900 pak:.3@900..1200 pak:.96@1200 bgd:.3@1300..1700 bgd:.9@1700 ind:.12@1200..1947 ind:.14@1947 "
     "idn:.3@1400..1600 idn:.87@1600 mys:.6@1450 brn:.7@1450 tur:.3@1100..1453 tur:.7@1453..1923 tur:.98@1923 "
     "aze:.9@700 uzb:.9@900 tkm:.9@900 tjk:.9@900 kgz:.9@900 kaz:.7@1500 alb:.6@1500 bih:.5@1500 esp:.5@711..1250 esp:.1@1250..1500 "
     "mli:.3@1100..1800 mli:.9@1800 sen:.3@1100..1800 sen:.9@1800 gin:.3@1100..1800 gin:.85@1800 ner:.3@1100..1800 ner:.95@1800 "
     "nga:.3@1800..1900 nga:.5@1900 sdn:.7@1500 som:.99@1000 eth:.3@1500 mrt:.99@1100 tcd:.5@1800 chn:.02@1300 rus:.1@1500 "
     "fra:.08@1980 deu:.06@1990 gbr:.05@1990"),
    ("Bez vyznání", 1900, None,
     "chn:.5@1950..1980 chn:.52@1980 cze:.7@1950 jpn:.55@1950 rus:.7@1917..1991 rus:.15@1991 ukr:.7@1917..1991 ukr:.1@1991 "
     "blr:.7@1917..1991 blr:.2@1991 fra:.3@1950 gbr:.4@1990 deu:.4@1990 nld:.5@1980 swe:.35@1990 nor:.3@1990 dnk:.2@1990 est:.6@1950 "
     "usa:.05@1950..1990 usa:.25@1990 kor:.45@1950 prk:.7@1950 vnm:.3@1950 aus:.35@1990 can:.25@1990 nzl:.4@1990"),
    ("Hinduismus", 1200, "Gangská nížina",
     "ind:.7@-1500..-300 ind:.6@-300..600 ind:.8@600..1200 ind:.7@1200..1947 ind:.8@1947 npl:.9@300..1950 npl:.81@1950 "
     "bgd:.7@600..1300 bgd:.3@1300..1947 bgd:.09@1947 pak:.7@-1500..900 pak:.2@900..1947 pak:.02@1947 lka:.15@1000 "
     "idn:.5@500..1400 idn:.02@1400 khm:.5@400..1200 mus:.5@1850"),
    ("Čínská lidová náboženství (taoismus, konfucianismus)", 430, None,
     "chn:.9@-1500..-500 chn:.7@-500..1950 chn:.3@1950..1980 chn:.22@1980 twn:.4@1700 vnm:.3@900..1950 vnm:.45@1950 hkg:.3@1850 sgp:.1@1850"),
    ("Buddhismus", 325, "Bódhgaja – Buddhovo osvícení",
     "ind:.2@-300..600 ind:.02@600..1200 chn:.25@500..1950 chn:.1@1950..1980 chn:.18@1980 jpn:.5@600..1950 jpn:.36@1950 "
     "kor:.5@400..1400 kor:.2@1400..1950 kor:.15@1950 vnm:.5@900..1950 vnm:.15@1950 tha:.95@1200 mmr:.9@1050 khm:.95@1300 "
     "lka:.7@-200 lao:.66@1350 mng:.9@1600 btn:.75@800 npl:.1@-300 twn:.3@1700 afg:.5@100..800 pak:.2@-200..800 idn:.2@600..1400"),
    ("Tradiční africká a domorodá náboženství", None, None,
     each(AFR, ".9@-500..1800") + " " + each(AFR, ".5@1800..1950") + " " + each(AFR, ".05@1950") + " "
     + each(LATAM, ".95@-1000..1560") + " " + each(LATAM, ".02@1560") +
     " usa:.95@-1000..1650 can:.95@-1000..1700 aus:.95@-1000..1800 nzl:.95@1300..1850 png:.9@-1000..1950 png:.05@1950 phl:.8@-500..1600 idn:.4@-500..500"),
    ("Sikhismus", 26, None, "ind:.015@1500..1947 ind:.017@1947 pak:.03@1500..1947"),
    ("Judaismus", 15, "Izrael a Judsko",
     "isr:.9@-1000..70 isr:.1@70..300 pse:.5@-1000..70 egy:.04@-300..115 irq:.05@-586..1950 esp:.03@300..1492 "
     "deu:.01@900..1350 cze:.01@1000..1942 pol:.1@1300..1939 ukr:.05@1700..1939 blr:.1@1700..1939 ltu:.08@1700..1939 rou:.04@1700..1939 "
     "rus:.02@1800..1950 usa:.02@1880 isr:.74@1948 fra:.007@1950 gbr:.004@1900"),
    ("Bahá'í", 8, None, "irn:.005@1860 ind:.002@1900 usa:.0015@1950"),
    ("Šintoismus", None, None, "jpn:.45@600..1945 jpn:.03@1945"),
    ("Džinismus", 4.5, None, "ind:.01@-500..1900 ind:.004@1900"),
    ("Zoroastrismus", None, "Írán", "irn:.5@-1000..-600 irn:.9@-600..650 irn:.5@650..900 irn:.1@900..1100 irn:.002@1100 afg:.5@-500..700 uzb:.6@-500..750 tjk:.6@-500..750 ind:.0001@900"),
    # starověká náboženství
    ("Staroegyptské náboženství", None, None, "egy:.95@-3000..300 egy:.4@300..400"),
    ("Mezopotámská náboženství", None, None, "irq:.9@-3000..100 syr:.6@-2500..-500"),
    ("Řecké a římské náboženství", None, None,
     "grc:.95@-1500..380 ita:.9@-700..380 tur:.6@-500..380 egy:.3@-300..380 esp:.7@-100..400 fra:.7@-50..400 tun:.5@-146..400"),
    ("Evropské pohanství (keltské, germánské, slovanské…)", None, None,
     "gbr:.9@-800..650 fra:.9@-800..-50 irl:.95@-800..450 deu:.95@-800..800 nld:.9@-500..800 dnk:.95@-800..1050 nor:.95@-800..1050 swe:.95@-800..1100 "
     "fin:.95@-500..1200 pol:.95@500..1000 cze:.95@500..950 svk:.95@500..950 rus:.9@500..1000 ukr:.9@500..1000 blr:.9@500..1000 ltu:.95@500..1400 lva:.95@500..1250 est:.95@500..1250"),
]


def main():
    years = list(range(-3000, 1700, 50)) + list(range(1700, 2021, 10)) + [NOW]
    path = os.path.join(ROOT, "data", "layers", "religions.json")
    lay = json.load(open(path))
    names = {i["n"] for i in lay["items"]}
    out = []
    for name, target, it, spec in R:
        comps = parse(spec)
        bad = [c for c, *_ in comps if c not in CI]
        assert not bad, (name, bad)
        assert it is None or it in names, (name, it)
        ser = [sum(sh * pop(c, y) for c, sh, a, b in comps if a <= y < b) for y in years]
        if target:
            k = target / ser[-1]
            ser = [v * k for v in ser]
        out.append({"n": name, "it": it, "s": [round(v, 3) for v in ser]})
    for y in [-1000, 0, 500, 1000, 1500, 1800, 1900, 2024]:
        i = min(range(len(years)), key=lambda k: abs(years[k] - y))
        top = sorted(((o["s"][i], o["n"]) for o in out), reverse=True)[:6]
        print(years[i], " | ".join(f"{n} {v:.0f}" for v, n in top if v > 0))
    lay["believers"] = {"years": years, "rels": out}
    json.dump(lay, open(path, "w"), ensure_ascii=False, separators=(",", ":"))


if __name__ == "__main__":
    main()
