# -*- coding: utf-8 -*-
"""Baut aus einer Episoden-Datei (episoden/*.json) ein virales Hochkant-Video 1080x1920.

    python scripts/render.py episoden/<datei>.json [weitere.json ...]

Stil: schnelle Schnitte (Pexels-Clips, alle ~2,5 s neu), dunkler Film-Look mit Körnung,
große Wort-für-Wort-Untertitel (Anton, Schlagwörter gelb – im Text mit *Wort* markieren),
Fortschrittsbalken oben, Label-Banner, düsterer Klangteppich mit Einschlägen bei Szenenwechseln.
Ergebnis: out/<id>.mp4 und out/<id>.txt (Caption + Hashtags).
"""
import json, math, os, random, re, shutil, subprocess, sys, tempfile, time, urllib.parse, urllib.request, wave

BASIS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(BASIS, "out")
W, H, FPS = 1080, 1920, 30
SCHNITT = 1.9            # max. Sekunden pro Einstellung
PAUSE = 0.14             # Pause nach jeder Szene (29.11.: kürzer, Zuschauer springen nach 4–6 s ab)
STIMMEN = {"de": "voices/de.onnx", "en": "voices/en.onnx"}
GELB = "&H0000E6FF&"     # ASS-Farbe (BGR)
LOOK = ("eq=contrast=1.18:saturation=0.80:brightness=-0.05,colorbalance=rs=-0.05:bs=0.08:bm=0.03:rh=0.05:bh=-0.04,"
        "unsharp=5:5:0.5,vignette=PI/4.5,noise=alls=3:allf=t")
UEBER = 0.25             # Überblendung zwischen Einstellungen (Sekunden)


def run(cmd, **kw):
    kw.setdefault("timeout", 1800)          # hängendes ffmpeg nicht 2 h laufen lassen (Doku 27.11.)
    if "input" not in kw:
        kw.setdefault("stdin", subprocess.DEVNULL)
    r = subprocess.run(cmd, capture_output=True, text=True, **kw)
    if r.returncode != 0:
        raise RuntimeError(f"Fehler bei {cmd[0]}: {r.stderr[-2000:]}")
    return r.stdout


def dauer(datei):
    return float(run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", datei]).strip())


def sauber(text):
    return text.replace("*", "")


# ------------------------------------------------------------------ Stimme
_KOKORO = []


def kokoro(text, sprache, ziel, stimme_name, tempo):
    """Kokoro-82M (Apache 2.0): sehr natürliche Stimme, läuft auf CPU."""
    modell, stimmen = os.path.join(BASIS, "voices/kokoro.onnx"), os.path.join(BASIS, "voices/kokoro-voices.bin")
    if not (os.path.exists(modell) and os.path.exists(stimmen)):
        return False
    try:
        if not _KOKORO:
            from kokoro_onnx import Kokoro
            _KOKORO.append(Kokoro(modell, stimmen))
        import soundfile
        proben, rate = _KOKORO[0].create(text, voice=stimme_name, speed=tempo, lang="en-us" if sprache == "en" else sprache)
        soundfile.write(ziel, proben, rate)
        return os.path.getsize(ziel) > 1000
    except Exception as e:
        print("  Kokoro ging nicht:", str(e)[:300])
        return False


def edge(text, ziel, stimme_name="en-US-AndrewMultilingualNeural", rate="+8%"):
    """Microsoft-Edge-Stimme (wie in den Dokus): klingt menschlicher als Kokoro. Kann auf GitHub blocken -> False."""
    try:
        import asyncio
        import edge_tts
        mp3 = ziel[:-4] + ".mp3"
        for v in range(6):   # Edge liefert auf GitHub oft erst beim 2.-4. Versuch
            try:
                asyncio.run(edge_tts.Communicate(text, stimme_name, rate=rate).save(mp3))
                if os.path.getsize(mp3) > 1000:
                    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", mp3, "-ar", "24000", "-ac", "1", ziel], check=True)
                    return True
            except Exception as e:
                print("  Edge Versuch", v + 1, "ging nicht:", str(e)[:120])
                time.sleep(4 * (v + 1))
    except ImportError:
        pass
    return False


def stimme(text, sprache, ziel, tempo, stimme_name="am_michael", edge_stimme=None):
    # User 29.11.: Stimme soll menschlicher klingen -> zuerst Edge, Kokoro nur als Rückfall. 09.12.: Edge-Stimme je Stil
    if sprache == "en" and edge(text, ziel, *(edge_stimme or ())):
        return "edge"
    if sprache == "en" and kokoro(text, sprache, ziel, stimme_name, 1.0 / tempo):
        return "kokoro"
    modell = os.path.join(BASIS, STIMMEN.get(sprache, STIMMEN["en"]))
    if os.path.exists(modell):
        for extra in (["--length-scale", str(tempo)], []):
            try:
                subprocess.run([sys.executable, "-m", "piper", "-m", modell, "-f", ziel, *extra], input=text, text=True,
                               capture_output=True, check=True, timeout=180)
                if os.path.getsize(ziel) > 1000:
                    return "piper"
            except Exception as e:
                print("  Piper ging nicht:", str(e)[:200])
    if shutil.which("espeak-ng"):
        run(["espeak-ng", "-v", "de" if sprache == "de" else "en-us", "-s", "170", "-w", ziel, text])
        return "espeak"
    sek = max(2.0, len(text.split()) / 2.8)
    with wave.open(ziel, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(22050); w.writeframes(b"\0\0" * int(22050 * sek))
    return "stille"


def gruenschirm(datei):
    """True, wenn der Clip überwiegend knallgrün/-blau ist (Chroma-Key-Hintergrund)."""
    try:
        roh = subprocess.run(["ffmpeg", "-v", "error", "-ss", "1", "-i", datei, "-frames:v", "1", "-vf", "scale=8:8",
                              "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, timeout=30).stdout
        px = [roh[i:i + 3] for i in range(0, len(roh) - 2, 3)]
        knall = sum(1 for r, g, b in px if (g > 140 and g > r + 60 and g > b + 60) or (b > 150 and b > r + 80 and b > g + 40))
        return len(px) > 0 and knall / len(px) > 0.35
    except Exception:
        return False


def zu_dunkel(datei, lang=0.0):
    """True, wenn der Clip fast schwarz ist (20.12.: Operation Trust hatte Szenen, in denen man nichts sah)."""
    try:
        hell = []
        for t in ((0.5, lang / 2, max(0.5, lang - 1)) if lang > 3 else (0.5,)):
            roh = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.2f}", "-i", datei, "-frames:v", "1", "-vf", "scale=32:32",
                                  "-f", "rawvideo", "-pix_fmt", "gray", "-"], capture_output=True, timeout=30).stdout
            if roh:
                hell.append(sum(roh) / len(roh))
        return bool(hell) and sum(hell) / len(hell) < DUNKEL
    except Exception:
        return False


# ------------------------------------------------------------------ Pexels
DUNKEL = 38      # mittlere Helligkeit 0-255; darunter ist nach dem dunklen Look nichts mehr zu erkennen


class Pexels:
    def __init__(self, zufall):
        self.key = os.environ.get("PEXELS_API_KEY")
        self.cache, self.benutzt, self.zufall = {}, set(), zufall

    def suche(self, q):
        if q in self.cache:
            return self.cache[q]
        treffer = []
        if self.key:
            try:
                url = "https://api.pexels.com/videos/search?" + urllib.parse.urlencode(
                    {"query": q, "orientation": "portrait", "per_page": 15, "size": "medium"})
                daten = json.load(urllib.request.urlopen(urllib.request.Request(
                    url, headers={"Authorization": self.key, "User-Agent": "video-buero/2"}), timeout=30))
                for v in daten.get("videos", []):
                    dateien = [f for f in v.get("video_files", []) if f.get("width") and f.get("height")]
                    hoch = [f for f in dateien if f["height"] > f["width"] and 1280 <= f["height"] <= 2560]
                    wahl = sorted(hoch or [f for f in dateien if f["width"] >= 1080], key=lambda f: abs(f["height"] - 1920))
                    if wahl:
                        treffer.append((v["id"], wahl[0]["link"], float(v.get("duration") or 5)))
                self.zufall.shuffle(treffer)
                print(f"  Pexels '{q}': {len(treffer)} Clips")
            except Exception as e:
                print(f"  Pexels '{q}' ging nicht:", str(e)[:200])
        pix = os.environ.get("PIXABAY_API_KEY")
        if pix and len(treffer) < 4:
            try:
                url = "https://pixabay.com/api/videos/?" + urllib.parse.urlencode({"key": pix, "q": q, "per_page": 20, "safesearch": "true", "video_type": "film"})
                daten = json.load(urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "video-buero/2"}), timeout=30))
                extra, schwach = [], []
                stich = {w for w in re.findall(r"[a-z]{4,}", q.lower())}
                for v in daten.get("hits", []):
                    tags = v.get("tags", "").lower()
                    tiere = r"\b(animal|squirrel|bird|flower|cat|dog|tree|baobab|forest|beach|sunset|landscape|waterfall|meadow|savanna)s?\b"
                    if re.search(r"green ?screen|chroma|blue ?screen|\balpha\b|logo|pixabay|intro|outro|subscribe|template|loading|cartoon|animation|animated|illustration|infographic|motion graphic|chart|fantasy|monster|anime|demon|dragon|wizard", tags) or \
                            (re.search(tiere, tags) and not re.search(tiere, q.lower())):
                        continue
                    # 20.12.: wie viele Suchwörter stehen wirklich in den Schlagwörtern? Volltreffer kommen zuerst.
                    passend = sum(bool(re.search(r"\b" + re.escape(w[:max(5, len(w) - 2)]), tags)) for w in stich)
                    groessen = [f for f in v.get("videos", {}).values() if f.get("url") and f.get("width", 0) >= 960]
                    wahl = sorted(groessen, key=lambda f: abs(f["width"] - 1920))
                    if wahl:
                        (extra if passend else schwach).append(("pb%s" % v["id"], wahl[0]["url"], float(v.get("duration") or 5), passend))
                self.zufall.shuffle(extra)
                extra.sort(key=lambda e: -e[3])           # stabil: innerhalb gleicher Güte bleibt es gemischt
                extra, schwach = [e[:3] for e in extra], [e[:3] for e in schwach]
                treffer += extra + (schwach[:2] if len(extra) < 3 else [])
                print(f"  Pixabay '{q}': {len(extra)} Clips")
            except Exception as e:
                print(f"  Pixabay '{q}' ging nicht:", str(e)[:200])
        self.cache[q] = treffer
        return treffer

    def clip(self, anfragen, ziel):
        notfall = None                                    # dunkler Clip nur, wenn gar nichts Helleres da ist
        dunkel = 0
        for q in anfragen:
            for vid, link, lang in self.suche(q):
                if vid in self.benutzt:
                    continue
                self.benutzt.add(vid)
                try:
                    req = urllib.request.Request(link, headers={"User-Agent": "video-buero/2 (+https://github.com/ONLYDEV101/video-buero)"})
                    with urllib.request.urlopen(req, timeout=60) as r, open(ziel, "wb") as f:
                        shutil.copyfileobj(r, f)
                    if gruenschirm(ziel):
                        print("  Greenscreen erkannt, übersprungen:", vid)
                        continue
                    if dunkel < 5 and zu_dunkel(ziel, lang):
                        print("  Zu dunkel, übersprungen:", vid)
                        dunkel += 1
                        if notfall is None:
                            shutil.copyfile(ziel, ziel + ".dunkel"); notfall = lang
                        continue
                    return lang
                except Exception as e:
                    print("  Download ging nicht:", str(e)[:150])
        if notfall is not None:
            shutil.copyfile(ziel + ".dunkel", ziel)
        return notfall


# ------------------------------------------------------------------ Bild
def einstellung(nr, sek, anfragen, px, tmp, zufall, blitz=False):
    roh, ziel = os.path.join(tmp, f"roh{nr}.mp4"), os.path.join(tmp, f"e{nr}.mp4")
    lang = px.clip(anfragen, roh)
    richtung = ["(iw-ow)*t/{d}", "(iw-ow)*(1-t/{d})"][nr % 2].format(d=f"{sek:.3f}")
    ruck = ""   # Wackeln beim Szenenwechsel abgeschaltet (User 29.11.: Bilder vibrieren), der Weißblitz bleibt
    bewegung = (f"scale={int(W*1.15)}:{int(H*1.15)}:force_original_aspect_ratio=increase,crop={int(W*1.15)}:{int(H*1.15)},"
                f"crop={W}:{H}:x='{richtung}{ruck}':y='(ih-oh)/2{ruck}'")
    if lang:
        start = zufall.uniform(0, max(0.0, lang - sek - 0.5))
        quelle = ["-ss", f"{start:.2f}", "-stream_loop", "-1", "-i", roh]
    else:
        farben = [("0x050608", "0x1a2230"), ("0x0a0505", "0x301414"), ("0x050a08", "0x14302a")][nr % 3]
        quelle = ["-f", "lavfi", "-i", f"gradients=s={W}x{H}:c0={farben[0]}:c1={farben[1]}:speed=0.03:r={FPS}"]
    run(["ffmpeg", "-y", *quelle, "-t", f"{sek:.3f}", "-vf", f"{bewegung},fps={FPS},{LOOK},format=yuv420p",
         "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "14", "-r", str(FPS), ziel])
    return ziel, bool(lang)


# ------------------------------------------------------------------ Archivfotos (Wikimedia Commons)
def archivfoto(titel, ziel, letztes=None):
    """Lädt ein ausgesuchtes Commons-Foto (nur gemeinfrei/CC0). 28.12.: bei Netzfehlern bis zu 5 Versuche;
    klappt es gar nicht, wird das zuletzt gezeigte Foto dieser Folge wiederholt statt ein beliebiger Stockclip."""
    for versuch in range(5):
        r = _archivfoto(titel, ziel)
        if r is not None:
            return r
        time.sleep(4 + 8 * versuch)
    if letztes and os.path.exists(letztes):
        print("  -> letztes Foto wird wiederholt"); shutil.copyfile(letztes, ziel); return True
    return False


def _archivfoto(titel, ziel):
    """True = geladen, False = abgelehnt, None = Netzfehler."""
    alt = FOTO_CACHE.get(titel)
    if alt and os.path.exists(alt):
        shutil.copyfile(alt, ziel); return True
    try:
        kopf = {"User-Agent": "video-buero/2 (automated video tool)"}
        def abfrage(breite):
            url = "https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode({
                "action": "query", "format": "json", "titles": titel, "prop": "imageinfo", "iiprop": "url|size|extmetadata", "iiurlwidth": breite})
            seiten = json.load(urllib.request.urlopen(urllib.request.Request(url, headers=kopf), timeout=30))["query"]["pages"]
            return next(iter(seiten.values()))["imageinfo"][0]
        info = abfrage(1920)
        if info["width"] <= 1920:
            if re.search(r"\.(jpe?g|png)$", titel, re.I):
                info["thumburl"] = info["url"]
            else:
                info = abfrage(max([b for b in (500, 960, 1280) if b < info["width"]] or [330]))
        lizenz = info["extmetadata"].get("LicenseShortName", {}).get("value", "")
        if not re.match(r"(public domain|cc0|pd\b)", lizenz.strip().lower()):
            print(f"  Archivfoto abgelehnt ({lizenz}): {titel}")
            return False
        roh = ziel + ".roh"
        with urllib.request.urlopen(urllib.request.Request(info.get("thumburl") or info["url"], headers=kopf), timeout=60) as r, open(roh, "wb") as f:
            shutil.copyfileobj(r, f)
        # GIF/TIFF/WebP usw. kennen "-loop 1" nicht -> immer als PNG (erstes Bild) ablegen
        run(["ffmpeg", "-y", "-i", roh, "-frames:v", "1", "-f", "image2", "-c:v", "png", ziel])
        os.remove(roh)
        FOTO_CACHE[titel] = ziel
        print(f"  Archivfoto: {titel} ({lizenz})")
        return True
    except Exception as e:
        print(f"  Archivfoto ging nicht: {titel}: {str(e)[:200]}")
        return None


FOTO_MITTE = 660          # Bildmitte der Fotos (darunter stehen die Wörter bei y=1180)
FOTO_CACHE = {}


def foto_masse(foto, ganz=False):
    """Zuschnitt und Anzeigegröße: Fotos füllen fast die ganze Breite, breite Bilder werden bis 5:4 beschnitten."""
    w, h = (int(x) for x in subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
                                             "-of", "csv=p=0", foto], capture_output=True, text=True).stdout.strip().split(",")[:2])
    v = w / h
    if not ganz:
        v = min(v, 1.25)
    bh = min(1030 / v, 860.0)
    return w, h, v, int(bh * v) // 2 * 2, int(bh) // 2 * 2


def foto_einstellung(nr, sek, foto, tmp, film=False, angabe=None):
    """Foto als grosser Abzug mit hellem Rand und langsamer Fahrt, dahinter unscharf dasselbe Bild.
    angabe (28.12.2026): {"fokus": [x, y] 0..1 = Ziel der Kamerafahrt, "nah": 1.0 = ganzes Bild, 1.6 = Ausschnitt, "ganz": true = nie beschneiden, "blaupause": true}"""
    ziel = os.path.join(tmp, f"e{nr}.mp4"); a = angabe or {}
    fx, fy = a.get("fokus") or (.5, .45)
    nah = float(a.get("nah", 1.0)); n = max(1, round(sek * FPS))
    w, h, v, bw, bh = foto_masse(foto, a.get("ganz"))
    # Kamera fährt IM Abzug (Rahmen bleibt stehen): 2,5-fach vergrößert, damit nichts zittert
    g = 2.5; z0, z1 = (nah, nah * 1.10) if nr % 2 == 0 else (nah * 1.10, nah)
    zoom = f"({z0}+({z1}-{z0})*(1-cos(PI*on/{n}))/2)"
    zu = f"crop='min(iw,ih*{v:.4f})':ih:'(iw-min(iw,ih*{v:.4f}))*{fx}':0" if w / h > v + .01 else "null"
    # "blaupause": Strichzeichnungen (schwarz auf weiß) als helle Linien auf dunkelblauem Grund
    blau = ",format=gray,negate,format=rgb24,colorlevels=romin=0.05:gomin=0.13:bomin=0.27:romax=0.88:gomax=0.95:bomax=1" if a.get("blaupause") else ""
    filt = (f"[0:v]fps={FPS}{',tpad=stop_mode=clone:stop_duration=10' if film else ''},format=yuv444p{blau},split[a][b];"
            f"[a]scale={W // 4}:{H // 4}:force_original_aspect_ratio=increase,crop={W // 4}:{H // 4},boxblur=9:3,scale={W}:{H}:flags=bicubic,"
            f"eq=brightness=-0.16:saturation=0.6:contrast=1.05,vignette=PI/4.2,setsar=1[h];"
            f"[b]{zu},scale={int(bw * g)}:{int(bh * g)}:flags=lanczos,setsar=1,"
            f"zoompan=z='{zoom}':x='clip(iw*{fx}-iw/zoom/2,0,iw-iw/zoom)':y='clip(ih*{fy}-ih/zoom/2,0,ih-ih/zoom)':d=1:s={bw}x{bh}:fps={FPS},"
            f"eq=contrast=1.08:brightness=0.01,unsharp=5:5:0.45,pad=iw+24:ih+24:12:12:0xEDE8DA[f];"
            f"[h]drawbox=x={(W - bw) // 2 - 22}:y={FOTO_MITTE - bh // 2 + 4}:w={bw + 44}:h={bh + 30}:color=black@0.35:t=fill,gblur=sigma=0.01[h2];"
            f"[h2][f]overlay=x='(W-w)/2':y='{FOTO_MITTE}-h/2',noise=alls=3:allf=t,format=yuv420p[v]")
    run(["ffmpeg", "-y"] + ([] if film else ["-loop", "1", "-framerate", str(FPS)]) + ["-i", foto, "-filter_complex", filt, "-map", "[v]", "-t", f"{sek:.3f}",
         "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "14", "-r", str(FPS), ziel])
    return ziel


def zeichnung_einstellung(nr, sek, bild, tmp):
    """Gezeichnete Szene (KI-Illustration) bildfüllend mit langsamem Schwenk; Hinweis "Illustration" im Bild."""
    ziel = os.path.join(tmp, f"e{nr}.mp4")
    gross = int(H * 1.12)
    weg = max(0, gross - W)
    start, ende = (0.25, 0.75) if nr % 2 else (0.75, 0.25)
    x = f"{weg}*({start}+({ende}-{start})*t/{sek:.3f})"
    filt = (f"[0:v]scale={gross}:{gross}:force_original_aspect_ratio=increase,crop={gross}:{gross},"
            f"crop={W}:{H}:x='{x}':y='({gross}-{H})/2',fps={FPS},{LOOK},vignette=PI/6,format=yuv420p[v]")
    run(["ffmpeg", "-y", "-loop", "1", "-framerate", str(FPS), "-i", bild, "-filter_complex", filt, "-map", "[v]",
         "-t", f"{sek:.3f}", "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "14", "-r", str(FPS), ziel])
    return ziel


# ------------------------------------------------------------------ Untertitel
def zeit(s):
    return f"{int(s // 3600)}:{int(s % 3600 // 60):02d}:{s % 60:05.2f}"


def bloecke(text):
    """Text in Häppchen à 1–3 Wörter, Satzzeichen beenden ein Häppchen."""
    woerter, teile, akt = text.split(), [], []
    for w in woerter:
        akt.append(w)
        laenge = len(sauber(" ".join(akt)))
        if len(akt) >= 3 or laenge >= 13 or re.search(r"[.,!?:;…]$", w.rstrip("*\"'")):
            teile.append(akt); akt = []
    if akt:
        teile.append(akt)
    return teile


def ass_text(woerter):
    aus = []
    for w in woerter:
        roh = w.upper()
        if "*" in roh:
            aus.append("{\\c" + GELB + "}" + roh.replace("*", "") + "{\\c&H00FFFFFF&}")
        else:
            aus.append(roh)
    return " ".join(aus)


def untertitel(szenen, gesamt, label, ziel, titel="", fotos=(), balken=""):
    zeilen = ["[Script Info]", "ScriptType: v4.00+", f"PlayResX: {W}", f"PlayResY: {H}", "WrapStyle: 0",
              "ScaledBorderAndShadow: yes", "", "[V4+ Styles]",
              "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, "
              "Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
              "Style: Cap,Anton,140,&H00FFFFFF,&H00FFFFFF,&H00000000,&H99000000,0,0,0,0,100,100,1,0,1,8,5,5,70,70,0,1",
              "Style: Label,Anton,62,&H00FFFFFF,&H00FFFFFF,&H001A1AD8,&H00000000,0,0,0,0,100,100,3,0,3,16,0,8,40,40,0,1",
              "Style: Stamp,Anton,150,&H002020E0,&H00FFFFFF,&H002020E0,&H00000000,0,0,0,0,100,100,6,0,1,9,0,5,40,40,0,1",
              "Style: Hook,Anton,120,&H0000E5FF,&H00FFFFFF,&H00000000,&H99000000,0,0,0,0,100,100,2,0,1,9,4,8,60,60,0,1",
              "Style: Foto,Anton,50,&H00000000,&H00FFFFFF,&H0000E5FF,&H00000000,0,0,0,0,100,100,3,0,3,12,0,5,40,40,0,1",
              "Style: Balken,Anton,96,&H00000000,&H00000000,&H00FFFFFF,&H00FFFFFF,0,0,0,0,100,100,1,0,3,22,0,8,90,90,0,1",
              "Style: CTA,Anton,64,&H00FFFFFF,&H00FFFFFF,&H00000000,&H99000000,0,0,0,0,100,100,2,0,1,5,3,5,40,40,0,1",
              "", "[Events]", "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"]
    if balken:   # 17.12. Test: fester weisser Titelbalken oben, Schlagwoerter rot (*Wort*) - Stil wie @60secondquest
        rot = re.sub(r"\*([^*]+)\*", lambda m: "{\\c&H002020E0&}" + m.group(1) + "{\\c&H00000000&}", balken.upper()).replace("*", "")
        zeilen.append(f"Dialogue: 4,{zeit(0)},{zeit(gesamt)},Balken,,0,0,0,,{{\\an8\\pos(540,210)}}{rot}")
        label, titel = "", ""   # Balken ersetzt Label und Hook-Titel
    if label:
        zeilen.append(f"Dialogue: 1,{zeit(0)},{zeit(gesamt)},Label,,0,0,0,,{{\\an8\\pos(540,120)}}{label.upper()}")
    if titel and len(szenen) > 1:   # Hook-Titel gross in den ersten Sekunden (Stopp-Moment beim Scrollen)
        ende = min(szenen[1][0], 3.0)
        # 28.12.: startet die Folge mit einem Foto, steht der Titel UNTER den Wörtern, damit das Foto frei bleibt
        ort = "\\pos(540,1290)\\fs112" if fotos and fotos[0][0] < 0.1 else "\\pos(540,250)"
        zeilen.append(f"Dialogue: 3,{zeit(0)},{zeit(ende)},Hook,,0,0,0,,{{\\an8{ort}\\fscx130\\fscy130\\t(0,160,\\fscx100\\fscy100)\\fad(0,200)}}{sauber(titel).upper()}")
    letzter = None
    for a, e, hinweis, *unten in fotos:
        if hinweis and hinweis != letzter:      # gleiches Foto näher gezeigt: Schild nicht nochmal einblenden
            letzter = hinweis
            zeilen.append(f"Dialogue: 2,{zeit(a + 0.2)},{zeit(e)},Foto,,0,0,0,,{{\\an5\\pos(540,{unten[0] if unten else 1035})\\fad(120,80)}}{hinweis.upper()}")
    stempel = False
    for nr, (start, sprech, text) in enumerate(szenen):
        roh = sauber(text).lower()
        wort = next((w for k, w in [("declassif", "DECLASSIFIED"), ("confirm", "CONFIRMED"), ("admitted", "ADMITTED"),
                                    ("classified", "CLASSIFIED"), ("top secret", "TOP SECRET"), ("cover", "COVERED UP"),
                                    ("unsolved", "UNSOLVED"), ("never found", "NEVER FOUND")] if k in roh), None)
        if wort and not stempel and nr > 0:
            stempel = True
            e = start + sprech * 0.55
            zeilen.append(f"Dialogue: 2,{zeit(e)},{zeit(e + 1.4)},Stamp,,0,0,0,,{{\\an5\\pos(540,720)\\frz12\\fscx260\\fscy260\\alpha&HFF&"
                          f"\\t(0,90,\\fscx100\\fscy100\\alpha&H00&)\\t(1150,1400,\\alpha&HFF&)}}{wort}")
        if nr == len(szenen) - 1:
            zeilen.append(f"Dialogue: 1,{zeit(start)},{zeit(gesamt)},CTA,,0,0,0,,{{\\an5\\pos(540,1520)\\fad(300,0)}}FOLLOW FOR MORE FILES")
        text = re.sub(r"\*([^*]+)\*", lambda m: " ".join("*" + w + "*" for w in m.group(1).split()), text)
        teile = bloecke(text)
        gewicht = [len(sauber(" ".join(t))) + (5 if re.search(r"[.,!?:;…]", t[-1]) else 1) for t in teile]
        summe, t = sum(gewicht), start + 0.05
        for teil, g in zip(teile, gewicht):
            d = (sprech - 0.1) * g / summe
            pop = "{\\an5\\pos(540,1180)\\fscx78\\fscy78\\t(0,110,\\fscx104\\fscy104)\\t(110,180,\\fscx100\\fscy100)}"
            zeilen.append(f"Dialogue: 0,{zeit(t)},{zeit(t + d)},Cap,,0,0,0,,{pop}{ass_text(teil)}")
            t += d
    open(ziel, "w", encoding="utf-8").write("\n".join(zeilen) + "\n")


# ------------------------------------------------------------------ Ton
def klangteppich(gesamt, schlaege, ziel, klicks=(), wischer=(), zufall=None):
    """Düsterer Klangteppich. Szenenwechsel bekommen WECHSELNDE Akzente (nie zweimal derselbe
    hintereinander, viele Wechsel bleiben still) – derselbe Einschlag bei jedem Schnitt nervt."""
    z = zufall or random.Random(int(gesamt * 1000))
    d = f"{gesamt:.3f}"
    grund = z.choice([49.0, 51.9, 55.0, 58.3, 61.7])          # Grundton je Video anders
    eingaenge = ["-f", "lavfi", "-i", f"anoisesrc=c=brown:a=0.6:d={d}:r=44100",
                 "-f", "lavfi", "-i", f"sine=f={grund}:d={d}:r=44100",
                 "-f", "lavfi", "-i", f"sine=f={grund * 1.06:.2f}:d={d}:r=44100",
                 "-f", "lavfi", "-i", f"sine=f={grund * 2.01:.2f}:d={d}:r=44100"]
    filt = ["[0]lowpass=f=200,volume=0.3[n]", "[1]volume=0.35[a]", "[2]volume=0.30[b]",
            f"[3]volume=0.06,tremolo=f={z.uniform(0.25, 0.6):.2f}:d=0.8[c]"]
    mix = ["[n]", "[a]", "[b]", "[c]"]

    def dazu(quelle, form, start):
        k = len(eingaenge) // 4
        eingaenge.extend(["-f", "lavfi", "-i", quelle])
        ms = max(0, int(start * 1000))
        filt.append(f"[{k}]{form},adelay={ms}|{ms}[k{k}]")
        mix.append(f"[k{k}]")

    def akzent(art, t):
        if art == "boom":        # tiefer Einschlag, Tonhöhe/Länge variiert
            l = z.uniform(1.0, 1.6)
            dazu(f"sine=f={z.uniform(36, 50):.1f}:d={l:.2f}:r=44100", f"afade=t=out:st=0.02:d={l - 0.05:.2f},volume={z.uniform(1.2, 1.6):.2f}", t)
        elif art == "sog":       # ansteigendes Rauschen, das IN den Schnitt zieht
            l = z.uniform(0.5, 0.8)
            dazu(f"anoisesrc=c=pink:a=0.8:d={l:.2f}:r=44100", f"highpass=f={z.randint(500, 900)},afade=t=in:d={l - 0.08:.2f},afade=t=out:st={l - 0.08:.2f}:d=0.08,volume=0.7", t - l)
        elif art == "schlag":    # kurzer dumpfer Schlag
            dazu("anoisesrc=c=brown:a=0.9:d=0.35:r=44100", f"lowpass=f={z.randint(140, 220)},afade=t=out:st=0.02:d=0.3,volume=2.2", t)
        elif art == "ton":       # leiser unheimlicher Ton
            l = z.uniform(1.2, 2.0)
            dazu(f"sine=f={z.choice([233.1, 246.9, 277.2, 311.1]):.1f}:d={l:.2f}:r=44100", f"tremolo=f=6:d=0.4,afade=t=in:d=0.15,afade=t=out:st=0.2:d={l - 0.25:.2f},volume=0.12", t)

    # Weniger ist mehr (Wunsch Inhaber 28.11.): KEIN Zischen/Rauschen/Klicken mehr.
    # Nur ein tiefer Einstieg + höchstens 2 weitere leise Akzente, mindestens 12 s Abstand.
    akzent("boom", schlaege[0] if schlaege else 0.0)
    letzt_t, letzte, anzahl = (schlaege[0] if schlaege else 0.0), "boom", 0
    for s in schlaege[1:]:
        if anzahl >= 2 or s - letzt_t < 12 or s > gesamt - 3:
            continue
        art = "ton" if letzte == "boom" else "boom"
        akzent(art, s); letzt_t, letzte, anzahl = s, art, anzahl + 1
    filt.append("".join(mix) + f"amix=inputs={len(mix)}:normalize=0,afade=t=in:d=0.4,afade=t=out:st={max(0, gesamt - 0.8):.2f}:d=0.8,volume=0.5[m]")
    run(["ffmpeg", "-y", *eingaenge, "-filter_complex", ";".join(filt), "-map", "[m]", "-ac", "2", "-t", d, ziel])


# ------------------------------------------------------------------ Episode
def hook_hinter_person(tmp, titel, ende):
    """05.12. Test: Hook-Titel HINTER der Person (Person freigestellt davor). Nur wenn im Anfang klar ein Mensch zu sehen ist.
    Baut bild.mp4 im Anfang neu und gibt True zurueck; sonst False -> normaler Hook-Untertitel."""
    if os.environ.get("HOOK_PERSON", "1") != "1" or not titel or ende < 1.0:
        return False
    try:
        from rembg import remove, new_session
        from PIL import Image, ImageDraw, ImageFont, ImageFilter
    except ImportError:
        print("  Hook hinter Person: rembg fehlt -> normaler Hook"); return False
    hk = os.path.join(tmp, "hk"); os.makedirs(hk, exist_ok=True)
    run(["ffmpeg", "-y", "-i", "bild.mp4", "-t", f"{ende:.3f}", os.path.join("hk", "%04d.png")], cwd=tmp)
    bilder = sorted(os.path.join(hk, f) for f in os.listdir(hk) if f.endswith(".png"))
    if not bilder:
        return False
    sitzung = new_session("u2net_human_seg")
    def maske(b):
        return remove(b, session=sitzung, only_mask=True, post_process_mask=True)
    erste = maske(Image.open(bilder[0]).convert("RGB"))
    anteil = sum(erste.histogram()[128:]) / (W * H)
    band = erste.crop((0, 300, W, 950)); im_band = sum(band.histogram()[128:]) / (W * 650)
    if not (0.06 < anteil < 0.65 and im_band > 0.05):
        print(f"  Hook hinter Person: keine klare Person (Anteil {anteil:.2f}, Band {im_band:.2f}) -> normaler Hook"); return False
    worte = sauber(titel).upper().split()
    for groesse in range(270, 110, -10):        # groesste Schrift, die in max. 3 Zeilen passt
        schrift = ImageFont.truetype(os.path.join(tmp, "fonts", "Anton-Regular.ttf"), groesse)
        zeilen, akt = [], ""
        for w in worte:
            probe = (akt + " " + w).strip()
            if schrift.getlength(probe) <= W - 100 or not akt:
                akt = probe
            else:
                zeilen.append(akt); akt = w
        zeilen.append(akt)
        if len(zeilen) <= 3 and all(schrift.getlength(z) <= W - 100 for z in zeilen):
            break
    hoehe = int(groesse * 1.05)
    def verdeckt(o):          # Anteil der Schrift, den die Person verdeckt (Lesbarkeit!)
        tm = Image.new("L", (W, H), 0); dd = ImageDraw.Draw(tm)
        for k, z in enumerate(zeilen):
            dd.text(((W - schrift.getlength(z)) / 2, o + k * hoehe), z, font=schrift, fill=255)
        ges = sum(tm.histogram()[128:]) or 1
        from PIL import ImageChops
        return sum(ImageChops.multiply(tm, erste.point(lambda v: 255 if v > 128 else 0)).histogram()[128:]) / ges
    oben, anteil_weg = min(((o, verdeckt(o)) for o in (230, 330, 450)), key=lambda x: x[1])
    if anteil_weg > 0.22:
        print(f"  Hook hinter Person: Person verdeckt {anteil_weg:.0%} der Schrift -> normaler Hook"); return False
    for i, b in enumerate(bilder):
        bild = Image.open(b).convert("RGB")
        m = erste if i == 0 else maske(bild)
        m = m.filter(ImageFilter.GaussianBlur(1.5))
        t = min(1.0, i / 6)
        ebene = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ebene)
        for k, z in enumerate(zeilen):
            x = (W - schrift.getlength(z)) / 2; y = oben + k * hoehe - int((1 - t) * 50)
            d.text((x + 6, y + 8), z, font=schrift, fill=(0, 0, 0, int(150 * t)))
            d.text((x, y), z, font=schrift, fill=(255, 229, 0, int(255 * t)) if k == len(zeilen) - 1 else (255, 255, 255, int(255 * t)))
        bunt = Image.alpha_composite(bild.convert("RGBA"), ebene).convert("RGB")
        bunt.paste(bild, (0, 0), m)
        bunt.save(b)
    run(["ffmpeg", "-y", "-framerate", str(FPS), "-i", os.path.join("hk", "%04d.png"), "-c:v", "libx264", "-preset", "veryfast",
         "-crf", "14", "-pix_fmt", "yuv420p", "-r", str(FPS), "hook.mp4"], cwd=tmp)
    n = len(bilder) / FPS
    run(["ffmpeg", "-y", "-i", "hook.mp4", "-i", "bild.mp4", "-filter_complex",
         f"[1:v]trim=start={n:.3f},setpts=PTS-STARTPTS[r];[0:v][r]concat=n=2:v=1:a=0[v]", "-map", "[v]",
         "-c:v", "libx264", "-preset", "veryfast", "-crf", "14", "-pix_fmt", "yuv420p", "-r", str(FPS), "bild2.mp4"], cwd=tmp)
    os.replace(os.path.join(tmp, "bild2.mp4"), os.path.join(tmp, "bild.mp4"))
    print(f"  Hook hinter Person: {len(bilder)} Bilder, Person {anteil:.0%}, verdeckt {anteil_weg:.0%}, Schrift {groesse}, {len(zeilen)} Zeile(n)")
    return True


def episode(pfad):
    ep = json.load(open(pfad, encoding="utf-8"))
    eid = ep.get("id") or os.path.splitext(os.path.basename(pfad))[0]
    sprache = ep.get("sprache", "en")
    print(f"Episode {eid}: {ep.get('titel', '')}")
    os.makedirs(OUT, exist_ok=True)
    zufall = random.Random(eid)
    px = Pexels(zufall)
    from stile import stil as stil_von
    st = stil_von(ep)
    es = (st["stimme"], st["rate"])
    print("  Stil:", ep.get("stil") or "tinte", "| Stimme:", st["stimme"])
    with tempfile.TemporaryDirectory() as tmp:
        shutil.copytree(os.path.join(BASIS, "fonts"), os.path.join(tmp, "fonts"))
        # 1) Stimme je Szene
        wavs, laengen, zeitplan, t = [], [], [], 0.0
        arten = [stimme(sauber(sz["text"]), sprache, os.path.join(tmp, f"s{i}.wav"), ep.get("tempo", 0.87), ep.get("stimme", "am_michael"), es)
                 for i, sz in enumerate(ep["szenen"])]
        if sprache == "en" and "edge" in arten and len(set(arten)) > 1:
            # Edge blockt GitHub-Server zeitweise: fehlende Szenen nach einer Minute nochmal mit Edge versuchen
            print("  Edge fehlte bei", arten.count("kokoro"), "Szene(n) -> zweiter Durchgang in 60 s")
            time.sleep(60)
            for i, sz in enumerate(ep["szenen"]):
                if arten[i] != "edge" and edge(sauber(sz["text"]), os.path.join(tmp, f"s{i}.wav"), *es):
                    arten[i] = "edge"
        if len(set(arten)) > 1:
            # Nie zwei Stimmen in einem Video: hat Edge bei einer Szene versagt, alles mit Kokoro sprechen
            print("  Gemischte Stimmen", arten, "-> alle Szenen mit Kokoro")
            for i, sz in enumerate(ep["szenen"]):
                kokoro(sauber(sz["text"]), sprache, os.path.join(tmp, f"s{i}.wav"), ep.get("stimme", "am_michael"), 1.0 / ep.get("tempo", 0.87))
            arten = ["kokoro"] * len(arten)
        for i, sz in enumerate(ep["szenen"]):
            wav = os.path.join(tmp, f"s{i}.wav"); art = arten[i]
            # 02.12. TikTok-Einstieg: Stille am Anfang jeder Szene weg -> Stimme ab dem ersten Frame
            try:
                run(["ffmpeg", "-y", "-i", wav, "-af", "silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.03", wav + ".k.wav"])
                if dauer(wav + ".k.wav") > 0.3:
                    os.replace(wav + ".k.wav", wav)
            except Exception as e:
                print("  Stille-Schnitt übersprungen:", e)
            sprech = dauer(wav)
            wavs.append(wav); laengen.append(sprech + PAUSE)
            zeitplan.append((t, sprech, sz["text"]))
            print(f"  Szene {i + 1}: {sprech:.1f}s Stimme={art}")
            t += sprech + PAUSE
        gesamt = t + 0.4
        # 2) Stimmen aneinander
        stimme_wav = os.path.join(tmp, "stimme.wav")
        ein = sum([["-i", w] for w in wavs], [])
        f = "".join(f"[{i}]aresample=44100,apad=whole_dur={l:.3f}[a{i}];" for i, l in enumerate(laengen))
        f += "".join(f"[a{i}]" for i in range(len(wavs))) + f"concat=n={len(wavs)}:v=0:a=1,apad=whole_dur={gesamt:.3f}[s]"
        run(["ffmpeg", "-y", *ein, "-filter_complex", f, "-map", "[s]", "-ac", "2", stimme_wav])
        # 3) Bilder: mehrere Einstellungen je Szene
        teile, nr, pex, fotos, letztes_foto = [], 0, 0, [], None
        for i, sz in enumerate(ep["szenen"]):
            anfragen = sz.get("suche") or ep.get("suche_standard") or ["dark night"]
            anfragen = [anfragen] if isinstance(anfragen, str) else list(anfragen)
            laenge = laengen[i] + (0.4 if i == len(ep["szenen"]) - 1 else 0)
            n = max(1, math.ceil(laenge / SCHNITT))
            if sz.get("nur_archiv") and sz.get("archiv"):   # Szene nur mit Archivfotos, keine Stockclips
                n = len(sz["archiv"])
            for j in range(n):
                folge = anfragen[j % len(anfragen):] + anfragen[:j % len(anfragen)]
                archiv = sz.get("archiv") or []
                foto = os.path.join(tmp, f"foto{nr}.img")
                film = bool(j < len(archiv) and archiv[j].get("film") and os.path.exists(archiv[j]["film"]))
                zeich = j < len(archiv) and archiv[j].get("zeichnung")
                typ = ""
                if zeich and os.path.exists(zeich):
                    typ = "zeichnung"
                    datei, echt = zeichnung_einstellung(nr, laenge / n + UEBER, zeich, tmp), False
                    beginn = sum(x[1] for x in teile)
                    fotos.append((beginn, beginn + laenge / n, archiv[j].get("hinweis", "Illustration")))
                elif film or (j < len(archiv) and archiv[j].get("datei") and archivfoto(archiv[j]["datei"], foto, letztes_foto)):
                    typ = "foto"
                    letztes_foto = letztes_foto if film else foto
                    datei, echt = foto_einstellung(nr, laenge / n + UEBER, archiv[j]["film"] if film else foto, tmp, film, archiv[j]), False
                    beginn = sum(x[1] for x in teile)
                    fotos.append((beginn, beginn + laenge / n, archiv[j].get("hinweis", "Archive photo"), FOTO_MITTE + foto_masse(archiv[j]["film"] if film else foto, archiv[j].get("ganz"))[4] // 2))
                else:
                    datei, echt = einstellung(nr, laenge / n + UEBER, folge, px, tmp, zufall, blitz=(j == 0 and i > 0))
                teile.append((datei, laenge / n, j == 0 and i > 0, typ))
                nr += 1; pex += echt
        # weiche Übergänge: Überblenden innerhalb einer Szene, Weißblitz beim Szenenwechsel
        ein = sum([["-i", os.path.basename(t_[0])] for t_ in teile], [])
        f, vorher, offset = "", "[0:v]", 0.0
        for k in range(1, len(teile)):
            offset += teile[k - 1][1]
            art = "fadewhite" if teile[k][2] else ("fade" if k % 3 else "smoothleft")
            if teile[k - 1][3] == "zeichnung" and teile[k][3] == "foto":
                art = "circleopen"   # 09.12.: Zeichnung -> echtes Archivfoto wird "aufgedeckt"
            f += f"{vorher}[{k}:v]xfade=transition={art}:duration={UEBER}:offset={offset:.3f}[x{k}];"
            vorher = f"[x{k}]"
        if len(teile) == 1:
            f, vorher = "[0:v]null[x0]", "[x0]"
        run(["ffmpeg", "-y", *ein, "-filter_complex", f.rstrip(";"), "-map", vorher, "-an", "-c:v", "libx264", "-preset", "veryfast",
             "-crf", "14", "-pix_fmt", "yuv420p", "-r", str(FPS), "bild.mp4"], cwd=tmp)
        print(f"  {nr} Einstellungen, davon {pex} Stockclips und {len(fotos)} Archivfotos")
        # 4) Untertitel + Klang
        hook_ok = False
        if len(zeitplan) > 1:
            try:
                hook_ok = not ep.get("titelbalken") and not (fotos and fotos[0][0] < 0.1) and hook_hinter_person(tmp, ep.get("hook_kurz") or ep.get("titel", ""), min(zeitplan[1][0], 3.0))
            except Exception as e:
                print("  Hook hinter Person übersprungen:", e)
        untertitel(zeitplan, gesamt, ep.get("label", ""), os.path.join(tmp, "caps.ass"), "" if hook_ok else ep.get("titel", ""), fotos, ep.get("titelbalken", ""))
        wechsel = [z[0] for z in zeitplan]
        klangteppich(gesamt, wechsel, os.path.join(tmp, "musik.wav"), [x[0] for x in fotos],
                     wechsel[1:] if ep.get("klang") == "voll" else [], zufall=random.Random(eid + "klang"))
        # 5) Alles zusammen
        ziel = os.path.join(OUT, f"{eid}.mp4")
        filt = (f"[0:v]{st['look']}[g];[g][3:v]overlay=x='-W+W*t/{gesamt:.3f}':y=0,subtitles=caps.ass:fontsdir=fonts[v];"
                "[1:a]asplit=2[s1][s2];[2:a][s1]sidechaincompress=threshold=0.02:ratio=6:attack=15:release=350[m];"
                "[s2][m]amix=inputs=2:normalize=0:duration=first,loudnorm=I=-14:TP=-1.5:LRA=11[a]")
        run(["ffmpeg", "-y", "-i", "bild.mp4", "-i", "stimme.wav", "-i", "musik.wav",
             "-f", "lavfi", "-i", f"color=c=0xD81A1A:s={W}x12:r={FPS}:d={gesamt:.3f}",
             "-filter_complex", filt, "-map", "[v]", "-map", "[a]", "-t", f"{gesamt:.3f}",
             "-c:v", "libx264", "-preset", "slow", "-crf", "18", "-maxrate", "12M", "-bufsize", "24M", "-pix_fmt", "yuv420p", "-r", str(FPS),
             "-c:a", "aac", "-b:a", "192k", "-ar", "44100", "-movflags", "+faststart", ziel], cwd=tmp)
    caption = (ep.get("caption", "").strip() + "\n\n" + " ".join(ep.get("hashtags", []))).strip()
    open(os.path.join(OUT, f"{eid}.txt"), "w", encoding="utf-8").write(caption)
    print(f"  fertig: {ziel} ({dauer(ziel):.1f}s)")
    try:
        story_karte(ep, eid, px, zufall)
    except Exception as e:
        print(f"  Story-Karte übersprungen: {e}")
    return ziel


def story_karte(ep, eid, px, zufall):
    """6-Sekunden-Story: 'TRUE or FAKE?' + Behauptung, Auflösung im Reel."""
    frage = ep.get("story_frage") or ep.get("titel", "")
    sek = 6.0
    ziel = os.path.join(OUT, f"{eid}_story.mp4")
    with tempfile.TemporaryDirectory() as tmp:
        shutil.copytree(os.path.join(BASIS, "fonts"), os.path.join(tmp, "fonts"))
        anfragen = ep["szenen"][0].get("suche") or ["old documents"]
        anfragen = [anfragen] if isinstance(anfragen, str) else list(anfragen)
        bild, _ = einstellung(900, sek, anfragen, px, tmp, zufall)
        ass = ["[Script Info]", "ScriptType: v4.00+", f"PlayResX: {W}", f"PlayResY: {H}", "WrapStyle: 0", "",
               "[V4+ Styles]",
               "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
               "Style: Big,Anton,150,&H0000E5FF,&H00FFFFFF,&H00000000,&H99000000,0,0,0,0,100,100,2,0,1,9,5,8,60,60,330,1",
               "Style: Q,Anton,92,&H00FFFFFF,&H00FFFFFF,&H00000000,&H99000000,0,0,0,0,100,100,1,0,1,7,4,5,90,90,0,1",
               "Style: Tag,Anton,62,&H00FFFFFF,&H00FFFFFF,&H001A1AD8,&H00000000,0,0,0,0,100,100,3,0,3,16,0,2,60,60,300,1",
               "", "[Events]", "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
               f"Dialogue: 0,0:00:00.00,{zeit(sek)},Big,,0,0,0,,{{\\fscx70\\fscy70\\t(0,250,\\fscx100\\fscy100)}}TRUE OR FAKE?",
               f"Dialogue: 0,0:00:00.40,{zeit(sek)},Q,,0,0,0,,{{\\fad(250,0)}}" + sauber(frage).replace("*", ""),
               f"Dialogue: 0,0:00:01.50,{zeit(sek)},Tag,,0,0,0,,{{\\fad(200,0)}}ANSWER: NEW REEL ON MY PROFILE"]
        open(os.path.join(tmp, "karte.ass"), "w", encoding="utf-8").write("\n".join(ass) + "\n")
        klangteppich(sek, [0.0, 1.5], os.path.join(tmp, "musik.wav"))
        run(["ffmpeg", "-y", "-i", os.path.basename(bild), "-i", "musik.wav",
             "-filter_complex", "[0:v]eq=brightness=-0.18:saturation=0.6,subtitles=karte.ass:fontsdir=fonts[v];[1:a]loudnorm=I=-16[a]",
             "-map", "[v]", "-map", "[a]", "-t", f"{sek:.2f}", "-c:v", "libx264", "-preset", "medium", "-crf", "21",
             "-pix_fmt", "yuv420p", "-r", str(FPS), "-c:a", "aac", "-b:a", "160k", "-ar", "44100", "-movflags", "+faststart", ziel], cwd=tmp)
    print(f"  Story-Karte: {ziel}")


if __name__ == "__main__":
    dateien = [a for a in sys.argv[1:] if a.endswith(".json")]
    if not dateien:
        sys.exit("Keine Episode angegeben")
    for d in dateien:
        # 09.12.2026 (User: "Nutz das in allen Plattformen ab jetzt"): Archivar-Stil (Gemini-Zeichentrick + Moderator).
        # Ohne Gemini-Schlüssel oder bei Fehler -> alter Stil, damit nie eine Folge ausfällt.
        try:
            import archivar
            # 28.12.2026 (User: "Brauchen den Archivar nicht, Videos laufen ohne Kommentator besser"; Zahlen: YT-Median 0 mit Figur,
            # 127-381 ohne, IG 90 gegen 119): Standard ist wieder Foto + Erzaehlstimme ohne Figur.
            if json.load(open(d, encoding="utf-8")).get("stil") != "archivar":
                episode(d)
                continue
            if archivar.bereit():
                archivar.episode(d)
                continue
            print("Archivar-Stil nicht bereit (GEMINI_API_KEY fehlt) -> alter Stil")
        except Exception as e:
            print("Archivar-Stil ging nicht -> alter Stil:", str(e)[:300])
        episode(d)
