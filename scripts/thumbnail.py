# -*- coding: utf-8 -*-
"""YouTube-Thumbnail 1280x720 für lange Videos: echtes Foto, links abgedunkelt, 2 große Textzeilen.

    python scripts/thumbnail.py <bild oder video> <ziel.jpg> "ZEILE 1" "ZEILE 2" [--marke DOCUMENTARY]
"""
import os, subprocess, sys, tempfile

BASIS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ANTON = os.path.join(BASIS, "fonts", "Anton-Regular.ttf").replace("\\", "/").replace(":", "\\:")


def thumbnail(quelle, ziel, zeilen, marke="DOCUMENTARY", sek=None):
    zeilen = [z.upper() for z in zeilen if z][:2]
    with tempfile.TemporaryDirectory() as tmp:
        filt = ["scale=1280:720:force_original_aspect_ratio=increase,crop=1280:720",
                "eq=contrast=1.15:saturation=0.85:brightness=-0.05",
                # Verlauf: links dunkel (Text), rechts das Foto
                "geq=r='r(X,Y)*(0.25+0.75*min(1,X/W*1.6))':g='g(X,Y)*(0.25+0.75*min(1,X/W*1.6))':b='b(X,Y)*(0.25+0.75*min(1,X/W*1.6))'",
                "vignette=PI/5"]
        groesse = 128 if max(len(z) for z in zeilen) <= 12 else 104 if max(len(z) for z in zeilen) <= 16 else 84
        for i, z in enumerate(zeilen):
            p = os.path.join(tmp, f"z{i}.txt")
            open(p, "w", encoding="utf-8").write(z)
            pfad = p.replace("\\", "/").replace(":", "\\:")
            farbe = "white" if i == 0 else "0xFFE500"
            y = 330 - (len(zeilen) - 1) * (groesse // 2 + 10) + i * (groesse + 20)
            filt.append(f"drawtext=expansion=none:fontfile='{ANTON}':textfile='{pfad}':fontsize={groesse}:fontcolor={farbe}:"
                        f"borderw=6:bordercolor=black:x=60:y={y}")
        if marke:
            p = os.path.join(tmp, "m.txt")
            open(p, "w", encoding="utf-8").write(marke)
            pfad = p.replace("\\", "/").replace(":", "\\:")
            filt.append(f"drawtext=expansion=none:fontfile='{ANTON}':textfile='{pfad}':fontsize=40:fontcolor=white:"
                        f"box=1:boxcolor=0xD01010:boxborderw=12:x=72:y=70")
        ein = (["-ss", str(sek)] if sek is not None else []) + ["-i", quelle]
        subprocess.run(["ffmpeg", "-v", "error", "-y", *ein, "-frames:v", "1", "-vf", ",".join(filt), "-q:v", "3", ziel], check=True)
    return ziel


if __name__ == "__main__":
    a = sys.argv[1:]
    marke = "DOCUMENTARY"
    if "--marke" in a:
        i = a.index("--marke"); marke = a[i + 1]; del a[i:i + 2]
    print(thumbnail(a[0], a[1], a[2:], marke))
