"""Nano Banana 3 (Gemini-API, eigener Schluessel in ~/.gemini_key): Foto -> Zeichentrick-Standbild.
python scripts/nb3.py EINGABE.jpg AUSGABE.jpg ["Zusatz zur Szene"]"""
import base64, json, os, sys, urllib.request

MODELL = "gemini-nano-banana-3"
STIL = ("Redraw this exact archive photo as a still frame from a high-end hand-drawn 2D animated feature film. "
        "Keep the same composition, subject, camera angle and proportions so it lines up with the photo, "
        "but render it with clean expressive ink line art, painterly backgrounds, soft cel shading and rich cinematic "
        "color grading. Historically faithful details. Vertical 9:16 framing. "
        "No text, no letters, no captions, no signature, no watermark, no borders.")


def schluessel():
    return (os.environ.get("GEMINI_API_KEY") or open(os.path.expanduser("~/.gemini_key"), encoding="utf-8-sig").read()).strip()


def umzeichnen(ein, aus, zusatz=""):
    bild = base64.b64encode(open(ein, "rb").read()).decode()
    koerper = {"contents": [{"parts": [{"inline_data": {"mime_type": "image/jpeg", "data": bild}},
                                       {"text": STIL + (" Scene: " + zusatz if zusatz else "")}]}],
               "generationConfig": {"responseModalities": ["IMAGE"], "imageConfig": {"aspectRatio": "9:16"}}}
    r = urllib.request.Request(f"https://generativelanguage.googleapis.com/v1beta/models/{MODELL}:generateContent",
                               data=json.dumps(koerper).encode(),
                               headers={"x-goog-api-key": schluessel(), "Content-Type": "application/json"})
    d = json.load(urllib.request.urlopen(r, timeout=300))
    for teil in d["candidates"][0]["content"]["parts"]:
        if "inlineData" in teil or "inline_data" in teil:
            x = teil.get("inlineData") or teil.get("inline_data")
            open(aus, "wb").write(base64.b64decode(x["data"]))
            return aus
    raise RuntimeError("kein Bild: " + json.dumps(d)[:400])


def erzeugen(prompt, aus, refs=(), seitenverhaeltnis="1:1"):
    """Bild aus Text, optional mit Referenzbildern (gleiche Figur/Stil)."""
    teile = [{"inline_data": {"mime_type": "image/png" if r.endswith(".png") else "image/jpeg",
                              "data": base64.b64encode(open(r, "rb").read()).decode()}} for r in refs]
    teile.append({"text": prompt})
    koerper = {"contents": [{"parts": teile}],
               "generationConfig": {"responseModalities": ["IMAGE"], "imageConfig": {"aspectRatio": seitenverhaeltnis}}}
    r = urllib.request.Request(f"https://generativelanguage.googleapis.com/v1beta/models/{MODELL}:generateContent",
                               data=json.dumps(koerper).encode(),
                               headers={"x-goog-api-key": schluessel(), "Content-Type": "application/json"})
    d = json.load(urllib.request.urlopen(r, timeout=300))
    for teil in d["candidates"][0]["content"]["parts"]:
        x = teil.get("inlineData") or teil.get("inline_data")
        if x:
            open(aus, "wb").write(base64.b64decode(x["data"]))
            return aus
    raise RuntimeError("kein Bild: " + json.dumps(d)[:400])


if __name__ == "__main__":
    print(umzeichnen(sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else ""))
