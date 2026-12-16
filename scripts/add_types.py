"""Doplní do data/events.json přesnější druh události (15. sloupec, index do TYPES).

Druh se určí z vlastnosti P31 (instance of) ve Wikidatech (cache v scripts/cache/p31.json,
stažená dotazem SELECT ?e ?c WHERE { VALUES ?e {...} ?e wdt:P31 ?c }), a když chybí,
podle slov v názvu. Slouží k hledání „podobných událostí v jiných dobách“.
Seznam druhů (klíč, název) se zapisuje do data/types.json.
"""
import json, re, collections, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# pořadí = priorita (konkrétnější druh vyhrává)
TYPES = [
 ('genocide', 'Genocidy a etnické čistky', 'Q41397 Q154278 Q837556 Q379693 Q2235125'),
 ('terror', 'Teroristické útoky', 'Q2223653 Q891854 Q217327 Q18493502 Q1371150'),
 ('assassination', 'Atentáty a politické vraždy', 'Q3882219 Q1139665 Q1475448 Q9026907 Q4676786 Q81672'),
 ('massacre', 'Masakry a válečné zločiny', 'Q3199915 Q750215 Q135010 Q21480300 Q5533440 Q124612203 Q21175615 Q173462 Q857833'),
 ('pogrom', 'Nepokoje a pogromy', 'Q177716 Q124757 Q686984 Q3588250 Q5465517 Q7897387 Q13634374'),
 ('naval', 'Námořní bitvy', 'Q1261499 Q876274 Q30880545'),
 ('siege', 'Obléhání a dobytí měst', 'Q188055 Q19841484 Q104708121 Q1361229 Q192623'),
 ('airstrike', 'Nálety a bombardování', 'Q2380335 Q4688003 Q678146 Q111034471 Q30588142 Q1344887'),
 ('battle', 'Bitvy', 'Q178561 Q997267 Q3817498 Q830494 Q680838 Q2406205'),
 ('civilwar', 'Občanské války', 'Q8465'),
 ('independence', 'Války za nezávislost', 'Q21994376 Q1006311'),
 ('religiouswar', 'Náboženské války', 'Q1827102'),
 ('succession', 'Války o dědictví a trůn', 'Q1348385'),
 ('campaign', 'Tažení, invaze a okupace', 'Q831663 Q467011 Q645883 Q2001676 Q1384277 Q476807 Q5919191 Q646740 Q348120 Q5176896 Q188686 Q1168287 Q194465'),
 ('peasant', 'Rolnická povstání', 'Q13427116'),
 ('slaverevolt', 'Vzpoury otroků', 'Q1155622'),
 ('revolution', 'Revoluce', 'Q10931'),
 ('coup', 'Státní převraty', 'Q45382 Q25906438 Q3449092'),
 ('rebellion', 'Povstání a vzpoury', 'Q124734 Q1323212 Q6107280 Q511866 Q1753200 Q138796'),
 ('war', 'Války', 'Q198 Q104212151 Q350604 Q180684 Q2659056 Q864113 Q7883019 Q103495 Q474138 Q11422542 Q107637520 Q766875 Q4176199 Q842332 Q718893 Q42750320'),
 ('protest', 'Protesty a stávky', 'Q273120 Q175331 Q1679887 Q15631336 Q49776 Q49775 Q3109572 Q49773 Q2738074'),
 ('peace', 'Mírové smlouvy a příměří', 'Q625298 Q107706 Q217901'),
 ('treaty', 'Mezinárodní smlouvy a spojenectví', 'Q131569 Q9557810 Q6934728 Q1691434 Q16567729 Q11122 Q864737 Q321839 Q252550 Q1498487 Q1412901 Q1127126 Q878249 Q213541 Q1646218 Q116741026 Q814924 Q1414472 Q79700418 Q727002 Q3847997'),
 ('earthquake', 'Zemětřesení a tsunami', 'Q7944 Q727990 Q114041309 Q5300157 Q7446977 Q11593211 Q8070'),
 ('volcano', 'Sopečné erupce', 'Q7692360 Q747501 Q1067217'),
 ('epidemic', 'Epidemie a pandemie', 'Q3241045 Q44512 Q12184 Q1516910 Q959265 Q30103545 Q17076801 Q83741704'),
 ('famine', 'Hladomory', 'Q168247'),
 ('disaster', 'Katastrofy a neštěstí', 'Q3839081 Q8065 Q744913'),
 ('council', 'Koncily, synody a církevní rozkoly', 'Q111161 Q51645 Q10551516 Q65083733 Q1123131 Q7311342'),
 ('trial', 'Soudní procesy', 'Q2334719 Q1265353 Q8016240 Q19692072 Q16738832'),
 ('crisis', 'Krize a skandály', 'Q5791104 Q3002772 Q934744 Q192909 Q18343076 Q1227249 Q12761956'),
 ('university', 'Založení univerzit a škol', 'Q875538 Q3918 Q62078547 Q902104 Q23002039 Q23002054 Q15936437 Q1767829 Q38723 Q615150 Q1371037 Q3551775 Q557206 Q1188663 Q115427560 Q2120466 Q3354859 Q16077796 Q98658352 Q1542938 Q5341295 Q2385804 Q31855'),
 ('expedition', 'Výpravy a objevy', 'Q366301 Q2401485 Q69502940 Q3337280'),
 ('building', 'Stavby a památky', 'Q16560 Q32815 Q16970 Q23413 Q751876 Q120560 Q2977 Q5393308 Q839954 Q15661340 Q33506 Q207694 Q4989906 Q35112127'),
 ('colony', 'Kolonie, protektoráty a loutkové státy', 'Q133156 Q164142 Q1351282 Q426759 Q985073 Q223832 Q208164 Q325261 Q1151405 Q1371288 Q2560551'),
 ('statefall', 'Zánik říší a států', ''),
 ('state', 'Vznik říší, království a států', 'Q3024240 Q417175 Q1250464 Q12759805 Q154547 Q48349 Q133442 Q331644 Q208500 Q353344 Q189898 Q165116 Q1074150 Q20521456 Q1345055 Q5402094 Q148837 Q846025 Q836688 Q50068795 Q2561694 Q190967 Q472538 Q1088391 Q141168505 Q3624078 Q26830017 Q164950 Q7270 Q188800 Q1093720 Q1336152'),
]
# záloha podle názvu (když P31 chybí nebo nic neříká)
NAME = [
 ('statefall', r'^zánik:'), ('state', r'^vznik:'),
 ('naval', r'^námořní bitva'), ('siege', r'^(obléhání|dobytí|vyplenění)'), ('battle', r'^bitv[ay]\b'),
 ('earthquake', r'zemětřesení|tsunami'), ('volcano', r'erupce|výbuch sopky'), ('epidemic', r'epidemie|pandemie|mor\b|cholera|chřipk'),
 ('famine', r'hladomor'), ('massacre', r'masakr'), ('genocide', r'genocid'), ('assassination', r'atentát|zavražděn'),
 ('peace', r'^(mír|mírová smlouva)\b|příměří'), ('treaty', r'smlouva|dohoda|pakt\b|úmluva'), ('coup', r'převrat|puč'),
 ('revolution', r'revoluce'), ('civilwar', r'občanská válka'), ('rebellion', r'povstání|vzpoura|revolta'),
 ('campaign', r'invaze|tažení|okupace'), ('council', r'koncil|synod'), ('university', r'univerzit'),
 ('war', r'válk[ay]\b|války'), ('protest', r'protest|stávka|demonstrace'),
]
def main():
    p31 = json.load(open(os.path.join(ROOT, 'scripts/cache/p31.json')))
    cls = {}
    for i, (k, n, qs) in enumerate(TYPES):
        for q in qs.split(): cls.setdefault(q, i)
    key = {k: i for i, (k, _, _) in enumerate(TYPES)}
    path = os.path.join(ROOT, 'data/events.json')
    ev = json.load(open(path))
    stat = collections.Counter()
    for r in ev:
        t = key['statefall'] if r[2].startswith('Zánik:') else min((cls[c] for c in p31.get(r[0], []) if c in cls), default=None)
        if t is None:
            nm = r[2].lower()
            t = next((key[k] for k, rx in NAME if re.search(rx, nm)), None)
        r[:] = r[:14] + [-1 if t is None else t]
        stat[TYPES[t][1] if t is not None else '—'] += 1
    with open(path, 'w') as f:
        f.write('[\n' + ',\n'.join(json.dumps(r, ensure_ascii=False) for r in ev) + '\n]\n')
    json.dump([[k, n] for k, n, _ in TYPES], open(os.path.join(ROOT, 'data/types.json'), 'w'), ensure_ascii=False)
    for k, v in stat.most_common(): print(v, k)
main()
