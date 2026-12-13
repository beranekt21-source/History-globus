# Historická zeměkoule – zápis nápadů

## Princip
- 3D zeměkoule (jako Google Earth), posuvník času (rok / století / epocha).
- Vybarvené oblasti, kde se v daném období dělo něco významného.
- Při přiblížení bubliny s událostmi, po kliknutí popis + odkaz na Wikipedii.

## Zdroje dat
- Wikidata (strukturované události: datum, místo, významnost = počet jazykových verzí článku)
- Wikipedie (popisy, česky kde to jde)
- historical-basemaps (hranice říší v čase)
- Seshat, CHGIS (Asie, mimoevropské státy)

## Zobrazení míst
- Bod: konkrétní místo (bitva, založení města)
- Oblast: s rozmazanými okraji, kde je místo nejisté
- Šíření v čase: oblast roste (např. mor 1346–1353)
- Globální událost: záře kolem celé zeměkoule + pruh nahoře
- Nejistota v čase: událost v okolních letech slabší / průhlednější

## Vrstvy (filtry), které se objevují s časem
- Mocenské: říše a státy, kolonie
- Obchod: proudící šipky, kdo s kým nejvíc obchodoval, kudy zboží proudilo
  (Hedvábná stezka, Hanza, trojúhelníkový obchod, indickooceánský obchod…);
  tloušťka šipky = objem, barva/ikona = druh zboží
- Vynálezy: písmo, papír, knihtisk, střelný prach, parní stroj, železnice,
  telegraf, telefon, elektřina, rozhlas, TV, internet
- Společnost: náboženství, měna (čím se platilo), zrušení otroctví,
  volební právo žen, univerzity
- Příroda a lidé: epidemie, výměna plodin, velká města, objevitelské plavby

## Rozhodnuto
- Publikum: veřejnost (kdokoli), jazyk: čeština (anglický popis jako záloha)
- Rozpětí: celé dějiny (~3000 př. n. l. – dnes)
- Výstup: odkaz na stránku + kód na GitHubu (nový repozitář)

## První prototyp
- zeměkoule + posuvník času
- události (body, oblasti, globální)
- vrstvy: Říše a státy, Obchod (proudící šipky), Železnice, Měna,
  Epidemie, Náboženství
