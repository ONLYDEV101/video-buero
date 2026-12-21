"""Astra (GPT-6.3) fuer Texte + Bilder, Auftrag verschluesselt (Roman-Inhalte nicht oeffentlich).
python scripts/astra_text.py auftrag.json -> out/astra/<name>.txt|.png
Auftrag: [{"name","system"?,"prompt"} | {"name","bild": "prompt","groesse"?,"qualitaet"?}]"""
import base64, json, os, sys, time, urllib.error, urllib.request
from concurrent.futures import ThreadPoolExecutor
KEY = os.environ["OPENAI_API_KEY"].strip(); API = "https://api.openai.com/v1/"
TEXT = os.environ.get("ASTRA_MODELL", "gpt-6.3-astra")

def ruf(pfad, feld):
    for v in range(4):
        r = urllib.request.Request(API + pfad, json.dumps(feld).encode(), {"Authorization": "Bearer " + KEY, "Content-Type": "application/json"})
        try:
            return json.load(urllib.request.urlopen(r, timeout=900))
        except urllib.error.HTTPError as e:
            print("HTTP", e.code, e.read().decode("utf8", "replace")[:500]); time.sleep(10 * (v + 1))
        except Exception as e:
            print("Fehler", e); time.sleep(10 * (v + 1))

def bildmodell():
    alle = [m["id"] for m in (json.load(urllib.request.urlopen(urllib.request.Request(API + "models", headers={"Authorization": "Bearer " + KEY}))) or {}).get("data", [])]
    return next((m for m in ("gpt-image-2.6-sunburst", "gpt-image-2.5-sunburst", "gpt-image-2") if m in alle), "gpt-image-2")

def job(a, bm):
    if a.get("bild"):
        d = ruf("images/generations", {"model": bm, "prompt": a["bild"], "size": a.get("groesse", "1024x1536"), "quality": a.get("qualitaet", "high")})
        if d: open(f"out/astra/{a['name']}.png", "wb").write(base64.b64decode(d["data"][0]["b64_json"])); print("ok bild", a["name"])
        return
    m = ([{"role": "system", "content": a["system"]}] if a.get("system") else []) + [{"role": "user", "content": a["prompt"]}]
    d = ruf("chat/completions", {"model": a.get("modell", TEXT), "messages": m})
    if d:
        open(f"out/astra/{a['name']}.txt", "w", encoding="utf-8").write(d["choices"][0]["message"]["content"]); print("ok text", a["name"], d.get("usage"))

os.makedirs("out/astra", exist_ok=True)
auf = json.load(open(sys.argv[1], encoding="utf-8")); bm = bildmodell(); print("Bildmodell", bm, "Textmodell", TEXT)
with ThreadPoolExecutor(6) as ex:
    list(ex.map(lambda a: job(a, bm), auf))
