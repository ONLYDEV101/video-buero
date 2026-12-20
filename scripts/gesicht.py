# -*- coding: utf-8 -*-
"""KI-Moderator "The Archivist" (erfundene Person, KI-Bild): Mund folgt dem Ton, Blinzeln, langsame Kamerafahrt.
gesicht.clip(wav, sek, ab, fps, breite, hoehe, ziel)  |  python scripts/gesicht.py vorbereiten <ordner mit gesicht_*.png>"""
import os, subprocess, sys, wave
import numpy as np
from PIL import Image, ImageFilter
ORT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "moderator", "echt")


def vorbereiten(quelle):
    import cv2
    g = cv2.imread(os.path.join(quelle, "gesicht_zu.png")); h, w = g.shape[:2]
    cv2.imwrite(os.path.join(ORT, "zu.png"), g)
    gg = cv2.cvtColor(g, cv2.COLOR_BGR2GRAY).astype("float32")
    # Gesichtsbereich (aus dem Bild abgelesen): Augen ~ y 0.27, Mund ~ y 0.36
    for name, (cx, cy, rx, ry) in {"halb": (.49, .375, .10, .058), "auf": (.49, .375, .10, .058), "blinzeln": (.475, .268, .125, .03)}.items():
        b = cv2.imread(os.path.join(quelle, f"gesicht_{name}.png"))
        m = np.eye(2, 3, dtype="float32"); mask = np.zeros((h, w), "uint8"); cv2.ellipse(mask, (int(.48 * w), int(.27 * h)), (int(.17 * w), int(.16 * h)), 0, 0, 360, 255, -1)
        try:
            _, m = cv2.findTransformECC(gg, cv2.cvtColor(b, cv2.COLOR_BGR2GRAY).astype("float32"), m, cv2.MOTION_EUCLIDEAN, (3, 80, 1e-5), mask, 5)
        except cv2.error as e:
            print(name, "Ausrichtung ging nicht", e)
        print(name, np.round(m, 4).tolist())
        b = cv2.warpAffine(b, m, (w, h), flags=cv2.INTER_LINEAR + cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE)
        a = np.zeros((h, w), "float32"); cv2.ellipse(a, (int(cx * w), int(cy * h)), (int(rx * w), int(ry * h)), 0, 0, 360, 1, -1)
        a = cv2.GaussianBlur(a, (0, 0), w * .012)[..., None]
        cv2.imwrite(os.path.join(ORT, name + ".png"), (g * (1 - a) + b * a).astype("uint8"))


def clip(wav, sek, ab, fps, b, h, ziel, zoom=(1.0, 1.09), mitte=(.5, .30), breite=.80):
    """Fenster b x h um das Gesicht; wav = Ton des Abschnitts, ab = Startsekunde darin."""
    with wave.open(wav) as w:
        r, k = w.getframerate(), w.getnchannels(); x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype("float32").reshape(-1, k).mean(1) / 32768
    n = int(round(sek * fps)); pegel = np.array([np.sqrt(np.mean(x[int((ab + i / fps) * r):int((ab + (i + 1.6) / fps) * r)] ** 2 + 1e-12)) if int((ab + i / fps) * r) < len(x) - 10 else 0 for i in range(n)])
    top = max(.02, np.percentile(pegel, 92)); p = pegel / top
    bild = {q: Image.open(os.path.join(ORT, q + ".png")).convert("RGB") for q in ("zu", "halb", "auf", "blinzeln")}
    W0, H0 = bild["zu"].size
    pr = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{b}x{h}", "-r", str(fps), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "12", "-pix_fmt", "yuv420p", ziel], stdin=subprocess.PIPE)
    stufe, seit, blinz = "zu", 0, {j for s in range(int(1.4 * fps), n, int(3.7 * fps)) for j in range(s, s + 4)}
    weich = None
    for i in range(n):
        soll = "auf" if p[i] > .72 else "halb" if p[i] > .22 else "zu"
        if soll != stufe and i - seit >= 2:
            stufe, seit = soll, i
        ziel_b = np.asarray(bild["blinzeln" if i in blinz and stufe == "zu" else stufe], "float32")
        weich = ziel_b if weich is None else weich * .42 + ziel_b * .58      # weicher Uebergang statt Klappmund
        z = zoom[0] + (zoom[1] - zoom[0]) * i / max(1, n - 1); bw = W0 * breite / z; bh = bw * h / b
        cx = W0 * mitte[0] + 3 * np.sin(i / fps * .9); cy = H0 * mitte[1] + 3 * np.sin(i / fps * 1.3)
        l, o = min(max(0, cx - bw / 2), W0 - bw), min(max(0, cy - bh / 2), H0 - bh)
        pr.stdin.write(Image.fromarray(weich.clip(0, 255).astype("uint8")).resize((b, h), Image.LANCZOS, box=(l, o, l + bw, o + bh)).tobytes())
    pr.stdin.close()
    if pr.wait():
        raise RuntimeError("Gesicht-Clip fehlgeschlagen")


if __name__ == "__main__" and sys.argv[1:2] == ["vorbereiten"]:
    os.makedirs(ORT, exist_ok=True); vorbereiten(sys.argv[2])
