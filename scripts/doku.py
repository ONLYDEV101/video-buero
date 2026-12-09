# -*- coding: utf-8 -*-
"""Baut eine lange Doku (1920x1080) aus dokus/<datei>.json.

    python scripts/doku.py dokus/warteschlange/wirecard_en.json

JSON:
{ "id": "...", "sprache": "en", "stimme": "en-US-AndrewMultilingualNeural", "rate": "-4%",
  "titel": "...", "beschreibung": "...", "tags": [...], "quellen": [...],
  "abschnitte": [
     {"kapitel": "CHAPTER 1", "untertitel": "The Rise"},
     {"text": "Gesprochener Absatz ...", "bilder": [
         {"archiv": "File:....jpg", "hinweis": "Real photo, 2018"},
         {"suche": ["stock term", "other term"]},
         {"karte": "€1.9 BILLION", "unter": "that never existed"},
         {"zitat": "Text eines Dokuments", "quelle": "EY, 18 June 2020"} ]} ] }
"""
import asyncio, json, os, random, re, shutil, sys, tempfile, textwrap, urllib.parse, urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from render import run, dauer, gruenschirm, klangteppich  # noqa: E402

W, H, FPS = 1920, 1080, 30
BASIS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ANTON = os.path.join(BASIS, "fonts", "Anton-Regular.ttf").replace("\\", "/")
MONO = next((p for p in ("/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf", "C:/Windows/Fonts/consola.ttf") if os.path.exists(p)), ANTON)
GELB, PAPIER = "0xFFE500", "0xE9E4D6"
ENC = ["-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", "-r", str(FPS), "-an"]


def pfad(p):
    return "'" + p.replace("\\", "/").replace(":", "\\:") + "'"


def textdatei(tmp, name, text):
    p = os.path.join(tmp, name)
    open(p, "w", encoding="utf-8").write(text)
    return pfad(p)


# ------------------------------------------------------------------ Stimme (Edge, wie Probe Nr. 6)
def sprechen(text, stimme, rate, ziel):
    import edge_tts
    import time
    mp3 = ziel[:-4] + ".mp3"

    def versuche(txt, datei, anzahl):
        for v in range(anzahl):
            try:
                asyncio.run(edge_tts.Communicate(txt, stimme, rate=rate).save(datei))
                if os.path.getsize(datei) > 1000:
                    return True
            except Exception as e:
                print("  Stimme Versuch", v + 1, "ging nicht:", str(e)[:100])
            time.sleep(min(60, 4 * 2 ** v))
        return False

    if not versuche(text, mp3, 5):
        # Notfall: Satz für Satz sprechen und zusammensetzen
        saetze = [s for s in re.split(r"(?<=[.!?])\s+", text) if s.strip()]
        teile = []
        for n, s in enumerate(saetze):
            d = f"{ziel[:-4]}_s{n}.mp3"
            if not versuche(s, d, 8):
                raise RuntimeError("Edge-Stimme nicht erreichbar")
            teile.append(d)
        liste = ziel[:-4] + "_s.txt"
        open(liste, "w").write("".join(f"file '{p.replace(os.sep, '/')}'\n" for p in teile))
        run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", liste, "-c", "copy", mp3])
    run(["ffmpeg", "-y", "-i", mp3, "-ar", "44100", "-ac", "2", ziel])


# ------------------------------------------------------------------ Stockclips (Querformat)
class Stock:
    def __init__(self, zufall):
        self.zufall, self.benutzt, self.cache = zufall, set(), {}

    ALLGEMEIN = {"night", "dark", "empty", "close", "view", "with", "from", "office", "city"}
    NATUR = r"(mountain|forest|tree|lake|beach|flower|sunset|waterfall|animal|bird|snow|meadow|volcano|desert|river|jungle|savanna|fuji|alps|alpine|valley|hill|countryside|landscape|neon sign|cartoon)s?"

    def passt(self, q, beschreibung):
        """Wie gut passt ein Clip zur Suche? Wörter aus Pexels-URL bzw. Pixabay-Tags vergleichen."""
        b = beschreibung.lower().replace("-", " ")
        if re.search(r"cartoon|animat|illustration|infographic|green ?screen|chroma|fantasy|anime", b):
            return -1
        if re.search(self.NATUR, b) and not re.search(self.NATUR, q.lower()):
            return -1
        woerter = [w for w in re.findall(r"[a-z]{3,}", q.lower())]
        wichtig = [w for w in woerter if w not in self.ALLGEMEIN] or woerter
        return sum(2 for w in wichtig if w[:5] in b) + sum(1 for w in woerter if w in self.ALLGEMEIN and w[:5] in b)

    def suche(self, q):
        if q in self.cache:
            return self.cache[q]
        treffer = []
        key = os.environ.get("PEXELS_API_KEY")
        if key:
            try:
                url = "https://api.pexels.com/videos/search?" + urllib.parse.urlencode({"query": q, "orientation": "landscape", "per_page": 20})
                d = json.load(urllib.request.urlopen(urllib.request.Request(url, headers={"Authorization": key, "User-Agent": "video-buero/2"}), timeout=30))
                for v in d.get("videos", []):
                    f = sorted([f for f in v.get("video_files", []) if f.get("width", 0) >= 1280 and f.get("height", 0) < f.get("width", 0)],
                               key=lambda f: abs(f["width"] - 1920))
                    wert = self.passt(q, v.get("url", ""))
                    if f and wert >= 2:
                        treffer.append((wert, v["id"], f[0]["link"]))
            except Exception as e:
                print(f"  Pexels '{q}':", str(e)[:120])
        pix = os.environ.get("PIXABAY_API_KEY")
        if pix and len(treffer) < 4:
            try:
                url = "https://pixabay.com/api/videos/?" + urllib.parse.urlencode({"key": pix, "q": q, "per_page": 20, "safesearch": "true", "video_type": "film"})
                d = json.load(urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "video-buero/2"}), timeout=30))
                for v in d.get("hits", []):
                    g = sorted([f for f in v.get("videos", {}).values() if f.get("url") and f.get("width", 0) >= 1280], key=lambda f: abs(f["width"] - 1920))
                    wert = self.passt(q, v.get("tags", ""))
                    if g and wert >= 2:
                        treffer.append((wert, "pb%s" % v["id"], g[0]["url"]))
            except Exception as e:
                print(f"  Pixabay '{q}':", str(e)[:120])
        self.zufall.shuffle(treffer)
        treffer.sort(key=lambda x: -x[0])
        treffer = [(vid, link) for _, vid, link in treffer]
        print(f"  Suche '{q}': {len(treffer)} passende Clips")
        self.cache[q] = treffer
        return treffer

    def clip(self, anfragen, ziel):
        for q in anfragen:
            for vid, link in self.suche(q):
                if vid in self.benutzt:
                    continue
                self.benutzt.add(vid)
                try:
                    with urllib.request.urlopen(urllib.request.Request(link, headers={"User-Agent": "video-buero/2"}), timeout=90) as r, open(ziel, "wb") as f:
                        shutil.copyfileobj(r, f)
                    if not gruenschirm(ziel):
                        return True
                except Exception as e:
                    print("  Clip-Download:", str(e)[:120])
        return False


# ------------------------------------------------------------------ Fotos (gemeinfrei, CC0, CC BY, CC BY-SA mit Namensnennung)
def bild_laden(titel, ziel):
    kopf = {"User-Agent": "video-buero/2 (automated video tool)"}
    try:
        url = "https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode({
            "action": "query", "format": "json", "titles": titel, "prop": "imageinfo", "iiprop": "url|extmetadata", "iiurlwidth": 1920})
        seite = next(iter(json.load(urllib.request.urlopen(urllib.request.Request(url, headers=kopf), timeout=30))["query"]["pages"].values()))
        info = seite["imageinfo"][0]
        m = info["extmetadata"]
        lizenz = m.get("LicenseShortName", {}).get("value", "").strip()
        if not re.match(r"(public domain|cc0|pd|cc by(-sa)? [234])", lizenz.lower()):
            print(f"  Foto abgelehnt ({lizenz}): {titel}")
            return None
        with urllib.request.urlopen(urllib.request.Request(info.get("thumburl") or info["url"], headers=kopf), timeout=60) as r, open(ziel, "wb") as f:
            shutil.copyfileobj(r, f)
        autor = re.sub(r"<[^>]+>", "", m.get("Artist", {}).get("value", "")).strip()[:60] or "unknown"
        print(f"  Foto: {titel} ({lizenz}, {autor})")
        return "" if re.match(r"(public domain|cc0|pd)", lizenz.lower()) else f"{titel[5:]} by {autor} ({lizenz}), Wikimedia Commons"
    except Exception as e:
        print(f"  Foto ging nicht: {titel}: {str(e)[:150]}")
        return None


# ------------------------------------------------------------------ Einstellungen
def e_clip(datei, sek, ziel):
    """Stockclip einpassen. Kaputte/leere Clips: -stream_loop -1 lief am 27./28.11. endlos -> vorher prüfen,
    nur bei Bedarf schleifen, hartes Zeitlimit. Gibt False zurück, wenn der Clip unbrauchbar ist."""
    try:
        laenge = dauer(datei)
    except Exception:
        laenge = 0
    if not laenge or laenge < 0.5:
        print(f"  Clip unbrauchbar ({laenge}), übersprungen")
        return False
    schleife = ["-stream_loop", "-1"] if laenge < sek else []
    try:
        run(["ffmpeg", "-y", *schleife, "-i", datei, "-t", f"{sek:.3f}", "-vf",
             f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},eq=brightness=-0.06:saturation=0.85:contrast=1.05,"
             f"vignette=PI/5,fps={FPS},fade=t=in:d=0.3", *ENC, ziel], timeout=240)
        return True
    except Exception as e:
        print(f"  Clip ging nicht: {str(e)[:120]}")
        return False


def e_foto(foto, sek, hinweis, nr, tmp, ziel):
    # Ruckelfreie Fahrt: fertig zusammensetzen, 2x hochskalieren, zoompan (früher scale je Frame -> Bild vibrierte)
    n = max(1, round(sek * FPS))
    z = f"1+0.07*on/{n}" if nr % 2 else f"1.07-0.07*on/{n}"
    filt = (f"[0:v]format=yuv420p,split[a][b];[a]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},boxblur=30:2,"
            f"eq=brightness=-0.25:saturation=0.4[h];[b]scale=1400:860:force_original_aspect_ratio=decrease,pad=iw+28:ih+28:14:14:{PAPIER}[f];"
            f"[h][f]overlay=x='(W-w)/2':y='(H-h)/2-10',scale={W*2}:{H*2}:flags=bicubic,"
            f"zoompan=z='{z}':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d=1:s={W}x{H}:fps={FPS},vignette=PI/5")
    if hinweis:
        filt += (f",drawtext=expansion=none:fontfile={pfad(ANTON)}:textfile={textdatei(tmp, f'h{nr}.txt', hinweis.upper())}:fontsize=34:fontcolor=black:"
                 f"box=1:boxcolor={GELB}:boxborderw=12:x=80:y=h-110")
    filt += f",fps={FPS},fade=t=in:d=0.3[v]"
    run(["ffmpeg", "-y", "-loop", "1", "-framerate", str(FPS), "-i", foto, "-filter_complex", filt, "-map", "[v]", "-t", f"{sek:.3f}", *ENC, ziel])


def e_karte(gross, klein, sek, nr, tmp, ziel, farbe=GELB):
    filt = (f"noise=alls=8:allf=t,vignette=PI/4,drawtext=expansion=none:fontfile={pfad(ANTON)}:textfile={textdatei(tmp, f'g{nr}.txt', gross.upper())}:"
            f"fontsize=150:fontcolor={farbe}:x=(w-tw)/2:y=(h-th)/2-60:alpha='min(1,t/0.5)'")
    if klein:
        filt += (f",drawtext=expansion=none:fontfile={pfad(ANTON)}:textfile={textdatei(tmp, f'k{nr}.txt', klein.upper())}:fontsize=54:fontcolor=white:"
                 f"x=(w-tw)/2:y=(h/2)+70:alpha='min(1,max(0,(t-0.5)/0.5))'")
    run(["ffmpeg", "-y", "-f", "lavfi", "-i", f"color=c=0x0c0c0c:s={W}x{H}:r={FPS}:d={sek:.3f}", "-vf", filt, *ENC, ziel])


def e_zitat(text, quelle, sek, nr, tmp, ziel):
    zeilen = "\n".join(textwrap.wrap(text, 44))
    filt = (f"drawbox=x=260:y=120:w=1400:h=840:color={PAPIER}:t=fill,noise=alls=6:allf=t,"
            f"drawtext=expansion=none:fontfile={pfad(MONO)}:textfile={textdatei(tmp, f'z{nr}.txt', zeilen)}:fontsize=46:line_spacing=10:fontcolor=0x1a1a1a:"
            f"x=340:y=220:alpha='min(1,t/0.6)'")
    if quelle:
        filt += (f",drawtext=expansion=none:fontfile={pfad(ANTON)}:textfile={textdatei(tmp, f'q{nr}.txt', '— ' + quelle.upper())}:fontsize=40:fontcolor=0xB00000:"
                 f"x=340:y=860")
    filt += ",vignette=PI/5"
    run(["ffmpeg", "-y", "-f", "lavfi", "-i", f"color=c=0x151515:s={W}x{H}:r={FPS}:d={sek:.3f}", "-vf", filt, *ENC, ziel])


def e_kapitel(titel, unter, sek, nr, tmp, ziel):
    filt = (f"drawbox=x=(iw-160)/2:y=430:w=160:h=8:color=0xD01010:t=fill,"
            f"drawtext=expansion=none:fontfile={pfad(ANTON)}:textfile={textdatei(tmp, f'c{nr}.txt', titel.upper())}:fontsize=64:fontcolor=0xD01010:x=(w-tw)/2:y=330,"
            f"drawtext=expansion=none:fontfile={pfad(ANTON)}:textfile={textdatei(tmp, f'u{nr}.txt', (unter or '').upper())}:fontsize=120:fontcolor=white:"
            f"x=(w-tw)/2:y=480:alpha='min(1,t/0.6)',fade=t=out:st={sek - 0.4:.2f}:d=0.4")
    run(["ffmpeg", "-y", "-f", "lavfi", "-i", f"color=c=black:s={W}x{H}:r={FPS}:d={sek:.3f}", "-vf", filt, *ENC, ziel])


# ------------------------------------------------------------------ Doku

# 09.12. (User): Dokus mit Gemini-Erzählerstimme - neugierig, fragend, Gänsehaut bei den unfassbaren Stellen
DOKU_REGIE = ("Narrate this like a gripping YouTube documentary narrator: curious and intrigued, genuinely asking the "
              "questions as if wondering together with the viewer, a touch of suspense and disbelief at the creepy or "
              "unbelievable parts, warm, clear and natural, the same calm voice throughout, never shouting, not over-dramatic")


def gemini_sprechen(text, ziel):
    """Abschnitt in Stücken (max. ~700 Zeichen) sprechen, abgeschnittene Stücke neu erzeugen, zusammensetzen."""
    from gemini_tts import sprechen as g_sprechen, vergessen
    stuecke, akt = [], ""
    for satz in re.split(r"(?<=[.!?])\s+", text.strip()):
        if akt and len(akt) + len(satz) > 700:
            stuecke.append(akt); akt = satz
        else:
            akt = (akt + " " + satz).strip()
    if akt:
        stuecke.append(akt)
    teile = []
    for n, st in enumerate(stuecke):
        wav = f"{ziel[:-4]}_g{n}.wav"
        for versuch in range(3):
            g_sprechen(st, DOKU_REGIE, wav, "Charon")
            if dauer(wav) >= len(st) / 21.0:
                break
            print(f"  Stück {n + 1} zu kurz ({dauer(wav):.1f}s) - nochmal")
            vergessen(st, DOKU_REGIE, "Charon")
        teile.append(wav)
    liste = ziel[:-4] + "_g.txt"
    open(liste, "w").write("".join("file '" + os.path.abspath(p).replace(os.sep, "/") + "'" + chr(10) for p in teile))
    run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", liste, "-af", "apad=pad_dur=0.25", "-ar", "44100", "-ac", "2", ziel])


def doku(pfad_json):
    d = json.load(open(pfad_json, encoding="utf-8"))
    did = d["id"]
    zufall = random.Random(did)
    stock = Stock(zufall)
    stimme, rate = d.get("stimme", "en-US-AndrewMultilingualNeural"), d.get("rate", "-4%")
    os.makedirs("out", exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        # Erst ALLE Sprachspuren erzeugen. Blockt Microsoft (Edge) die GitHub-Server, wird die ganze Doku
        # einheitlich mit Kokoro gesprochen (läuft lokal auf dem Runner) statt abzubrechen.
        texte = {i: re.sub(r"\*", "", ab["text"]) for i, ab in enumerate(d["abschnitte"]) if "kapitel" not in ab}
        fertig = False
        if os.environ.get("GEMINI_API_KEY") or os.path.exists(os.path.expanduser("~/.gemini_key")):
            try:
                for i, txt in texte.items():
                    gemini_sprechen(txt, os.path.join(tmp, f"a{i}.wav"))
                fertig = True
                print("  Stimme: Gemini-Erzähler (Charon)")
            except Exception as e:
                print("  Gemini-Stimme ging nicht -> Edge:", str(e)[:200])
        try:
            if not fertig:
                for i, txt in texte.items():
                    sprechen(txt, stimme, rate, os.path.join(tmp, f"a{i}.wav"))
        except RuntimeError as e:
            print(f"  {e} -> Rückfall: komplette Doku mit Kokoro ({d.get('kokoro_stimme', 'am_michael')})")
            from render import kokoro
            for i, txt in texte.items():
                if not kokoro(txt, "en", os.path.join(tmp, f"a{i}.wav"), d.get("kokoro_stimme", "am_michael"), 0.95):
                    raise RuntimeError("Weder Edge noch Kokoro konnten sprechen")
        teile, sprache, t, schlaege, nr, credits = [], [], 0.0, [], 0, []
        for i, ab in enumerate(d["abschnitte"]):
            if "kapitel" in ab:
                sek = 3.2
                ziel = os.path.join(tmp, f"v{nr:04d}.mp4"); nr += 1
                e_kapitel(ab["kapitel"], ab.get("untertitel", ""), sek, nr, tmp, ziel)
                teile.append(ziel); schlaege.append(t)
                stille = os.path.join(tmp, f"a{i}.wav")
                run(["ffmpeg", "-y", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo", "-t", f"{sek:.3f}", stille])
                sprache.append(stille); t += sek
                continue
            wav = os.path.join(tmp, f"a{i}.wav")
            laenge = dauer(wav) + 0.45
            gepolstert = os.path.join(tmp, f"p{i}.wav")
            run(["ffmpeg", "-y", "-i", wav, "-af", f"apad=whole_dur={laenge:.3f}", gepolstert])
            sprache.append(gepolstert)
            bilder = ab.get("bilder") or [{"suche": ["dark city night"]}]
            stueck = laenge / len(bilder)
            for b in bilder:
                ziel = os.path.join(tmp, f"v{nr:04d}.mp4"); nr += 1
                ok = False
                if "archiv" in b:
                    foto = os.path.join(tmp, f"f{nr}.img")
                    nachweis = bild_laden(b["archiv"], foto)
                    if nachweis is not None:
                        if nachweis and nachweis not in credits:
                            credits.append(nachweis)
                        e_foto(foto, stueck, b.get("hinweis", ""), nr, tmp, ziel); ok = True
                elif "karte" in b:
                    e_karte(b["karte"], b.get("unter", ""), stueck, nr, tmp, ziel); ok = True
                elif "zitat" in b:
                    e_zitat(b["zitat"], b.get("quelle", ""), stueck, nr, tmp, ziel); ok = True
                if not ok:
                    roh = os.path.join(tmp, f"r{nr}.mp4")
                    reserve = d.get("suche_reserve", ["stock market screen", "money counting", "business documents desk", "financial district night"])
                    if not (stock.clip((b.get("suche") or ab.get("suche") or []) + reserve, roh) and e_clip(roh, stueck, ziel)):
                        e_karte("", "", stueck, nr, tmp, ziel)
                teile.append(ziel)
            t += laenge
            print(f"  Abschnitt {i + 1}/{len(d['abschnitte'])}: {laenge:.1f} s, {len(bilder)} Bilder")
        liste = os.path.join(tmp, "liste.txt")
        open(liste, "w").write("".join(f"file '{p.replace(os.sep, '/')}'\n" for p in teile))
        bild = os.path.join(tmp, "bild.mp4")
        run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", liste, "-c", "copy", bild])
        sl = os.path.join(tmp, "sprache.txt")
        open(sl, "w").write("".join(f"file '{p.replace(os.sep, '/')}'\n" for p in sprache))
        stimme_wav = os.path.join(tmp, "stimme.wav")
        run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", sl, "-c:a", "pcm_s16le", stimme_wav])
        gesamt = dauer(stimme_wav)
        musik = os.path.join(tmp, "musik.wav")
        # User 29.11.: keine Zwischengeräusche (Einschläge/Sog bei Schnitten) -> nur leiser, ruhiger Teppich
        klangteppich(gesamt, [], musik)
        ziel = os.path.join("out", f"{did}.mp4")
        run(["ffmpeg", "-y", "-i", bild, "-i", stimme_wav, "-i", musik, "-filter_complex",
             "[2:a]volume=0.32[m];[1:a][m]amix=inputs=2:normalize=0:duration=first,loudnorm=I=-16:TP=-1.5[a]",
             "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", ziel])
        beschreibung = d.get("beschreibung", "") + "\n\nSources:\n" + "\n".join("- " + q for q in d.get("quellen", []))
        beschreibung += "\n\n" + d.get("hinweis", "AI voice. Footage: Pexels/Pixabay. Archive images: Wikimedia Commons (public domain/CC0).")
        if credits:
            beschreibung += "\nPhoto credits: " + "; ".join(credits)
        beschreibung += "\n" + " ".join(d.get("hashtags", []))
        open(os.path.join("out", f"{did}.txt"), "w", encoding="utf-8").write(d["titel"] + "\n\n" + beschreibung)
        # Thumbnail aus echtem Foto (Feld "thumbnail": {"zeilen": [..], "archiv": "File:..."}), sonst erstes Archivfoto
        try:
            from thumbnail import thumbnail
            th = d.get("thumbnail", {})
            fotos = [th["archiv"]] if th.get("archiv") else []
            fotos += [b["archiv"] for ab in d["abschnitte"] for b in ab.get("bilder", []) if "archiv" in b]
            zeilen = th.get("zeilen") or [re.split(r"[:|]", d["titel"])[0].strip()]
            for f in fotos[:5]:
                tb = os.path.join(tmp, "thumb.img")
                if bild_laden(f, tb) is not None:
                    thumbnail(tb, os.path.join("out", f"{did}.jpg"), zeilen)
                    print("Thumbnail:", f)
                    break
            else:   # keine Archivfotos -> Standbild aus dem Video (nach 20 % der Laufzeit)
                thumbnail(ziel, os.path.join("out", f"{did}.jpg"), zeilen, sek=round(gesamt * .2, 1))
                print("Thumbnail: Standbild aus dem Video")
        except Exception as e:
            print("Thumbnail ging nicht:", str(e)[:200])
        print(f"Fertig: {ziel} ({gesamt / 60:.1f} Min., {len(teile)} Einstellungen)")


if __name__ == "__main__":
    for p in sys.argv[1:]:
        doku(p)
