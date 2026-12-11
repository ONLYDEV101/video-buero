# -*- coding: utf-8 -*-
"""Archivar-Stil (User-Freigabe 09.12.2026: "Nutz das in allen Plattformen ab jetzt").
Jede Szene: Zeichentrick-Bild (Gemini Nano Banana 3) -> echtes Archivfoto per Kreis-Aufdeckung (falls vorhanden).
EINE durchgehende Gemini-Stimme (lehrend + spaßig, nicht dramatisch), Moderator "der Archivar" unten links mit Mundbewegung,
am Ende Aufruf zum Kommentieren/Folgen. Braucht GEMINI_API_KEY (GitHub-Secret) oder ~/.gemini_key.
Ergebnis wie render.py: out/<id>.mp4 + out/<id>.txt
    python scripts/archivar.py episoden/X.json"""
import json, math, os, re, shutil, struct, subprocess, sys, tempfile, textwrap, wave

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import render  # noqa: E402
from render import run, dauer, sauber, W, H, FPS, OUT, BASIS  # noqa: E402

MOD = os.path.join(BASIS, "moderator")
STIMME = "Charon"
TTS_MODELL = "gemini-2.5-pro-preview-tts"
REGIE = ("Say this in one consistent voice like a fun, curious history teacher on YouTube who loves telling wild true stories: "
         "warm, playful and clear, a little amused at the crazy details, with natural pauses between sentences, "
         "not dramatic, not spooky. End with an upbeat, friendly invitation")
CTA_SPRECHEN = "Tell me what you think in the comments, and follow for more true files!"
CTA_TEXT = "*COMMENT* what you think & *FOLLOW* for more TRUE files!"
BILD_STIL = ("Still frame from a high-end hand-drawn 2D animated feature film: clean expressive ink line art, painterly "
             "backgrounds, soft cel shading, rich cinematic colors, friendly educational documentary mood (not horror). "
             "Historically faithful clothing, uniforms, vehicles and places for the exact country and decade. "
             "Anatomically correct hands and faces. Vertical 9:16 full-bleed framing. No text, no letters, no captions, "
             "no watermark, no borders. ")


def schluessel():
    k = os.environ.get("GEMINI_API_KEY", "").strip()
    if not k and os.path.exists(os.path.expanduser("~/.gemini_key")):
        k = open(os.path.expanduser("~/.gemini_key"), encoding="utf-8-sig").read().strip()
    return k


def bereit():
    return bool(schluessel()) and os.path.exists(os.path.join(MOD, "m_neutral.png"))


# ------------------------------------------------------------------ Stimme
def sprechen_ganz(text, ziel):
    """Ganze Folge in EINER Aufnahme (User 09.12.: Stimme darf nicht mittendrin wechseln). Abgeschnittene Aufnahmen wiederholen.
    09.12. (User): die bekannte Kanal-Stimme behalten (Edge "Andrew", lief auf TikTok gut) – kostet auch nichts.
    Gemini nur als Ersatz, wenn Edge auf GitHub blockt."""
    if os.environ.get("ARCHIVAR_STIMME", "edge") == "edge" and render.edge(
            text.replace("...", ","), ziel, "en-US-AndrewMultilingualNeural", "+8%"):
        print(f"  Stimme: Edge Andrew {dauer(ziel):.1f}s")
        return True
    from gemini_tts import sprechen, vergessen
    beste = None
    for versuch in range(3):
        try:
            sprechen(text, REGIE, ziel, STIMME, TTS_MODELL)
        except Exception as e:
            print(f"  Gemini-Stimme Versuch {versuch + 1}: {str(e)[:200]}")
            continue
        d = dauer(ziel)
        soll = len(text) / 17.0          # ~17 Zeichen/s bei ruhigem Erzählen
        print(f"  Stimme: {d:.1f}s (erwartet ~{soll:.1f}s)")
        if d >= soll * 0.7:
            return True
        beste = beste or (d, open(ziel, "rb").read())
        vergessen(text, REGIE, STIMME, TTS_MODELL)
    if beste:
        open(ziel, "wb").write(beste[1])
        return True
    return False


def stillen(wav):
    log = subprocess.run(["ffmpeg", "-i", wav, "-af", "silencedetect=noise=-38dB:d=0.16", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    a = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", log)]
    e = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", log)]
    return [(s, t) for s, t in zip(a, e)]


def schnittpunkte(wav, texte):
    """Teilt die durchgehende Aufnahme in Szenen: je Szenengrenze die Pause, die am nächsten an der erwarteten Stelle liegt."""
    ges = dauer(wav)
    zeichen = [len(t) + 8 for t in texte]
    summe, akk, soll = sum(zeichen), 0, []
    for z in zeichen[:-1]:
        akk += z; soll.append(ges * akk / summe)
    pausen = [((s + t) / 2) for s, t in stillen(wav) if s > 0.3 and t < ges - 0.2]
    grenzen, letzte = [], 0.0
    for k, s in enumerate(soll):
        kand = [p for p in pausen if p > letzte + 0.6]
        p = min(kand, key=lambda x: abs(x - s)) if kand else s
        if abs(p - s) > max(2.5, ges * 0.12):
            p = max(s, letzte + 0.6)
        grenzen.append(p); letzte = p
    return [0.0] + grenzen + [ges]


# ------------------------------------------------------------------ Bilder
def zeichnung_aus_foto(foto, ziel, szene):
    from nb3 import umzeichnen
    try:
        umzeichnen(foto, ziel, szene)
        return True
    except Exception as e:
        print("  Umzeichnen ging nicht:", str(e)[:200])
        return False


def zeichnung_aus_text(titel, szene, ziel):
    from nb3 import erzeugen
    for _ in range(2):
        try:
            erzeugen(BILD_STIL + f"Story: {titel}. This scene shows: {szene}", ziel, seitenverhaeltnis="9:16")
            return True
        except Exception as e:
            print("  Zeichnung ging nicht:", str(e)[:200])
    return False


def schwenk(bild, t, aus, z0, dz, cwd):
    run(["ffmpeg", "-y", "-framerate", str(FPS), "-loop", "1", "-t", f"{t:.3f}", "-i", bild, "-filter_complex",
         f"[0]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},boxblur=30:3,eq=brightness=-0.2[bg];"
         f"[0]scale={W}:{H}:force_original_aspect_ratio=decrease[fg];[bg][fg]overlay=(W-w)/2:(H-h)/2,"
         f"scale={2 * W}:{2 * H},zoompan=z='{z0}+{dz}*on/{FPS}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s={W}x{H}:fps={FPS},"
         f"scale=out_range=tv,format=yuv420p", "-t", f"{t:.3f}", "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", aus],
        cwd=cwd)


# ------------------------------------------------------------------ Einstieg "Modell -> echt" (User 11.12.: "Die Probe ist Bombe")
HAKEN = "This is *NOT* a toy."


def einstieg_modell(szenen, tmp, text0):
    """Sucht das Archivfoto, das sich als Spielzeugmodell eignet, und legt foto.png (9:16) + toy.png an. False = alter Einstieg."""
    import base64
    from archiv_auto import _gemini
    from nb3 import erzeugen
    titel = []
    for s in szenen:
        titel += [x["datei"] for x in s.get("archiv") or [] if x.get("datei") and x["datei"] not in titel]
    fotos, teile = [], []
    for i, d in enumerate(titel[:4]):
        p = os.path.join(tmp, f"kand{i}.png")
        if not render.archivfoto(d, p):
            continue
        run(["ffmpeg", "-y", "-i", p, "-vf", "scale=640:-2", "-q:v", "4", p + ".jpg"])
        teile.append({"inline_data": {"mime_type": "image/jpeg", "data": base64.b64encode(open(p + ".jpg", "rb").read()).decode()}})
        fotos.append((p, d))
    if not fotos:
        return False
    teile.append({"text": f"Photos are numbered from 0. Narration right after the opening line 'This is not a toy': \"{text0}\". "
                  "Pick the ONE photo whose main subject is a single real VEHICLE, MACHINE, SHIP, AIRCRAFT, ROCKET, WEAPON SYSTEM or DEVICE "
                  "that the narration is about and that would look great as a small tin toy model, and that stays clearly recognisable when the photo is "
                  "cropped to a vertical 9:16 strip. Never pick people, portraits, documents, maps, places, rooms, buildings, "
                  "human remains, wrecks with victims. If none fits answer -1. focus_x = horizontal centre of the subject, 0 (left) to 1 (right). "
                  "subject = what it is, at most 8 words. JSON: {\"best\": number, \"focus_x\": number, \"subject\": \"...\"}"})
    w = _gemini(teile)
    if not isinstance(w, dict) or not 0 <= int(w.get("best", -1)) < len(fotos):
        print("  Einstieg: kein Foto als Modell geeignet")
        return False
    p, datei = fotos[int(w["best"])]
    fx = min(1.0, max(0.0, float(w.get("focus_x", 0.5))))
    ziel, toy = os.path.join(tmp, "e_foto.png"), os.path.join(tmp, "e_toy.png")
    run(["ffmpeg", "-y", "-i", p, "-vf", f"scale={W}:{H}:force_original_aspect_ratio=increase,"
         f"crop={W}:{H}:'min(max(iw*{fx}-{W}/2,0),iw-{W})':0,setsar=1", "-frames:v", "1", ziel])
    run(["ffmpeg", "-y", "-i", ziel, "-vf", "scale=720:-2", "-q:v", "3", ziel + ".jpg"])
    erzeugen("Use the reference photo only for composition. Photorealistic close-up photo of a small vintage TIN TOY model of exactly this "
             f"subject ({str(w.get('subject', ''))[:80]}): same shape, same view, SAME size and SAME position in the frame as in the reference, so both "
             "pictures line up perfectly. It stands on a wooden archive desk covered with old papers, warm desk lamp, shallow depth of field, "
             "dark archive shelves blurred in the background. The desk edge is at the same height as the horizon or ground line in the reference. "
             "Vertical 9:16. No text, no letters, no hands, no people, no watermark.", toy, [ziel + ".jpg"], "9:16")
    print("  Einstieg: Modell ->", datei)
    return True


def einstieg_szenen(t0, t1, cwd):
    """teil0 = Modell mit Zoom, teil1 = echtes Foto, weiche Deckung genau am Schnitt."""
    def zoom(bild, t, formel, aus):
        run(["ffmpeg", "-y", "-framerate", str(FPS), "-loop", "1", "-t", f"{t:.3f}", "-i", bild, "-vf",
             f"scale={2 * W}:{2 * H}:force_original_aspect_ratio=increase,crop={2 * W}:{2 * H},zoompan=z='{formel}':x='(iw-iw/zoom)/2':"
             f"y='(ih-ih/zoom)*0.55':d=1:s={W}x{H}:fps={FPS},scale=out_range=tv,setsar=1,format=yuv420p", "-t", f"{t:.3f}", "-an",
             "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", aus], cwd=cwd)
    n = max(1, round(t0 * FPS))
    zoom("e_toy.png", t0, f"1+0.28*pow(min(on/{n},1),3)", "teil0.mp4")
    zoom("e_toy.png", 0.2, "1.28", "e_a.mp4")
    zoom("e_foto.png", t1, f"1.28-0.23*min(on/{round(min(t1, 2.2) * FPS)},1)", "e_b.mp4")
    run(["ffmpeg", "-y", "-i", "e_a.mp4", "-i", "e_b.mp4", "-filter_complex",
         "[0][1]xfade=transition=fade:duration=0.16:offset=0,drawtext=fontfile=fonts/Anton-Regular.ttf:text='REAL PHOTO':fontsize=44:fontcolor=white:"
         "box=1:boxcolor=red@0.85:boxborderw=14:x=w-tw-50:y=h*0.58:enable='gte(t,0.15)',format=yuv420p",
         "-t", f"{t1:.3f}", "-r", str(FPS), "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "teil1.mp4"], cwd=cwd)


# ------------------------------------------------------------------ Moderator
def mund_bilder(wav, a, b, zu, auf, start_frame):
    """Je Frame Mund auf/zu nach Lautstärke (klappend), ab und zu blinzeln."""
    with wave.open(wav) as w:
        rate = w.getframerate(); w.setpos(int(a * rate)); daten = w.readframes(int((b - a) * rate))
    s = struct.unpack(f"<{len(daten) // 2}h", daten)
    je = max(1, rate // FPS)
    n = max(1, round((b - a) * FPS))
    pegel = [math.sqrt(sum(x * x for x in s[i * je:(i + 1) * je]) / je) if s[i * je:(i + 1) * je] else 0 for i in range(n)]
    schwelle = (max(pegel) or 1) * 0.18
    liste, halten = [], 0
    for i, p in enumerate(pegel):
        if p > schwelle and halten <= 0:
            halten = 3
        offen = halten > 0 and (i // 3) % 2 == 0
        halten -= 1
        if not offen and zu == "m_neutral" and (start_frame + i) % 95 in (60, 61, 62):
            liste.append("m_blinzeln")
        else:
            liste.append(auf if offen else zu)
    return liste


def untertitel_text(text):
    t = re.sub(r"\*([^*]+)\*", lambda m: m.group(1).upper(), text)
    return "\n".join(textwrap.wrap(t, 22))


# ------------------------------------------------------------------ Episode
def episode(pfad):
    ep = json.load(open(pfad, encoding="utf-8"))
    eid = ep.get("id") or os.path.splitext(os.path.basename(pfad))[0]
    print(f"Archivar-Stil {eid}: {ep.get('titel', '')}")
    os.makedirs(OUT, exist_ok=True)
    szenen = [dict(s) for s in ep["szenen"]] + [{"text": CTA_TEXT, "cta": True}]
    texte = [sauber(s["text"]) if not s.get("cta") else CTA_SPRECHEN for s in szenen]
    with tempfile.TemporaryDirectory() as tmp:
        modell = False
        try:
            modell = einstieg_modell(szenen, tmp, texte[0])
        except Exception as e:
            print("  Einstieg Modell ging nicht:", str(e)[:200])
        if modell:
            szenen.insert(0, {"text": HAKEN, "modell": True})
            texte.insert(0, sauber(HAKEN))
        shutil.copytree(os.path.join(BASIS, "fonts"), os.path.join(tmp, "fonts"))
        roh = os.path.join(tmp, "roh.wav")
        if not sprechen_ganz(" ".join(texte), roh):
            raise RuntimeError("Gemini-Stimme ging nicht")
        # kurze Stille am Anfang weg, 0.8 s Ausklang ans Ende (User 09.12.: Ende war abgehackt)
        stimme = os.path.join(tmp, "stimme.wav")
        run(["ffmpeg", "-y", "-i", roh, "-af", "silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.05,apad=pad_dur=0.9",
             "-ar", "24000", "-ac", "1", stimme])
        grenzen = schnittpunkte(stimme, texte)
        gesamt = grenzen[-1]
        print("  Szenen-Grenzen:", [round(g, 2) for g in grenzen])

        # 10.12. (User): Der Wechsel Comic -> echtes Foto muss in der ersten Sekunde kommen (entscheidet, ob jemand bleibt).
        # Hat Szene 1 kein eigenes Archivfoto, leiht sie sich das erste aus einer späteren Szene.
        if not modell and not any(x.get("datei") for x in szenen[0].get("archiv") or []):
            for s in szenen[1:]:
                treffer = [x for x in s.get("archiv") or [] if x.get("datei")]
                if treffer:
                    szenen[0].update(archiv=treffer, geliehen=True)
                    print("  Einstieg: Archivfoto aus späterer Szene geliehen")
                    break

        teile, mod_frames, filt, zeichnungen = [], [], [], 0
        for k, sz in enumerate(szenen):
            a, b = grenzen[k], grenzen[k + 1]
            t = b - a
            ziel = f"teil{k}.mp4"
            foto = None
            for arch in (sz.get("archiv") or []) if not (modell and k < 2) else []:
                if arch.get("datei") and render.archivfoto(arch["datei"], os.path.join(tmp, f"foto{k}.png")):
                    foto = os.path.join(tmp, f"foto{k}.png"); break
            zeich = os.path.join(tmp, f"z{k}.png")
            if modell and k < 2:
                ok = False
                if k == 0:
                    shutil.copy(os.path.join(tmp, "e_toy.png"), zeich)
                    einstieg_szenen(t, grenzen[2] - grenzen[1], tmp)
                    zeichnungen += 1
            elif sz.get("cta"):
                quelle = os.path.join(tmp, "z0.png")
                ok = os.path.exists(quelle)
                if ok:
                    shutil.copy(quelle, zeich)
            elif foto and not sz.get("geliehen"):
                ok = zeichnung_aus_foto(foto, zeich, texte[k])
            else:
                ok = zeichnung_aus_text(ep.get("titel", ""), texte[k], zeich)
            zeichnungen += ok and not sz.get("cta")
            if modell and k < 2:
                pass                            # teil0/teil1 sind schon gebaut
            elif ok and foto and t > (1.4 if k == 0 else 2.2):
                h = 0.6 if k == 0 else min(t * 0.5, 1.0) if k <= 2 else t * 0.5
                x = 0.35 if k <= 2 else 0.8          # Dauer der Kreis-Aufdeckung
                schwenk(zeich, h + x, f"z{k}.mp4", 1.0, 0.03, tmp)
                schwenk(foto, t - h + x, f"f{k}.mp4", 1.04, 0.03, tmp)
                hinweis = next((x.get("hinweis") for x in sz["archiv"] if x.get("datei")), "") or ""
                etikett = "REAL PHOTO" if hinweis.lower() in ("", "archive photo") else "REAL PHOTO - " + hinweis.upper()
                open(os.path.join(tmp, f"et{k}.txt"), "w", encoding="utf-8", newline="\n").write(etikett[:34])
                run(["ffmpeg", "-y", "-i", f"z{k}.mp4", "-i", f"f{k}.mp4", "-filter_complex",
                     f"[0][1]xfade=transition=circleopen:duration={x}:offset={h:.3f},"
                     f"drawtext=fontfile=fonts/Anton-Regular.ttf:textfile=et{k}.txt:fontsize=44:fontcolor=white:box=1:boxcolor=red@0.85:"
                     f"boxborderw=14:x=w-tw-50:y=h*0.58:enable='gte(t,{h + x / 2:.3f})',format=yuv420p",
                     "-t", f"{t:.3f}", "-r", str(FPS), "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", ziel], cwd=tmp)
            elif ok:
                schwenk(zeich, t, ziel, 1.12 if k % 2 else 1.0, 0.05 if k % 2 else 0.04, tmp)
            elif foto:
                schwenk(foto, t, ziel, 1.0, 0.04, tmp)
            else:
                raise RuntimeError(f"Szene {k + 1}: kein Bild")
            teile.append(ziel)
            schock = "!" in sz["text"] and not sz.get("cta")
            zu, auf = ("m_schock_zu", "m_schock") if schock else ("m_neutral", "m_reden")
            n_vorher = len(mod_frames)
            mod_frames += mund_bilder(stimme, a, b, zu, auf, n_vorher)
            open(os.path.join(tmp, f"ut{k}.txt"), "w", encoding="utf-8", newline="\n").write(untertitel_text(sz["text"]))
            filt.append(f"drawtext=fontfile=fonts/Anton-Regular.ttf:textfile=ut{k}.txt:fontsize=78:fontcolor=white:borderw=7:"
                        f"bordercolor=black:line_spacing=4:x=(w-tw)/2:y=h*0.13:enable='between(t,{a:.2f},{b - 0.02:.2f})'")
        if zeichnungen == 0:
            raise RuntimeError("keine einzige Zeichnung – Gemini-Bilder gehen nicht")

        with open(os.path.join(tmp, "mod.txt"), "w", encoding="utf-8") as f:
            for bld in mod_frames:
                f.write(f"file '{os.path.join(MOD, bld + '.png').replace(os.sep, '/')}'\nduration {1 / FPS:.5f}\n")
        run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", "mod.txt", "-vf", f"scale=600:-2,fps={FPS}",
             "-pix_fmt", "yuv420p", "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "mod.mp4"], cwd=tmp)
        with open(os.path.join(tmp, "liste.txt"), "w") as f:
            f.write("".join(f"file '{p}'\n" for p in teile))
        run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", "liste.txt", "-c", "copy", "bild.mp4"], cwd=tmp)

        ziel = os.path.join(OUT, f"{eid}.mp4")
        ton = "[2]aresample=44100,loudnorm=I=-14:TP=-1.5:LRA=11[a]"
        if modell:                              # Zischen vor dem Schnitt, dumpfer Schlag auf dem Schnitt
            w, b = int(max(0, grenzen[1] - 0.6) * 1000), int(grenzen[1] * 1000)
            ton = ("[2]aresample=44100,loudnorm=I=-14:TP=-1.5:LRA=11,aresample=44100[s];"
                   "anoisesrc=c=pink:a=0.6:d=0.7:r=44100,highpass=f=300,lowpass=f=5000,afade=t=in:d=0.5:curve=exp,"
                   f"afade=t=out:st=0.55:d=0.15,volume=0.35,adelay={w}[w];"
                   f"sine=f=55:d=1.2:r=44100,afade=t=out:d=1.2,volume=2.5,adelay={b}[b];"
                   "[s][w][b]amix=inputs=3:duration=first:normalize=0,alimiter=limit=0.84:level=0[a]")
        run(["ffmpeg", "-y", "-i", "bild.mp4", "-i", "mod.mp4", "-i", "stimme.wav", "-filter_complex",
             "[1]chromakey=0x00FF00:0.16:0.06,despill=green[m];"
             "[0][m]overlay=x=-30:y=H-h+40+8*sin(t*2.2):eof_action=repeat" + (f":enable='gte(t,{grenzen[1]:.2f})'" if modell else "") + "," + ",".join(filt) + ",scale=out_range=tv,format=yuv420p[v];"
             + ton,
             "-map", "[v]", "-map", "[a]", "-t", f"{gesamt:.3f}", "-c:v", "libx264", "-preset", "medium", "-crf", "21",
             "-maxrate", "8M", "-bufsize", "16M", "-r", str(FPS), "-c:a", "aac", "-b:a", "192k", "-ac", "2",
             "-movflags", "+faststart", ziel], cwd=tmp)
    caption = ep.get("caption", "").strip()
    if "AI" not in caption:
        caption += "\n\nAI voice & animation."
    caption = (caption + "\n\n" + " ".join(ep.get("hashtags", []))).strip()
    open(os.path.join(OUT, f"{eid}.txt"), "w", encoding="utf-8").write(caption)
    print(f"  fertig: {ziel} ({dauer(ziel):.1f}s, {zeichnungen} Zeichnungen)")
    return ziel


if __name__ == "__main__":
    for d in [a for a in sys.argv[1:] if a.endswith(".json")]:
        episode(d)
