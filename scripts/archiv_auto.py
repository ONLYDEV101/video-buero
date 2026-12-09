# Ergänzt Archivfotos (Wikimedia Commons, nur Public Domain/CC0) in Folgen, die noch keine haben.
# Grund (02.12.): Der Cloud-Agent erreicht Wikimedia nicht -> Folgen kamen ohne Fotos, obwohl Archivfotos
# die Wiedergabezeit vervielfachen. Der Agent schreibt deshalb nur "archiv_begriffe" (2-4 genaue Suchbegriffe),
# die Fotos sucht dieses Skript im GitHub-Build (dort ist das Netz frei).
# Aufruf: python3 scripts/archiv_auto.py episoden/warteschlange/X.json [...]   (--probe = nur anzeigen)
import json, re, sys, time, urllib.parse, urllib.request

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
KOPF = {"User-Agent": "video-buero/2 (automated video tool)"}
TABU = re.compile(r"corpse|dead body|cadaver|autopsy|victim|grave|skull|wound|injur|execution|hanged|lynch|nude", re.I)
FUELL = {"the", "and", "with", "from", "that", "this", "over", "into", "under", "after", "photo", "image", "file"}
CREDIT = "Archive images: Wikimedia Commons (public domain/CC0)."


def suche(begriff):
    url = "https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode({
        "action": "query", "format": "json", "generator": "search", "gsrsearch": begriff + " filetype:bitmap",
        "gsrnamespace": 6, "gsrlimit": 20, "prop": "imageinfo", "iiprop": "size|extmetadata"})
    for versuch in range(3):
        try:
            d = json.load(urllib.request.urlopen(urllib.request.Request(url, headers=KOPF), timeout=30))
            break
        except Exception as e:
            print(f"  Suche '{begriff}' Fehler: {str(e)[:80]} – warte")
            time.sleep(20 * (versuch + 1))
    else:
        return []
    woerter = [w for w in re.findall(r"[a-z0-9-]+", begriff.lower()) if len(w) > 3 and w not in FUELL]
    treffer = []
    for p in sorted(d.get("query", {}).get("pages", {}).values(), key=lambda p: p.get("index", 99)):
        i = p["imageinfo"][0]; m = i["extmetadata"]
        lizenz = m.get("LicenseShortName", {}).get("value", "").strip().lower()
        if not re.match(r"(public domain|cc0|pd\b)", lizenz) or i["width"] < 700 or i["height"] < 450:
            continue
        text = (p["title"] + " " + re.sub("<[^>]+>", " ", m.get("ImageDescription", {}).get("value", ""))
                + " " + re.sub("<[^>]+>", " ", m.get("Categories", {}).get("value", ""))).lower()
        if TABU.search(text):
            continue
        # 09.12. (High-End-Regel): Gemälde-Porträts aus Kunstsammlungen ("Name (by Maler) – Ort") zeigen fast nie
        # die Person der Geschichte ("British Embassy Ankara" -> Porträt George V. statt Cicero)
        if re.search(r"\(by [^)]+\)", p["title"]):
            continue
        # streng: ganzer Begriff als Wortgruppe ODER alle Suchwörter im Titel (02.12.: "Ghost Army" fand sonst
        # moderne "Anduril Ghost X"-Drohnen der U.S. Army)
        phrase = " ".join(woerter)
        titel = p["title"].lower()
        if woerter and phrase not in re.sub(r"[^a-z0-9-]+", " ", text) and not all(w in titel for w in woerter):
            continue
        treffer.append((phrase not in re.sub(r"[^a-z0-9-]+", " ", titel), p["title"]))
    return [t for _, t in sorted(treffer, key=lambda x: x[0])]    # Treffer mit Begriff im Dateinamen zuerst


def ergaenzen(pfad, probe=False):
    d = json.load(open(pfad, encoding="utf-8"))
    szenen = d["szenen"]
    if any(a.get("datei") or a.get("film") for s in szenen for a in (s.get("archiv") or [])):
        print(pfad, "hat schon Archivfotos"); return
    begriffe = d.get("archiv_begriffe") or []
    if not begriffe:
        print(pfad, "ohne archiv_begriffe – übersprungen"); return
    fotos = []
    for b in begriffe:
        for t in suche(b):
            if t not in fotos:
                fotos.append(t)
        time.sleep(4)
    # bevorzugt je Begriff den besten Treffer, dann auffüllen
    fotos = fotos[:6]
    if not fotos:
        print(pfad, "keine passenden gemeinfreien Fotos gefunden"); return
    # Szene 1 (Hook) + gleichmäßig über die Mitte verteilt; letzte Szene (Frage/Follow) bleibt Stockclip
    plaetze = [0] + [round(1 + k * (len(szenen) - 3) / max(1, len(fotos) - 2)) for k in range(len(fotos) - 1)]
    for foto, nr in zip(fotos, plaetze):
        sz = szenen[min(nr, len(szenen) - 2)]
        sz.setdefault("archiv", []).append({"datei": foto, "hinweis": "Archive photo"})
        sz["nur_archiv"] = True
    d["klang"] = "voll"
    if "Wikimedia" not in d.get("caption", ""):
        d["caption"] = d.get("caption", "").rstrip() + "\n\n" + CREDIT
    print(pfad, "->", len(fotos), "Archivfotos:", ", ".join(f[5:50] for f in fotos))
    if not probe:
        json.dump(d, open(pfad, "w", encoding="utf-8"), ensure_ascii=False, indent=2)


if __name__ == "__main__":
    probe = "--probe" in sys.argv
    for p in [a for a in sys.argv[1:] if a.endswith(".json")]:
        try:
            ergaenzen(p, probe)
        except Exception as e:
            print(p, "Fehler:", e)    # Fotos sind Kür – Build läuft trotzdem weiter
