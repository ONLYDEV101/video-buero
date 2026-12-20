"""Bilder fuer Buch/Website/Moderator ueber die OpenAI-API (Schluessel nur als GitHub-Secret).
python scripts/ki_bilder.py modelle            -> listet verfuegbare Bild-/Videomodelle
python scripts/ki_bilder.py auftraege/<x>.json -> [{"name","prompt","groesse","qualitaet","vorlage"?}] nach out/ki/"""
import base64, json, os, sys, urllib.error, urllib.request, uuid
KEY = os.environ["OPENAI_API_KEY"].strip()
API = "https://api.openai.com/v1/"

def ruf(pfad, daten=None, kopf=None):
    r = urllib.request.Request(API + pfad, data=daten, headers={"Authorization": "Bearer " + KEY, **(kopf or {})})
    try:
        return json.load(urllib.request.urlopen(r, timeout=400))
    except urllib.error.HTTPError as e:
        print("HTTP", e.code, e.read().decode("utf8", "replace")[:600]); return None

def modelle():
    return sorted(m["id"] for m in (ruf("models") or {}).get("data", []))

def main():
    alle = modelle()
    print("Modelle:", [m for m in alle if any(x in m for x in ("image", "sora", "video", "tts", "astra"))])
    if sys.argv[1] == "modelle":
        return
    bild = os.environ.get("BILD_MODELL") or next((m for m in ("gpt-image-2.6-sunburst", "gpt-image-2.5-sunburst", "gpt-image-2") if m in alle), None)
    print("nutze", bild); os.makedirs("out/ki", exist_ok=True); fehler = 0
    for a in json.load(open(sys.argv[1], encoding="utf-8")):
        if a.get("text"):                                   # Sprecherstimme mit Regieanweisung
            r = urllib.request.Request(API + "audio/speech", json.dumps({"model": "gpt-4o-mini-tts", "voice": a.get("stimme", "onyx"), "input": a["text"],
                "instructions": a.get("regie", ""), "response_format": "wav"}).encode(), {"Authorization": "Bearer " + KEY, "Content-Type": "application/json"})
            try:
                open(f"out/ki/{a['name']}.wav", "wb").write(urllib.request.urlopen(r, timeout=300).read()); print("ok", a["name"])
            except urllib.error.HTTPError as e:
                print("HTTP", e.code, e.read()[:400]); fehler += 1
            continue
        feld = {"model": bild, "prompt": a["prompt"], "size": a.get("groesse", "1024x1536"), "quality": a.get("qualitaet", "high")}
        if a.get("vorlage"):
            g = uuid.uuid4().hex; teile = b""
            for k, v in feld.items():
                teile += f'--{g}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode()
            v = a["vorlage"]; v = v if os.path.exists(v) else f"out/ki/{v}.png"
            teile += f'--{g}\r\nContent-Disposition: form-data; name="image"; filename="v.png"\r\nContent-Type: image/png\r\n\r\n'.encode() + open(v, "rb").read() + f"\r\n--{g}--\r\n".encode()
            d = ruf("images/edits", teile, {"Content-Type": "multipart/form-data; boundary=" + g})
        else:
            d = ruf("images/generations", json.dumps(feld).encode(), {"Content-Type": "application/json"})
        if d:
            open(f"out/ki/{a['name']}.png", "wb").write(base64.b64decode(d["data"][0]["b64_json"])); print("ok", a["name"], d.get("usage"))
        else:
            fehler += 1
    sys.exit(1 if fehler and not os.listdir("out/ki") else 0)
main()
