"""Nano Banana 3 (Gemini-API, Schluessel GEMINI_API_KEY oder ~/.gemini_key): Foto -> Zeichentrick-Standbild.
Jedes Bild wird zwischengespeichert (gleiche Anfrage = kein zweites Mal bezahlen).
python scripts/nb3.py EINGABE.jpg AUSGABE.jpg ["Zusatz zur Szene"]"""
import base64, hashlib, json, os, shutil, sys, urllib.request

MODELL = "gemini-nano-banana-3"
CACHE = os.environ.get("GEMINI_CACHE", os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "stimmen_cache"))
STIL = ("Redraw this exact archive photo as a still frame from a high-end hand-drawn 2D animated feature film. "
        "Keep the same composition, subject, camera angle and proportions so it lines up with the photo, "
        "but render it with clean expressive ink line art, painterly backgrounds, soft cel shading and rich cinematic "
        "color grading. Historically faithful details. Vertical 9:16 framing. "
        "No text, no letters, no captions, no signature, no watermark, no borders.")


def schluessel():
    return (os.environ.get("GEMINI_API_KEY") or open(os.path.expanduser("~/.gemini_key"), encoding="utf-8-sig").read()).strip()


def _bild_teil(pfad):
    mime = "image/png" if pfad.lower().endswith(".png") else "image/jpeg"
    return {"inline_data": {"mime_type": mime, "data": base64.b64encode(open(pfad, "rb").read()).decode()}}


def _anfrage(teile, verhaeltnis, aus):
    koerper = {"contents": [{"parts": teile}],
               "generationConfig": {"responseModalities": ["IMAGE"], "imageConfig": {"aspectRatio": verhaeltnis}}}
    roh = json.dumps(koerper).encode()
    merk = os.path.join(CACHE, "bild_" + hashlib.sha1(MODELL.encode() + roh).hexdigest() + ".png")
    if os.path.exists(merk):
        shutil.copy(merk, aus)
        return aus
    r = urllib.request.Request(f"https://generativelanguage.googleapis.com/v1beta/models/{MODELL}:generateContent",
                               data=roh, headers={"x-goog-api-key": schluessel(), "Content-Type": "application/json"})
    d = json.load(urllib.request.urlopen(r, timeout=300))
    for teil in d["candidates"][0]["content"]["parts"]:
        x = teil.get("inlineData") or teil.get("inline_data")
        if x:
            open(aus, "wb").write(base64.b64decode(x["data"]))
            os.makedirs(CACHE, exist_ok=True)
            shutil.copy(aus, merk)
            return aus
    raise RuntimeError("kein Bild: " + json.dumps(d)[:400])


def umzeichnen(ein, aus, zusatz=""):
    return _anfrage([_bild_teil(ein), {"text": STIL + (" Scene: " + zusatz if zusatz else "")}], "9:16", aus)


def erzeugen(prompt, aus, refs=(), seitenverhaeltnis="1:1"):
    """Bild aus Text, optional mit Referenzbildern (gleiche Figur/Stil)."""
    return _anfrage([_bild_teil(r) for r in refs] + [{"text": prompt}], seitenverhaeltnis, aus)


if __name__ == "__main__":
    print(umzeichnen(sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else ""))
