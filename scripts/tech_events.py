"""Kategorie „Technika“: ručně vybrané milníky techniky a vynálezů.

Pro každý milník dohledá na Wikidatech QID, český název článku a počet jazykových verzí,
stáhne krátký úryvek z české (jinak anglické) Wikipedie a přidá řádky do data/events.json
(předchozí řádky kategorie 'tech' nahradí). Typy (podskupiny) doplní do data/types.json.

Použití: python3 scripts/tech_events.py
Řádek události: [id, cat, name, y0, y1, fz, lon, lat, spread, sl, desc, csTitle, enTitle, glob, typeIdx, big]
big = 1 u průlomových vynálezů (na mapě se zvýrazní).
"""
import json, os, time, urllib.parse, urllib.request

ROOT = os.path.join(os.path.dirname(__file__), "..")
UA = "history-globe-builder/1.0"
CACHE = os.path.join(ROOT, "scripts", "cache", "tech_wd.json")

TYPES = [
    ("t_comm", "Komunikace a média"),
    ("t_transport", "Doprava"),
    ("t_computing", "Počítače, internet a umělá inteligence"),
    ("t_energy", "Energie, stroje a výroba"),
    ("t_tools", "Nástroje, přístroje a materiály"),
]

# (anglický článek, český název, rok, délka, šířka, rozptyl km, nejistota datace, typ, průlom, popis)
T = [
    # --- starověk a středověk ---
    ("Wheel", "Kolo", -3500, 46.1, 30.96, 600, 300, "t_transport", 1, "nejstarší kola na vozech se objevují v Mezopotámii a střední Evropě"),
    ("Ferrous metallurgy", "Tavba železa", -1200, 34.62, 40.02, 800, 150, "t_tools", 1, "zpracování železa se šíří z Anatolie – začíná doba železná"),
    ("Archimedes' screw", "Archimédův šroub", -250, 15.29, 37.07, 0, 30, "t_tools", 0, "šroubové čerpadlo na zvedání vody připisované Archimédovi ze Syrakus"),
    ("Antikythera mechanism", "Mechanismus z Antikythéry", -150, 23.3, 35.87, 0, 50, "t_tools", 0, "řecký „analogový počítač“ s ozubenými koly pro výpočet polohy Slunce a Měsíce"),
    ("Aeolipile", "Heronova parní baňka", 50, 29.92, 31.2, 0, 20, "t_energy", 0, "první známé zařízení poháněné párou, popsané Heronem Alexandrijským"),
    ("Paper", "Vynález papíru", 105, 112.45, 34.62, 0, 0, "t_comm", 1, "dvorní úředník Cchaj Lun zdokonalil výrobu papíru z vláken"),
    ("Gunpowder", "Střelný prach", 850, 108.94, 34.34, 300, 50, "t_tools", 1, "čínští alchymisté objevili hořlavou směs ledku, síry a uhlí"),
    ("Compass", "Kompas", 1040, 114.3, 34.8, 300, 20, "t_transport", 1, "magnetická střelka v Číně, později klíč k zámořským plavbám"),
    ("Glasses", "Brýle", 1286, 10.4, 43.72, 100, 10, "t_tools", 0, "první brýle na čtení se objevují v Itálii"),
    ("Prague astronomical clock", "Pražský orloj", 1410, 14.4207, 50.087, 0, 0, "t_tools", 0, "jeden z nejstarších dosud fungujících astronomických orlojů"),
    ("Printing press", "Gutenbergův knihtisk", 1450, 8.27, 50.0, 0, 5, "t_comm", 1, "tisk pohyblivými literami umožnil levné knihy a šíření myšlenek"),
    # --- raný novověk ---
    ("Microscope", "Mikroskop", 1590, 3.62, 51.49, 0, 10, "t_tools", 0, "složený mikroskop z dílny brusičů čoček v Middelburgu"),
    ("Telescope", "Dalekohled", 1608, 3.61, 51.5, 0, 0, "t_tools", 1, "Hans Lipperhey žádá o patent na dalekohled; brzy jej použije Galileo"),
    ("Pascal's calculator", "Pascalina – mechanická kalkulačka", 1642, 1.1, 49.44, 0, 0, "t_computing", 0, "Blaise Pascal sestrojil stroj na sčítání a odčítání"),
    ("Pendulum clock", "Kyvadlové hodiny", 1656, 4.3, 52.08, 0, 0, "t_tools", 0, "Christiaan Huygens zpřesnil měření času kyvadlem"),
    ("Newcomen atmospheric engine", "Newcomenův parní stroj", 1712, -2.08, 52.51, 0, 0, "t_energy", 1, "první prakticky použitelný parní stroj čerpal vodu z dolů"),
    ("Lightning rod", "Bleskosvod", 1752, -75.16, 39.95, 0, 0, "t_tools", 0, "Benjamin Franklin; nezávisle v Čechách Prokop Diviš (1754)"),
    ("Spinning jenny", "Spřádací stroj Jenny", 1764, -2.4, 53.75, 0, 0, "t_energy", 0, "stroj na předení více nití najednou – začátek průmyslové revoluce v textilu"),
    ("Watt steam engine", "Wattův parní stroj", 1769, -4.25, 55.86, 0, 0, "t_energy", 1, "James Watt výrazně zlepšil účinnost parního stroje – motor průmyslové revoluce"),
    ("Montgolfier brothers", "První let balonem", 1783, 4.67, 45.24, 0, 0, "t_transport", 1, "bratři Montgolfierové vypustili horkovzdušný balon, brzy s lidmi na palubě"),
    ("Semaphore line", "Chappeův optický telegraf", 1794, 2.35, 48.86, 0, 0, "t_comm", 0, "síť věží s ramenovými návěstidly přenášela zprávy napříč Francií"),
    # --- 19. století ---
    ("Voltaic pile", "Voltův sloup – první baterie", 1800, 9.08, 45.81, 0, 0, "t_energy", 1, "Alessandro Volta sestrojil první zdroj stálého elektrického proudu"),
    ("Jacquard machine", "Žakárový tkalcovský stav", 1804, 4.83, 45.76, 0, 0, "t_computing", 0, "stav řízený děrnými štítky – předchůdce programování"),
    ("North River Steamboat", "Fultonův parník", 1807, -74.0, 40.7, 0, 0, "t_transport", 0, "první obchodně úspěšná paroplavba po řece Hudson"),
    ("Electric motor", "Elektromotor", 1821, -0.13, 51.5, 0, 0, "t_energy", 0, "Michael Faraday předvedl přeměnu elektřiny v pohyb"),
    ("View from the Window at Le Gras", "První fotografie", 1826, 4.85, 46.72, 0, 1, "t_comm", 1, "Nicéphore Niépce zachytil pohled z okna – nejstarší dochovaná fotografie"),
    ("Josef Ressel", "Lodní šroub (Josef Ressel)", 1827, 13.77, 45.65, 0, 0, "t_transport", 0, "rodák z Chrudimi si v Terstu patentoval lodní šroub"),
    ("Stephenson's Rocket", "Stephensonova Raketa", 1829, -2.77, 53.42, 0, 0, "t_transport", 0, "parní lokomotiva, která vyhrála soutěž v Rainhillu a určila podobu železnic"),
    ("Electromagnetic induction", "Elektromagnetická indukce", 1831, -0.14, 51.51, 0, 0, "t_energy", 1, "Faradayův objev – základ dynam, generátorů a transformátorů"),
    ("Analytical engine", "Babbageův analytický stroj", 1837, -0.12, 51.52, 0, 0, "t_computing", 0, "návrh prvního univerzálního počítače; Ada Lovelace k němu napsala první program"),
    ("Daguerreotype", "Daguerrotypie", 1839, 2.35, 48.86, 0, 0, "t_comm", 0, "první prakticky použitelný fotografický postup"),
    ("Electrical telegraph", "Morseův telegraf", 1844, -77.03, 38.9, 0, 0, "t_comm", 1, "první dálková zpráva Washington–Baltimore: „What hath God wrought“"),
    ("Elisha Otis", "Bezpečný výtah", 1853, -73.99, 40.75, 0, 0, "t_transport", 0, "Otisova záchranná brzda umožnila stavbu výškových budov"),
    ("Bessemer process", "Bessemerův proces – levná ocel", 1856, -1.47, 53.38, 0, 0, "t_energy", 0, "hromadná výroba oceli pro železnice, mosty a lodě"),
    ("Transatlantic telegraph cable", "Transatlantický telegrafní kabel", 1866, -10.3, 51.9, 0, 0, "t_comm", 1, "trvalé spojení Evropy a Ameriky – zpráva za minuty místo za týdny"),
    ("Dynamite", "Dynamit", 1867, 18.05, 59.32, 0, 0, "t_tools", 0, "Alfred Nobel zkrotil nitroglycerin; dynamit urychlil stavby tunelů a dolů"),
    ("Sholes and Glidden typewriter", "Psací stroj", 1868, -87.91, 43.04, 0, 0, "t_comm", 0, "první komerčně úspěšný psací stroj s klávesnicí QWERTY"),
    ("Invention of the telephone", "První telefon", 1876, -71.06, 42.36, 0, 0, "t_comm", 1, "Alexander Graham Bell přenesl po drátě lidský hlas"),
    ("Otto engine", "Ottův čtyřdobý motor", 1876, 6.98, 50.94, 0, 0, "t_energy", 0, "spalovací motor, který pohání většinu automobilů dodnes"),
    ("Phonograph", "Fonograf – první záznam zvuku", 1877, -74.33, 40.56, 0, 0, "t_comm", 0, "Thomas Edison nahrál a přehrál lidský hlas"),
    ("Incandescent light bulb", "Žárovka", 1879, -74.34, 40.57, 0, 0, "t_energy", 1, "Edisonova žárovka s uhlíkovým vláknem vydržela svítit stovky hodin"),
    ("František Křižík", "Křižíkova oblouková lampa", 1880, 13.38, 49.75, 0, 0, "t_energy", 0, "samoregulační oblouková lampa Františka Křižíka z Plzně"),
    ("Pearl Street Station", "První elektrárna pro město", 1882, -74.0, 40.71, 0, 0, "t_energy", 0, "Edisonova elektrárna zásobovala proudem čtvrť na Manhattanu"),
    ("Benz Patent-Motorwagen", "První automobil", 1886, 8.47, 49.49, 0, 0, "t_transport", 1, "Carl Benz si patentoval vůz se spalovacím motorem"),
    ("Induction motor", "Teslův střídavý motor", 1888, -73.98, 40.74, 0, 0, "t_energy", 0, "Nikola Tesla – střídavý proud vyhrál „válku proudů“"),
    ("Diesel engine", "Dieselův motor", 1893, 10.9, 48.37, 0, 0, "t_energy", 0, "úsporný vznětový motor Rudolfa Diesela"),
    ("Cinématographe", "První filmové představení", 1895, 2.33, 48.87, 0, 0, "t_comm", 1, "bratři Lumièrové promítli v pařížské kavárně první filmy pro veřejnost"),
    ("X-ray", "Rentgenové záření", 1895, 9.93, 49.79, 0, 0, "t_tools", 1, "Wilhelm Röntgen objevil paprsky, které umožnily vidět dovnitř těla"),
    ("Invention of radio", "Rádio – bezdrátový přenos", 1895, 11.21, 44.44, 0, 0, "t_comm", 1, "Guglielmo Marconi poslal první signály bez drátů; roku 1901 přes Atlantik"),
    ("Zeppelin LZ 1", "První vzducholoď Zeppelin", 1900, 9.48, 47.65, 0, 0, "t_transport", 0, "řiditelná vzducholoď hraběte Zeppelina nad Bodamským jezerem"),
    # --- 20. století ---
    ("Wright Flyer", "První let letadlem", 1903, -75.67, 36.02, 0, 0, "t_transport", 1, "bratři Wrightové uskutečnili první řízený let letounu s motorem"),
    ("Bakelite", "Bakelit – první umělá hmota", 1907, -73.9, 40.93, 0, 0, "t_tools", 0, "první plně syntetický plast"),
    ("Assembly line", "Pásová výroba", 1913, -83.05, 42.33, 0, 0, "t_energy", 1, "Henry Ford zavedl montážní pás – auto pro každého"),
    ("Haber process", "Výroba dusíkatých hnojiv", 1913, 8.4, 49.5, 0, 0, "t_energy", 1, "Haberova–Boschova syntéza amoniaku dnes živí polovinu lidstva"),
    ("R.U.R.", "Slovo robot (R.U.R.)", 1920, 14.42, 50.08, 0, 0, "t_computing", 0, "hra Karla Čapka dala světu slovo robot (vymyslel ho Josef Čapek)"),
    ("KDKA (AM)", "První pravidelné rozhlasové vysílání", 1920, -79.99, 40.44, 0, 0, "t_comm", 0, "stanice KDKA v Pittsburghu odvysílala výsledky prezidentských voleb"),
    ("Radiojournal", "Radiojournal – rozhlas v Československu", 1923, 14.54, 50.13, 0, 0, "t_comm", 0, "pravidelné vysílání ze stanu v Kbelích, jedno z prvních v Evropě"),
    ("Mechanical television", "První ukázka televize", 1926, -0.13, 51.51, 0, 0, "t_comm", 1, "John Logie Baird předvedl v Londýně přenos pohyblivého obrazu"),
    ("Turing machine", "Turingův stroj – teorie počítání", 1936, 0.12, 52.2, 0, 0, "t_computing", 0, "Alan Turing popsal, co vůbec lze vypočítat"),
    ("BBC Television Service", "Pravidelné televizní vysílání", 1936, -0.13, 51.59, 0, 0, "t_comm", 0, "BBC zahájila z Alexandra Palace první pravidelné vysílání ve vysokém rozlišení"),
    ("Radar", "Radar", 1935, -1.16, 52.26, 0, 0, "t_tools", 0, "odražené rádiové vlny odhalí letadla – klíčová technika 2. světové války"),
    ("Heinkel He 178", "První proudové letadlo", 1939, 12.1, 54.09, 0, 0, "t_transport", 0, "první let letounu s proudovým motorem"),
    ("Vought-Sikorsky VS-300", "Vrtulník", 1939, -73.13, 41.18, 0, 0, "t_transport", 0, "Igor Sikorskij sestrojil první prakticky použitelný vrtulník"),
    ("Z3 (computer)", "Z3 – první programovatelný počítač", 1941, 13.4, 52.52, 0, 0, "t_computing", 0, "Konrad Zuse sestrojil funkční programovatelný počítač z relé"),
    ("Chicago Pile-1", "První jaderný reaktor", 1942, -87.6, 41.79, 0, 0, "t_energy", 1, "Enrico Fermi spustil první řízenou řetězovou reakci"),
    ("Colossus computer", "Colossus", 1943, -0.74, 51.99, 0, 0, "t_computing", 0, "elektronkový počítač k luštění německých šifer v Bletchley Parku"),
    ("Trinity (nuclear test)", "První jaderný výbuch", 1945, -106.48, 33.68, 0, 0, "t_energy", 1, "test Trinity v Novém Mexiku zahájil atomový věk"),
    ("ENIAC", "ENIAC – elektronický počítač", 1945, -75.19, 39.95, 0, 0, "t_computing", 1, "první univerzální elektronický počítač"),
    ("Transistor", "Tranzistor", 1947, -74.4, 40.68, 0, 0, "t_computing", 1, "v Bellových laboratořích vznikl základní stavební kámen elektroniky"),
    ("Computing Machinery and Intelligence", "Turingův test", 1950, -2.24, 53.48, 0, 0, "t_computing", 0, "Alan Turing se ptá: Mohou stroje myslet?"),
    ("de Havilland Comet", "Proudové dopravní letadlo", 1952, -0.34, 51.7, 0, 0, "t_transport", 0, "první pravidelná letecká linka s proudovým letadlem"),
    ("Color television", "Barevné televizní vysílání", 1954, -73.98, 40.76, 0, 0, "t_comm", 0, "v USA začalo pravidelné vysílání v barvě (v ČSSR od roku 1973)"),
    ("Solar cell", "Křemíkový solární článek", 1954, -74.41, 40.69, 0, 0, "t_energy", 0, "první prakticky použitelná přeměna slunečního světla na elektřinu"),
    ("Obninsk Nuclear Power Plant", "První jaderná elektrárna", 1954, 36.6, 55.08, 0, 0, "t_energy", 0, "v Obninsku poprvé dodával elektřinu do sítě jaderný reaktor"),
    ("Dartmouth workshop", "Zrod umělé inteligence", 1956, -72.29, 43.7, 0, 0, "t_computing", 1, "na konferenci v Dartmouthu vznikl obor i název „umělá inteligence“"),
    ("Containerization", "Kontejnerová přeprava", 1956, -74.15, 40.68, 0, 0, "t_transport", 0, "standardní kontejnery zlevnily dopravu zboží po celém světě"),
    ("Integrated circuit", "Integrovaný obvod (čip)", 1958, -96.8, 32.78, 0, 0, "t_computing", 1, "Jack Kilby spojil více součástek na jedné destičce"),
    ("Laser", "Laser", 1960, -118.78, 34.03, 0, 0, "t_tools", 0, "Theodore Maiman sestrojil první funkční laser"),
    ("Otto Wichterle", "Měkké kontaktní čočky", 1961, 14.42, 50.08, 0, 0, "t_tools", 0, "Otto Wichterle je doma vyrobil na stavebnici Merkur"),
    ("Telstar 1", "Telstar – přímý přenos přes oceán", 1962, -70.7, 44.63, 0, 0, "t_comm", 1, "první živý televizní přenos mezi Amerikou a Evropou přes družici"),
    ("Shinkansen", "Šinkansen – vysokorychlostní vlak", 1964, 139.77, 35.68, 0, 0, "t_transport", 0, "první vysokorychlostní železnice Tokio–Ósaka"),
    ("Our World (1967 TV program)", "Our World – celosvětový přímý přenos", 1967, -0.13, 51.5, 0, 0, "t_comm", 0, "první přenos vysílaný živě po celém světě; Beatles zahráli All You Need Is Love"),
    ("Automated teller machine", "Bankomat", 1967, -0.08, 51.65, 0, 0, "t_computing", 0, "první bankomat v londýnské čtvrti Enfield"),
    ("The Mother of All Demos", "Předvedení počítačové myši", 1968, -122.42, 37.78, 0, 0, "t_computing", 0, "Douglas Engelbart ukázal myš, okna, hypertext i videohovor"),
    ("ARPANET", "ARPANET – první počítačová síť", 1969, -118.44, 34.07, 0, 0, "t_computing", 1, "první zpráva mezi počítači UCLA a Stanfordu – předchůdce internetu"),
    ("Concorde", "Concorde – nadzvukové dopravní letadlo", 1969, 1.36, 43.63, 0, 0, "t_transport", 0, "první let nadzvukového dopravního letadla v Toulouse"),
    ("Email", "E-mail", 1971, -71.1, 42.37, 0, 0, "t_comm", 0, "Ray Tomlinson poslal první zprávu se zavináčem v adrese"),
    ("Intel 4004", "Mikroprocesor", 1971, -121.95, 37.35, 0, 0, "t_computing", 1, "celý procesor počítače na jediném čipu"),
    ("Pong", "Pong – první úspěšná videohra", 1972, -122.03, 37.37, 0, 0, "t_computing", 0, "arkádová hra firmy Atari odstartovala herní průmysl"),
    ("Motorola DynaTAC", "První mobilní telefon", 1973, -73.98, 40.75, 0, 0, "t_comm", 1, "Martin Cooper uskutečnil v New Yorku první hovor z mobilu"),
    ("Digital camera", "Digitální fotoaparát", 1975, -77.61, 43.16, 0, 0, "t_comm", 0, "Steven Sasson z Kodaku sestrojil první digitální fotoaparát"),
    ("Global Positioning System", "GPS – družicová navigace", 1978, -104.82, 38.83, 0, 0, "t_transport", 0, "start první družice systému GPS; plně funkční od roku 1995"),
    ("1G", "První mobilní síť", 1979, 139.69, 35.69, 0, 0, "t_comm", 0, "NTT spustila v Tokiu první komerční buňkovou síť"),
    ("IBM Personal Computer", "Osobní počítač IBM PC", 1981, -80.1, 26.37, 0, 0, "t_computing", 1, "počítač pro domácnosti a kanceláře, který určil standard na desetiletí"),
    ("Compact disc", "CD – kompaktní disk", 1982, 5.47, 51.44, 0, 0, "t_comm", 0, "digitální záznam hudby od firem Philips a Sony"),
    ("Internet protocol suite", "TCP/IP – zrod internetu", 1983, -122.17, 37.43, 0, 0, "t_computing", 1, "1. ledna 1983 přešel ARPANET na protokoly TCP/IP – vzniká internet"),
    ("TAT-8", "Optický podmořský kabel", 1988, -74.34, 39.6, 0, 0, "t_comm", 0, "první transatlantický kabel z optických vláken"),
    ("World Wide Web", "World Wide Web", 1991, 6.05, 46.23, 0, 0, "t_computing", 1, "Tim Berners-Lee v CERNu spustil první webovou stránku"),
    ("GSM", "GSM – digitální mobilní síť", 1991, 24.94, 60.17, 0, 0, "t_comm", 0, "první hovor v síti GSM ve Finsku"),
    ("Linux", "Linux", 1991, 24.96, 60.2, 0, 0, "t_computing", 0, "student Linus Torvalds zveřejnil jádro svobodného operačního systému"),
    ("Internet in the Czech Republic", "Československo se připojilo k internetu", 1992, 14.39, 50.1, 0, 0, "t_computing", 0, "13. února 1992 na ČVUT v Praze"),
    ("SMS", "První SMS", 1992, -1.32, 51.4, 0, 0, "t_comm", 0, "první textová zpráva v mobilní síti: „Merry Christmas“"),
    ("Mosaic (web browser)", "Mosaic – webový prohlížeč", 1993, -88.2, 40.11, 0, 0, "t_computing", 0, "prohlížeč s obrázky, který zpřístupnil web všem"),
    ("MP3", "MP3", 1993, 11.0, 49.6, 0, 0, "t_comm", 0, "formát komprimované hudby z Fraunhoferova institutu"),
    ("Plasma display", "Plochá televize", 1997, 139.75, 35.66, 0, 0, "t_comm", 0, "na trh přišly první velkoplošné ploché plazmové televizory"),
    ("Deep Blue versus Garry Kasparov", "Deep Blue porazil Kasparova", 1997, -73.98, 40.76, 0, 0, "t_computing", 0, "počítač poprvé porazil mistra světa v šachu v zápase"),
    ("Google Search", "Google", 1998, -122.18, 37.45, 0, 0, "t_computing", 0, "vyhledávač, který zpřehlednil web"),
    ("Wikipedia", "Wikipedie", 2001, -82.64, 27.77, 0, 0, "t_computing", 0, "otevřená encyklopedie psaná dobrovolníky"),
    ("Facebook", "Facebook a sociální sítě", 2004, -71.12, 42.37, 0, 0, "t_comm", 0, "sociální síť se stala jedním z hlavních zdrojů zpráv"),
    ("YouTube", "YouTube", 2005, -122.33, 37.56, 0, 0, "t_comm", 0, "video na internetu pro každého"),
    ("IPhone (1st generation)", "iPhone – chytré telefony", 2007, -122.03, 37.33, 0, 0, "t_comm", 1, "dotykový chytrý telefon změnil způsob, jak lidé používají internet"),
    ("Tesla Roadster (first generation)", "Moderní elektromobil", 2008, -122.14, 37.39, 0, 0, "t_transport", 0, "Tesla Roadster ukázal, že elektromobil může mít dlouhý dojezd"),
    ("AlexNet", "Průlom hlubokého učení", 2012, -79.39, 43.66, 0, 0, "t_computing", 0, "neuronová síť AlexNet překonala v rozpoznávání obrázků všechny dosavadní metody"),
    ("AlphaGo versus Lee Sedol", "AlphaGo porazil mistra v go", 2016, 126.98, 37.57, 0, 0, "t_computing", 0, "umělá inteligence zvládla hru, která se považovala za doménu lidí"),
    ("ChatGPT", "ChatGPT – nástup generativní AI", 2022, -122.42, 37.77, 0, 0, "t_computing", 1, "jazykový model, se kterým během několika měsíců mluvily stovky milionů lidí"),
]


def get(url):
    for a in range(5):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=60) as r:
                return json.load(r)
        except Exception as ex:
            print("chyba", ex); time.sleep(15 * (a + 1))
    raise SystemExit("nepodařilo se stáhnout " + url)


def wikidata(titles):
    """anglický článek → QID (přes pageprops Wikipedie, zvládá přesměrování), pak počet jazykových verzí a český článek."""
    cache = json.load(open(CACHE)) if os.path.exists(CACHE) else {}
    todo = [t for t in titles if t not in cache]
    qids = {}
    for i in range(0, len(todo), 50):
        chunk = todo[i:i + 50]
        q = {"action": "query", "prop": "pageprops", "ppprop": "wikibase_item", "redirects": 1, "format": "json", "titles": "|".join(chunk)}
        d = get("https://en.wikipedia.org/w/api.php?" + urllib.parse.urlencode(q))["query"]
        fwd = {}
        for n in d.get("normalized", []) + d.get("redirects", []):
            fwd[n["from"]] = n["to"]
        byt = {p.get("title"): p.get("pageprops", {}).get("wikibase_item") for p in d.get("pages", {}).values()}
        for t in chunk:
            u = t
            while u in fwd: u = fwd[u]
            if byt.get(u): qids[t] = byt[u]
        time.sleep(1)
    ids = sorted(set(qids.values()))
    ents = {}
    for i in range(0, len(ids), 50):
        q = {"action": "wbgetentities", "ids": "|".join(ids[i:i + 50]), "props": "sitelinks", "format": "json"}
        ents.update(get("https://www.wikidata.org/w/api.php?" + urllib.parse.urlencode(q)).get("entities", {}))
        time.sleep(3)
    for t, qid in qids.items():
        sl = ents.get(qid, {}).get("sitelinks", {})
        cache[t] = {"q": qid, "n": len(sl), "cs": sl.get("cswiki", {}).get("title"), "en": sl.get("enwiki", {}).get("title")}
    json.dump(cache, open(CACHE, "w"), ensure_ascii=False, indent=0)
    return cache


def extracts(lang, titles):
    out = {}
    for i in range(0, len(titles), 20):
        q = {"action": "query", "prop": "extracts", "exintro": 1, "explaintext": 1, "exsentences": 3,
             "exlimit": "max", "redirects": 1, "format": "json", "titles": "|".join(titles[i:i + 20])}
        d = get(f"https://{lang}.wikipedia.org/w/api.php?" + urllib.parse.urlencode(q))["query"]
        back = {}
        for n in d.get("normalized", []) + d.get("redirects", []):
            back[n["to"]] = back.get(n["from"], n["from"])
        for p in d.get("pages", {}).values():
            t = p.get("title"); ex = (p.get("extract") or "").strip()
            if ex:
                out[back.get(t, t)] = ex[:600]
        time.sleep(5)
    return out


def main():
    types = json.load(open(os.path.join(ROOT, "data", "types.json")))
    keys = [k for k, _ in types]
    for k, n in TYPES:
        if k not in keys:
            types.append([k, n]); keys.append(k)
    json.dump(types, open(os.path.join(ROOT, "data", "types.json"), "w"), ensure_ascii=False)

    wd = wikidata([t[0] for t in T])
    miss = [t[0] for t in T if t[0] not in wd]
    if miss:
        print("bez Wikidat:", miss)
    rows = []
    for en, name, y, lon, lat, spread, fz, ty, big, desc in T:
        w = wd.get(en, {})
        qid = w.get("q") or "tech:" + en
        # význam pro řazení a velikost bubliny: počet jazykových verzí, průlomy aspoň 120
        sl = max(w.get("n", 20), 120 if big else 0)
        rows.append([qid, "tech", name, y, y, fz, lon, lat, spread, sl, desc, w.get("cs"), w.get("en") or en, 0, keys.index(ty), big])

    ev_path = os.path.join(ROOT, "data", "events.json")
    ev = [r for r in json.load(open(ev_path)) if r[1] != "tech"]
    have = {r[0] for r in ev}
    dup = [r[2] for r in rows if r[0] in have]
    if dup:
        print("už v jiné kategorii (přesunuto do Techniky):", dup)
        ids = {r[0] for r in rows}
        ev = [r for r in ev if r[0] not in ids]
    ev += rows
    json.dump(ev, open(ev_path, "w"), ensure_ascii=False, separators=(",", ":"))

    ex_path = os.path.join(ROOT, "data", "extracts.json")
    ex = json.load(open(ex_path))
    cs = extracts("cs", [r[11] for r in rows if r[11]])
    en = extracts("en", [r[12] for r in rows if r[12] and not (r[11] and r[11] in cs)])
    n = 0
    for r in rows:
        t = cs.get(r[11]) if r[11] else None
        if t:
            ex[r[0]] = t; n += 1
    json.dump(ex, open(ex_path, "w"), ensure_ascii=False)
    print(len(rows), "milníků;", n, "s českým úryvkem;", sum(1 for r in rows if r[11]), "s českým článkem")
    print("jen anglický článek:", [r[2] for r in rows if not r[11]])
    json.dump(en, open(os.path.join(ROOT, "scripts", "cache", "tech_en_extracts.json"), "w"), ensure_ascii=False, indent=0)


if __name__ == "__main__":
    main()
