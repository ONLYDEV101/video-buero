"""Seit 12.12. live (User-OK): TikTok bekommt statt Teaser die ganze Folge hochkant in 2 Teilen (je >1 min, TikTok-Creator-Rewards-tauglich).
Im Ordner hoerserie/, nach bauen.py N: python teile.py N -> aus/teil_N_1.mp4, aus/teil_N_2.mp4
Teil 1 endet am Satzende nahe der Mitte mit Karte "PART 2 ->", Teil 2 startet mit kurzem "PREVIOUSLY"-Schnipsel."""
import json, os, subprocess, sys
F = sys.argv[1]; D = f"folge{F}"; J = json.load(open(f"folgen/{F}.json", encoding="utf-8")); P = json.load(open(f"{D}/plan.json", encoding="utf-8"))
os.makedirs("aus", exist_ok=True)
ENDE = P["ende"]; U = P["unt"]
# Schnitt: Satzende, das der Mitte am nächsten liegt (mind. 70 s pro Teil)
mitte = ENDE / 2
S = min((u[1] + .35 for u in U if 70 < u[1] < ENDE - 70), key=lambda s: abs(s - mitte))
KARTE = 4.0
MITTE = {1: .5, 16: .36, 9: .45, 3: .42, 6: .4, 2: .5, 12: .72}
def z(s): return "0:%02d:%05.2f" % (s // 60, s % 60)
KOPF = ["[Script Info]", "PlayResX: 1080", "PlayResY: 1920", "[V4+ Styles]", "Format: Name,Fontname,Fontsize,PrimaryColour,OutlineColour,BackColour,Bold,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV",
        "Style: U,Anton,82,&H00FFFFFF,&H00000000,&H00000000,0,1,6,3,2,110,150,560", "Style: K,Anton,40,&H00D7EAF3,&H00000000,&H00000000,0,1,3,1,8,0,0,150",
        "Style: T,Anton,170,&H00D7EAF3,&H00000000,&H00000000,0,1,6,4,5,60,60,0", "Style: P,Anton,64,&H0000D7FF,&H00000000,&H00000000,0,1,4,2,8,0,0,260", "Style: B,Anton,80,&H0000D7FF,&H50000000,&H50000000,0,3,18,0,8,0,0,250",
        "[Events]", "Format: Layer,Start,End,Style,Text"]

def teil(nr, a0, a1, vorspann=None):
    """Video aus Ton a0..a1 (Sekunden im Original). vorspann=(v0,v1): kurzer Rückblick vorneweg."""
    stuecke = ([vorspann] if vorspann else []) + [(a0, a1)]
    dauer_ton = sum(e - a for a, e in stuecke); GES = dauer_ton + (KARTE if nr == 1 else 0)
    L = list(KOPF); off = 0
    for a, e in stuecke:
        for x0, x1, _, x in U:
            if x1 <= a or x0 >= e: continue
            s0, s1 = max(x0, a) - a + off, min(x1, e) - a + off
            w = x.split(); n = max(1, -(-len(w) // 4)); k = -(-len(w) // n); d = (s1 - s0) / len(w)
            for i in range(0, len(w), k): L.append(f"Dialogue: 0,{z(s0 + i * d)},{z(min(s1, s0 + (i + k) * d))},U," + " ".join(w[i:i + k]).upper())
        off += e - a
    L.append(f"Dialogue: 0,{z(0)},{z(GES)},K,FILE NINE  ·  EP {F}  ·  PART {nr}/2  ·  FICTION")
    if vorspann: L.append(f"Dialogue: 0,{z(0)},{z(vorspann[1] - vorspann[0])},P,PREVIOUSLY...")
    if nr == 1:
        # 13.12. (User-OK): nur ~1/3 sah Teil 2 -> Hinweis schon in den letzten 25 s dauerhaft oben + laengere Endkarte
        L.append(f"Dialogue: 0,{z(max(0, dauer_ton - 25))},{z(dauer_ton)},B," + "{\\fad(300,0)}PART 2 IS LIVE → TAP MY PROFILE")
        L.append(f"Dialogue: 0,{z(dauer_ton)},{z(GES)},T," + "{\\fad(120,0)\\fs120}WHAT HAPPENS NEXT?\\N{\\fs90\\c&H0000D7FF&}PART 2 → ON MY PROFILE")
    open(f"{D}/teil{nr}.ass", "w", encoding="utf-8").write("\n".join(L))
    # Bilder: Bildwechsel aus dem Plan, auf die Stücke umgerechnet, lange Standbilder alle ~6 s neu ausgeschnitten
    seg = []; off = 0
    for a, e in stuecke:
        wechsel = [(t, n) for t, n in P["bild"]]
        for i, (t, n) in enumerate(wechsel):
            t2 = wechsel[i + 1][0] if i + 1 < len(wechsel) else ENDE + 99
            s0, s1 = max(t, a), min(t2, e)
            if s1 > s0: seg.append((n, s0 - a + off, s1 - a + off))
        off += e - a
    if nr == 1: seg.append((seg[-1][0], dauer_ton, GES))
    B = []
    for n, a, e in seg:
        m = max(1, round((e - a) / 6)); B += [(n, a + (e - a) * i / m, a + (e - a) * (i + 1) / m, len(B) + i) for i in range(m)]
    ein = []; fl = []
    for i, (n, a, e, v) in enumerate(B):
        fr = max(1, round(e * 30) - round(a * 30)); ein += ["-i", f"bilder/{n}.jpg"]
        zo = f"1+0.14*on/{fr}" if v % 2 == 0 else f"1.3-0.14*on/{fr}"
        fl.append(f"[{i}:v]scale=-2:3840,crop=2160:3840:(iw-2160)*{MITTE.get(n, .5)}:0,zoompan=z='{zo}':x='iw/2-iw/zoom/2':y='(ih-ih/zoom)*0.4':d={fr}:s=1080x1920:fps=30,setsar=1,format=yuv420p[v{i}]")
    N = len(B); fl.append("".join(f"[v{i}]" for i in range(N)) + f"concat=n={N}:v=1:a=0,subtitles={D}/teil{nr}.ass:fontsdir=../fonts[v]")
    k = len(stuecke); fl.append(f"[{N}:a]asplit={k}" + "".join(f"[s{j}]" for j in range(k)))
    for j, (a, e) in enumerate(stuecke): fl.append(f"[s{j}]atrim={a:.3f}:{e:.3f},asetpts=N/SR/TB[t{j}]")
    fl.append("".join(f"[t{j}]" for j in range(k)) + f"concat=n={k}:v=0:a=1,apad,loudnorm=I=-14:TP=-1.5[a]")
    Z = f"aus/teil_{F}_{nr}.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", *ein, "-i", f"{D}/ton.wav", "-filter_complex", ";".join(fl), "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-preset", "veryfast", "-crf", "21",
                    "-pix_fmt", "yuv420p", "-ar", "48000", "-c:a", "aac", "-b:a", "160k", "-t", f"{GES:.2f}", "-movflags", "+faststart", Z], check=True)
    print(f"Teil {nr}: {GES:.1f}s -> {Z}")

teil(1, 0, S)
# Teil 2: 6-s-Rückblick auf den letzten Satz von Teil 1, dann weiter
letzter = max((u for u in U if u[1] <= S), key=lambda u: u[1])
teil(2, S, ENDE, vorspann=(max(0, letzter[0] - .2), S))
haken = U[0][3]
tags = "#audiodrama #fiction #mystery #thriller #storytime"
open(f"aus/teil_{F}_1.txt", "w", encoding="utf-8").write(
    f"Part 1/2: {haken}\n\nFILE NINE, episode {F}: {J['name']}. A fictional audio drama in parts. Part 2 is on my profile.\n\nThis story is fiction. AI voices & images.\n\n{tags} #part1")
open(f"aus/teil_{F}_2.txt", "w", encoding="utf-8").write(
    f"Part 2/2: FILE NINE, episode {F}: {J['name']}. Watch part 1 first. Follow for the next episode.\n\nThis story is fiction. AI voices & images.\n\n{tags} #part2")
print("Schnitt bei %.1f von %.1f s" % (S, ENDE))
