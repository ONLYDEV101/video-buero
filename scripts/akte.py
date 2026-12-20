# -*- coding: utf-8 -*-
"""Akten-Stil (20.12.2026, User-Wunsch): echte, gemeinfreie Archivfilme im Fenster, Schreibmaschinen-Untertitel,
ruhige Erzaehlerstimme, Original-Toene aus dem Film, grosses Titelbild am Anfang.

    python scripts/akte.py <akte.json> [ziel.mp4]

akte.json: {"id","kopf","titel":["WEISS","ROT"],"titel_unter", "teile":[
   {"ton":"s1.wav","text":"...","clips":[{"film":"cc.mpeg","ab":120.0} | {"bild":"radar.jpg"}], "sw":true},
   {"original":"cc.mpeg","ab":37.8,"bis":46.0,"text":"...","clips":[...]} ]}
Pfade sind relativ zur akte.json. Regel: nur gemeinfreies Material (Quelle in "quellen"), nur belegte Fakten."""
import json, os, random, re, subprocess, sys, tempfile

W, H, FPS = 1080, 1920, 30
FW, FH, FY = 1080, 790, 500            # Filmfenster
BASIS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCHRIFT = os.path.join(BASIS, "fonts")


def run(*cmd, cwd=None):
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", stdin=subprocess.DEVNULL, cwd=cwd)
    if r.returncode:
        raise RuntimeError(f"{cmd[0]}: {r.stderr[-1800:]}")
    return r.stdout


def dauer(f):
    return float(run("ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f).strip())


_M = []


def _norm(w):
    return re.sub(r"[^a-z0-9]", "", w.lower())


def woerter(wav, text):
    """Zeiten je Wort (Whisper), Schreibweise aus dem Originaltext. Gleiche Woerter werden einander zugeordnet,
    alles dazwischen (Zahlen, Verhoerer) wird nach Buchstabenlaenge verteilt. Kein initial_prompt: damit
    ueberspringt Whisper Text, den es schon 'kennt', und die Untertitel haengen."""
    import difflib
    import numpy as np, wave
    from faster_whisper import WhisperModel
    if not _M:
        _M.append(WhisperModel("base.en", device="cpu", compute_type="int8"))
    with tempfile.TemporaryDirectory() as d:
        k = os.path.join(d, "a.wav")
        run("ffmpeg", "-v", "error", "-y", "-i", wav, "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le", k)
        with wave.open(k) as w:
            a = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype("float32") / 32768
    ende = len(a) / 16000
    geh = [(x.start, x.end, _norm(x.word)) for s in _M[0].transcribe(a, word_timestamps=True, beam_size=5, condition_on_previous_text=False)[0] for x in s.words]
    geh = [g for g in geh if g[2]]
    soll = text.split(); n = len(soll)
    z = [None] * n
    for m in difflib.SequenceMatcher(None, [_norm(w) for w in soll], [g[2] for g in geh], autojunk=False).get_matching_blocks():
        for i in range(m.size):
            z[m.a + i] = geh[m.b + i][:2]
    print(f"    Untertitel: {sum(x is not None for x in z)}/{n} Woerter genau zugeordnet", flush=True)
    i = 0
    while i < n:
        if z[i]:
            i += 1; continue
        j = i
        while j < n and not z[j]:
            j += 1
        von = z[i - 1][1] if i else (min(geh[0][0], 0.3) if geh else 0.0)
        bis = z[j][0] if j < n else max(von + 0.1, geh[-1][1] if geh else ende)
        laenge = [len(w) + 2 for w in soll[i:j]]; t = von
        for q, l in enumerate(laenge):
            e = t + max(0.02, bis - von) * l / sum(laenge); z[i + q] = (t, e); t = e
        i = j
    return [(x, min(ende, max(y, x + 0.12)), w) for (x, y), w in zip(z, soll)]


def zeit(s):
    s = max(0, s)
    return f"{int(s // 3600)}:{int(s % 3600 // 60):02d}:{s % 60:05.2f}"


def untertitel(alle, d, ziel, gesamt, ki=()):
    """alle: [(start, ende, wort, original?)] -> 1-3 Woerter je Einblendung"""
    k = ["[Script Info]", "ScriptType: v4.00+", f"PlayResX: {W}", f"PlayResY: {H}", "WrapStyle: 0", "ScaledBorderAndShadow: yes", "", "[V4+ Styles]",
         "Format: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding",
         "Style: T,Special Elite,66,&H00F2F7FA,&H0,&H50000000,&H50000000,0,0,0,0,100,100,1,0,3,16,0,5,60,60,0,1",
         "Style: O,Special Elite,66,&H008FD6FF,&H0,&H50000000,&H50000000,0,0,0,0,100,100,1,0,3,16,0,5,60,60,0,1",
         "Style: K,Special Elite,36,&H00B9C4CC,&H0,&H00000000,&H00000000,0,0,0,0,100,100,5,0,1,2,0,8,40,40,330,1",
         "Style: A,Anton,150,&H00DCEBF2,&H0,&H00101010,&H90000000,0,0,0,0,100,100,1,0,1,5,4,5,40,40,0,1",
         "Style: Q,Special Elite,27,&H00B4BEC4,&H0,&H00000000,&H00000000,0,0,0,0,100,100,1,0,1,1,0,2,40,40,330,1", "", "[Events]",
         "Format: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text"]
    y = FY + FH + 95
    alle = [(x[0], min(x[1], alle[i + 1][0]) if i + 1 < len(alle) else x[1], *x[2:]) for i, x in enumerate(alle)]
    gruppe = []

    def weg():
        if gruppe:
            t = " ".join(g[2] for g in gruppe).upper().replace("*", "")
            k.append(f"Dialogue: 2,{zeit(gruppe[0][0])},{zeit(gruppe[-1][1])},{'O' if gruppe[0][3] else 'T'},,0,0,0,,{{\\pos({W // 2},{y})}}{t}")
            gruppe.clear()
    for x in alle:
        if gruppe and (len(" ".join(g[2] for g in gruppe)) + len(x[2]) > 17 or gruppe[-1][2][-1] in ".,?!:" or x[3] != gruppe[0][3] or x[0] - gruppe[-1][1] > 0.4):
            weg()
        gruppe.append(x)
    weg()
    kopf = " · ".join(d["kopf"]) if isinstance(d["kopf"], list) else d["kopf"]
    k.append(f"Dialogue: 1,{zeit(0)},{zeit(gesamt)},K,,0,0,0,,{kopf.upper()}")
    ti = d.get("titel")
    if ti:                                     # grosser Titel (zugleich Vorschaubild)
        bis = d.get("titel_bis", 2.6)
        zeilen = ti[0].upper().replace("|", "\\N") + "\\N{\\c&H2A35D8&}" + ti[1].upper().replace("|", "\\N")
        k.append(f"Dialogue: 3,{zeit(0)},{zeit(bis)},A,,0,0,0,,{{\\pos({W // 2},{FY + FH // 2})\\fad(0,250)\\fs{d.get('titel_groesse', 150)}}}{zeilen}")
    for a, b in ki:                            # Kennzeichnung KI-Moderator
        k.append(f"Dialogue: 2,{zeit(a)},{zeit(b)},Q,,0,0,0,,{{\\an9\\pos({W - 28},{FY + 22})}}AI-generated host")
    if d.get("quelle_kurz"):
        k.append(f"Dialogue: 1,{zeit(0)},{zeit(gesamt)},Q,,0,0,0,,{d['quelle_kurz']}")
    open(ziel, "w", encoding="utf-8").write("\n".join(k))


def einstellung(c, sek, ziel, ordner, sw, zufall, wav=None, ab=0.0):
    """Ein Schnitt: Filmfenster + unscharfer Hintergrund aus demselben Bild."""
    look = "eq=contrast=1.12:brightness=0.02:gamma=1.14:saturation=" + ("0" if sw else "0.88")
    if c.get("archivar"):                      # KI-Moderator spricht (Mund folgt dem Ton)
        sys.path.insert(0, os.path.join(BASIS, "scripts"))
        import gesicht
        g = ziel[:-4] + "_g.mp4"
        gesicht.clip(wav, sek + 0.2, ab, FPS, FW, FH, g, breite=c.get("breite", .80), zoom=c.get("zoomweg", (1.0, 1.09)))
        c, look, ordner = {"film": g, "ab": 0, "zoom": 1.0}, "eq=gamma=1.12", ""
    if c.get("bild"):
        q = ["-loop", "1", "-framerate", str(FPS), "-t", f"{sek:.3f}", "-i", os.path.join(ordner, c["bild"])]
        zoom = f"scale=2160:-2,zoompan=z='1+{c.get('zoom', 0.12)}*on/{max(1, int(sek * FPS))}':x='iw*{c.get('x', 0.5)}-iw/zoom*{c.get('x', 0.5)}':y='ih*{c.get('y', 0.5)}-ih/zoom*{c.get('y', 0.5)}':d=1:s={FW}x{FH}:fps={FPS}"
        # erst passend zuschneiden, sonst verzerrt zoompan
        vor = f"[0:v]scale={FW * 2}:{FH * 2}:force_original_aspect_ratio=increase,crop={FW * 2}:{FH * 2},{zoom.split(',', 1)[1]},setsar=1,{look}[f]"
    else:
        film = os.path.join(ordner, c["film"])
        q = ["-ss", f"{c['ab']:.2f}", "-t", f"{sek / c.get('tempo', 1) + 0.3:.3f}", "-i", film]
        s = c.get("zoom", 1.10)                # leicht hinein: Filmraender/Schwarzrand weg
        vor = (f"[0:v]setpts=(PTS-STARTPTS)/{c.get('tempo', 1)},yadif=deint=interlaced,fps={FPS},scale={int(FW * s)}:-2,setsar=1,"
               f"crop={FW}:min(ih\\,{FH}):(iw-{FW})*{c.get('x', 0.5)}:(ih-oh)*{c.get('y', 0.5)},scale={FW}:{FH},unsharp=5:5:0.6,{look}[f]")
    ff = (vor + f";[f]split[a][b];[b]scale=270:480:force_original_aspect_ratio=increase,crop=270:480,gblur=sigma=14,eq=brightness=-0.12:saturation=0.75,scale={W}:{H}[bg];"
          f"[bg][a]overlay=0:{FY},drawbox=0:{FY - 3}:{W}:3:black@0.8:fill,drawbox=0:{FY + FH}:{W}:3:black@0.8:fill,noise=alls=9:allf=t,vignette=PI/5[v]")
    run("ffmpeg", "-v", "error", "-y", *q, "-filter_complex", ff, "-map", "[v]", "-an", "-frames:v", str(max(1, round(sek * FPS))), "-r", str(FPS),
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-pix_fmt", "yuv420p", ziel)


def bauen(pfad, ziel):
    ordner = os.path.dirname(os.path.abspath(pfad))
    d = json.load(open(pfad, encoding="utf-8"))
    zufall = random.Random(d["id"])
    with tempfile.TemporaryDirectory() as tmp:
        t, worte, stuecke, toene, wechsel, ki = 0.0, [], [], [], [], []
        for i, s in enumerate(d["teile"]):
            wav = os.path.join(tmp, f"ton{i}.wav")
            if s.get("original"):
                run("ffmpeg", "-v", "error", "-y", "-ss", str(s["ab"]), "-to", str(s["bis"]), "-i", os.path.join(ordner, s["original"]), "-vn", "-af",
                    "highpass=f=140,lowpass=f=5200,loudnorm=I=-17:TP=-2,afade=t=in:d=0.05", "-ar", "48000", "-ac", "2", wav)
            else:
                run("ffmpeg", "-v", "error", "-y", "-i", os.path.join(ordner, s["ton"]), "-af",
                    f"silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse,atempo={s.get('tempo', 1.0)},loudnorm=I=-16:TP=-2", "-ar", "48000", "-ac", "2", wav)
            lang = dauer(wav) + s.get("pause", 0.35)
            worte += [(t + a, t + b, w, bool(s.get("original"))) for a, b, w in woerter(wav, s["text"])]
            toene.append((t, wav)); wechsel.append(t)
            # Bilder verteilen: feste Laengen ("sek") zuerst, der Rest gleichmaessig
            cl = s["clips"]; fest = sum(c.get("sek", 0) for c in cl); offen = [c for c in cl if not c.get("sek")]
            ende_f = round((t + lang) * FPS); lauf = round(t * FPS)
            for j, c in enumerate(cl):
                sek = c.get("sek") or max(0.4, (lang - fest) / max(1, len(offen)))
                fr = (ende_f - lauf) if j == len(cl) - 1 else round(sek * FPS)
                if fr <= 0:
                    continue
                st = os.path.join(tmp, f"v{i:02d}_{j:02d}.mp4")
                einstellung(c, fr / FPS, st, ordner, c.get("sw", s.get("sw", False)), zufall, wav, (lauf - round(t * FPS)) / FPS)
                if c.get("archivar"):
                    ki.append((lauf / FPS, (lauf + fr) / FPS))
                stuecke.append(st); lauf += fr
            t += lang
            print(f"  Teil {i + 1}/{len(d['teile'])}: {lang:.1f} s", flush=True)
        gesamt = round(t * FPS) / FPS
        open(os.path.join(tmp, "l.txt"), "w").write("".join(f"file '{os.path.basename(x)}'\n" for x in stuecke))
        run("ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", "l.txt", "-c", "copy", "roh.mp4", cwd=tmp)
        untertitel(worte, d, os.path.join(tmp, "u.ass"), gesamt, ki)
        # Klang: dunkler Teppich + Stimme, Teppich weicht der Stimme
        sys.path.insert(0, os.path.join(BASIS, "scripts"))
        musik = os.path.join(tmp, "m.wav")
        import render
        render.klangteppich(gesamt, wechsel, musik, zufall=zufall)
        ein, fi, mx = [], [], []
        for n, (st, w) in enumerate(toene):
            ein += ["-i", w]; ms = int(st * 1000); fi.append(f"[{n}]adelay={ms}|{ms}[t{n}]"); mx.append(f"[t{n}]")
        n = len(toene)
        fi.append("".join(mx) + f"amix=inputs={n}:normalize=0,apad,atrim=0:{gesamt:.3f},asplit[st][sc]")
        fi.append(f"[{n}]aresample=48000,volume=0.75[mu];[mu][sc]sidechaincompress=threshold=0.04:ratio=5:attack=60:release=500[md];[st][md]amix=inputs=2:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=9,aresample=48000[a]")
        run("ffmpeg", "-v", "error", "-y", *ein, "-i", musik, "-filter_complex", ";".join(fi), "-map", "[a]", os.path.join(tmp, "a.wav"))
        for f in os.listdir(SCHRIFT):
            if f.endswith(".ttf"):
                import shutil; os.makedirs(os.path.join(tmp, "f"), exist_ok=True); shutil.copy(os.path.join(SCHRIFT, f), os.path.join(tmp, "f"))
        ziel = os.path.abspath(ziel)
        run("ffmpeg", "-v", "error", "-y", "-i", "roh.mp4", "-i", "a.wav", "-vf",
            f"ass=u.ass:fontsdir=f,drawbox=0:0:'{W}':6:0xB3201B@0.0:fill", "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-maxrate", "9M", "-bufsize", "18M",
            "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart", "-t", f"{gesamt:.3f}", ziel, cwd=tmp)
    print(ziel, f"{gesamt:.1f} s")


if __name__ == "__main__":
    p = sys.argv[1]
    os.makedirs(os.path.join(BASIS, "out"), exist_ok=True)
    bauen(p, sys.argv[2] if len(sys.argv) > 2 else os.path.join(BASIS, "out", json.load(open(p, encoding="utf-8"))["id"] + ".mp4"))
