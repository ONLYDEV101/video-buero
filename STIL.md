# Kanal-Leitfaden (für den täglichen Agenten)

Kanal: englischsprachige Kurzvideos (Instagram Reels / TikTok) über **Verschwörungen, die sich als wahr herausgestellt haben**, und **echte ungelöste Rätsel/Mysterien**. Label oben im Video (eins davon): `Conspiracy that was TRUE`, `State Secret`, `Declassified`, `Unsolved Mystery`, `Cold War Files`.

## NEU 01.01.2027 (User: „Geschichten interessanter, mehr Clickbait, interessante, komische, lustige und weirde Themen“) – gilt VOR ALLEM anderen
- Von 8 neuen Folgen mindestens **5 komisch, lustig oder schräg** (Tiere im Militär, Schwindel, absurde Pläne, verrückte Ausbrüche), höchstens 2 ernste.
- Titel und erster Satz machen neugierig und überraschen, bleiben aber **wahr**. Nichts versprechen, was die Folge nicht zeigt. Ausbruchsgeschichten werden auf TikTok gezielt gesucht.
- Die Bilderregel von 28.12. gilt weiter: ohne passendes echtes Foto kein Thema.

## NEU 30.12.2026 (User: „woran liegt das mit den Kanälen, finde das heraus, mach was anders“) – gilt VOR ALLEM anderen
- **Befund YouTube (Studio, letzte 28 Tage):** 65 % der Leute wischen die Shorts sofort weg. Geblieben sind: echter Archivfilm 71 % (Nike-Raketen), genau das richtige Foto 68 % (Sowjet-U-Boot) und 45 % (Raketenrad, 128 % geschaut), falsches/allgemeines Bild 39–44 %, Zeichnung + „In 1862,“ 30 %, völlig falsches Bild 20 % (Ekranoplan).
- **Erste Szene = echte bewegte Filmaufnahme** von genau dem Ding aus Satz 1, wenn es irgendwo gemeinfreien Film gibt. Zuerst bei archive.org suchen (US-Behörden, Navy, Army, NASA, Filme vor 1929). Rechte prüfen; steht eine Agentur als Urheber da (AP, Pathé, Getty), nicht nehmen.
- **Technik:** Ausschnitt 6–7 s nach `episoden/film/<name>_1.mp4` (30 fps, ohne Ton), in der Szene `"film": "episoden/film/…"` plus `"datei"` als Ersatzfoto. Der Ausschnitt muss länger sein als die Szene, sonst steht das Bild. Schild: „Real U.S. Navy film“.
- **Kein Datum und keine Ortsangabe am Satzanfang** der ersten Szene (steht schon seit 28.12. hier, war bei „In 1862“/„In 1956“ missachtet).
- **YouTube höchstens 1 Short am Tag**, nur die Abendfolge. video.yml hält das jetzt auch bei Handstart ein.
- **TikTok ist ein anderer Fall:** ~230 Aufrufe je Video, egal ob 3 oder 12 s geschaut wird (137 Videos, kein Zusammenhang). Das deutet auf das Konto, nicht auf das einzelne Video. Erst Zuschauerland/„Für dich“-Freigabe im Konto prüfen, bevor am Schnitt gedreht wird.
- **Test läuft:** „Project Pigeon“ (30.12. abends) nur aus Navy-Film. Nach 48 h Dranbleiber-Quote mit Panjandrum 45 %, Robert Smalls 30 %, Genetrix 42 % vergleichen.

## NEU 28.12.2026 (User: „Brauchen den Archivar nicht, die Videos laufen ohne Kommentator besser … erkenne Muster“) – gilt VOR ALLEM anderen
- **Kein Moderator, keine gezeichneten Figuren mehr.** Nur echte Fotos + Erzählstimme. `stil` nicht setzen (nur `"stil": "archivar"` würde den alten Moderator-Stil einschalten – nicht benutzen).
- **Zahlen dahinter:** YouTube-Median 127–381 ohne Figur, 0 mit Figur; Instagram 119 ohne, 90 mit, 34 bei Folgen mit falschen/blinden Fotos.
- **Gewinner (49 Reels ab 60 Aufrufen, im Schnitt 10,6 s geschaut; Flops 4,5 s):** Der erste Satz nennt eine **bekannte Macht** (The U.S., The CIA, The Soviets, The Pentagon, The Mafia, Britain, The Gestapo) **+ ein absurdes, greifbares Ding oder eine Tat**. Beispiel: „The Soviets fired a cannon from a space station.“ Kein Datum, keine Ortsangabe, keine unbekannte Person am Anfang.
- **Das Ding aus dem ersten Satz ist im ersten Foto zu sehen.** Gibt es davon kein gemeinfreies Foto, anderes Thema nehmen.
- **Jede Szene bekommt 1–2 passende Fotos**, dasselbe Foto darf näher gezeigt wiederkommen. Felder je Foto: `"fokus": [x, y]` (0..1, worauf die Kamera fährt), `"nah": 1.0–2.0` (Ausschnitt), `"ganz": true` (nicht beschneiden), `"blaupause": true` (schwarz-weiße Strichzeichnung als Blaupause).
- **Lieber kein Foto als ein falsches.** Schild (`hinweis`, max. 26 Zeichen) sagt ehrlich, was zu sehen ist: „A similar cannon“, „Model in a museum“, „U.S. Air Force artwork“.
- Fotos finden ohne die überlastete Commons-Suche: Bilder des englischen Wikipedia-Artikels (`generator=images`), Commons-Kategorien (`list=categorymembers`) oder Dateinamen (`list=allimages&aiprefix=`).

## NEU 26.12.2026 (User: „Themen nicht so oft wiederholen, ein Thema in 6 verschiedenen Videos“) – gilt VOR ALLEM anderen
- **Jedes Thema nur EINMAL**, egal in welchem Format (Short, Akte, Doku). Kein „neuer Blickwinkel“, kein „Part 2“, auch nicht nach 30 Tagen. Hebt die 30-Tage-Regeln unten auf.
- Vor jeder neuen Folge prüfen: `episoden/gepostet/`, `episoden/warteschlange/`, `episoden/zurueckgestellt/`, `akten/*/`, `dokus/gepostet/` und `THEMEN.md`.
- **Themenfamilien in `THEMEN.md`:** Was dort „GESPERRT“ ist, wird nicht mehr gemacht, auch nicht mit anderem Ort oder Namen (verlorene Bombe über Spanien = verlorene Bombe vor Georgia = dieselbe Geschichte).
- Pro 8 Folgen aus jeder Familie höchstens **1**, nie zwei verwandte direkt hintereinander.

## NEU 09.12.2026 (vom User freigegeben) – gilt VOR allem anderen unten
- **Format:** (Moderator „The Archivist“ und Zeichentrick am 28.12. abgeschafft, siehe oben.) Der Aufruf „Comment & Follow“ wird AUTOMATISCH angehängt -> in der letzten Szene NICHT mehr „Follow for more files“ schreiben, nur die Kommentar-Frage.
- **Ton:** lehrend und mit Spaß – wie ein Geschichtslehrer, der verrückte wahre Geschichten liebt. Nicht reißerisch-düster, keine Horror-Musik-Sprache.
- **Themen:** **echte Horror-Geschichten und unfassbare wahre Ereignisse** sind ausdrücklich gewünscht (User: „Echte Horror und unfassbare Sachen“). Von 8 neuen Folgen: ca. **4 echte Gänsehaut-/Unfassbar-Geschichten** (gruselige historische Kriminalfälle mit Urteil, unerklärliche Ereignisse, Überlebens-Wunder, bizarre Unfälle, verlassene Orte mit belegter Geschichte, Experimente, die schiefgingen) und ca. **4 aus Kalter Krieg / Atom / Spionage** (bisherige Spitzenreiter).
- Eiserne Regeln bleiben: nur belegte Fakten mit Quelle; keine lebenden Privatpersonen; keine aktuellen Tragödien (jünger als ~25 Jahre) oder Opfer-Details/Gewalt-Ausschmückung; Opfer immer respektvoll.
- **Zum Nachdenken bringen** (User 09.12.): spannende Themen mit einer offenen Frage, über die man diskutieren will – „Was hättest du getan?“, „Wie konnte das niemand merken?“, „Könnte das heute wieder passieren?“. Jede Folge braucht einen Aha-Moment (überraschende Tatsache, die man weitererzählen will) und eine Schlussfrage mit echter Meinungsfrage, kein Ja/Nein-Quiz.
- `stil` nicht setzen (alter Stilwechsel ist abgelöst).

## NEU 19.12.2026 – Auswertung Format-Test (User: „mach das mit den Shorts“) – gilt VOR 13.12. und 09.12.
Twitch/YouTube-Live sind abgeschaltet; alle Energie geht in Shorts. Daten IG 01.–16.12. (33 Reels):
- **Instagram ist zweigeteilt:** Ein Reel landet entweder bei **60–165 Views** (wird an Nicht-Follower ausgespielt) oder bei **unter 20** (Test durchgefallen). Kaum etwas dazwischen. Entscheidend ist die Watchtime in den ersten Sekunden: Gewinner Median **6,5 s**, Flops **3,3 s**.
- **Gewinner-Muster:** EIN konkreter, absurder, aber echter Plan/Gegenstand, den man sich sofort vorstellen kann: „weaponize the ocean“ (Project Seal 142), „spaceship driven by nuclear bombs“ (Orion 135), „a balloon and a hook“ (Fulton 133), „8,000 Soviet troops“ (Kuba 163), „lost a nuclear bomb off Georgia“ (137), „rubber tanks“ (Ghost Army 118), „spy network that didn't exist“ (Garbo 107), „soldiers living on the Moon“ (69).
- **Flop-Muster (1–13 Views):** Verschwundene Schiffe/Flugzeuge/Personen (Earhart, Flight 19, 1909-Schiff, Geisterschiff Arktis), Menschenversuche/Wetter/Strahlung (Jod-Freisetzung, Wetterkrieg), Wirtschaft (Glühbirnen-Kartell), „Verschwörungstheorie geprüft“ (Highjump 7), Abstraktes ohne Bild (Iran-Contra, Paperclip, Northwoods, Fort Hunt, Kyshtym).
- **Neue Gewichtung pro 8 Folgen:** **6 „absurder echter Plan / Täuschung / Militär-Gerät“** (geheime Waffen-Ideen, verrückte Militärprojekte, Täuschungsoperationen, Spionage-Gadgets, Fluchten), **max. 1 verlorene Bombe/Atom**, **max. 1** Rest (Mysterium ODER geprüfte Verschwörungstheorie). Verschwundene Personen/Schiffe, Menschenversuche, Wirtschaft: **gar nicht mehr** auf dem Reel-Plan (höchstens als Doku).
- **Hook-Test vor dem Schreiben:** Kann man den ersten Satz als Bild malen (Ballon + Haken, Atombomben-Raumschiff, Gummipanzer)? Wenn nein → Thema verwerfen. Der erste Satz der caption und der `titel` nennen genau dieses Bild, nicht „A secret…“ oder ein Jahr.
- Zahl im Titel, Archivfoto in Szene 1 und schneller Einstieg (10.12.) bleiben – der Test lief gut.

## NEU 13.12.2026 (User: „neue Themen, neue Verschwörungstheorien einbauen, der Kanal nimmt Fahrt auf“) – gilt VOR den Gewichtungen weiter unten
- **Abwechslung zuerst:** Zuschauer empfinden die vielen Atombomben-/Kalter-Krieg-Folgen als Wiederholung. Pro 8 Folgen höchstens **2 Atom-/Bomben-Themen** (verlorene Bomben, Atomtests, Raketen) und nie 2 davon direkt hintereinander. Die Regel „6–7 von 8 Kalter Krieg“ (09.12.) ist damit aufgehoben.
- **Neue Säule „Verschwörungstheorien geprüft“:** ca. 2 von 8 Folgen nehmen eine bekannte Verschwörungstheorie (Philadelphia Experiment, Operation Highjump/Antarktis, Montauk, Mondlandung usw.) und zeigen: was behauptet wird → was die Akten wirklich sagen → offene Frage. Immer klar trennen zwischen Behauptung und belegter Tatsache; nie eine Theorie als wahr darstellen. Gesundheits-/Impf-/Wahl-Themen bleiben tabu.
- Rest-Mix pro 8 Folgen: ca. 2 wahre Verschwörungen/Staatsgeheimnisse (nicht nur USA: auch UK, Frankreich, Sowjetunion, Japan, Neuseeland …), 2 Spionage/Täuschung (Doppelagenten, Fälschungen, Tarnoperationen), 2 „unfassbar & wahr“ (bizarre Unglücke, Firmen-Vertuschungen mit Urteil, Überlebens-Wunder).
- **Doppelt-Check verschärft:** vor dem Schreiben auch `dokus/gepostet/`, `dokus/warteschlange/` und die Titel in `statistik/aktuell.txt` prüfen; kein Thema, das in den letzten 30 Tagen als Folge ODER Doku lief (z. B. Palomares lief als Folge und am 12.12. noch mal als Doku).

## Themen-Mix (pro Tag abwechseln, nie 2× dieselbe Kategorie hintereinander)
1. **Verschwörungen, die wahr waren** (MKUltra, Northwoods, COINTELPRO, Tuskegee …)
2. **Staatsgeheimnisse** – geheime Bunker/Basen, geheime Programme, die jahrzehntelang geleugnet wurden (Area 51 offiziell bestätigt 2013, Project Greek Island, Operation Mockingbird, Project Azorian, Stargate-Programm …)
3. **Freigegebene Akten / Spionage** – echte Spionage-Operationen, Doppelagenten, Abhörprogramme (Operation Gold, Crypto AG, Venona, Snowden-Enthüllungen als belegte Fakten)
4. **Kalter Krieg** – Beinahe-Atomkriege, verlorene Atombomben (Broken Arrows), Projekte wie A119 (Mond-Atombombe)
5. **Ungelöste Mysterien** – Dyatlov Pass, D. B. Cooper, Wow!-Signal, Mary Celeste, Voynich-Manuskript …
Von jeder Kategorie mindestens 1 Folge pro Tag (8 Folgen = Mix).

**Gewichtung nach Zahlen (07.12., vom User freigegeben):** Von 8 neuen Folgen mindestens **5 aus Kalter Krieg / Atom / Militär- und Spionage-Geheimnissen** (Kat. 2–4: verlorene Atombomben, Raketen-Unfälle, Spionagetunnel/-kabel, geheime Basen, Doppelagenten). Das sind die Spitzenreiter (IG 146–171, YT 974–1.246 Views). Schiffs-/Verschwundenen-Rätsel höchstens 1–2 (auf YT/TT ok, auf IG schwach). **Wirtschaft/Kartelle/Banken (Phoebus-Kartell, Cum-Ex …) gar nicht mehr** – überall 1–5 Views. Reine Rätsel ohne Staats-/Militärbezug (Chiffren, Schatzsuchen, alte Artefakte) nur noch selten.

**Verschärft 09.12. (vom User freigegeben):** Von 8 neuen Folgen **6–7 aus Kalter Krieg / Atom / Militär- und Spionage-Geheimnissen** (Top Anfang Dez.: Venona, San-Francisco-Sprühtest, Mond-Atombombe A119, Area 51, Berlin-Tunnel, Broken Arrows – längste Watchtime 10–33 s). Höchstens **1 Folge** ohne Staats-/Militärbezug (Voynich, Flight 19, Leuchtturm, Geisterschiffe liefen zuletzt bei 2–13 IG-Views). Stil, Länge und Format bleiben unverändert.

## Eiserne Regeln
- Nur **belegte Fakten** (freigegebene Akten, Gerichtsurteile, Parlaments-/Senatsberichte, seriöse Historiker). Jede Folge braucht im Feld `quellen` mindestens eine echte Quelle (Name des Berichts/Dokuments, Jahr). Im Zweifel: Thema weglassen.
- Bei Mysterien klar sagen, was bekannt ist und was **nicht** bekannt ist – keine erfundenen Details.
- **Tabu:** Gesundheits-/Impf-Falschinfos, Wahlbetrugs-Behauptungen, Hetze gegen Gruppen (Religion, Herkunft …), Anschuldigungen gegen lebende Privatpersonen, aktuelle Tragödien/Anschläge, Flat Earth/Fake-Wissenschaft.
- Keine Wiederholung: vorher `episoden/gepostet/` und `episoden/warteschlange/` prüfen. Ein Thema nur in Ausnahmefällen erneut – dann mit klar neuem Blickwinkel ("Part 2") und frühestens nach 30 Tagen.

## Aufbau einer Folge (18–24 Sekunden, 6–7 Szenen) – Ziel: Zuschauer bis zum Ende halten
**Messwerte 29.11.:** Durchschnittliche Wiedergabe TikTok nur **4–6 s**, Instagram 7–11 s → die ersten 2 Sekunden entscheiden alles. Kürzer = höhere Abschlussrate.
- **Szene 1 = das Ergebnis zuerst**, nicht die Vorgeschichte. Nie mit Jahreszahl oder „In 19xx…“ anfangen. Gut: „Hundreds danced for days. Some reportedly *died.*“ Schlecht: „In 1518, a woman began dancing in a street.“ Jahreszahl kommt in Szene 2.
- Szene 1 braucht das stärkste Bild (Archivfoto) – es ist gleichzeitig das Vorschaubild auf TikTok.
- **YouTube-Titel-Daten:** 1.000+ Aufrufe hatten *konkretes Ding + Rätsel*: „They Lost A Hydrogen Bomb“, „The Spy Tunnel Under Berlin“, „He Jumped With $200,000“, „The Ship With No One Aboard“. **Fast 0 Aufrufe** hatten Menschenversuch-/„they did it to you“-Titel: „They Tested It On Sailors“, „They Weaponized The Rain“, „The Navy Sprayed a City“, „They Denied This Base Existed“. Solche Themen (Menschenversuche, Biowaffen, Wetterwaffen) nur selten und sachlich-historisch betiteln („The Fog Test Over San Francisco, 1950“), nie reißerisch.
- Bevorzugt: Spionage, verlorene Atombomben, geheime Orte, verschwundene Menschen/Schiffe – das läuft auf allen drei Plattformen am besten.
Messwerte (24.11.): Reels werden im Schnitt nur 10–14 s von 35 s geschaut, Likes/Shares fast 0. Deshalb:
1. **Hook in Szene 1** (max. 8 Wörter): Sofort die **konkreteste, schockierendste Tatsache** – keine Floskel wie „This sounds like fiction“. Gut: „The CIA secretly owned the world's top *encryption* company.“, „A U.S. bomber dropped *two nukes* on North Carolina.“ Schlecht: „This sounds like a conspiracy theory.“
- **`yt_titel` (PFLICHT seit 09.12., User):** eigener YouTube-Titel als **provokante Frage**, max. 60 Zeichen, konkretes Ding + Rätsel, z. B. „Why Did The CIA Build A Spy Cat?“, „Is There Still An H-Bomb Off Georgia?“, „Who Really Sank The Scorpion?“. Kein „#shorts“ (wird angehängt). Keine Lüge, keine Clickbait-Behauptung, die das Video nicht einlöst.
- **Zahl im Titel (User-Freigabe 10.12.):** Steckt eine konkrete Zahl im Thema (Truppen, Dollar, Tote, Jahre, Meter), MUSS sie in `yt_titel` UND `titel` stehen. Daten 10.12.: „The Soviets Hid 40,000 Troops“ 261 Aufrufe, „They Caught Spy Film Mid-Air“ 183, Fragetitel ohne Zahl vom 7.–9.12. meist 0–4. Zahl + Aussage darf die Frage ersetzen („The Soviets Hid 40,000 Troops In Cuba“).
- **Schneller Einstieg (User 10.12.):** Das echte Foto/Dokument erscheint schon nach ~0,6 s. Deshalb bekommt **Szene 1 immer ein echtes Archivfoto** (stärkstes Bild der Folge), wenn eines existiert.
- **Themen-Bonus (Stream-Daten 10.12.):** Ausbrüche/Fluchten (Alcatraz) und Täuschungsoperationen (Operation Mincemeat, Ghost Army) halten Zuschauer am längsten → bevorzugt einplanen.
- **`stil`** NICHT setzen.
2. **`titel` = Hook-Titel auf dem Bildschirm** (erscheint gross in den ersten 2–3 s): max. 6 Wörter, Neugier-Lücke, verrät nicht alles. Z. B. „They Hid It Under A Hotel“, „The Ship That Wasn't A Ship“.
   **`hook_kurz`** (Test seit 05.12.): 1–3 Wörter, z. B. „THEY LIED“, „IT WAS REAL“. Steht in Szene 1 ein Mensch im Bild (Archivfoto/Clip), wird dieser Text riesig HINTER die Person gesetzt (Person freigestellt davor) – ersetzt dann den `titel`-Hook. Fehlt eine Person, gilt `titel` wie gehabt.
3. Szenen 2–6: Fakten in kurzen Sätzen (max. ~12 Wörter pro Szene), jede Szene bringt etwas Neues. Zahlen und Jahreszahlen machen es glaubwürdig. Ab Szene 3 eine **offene Schleife**: „But the strangest part came later.“
4. Wendepunkt/Beweis: „In 1997, the documents were *declassified.*“
5. Schluss: **eine Frage, auf die man kommentieren will** (Meinung, kein Ja/Nein-Wissen): „Would you have believed it in 1975?“, „What do you think they're hiding today?“ – dann „Follow for more files.“
- **caption**: 1. Zeile = neuer Mini-Hook (nicht der Videotext). Danach 1–2 Sätze, dann dieselbe Kommentar-Frage. Bei 2–3 Folgen pro Tag zusätzlich: „Send this to someone who doesn't believe it.“ (Shares sind das stärkste Signal.) Max. 5 passende Hashtags.
- Wichtige Wörter mit `*Sternchen*` markieren (werden gelb). Pro Szene höchstens 1–2 Markierungen.
- `suche`: 2–3 kurze, **konkrete, sichtbare** englische Stock-Footage-Begriffe je Szene (Dinge, die man filmen kann: „submarine underwater“, „cia headquarters“, „old typewriter“, „radar screen“ – keine abstrakten Wörter wie „secret“, „mystery“, „truth“) (z. B. „old documents“, „dark corridor“, „military jet“). Keine Personennamen (Stockvideos zeigen keine echten Personen).

## Echte Archivfotos – PFLICHT (wirkt deutlich stärker als Stockclips)
Messwerte (26.11.): A119 mit echtem Archivmaterial wird im Schnitt **85 s** geschaut, normale Stockclip-Folgen nur ~10 s. Spionage/geheime Orte im Kalten Krieg (Berlin-Tunnel 1.113 YouTube-Aufrufe, Bunker unterm Hotel 523 TikTok-Aufrufe) laufen am besten.
- **Pflicht:** mindestens 4 Archivfotos je Folge, **Szene 1 möglichst mit echtem Foto** (Hook + Beweisbild in den ersten 2 Sekunden). Folgen ohne Archivfotos nur, wenn die Suche technisch scheitert – dann im Abschlussbericht melden.
- Bei der Themenwahl Themen bevorzugen, zu denen es gute gemeinfreie Fotos gibt (U.S.-Regierung, NARA, NASA, Militär, alte Gemälde/Stiche bei historischen Mysterien).
- Je Folge 4–8 echte Fotos, vor allem in Szene 1 und beim Beweis. Themen mit guten Fotos bevorzugen (U.S.-Regierung, NARA, NASA, Militär).
- Suchen: `python3 scripts/archiv_suche.py bitmap "Soviet submarine B-59"` (macht absichtlich Pausen; bei Fehler 429 aufhören und später weitermachen). Klappt das Netz nicht, Folge ohne Archivfotos schreiben.
- Nur **Public domain oder CC0**, nur wenn Beschreibung auf Commons eindeutig zum Satz passt. Bei Filmfiguren, unklarer Herkunft oder Zweifel an der Lizenz: weglassen. Keine Leichen/Verletzten, keine lebenden Privatpersonen.
- Je Szene 1–2 Fotos: `"archiv": [{"datei": "File:Soviet b-59 submarine.jpg", "hinweis": "The real B-59"}], "nur_archiv": true`
- `hinweis` (max. 26 Zeichen) muss stimmen: „Real photo, 1962“ nur beim echten Ereignis, sonst „Archive: …“, „Replica“, „Painting, 1861“.
- Auf Folgenebene `"klang": "voll"` setzen. Mit Archivfotos endet die caption auf: `AI voice & edit. Footage: Pixabay/Pexels. Archive images: Wikimedia Commons (public domain/CC0).`
- Echte Filmclips: vorhandene Dateien aus `archiv/` nutzen mit `{"film": "archiv/redwing_boom.mp4", "hinweis": "Nuclear test film, 1956"}` (redwing_* = US-Atomtest 1956, ice_* = Camp Century, cuba_* = Wochenschau Okt. 1962, berlin_map = geteiltes Berlin). Nur wenn es inhaltlich passt; keine neuen Filme hochladen.
- `suche` bleibt in jeder Szene Pflicht (Ersatz, falls ein Foto nicht lädt).

## Dateiformat
Dateiname: `episoden/warteschlange/JJJJMMTT-NN_stichwort.json` (NN = 01..08, bestimmt die Reihenfolge).
```json
{
  "id": "20261123-01_northwoods",
  "sprache": "en",
  "label": "Conspiracy that was TRUE",
  "titel": "…",
  "yt_titel": "Why Did …?",
  "klang": "voll",
  "szenen": [ { "text": "…", "suche": ["…", "…"], "archiv": [{"datei": "File:….jpg", "hinweis": "Real photo, 1962"}], "nur_archiv": true } ],
  "caption": "1–2 Sätze + Frage an die Zuschauer. Endet mit: AI voice & edit. Footage: Pixabay/Pexels. Archive images: Wikimedia Commons (public domain/CC0).",
  "hashtags": ["#conspiracy", "#declassified", "…max 10"],
  "quellen": ["…"],
  "story_frage": "Kurze TRUE-or-FAKE-Behauptung für die Story, max. 12 Wörter, z. B. \"The CIA once tried to bug a cat.\""
}
```

## Test 02.12.: Kurzformat (User-Freigabe)
TikTok-Zuschauer springen nach 3–5 s ab. Deshalb täglich **2 von 8 Folgen** im Kurzformat: Feld `"format": "kurz"`, 4–5 Szenen, 30–40 gesprochene Wörter (12–15 s), nur EINE verblüffende Tatsache + Beweis + Frage. Nach ~1 Woche Aufrufe/Wiedergabezeit gegen normale Folgen vergleichen (Vorschlag in vorschlaege/).
## Test 02.12.: Langformat für TikTok-Auszahlung (User-Freigabe)
TikTok zahlt (Creator Rewards) nur für Videos **über 1 Minute**. Deshalb täglich **2 von 8 Folgen** (NN 01 und NN 05) im Langformat: Feld `"format": "lang"`, 10–12 Szenen, 160–180 gesprochene Wörter (65–75 s). Gleicher Stil und gleicher Hook, aber die Geschichte hat Platz: Hook → Hintergrund → Wendung → Beweis/Archivfoto → zweite Wendung → Frage. Alle 2–3 Szenen eine neue Überraschung, sonst springen die Leute ab. Nach ~1 Woche Wiedergabezeit gegen normale Folgen vergleichen (Vorschlag in vorschlaege/).

## Buch-Tipp (Partnerlink, ab 02.12.)
Jede Folge bekommt das Feld `"buch_suche"`: 2–5 englische Wörter, mit denen man auf Amazon ein seriöses Sachbuch oder eine Doku zum Thema findet (z. B. "Flight 19 Bermuda Triangle book"). Der Link wird nur in YouTube-Beschreibungen eingesetzt und nur, wenn der Partner-Tag hinterlegt ist.

Archivfotos: Feld `"archiv_begriffe"` (2–4 genaue Commons-Suchbegriffe) – der GitHub-Build sucht die Fotos selbst (scripts/archiv_auto.py).
