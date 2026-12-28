# Ergänzt Archivfotos (Wikimedia Commons, nur Public Domain/CC0) in Folgen, die noch keine haben.
# Grund (02.12.): Der Cloud-Agent erreicht Wikimedia nicht -> Folgen kamen ohne Fotos, obwohl Archivfotos
# die Wiedergabezeit vervielfachen. Der Agent schreibt deshalb nur "archiv_begriffe" (2-4 genaue Suchbegriffe),
# die Fotos sucht dieses Skript im GitHub-Build (dort ist das Netz frei).
# Aufruf: python3 scripts/archiv_auto.py episoden/warteschlange/X.json [...]   (--probe = nur anzeigen)
import base64, json, os, re, sys, time, urllib.parse, urllib.request

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
KOPF = {"User-Agent": "video-buero/2 (automated video tool)"}
TABU = re.compile(r"corpse|dead body|cadaver|autopsy|victim|grave|skull|wound|injur|execution|hanged|lynch|nude", re.I)
FUELL = {"the", "and", "with", "from", "that", "this", "over", "into", "under", "after", "photo", "image", "file"}
CREDIT = "Archive images: Wikimedia Commons (public domain/CC0)."
VORSCHAU = {}   # Dateiname -> (Vorschaubild-URL, Beschreibung)


# 10.12.: Bildprüfung mit Gemini (sieht das Foto) – vorher landeten Fotos zufällig verteilt in Szenen
# (Antikythera: Statuen aus demselben Wrack statt des Mechanismus). Jetzt: nur Fotos, die zur Szene passen,
# und jedes Foto in die Szene, über die gerade gesprochen wird. Ohne Schlüssel/bei Fehler: alter Weg.
_MODELL = None


def _gemini(teile):
    global _MODELL
    key = os.environ.get("GEMINI_API_KEY") or (open(os.path.expanduser("~/.gemini_key")).read().strip()
                                               if os.path.exists(os.path.expanduser("~/.gemini_key")) else "")
    if not key:
        return None
    kopf = {"x-goog-api-key": key, "Content-Type": "application/json"}
    if _MODELL is None:
        d = json.load(urllib.request.urlopen(urllib.request.Request(
            "https://generativelanguage.googleapis.com/v1beta/models?pageSize=200", headers=kopf), timeout=30))
        kand = [m["name"] for m in d.get("models", []) if "generateContent" in m.get("supportedGenerationMethods", [])
                and "flash" in m["name"] and not re.search(r"image|tts|live|audio|exp|preview|lite", m["name"])]
        _MODELL = sorted(kand, key=lambda n: [int(x) for x in re.findall(r"\d+", n)], reverse=True)[0] if kand else "models/gemini-2.5-flash"
        print("  Bildprüfung mit", _MODELL)
    body = {"contents": [{"parts": teile}], "generationConfig": {"temperature": 0, "maxOutputTokens": 2048,
                                                                 "responseMimeType": "application/json"}}
    d = json.load(urllib.request.urlopen(urllib.request.Request(
        f"https://generativelanguage.googleapis.com/v1beta/{_MODELL}:generateContent", json.dumps(body).encode(), kopf), timeout=60))
    return json.loads(d["candidates"][0]["content"]["parts"][0]["text"])


def pruefen(datei, szenen, thema):
    """-> (passt, szenen_index) per Bildanalyse; None wenn nicht prüfbar."""
    url, beschreibung = VORSCHAU.get(datei, (None, ""))
    if not url:
        return None
    bild = urllib.request.urlopen(urllib.request.Request(url, headers=KOPF), timeout=30).read()
    NL = chr(10)
    liste = NL.join(f"{k}: {s.get('text', '')}" for k, s in enumerate(szenen[:-1]))
    frage = (f"This is a candidate archive photo for a short true-story video about: {thema}.{NL}"
             f"Commons file: {datei}{NL}Commons description: {beschreibung}{NL}{NL}"
             f"Narration per scene:{NL}{liste}{NL}{NL}"
             "Look at the photo. Does it clearly show something the narration of ONE scene is talking about "
             "(the actual object, person, place, vehicle or document - not just something from the same era, the same "
             "shipwreck, the same country or a loosely related topic)? Reject maps-only images, logos, modern unrelated "
             "photos, artworks of other people. Answer JSON: {\"fits\": true/false, \"scene\": <number>, \"why\": \"...\"}")
    r = _gemini([{"inline_data": {"mime_type": "image/jpeg", "data": base64.b64encode(bild).decode()}}, {"text": frage}])
    if not isinstance(r, dict):
        return None
    return bool(r.get("fits")), int(r.get("scene", 0) or 0), str(r.get("why", ""))[:90]


def artikelbilder(begriff):
    """Bilder des passenden englischen Wikipedia-Artikels (gleiches Antwortformat wie die Commons-Suche)."""
    url = "https://en.wikipedia.org/w/api.php?" + urllib.parse.urlencode({
        "action": "query", "format": "json", "titles": begriff, "redirects": 1, "generator": "images", "gimlimit": 30,
        "prop": "imageinfo", "iiprop": "size|extmetadata|url", "iiurlwidth": 512})
    try:
        d = json.load(urllib.request.urlopen(urllib.request.Request(url, headers=KOPF), timeout=30))
    except Exception as e:
        print(f"  Wikipedia-Artikel '{begriff}': {str(e)[:80]}"); return {}
    seiten = {k: p for k, p in d.get("query", {}).get("pages", {}).items()
              if p.get("imageinfo") and re.search(r"\.(jpe?g|png|tiff?)$", p["title"], re.I)}
    print(f"  Wikipedia-Artikel '{begriff}': {len(seiten)} Bilder")
    return {"query": {"pages": seiten}}


def suche(begriff):
    url = "https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode({
        "action": "query", "format": "json", "generator": "search", "gsrsearch": begriff + " filetype:bitmap",
        "gsrnamespace": 6, "gsrlimit": 20, "prop": "imageinfo", "iiprop": "size|extmetadata|url", "iiurlwidth": 512})
    for versuch in range(3):
        try:
            d = json.load(urllib.request.urlopen(urllib.request.Request(url, headers=KOPF), timeout=30))
            # 20.12.: Bei Überlastung kommt HTTP 200 mit {"error": "cirrussearch-too-busy-error"} – das galt bisher
            # als "0 Treffer" (A-4 Skyhawk lief deshalb ohne ein einziges Archivfoto). Jetzt: neuer Versuch.
            if d.get("error"):
                raise RuntimeError(d["error"].get("code", "API-Fehler"))
            break
        except Exception as e:
            print(f"  Suche '{begriff}' Fehler: {str(e)[:80]} – warte")
            time.sleep(12 * (versuch + 1))
    else:
        d = artikelbilder(begriff)     # 28.12.: Commons-Suche dauernd überlastet -> Bilder aus dem Wikipedia-Artikel
    woerter = [w for w in re.findall(r"[a-z0-9-]+", begriff.lower()) if len(w) > 3 and w not in FUELL]
    treffer = []
    for p in sorted(d.get("query", {}).get("pages", {}).values(), key=lambda p: p.get("index", 99)):
        i = p["imageinfo"][0]; m = i.get("extmetadata") or {}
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
        VORSCHAU[p["title"]] = (i.get("thumburl"), text[:300])
    return [t for _, t in sorted(treffer, key=lambda x: x[0])]    # Treffer mit Begriff im Dateinamen zuerst


def _glatt(t):
    return " " + re.sub(r"[^a-z0-9]+", " ", t.lower()).strip() + " "


def eindeutig(fotos, begriffe, szenen):
    """Fotos ohne Bildprüfung: ganzer Begriff im Dateinamen, Begriff mit mind. 2 Wörtern oder ein langes Eigenwort."""
    gut, plaetze, belegt = [], [], set()
    for b in sorted(begriffe, key=len, reverse=True):
        g = _glatt(b)
        if len(g.split()) < 2 and len(g.strip()) < 8:
            continue
        for f in fotos:
            if f in gut or g not in _glatt(f):
                continue
            wort = max(g.split(), key=len)
            kand = [i for i, s in enumerate(szenen[:-1]) if wort in _glatt(s.get("text", "")) and i not in belegt] or ([0] if 0 not in belegt else [])
            if kand:
                gut.append(f); plaetze.append(kand[0]); belegt.add(kand[0])
                print(f"  eindeutig Szene {kand[0]}: {f[5:70]}")
    return gut, plaetze


def ergaenzen(pfad, probe=False):
    d = json.load(open(pfad, encoding="utf-8"))
    szenen = d["szenen"]
    if any(a.get("datei") or a.get("film") for s in szenen for a in (s.get("archiv") or [])):
        print(pfad, "hat schon Archivfotos"); return
    begriffe = d.get("archiv_begriffe") or []
    if not begriffe:
        print(pfad, "ohne archiv_begriffe – übersprungen"); return
    fotos, gesehen = [], set()
    for b in begriffe:
        for t in suche(b):
            stamm = re.sub(r"\W+", "", os.path.splitext(t)[0].lower())   # gleiches Foto als .jpg und .tif nur einmal
            if stamm not in gesehen:
                gesehen.add(stamm); fotos.append(t)
        time.sleep(4)
    plaetze = None
    if fotos:
        # 10.12.: jedes Foto per Bildanalyse prüfen und der passenden Szene zuordnen
        thema = d.get("titel") or d.get("yt_titel") or szenen[0].get("text", "")
        geprueft, belegt = [], set()
        try:
            for f in fotos[:10]:
                r = pruefen(f, szenen, thema)
                if r is None:
                    raise RuntimeError("nicht prüfbar")
                passt, nr, warum = r
                nr = max(0, min(nr, len(szenen) - 2))
                print(f"  {'OK ' if passt else 'NEIN'} Szene {nr}: {f[5:60]} – {warum}")
                if passt and nr in belegt:
                    # Szene schon belegt: nächste freie Nachbarszene (Foto passt ja zum Thema)
                    frei = [k for k in range(len(szenen) - 1) if k not in belegt]
                    if frei:
                        nr = min(frei, key=lambda k: (abs(k - nr), k))
                if passt and nr not in belegt:
                    geprueft.append((f, nr)); belegt.add(nr)
                if len(geprueft) >= 6:
                    break
                time.sleep(1)
            fotos, plaetze = [f for f, _ in geprueft], [n for _, n in geprueft]
        except Exception as e:
            # 28.12.2026: nie mehr blind verteilen (Weinberge "Luna" im Apollo-Video, Handschrift im Ekranoplan-Video).
            # Ohne Bildprüfung zählen nur Fotos, deren Dateiname den ganzen Suchbegriff trägt, und zwar in Szenen,
            # in denen genau dieses Ding genannt wird (sonst im Einstieg).
            print("  Bildprüfung nicht möglich (", str(e)[:80], ") – nur eindeutige Dateinamen")
            fotos, plaetze = eindeutig(fotos, begriffe, szenen)
    # bevorzugt je Begriff den besten Treffer, dann auffüllen
    fotos = fotos[:6]
    if not fotos:
        print(pfad, "keine passenden gemeinfreien Fotos gefunden"); return
    if plaetze is None:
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
