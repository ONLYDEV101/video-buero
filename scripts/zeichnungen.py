"""Erzeugt 2-3 gezeichnete Szenen je Folge (Composio -> Gemini) und hängt sie als "zeichnung" an die Szenen.
Läuft LOKAL (Composio-CLI ist hier angemeldet), committet die Bilder ins Repo; render.py nutzt sie im GitHub-Build.
Aufruf: python scripts/zeichnungen.py episoden/warteschlange/X.json [...]   (ohne Pfad = ganze Warteschlange)"""
NEU = False
import json, os, subprocess, sys, glob, urllib.request, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from stile import STILE, REIHE, ZUSATZ  # noqa: E402
ZAEHLER = "episoden/stil_zaehler.txt"

STIL = ("Hand-drawn 2D animated film still, bold clean ink outlines, painted flat colors, cinematic lighting, "
        "dark historical mood, full-bleed image without borders or black bars. Uniforms, flags and clothing must match the exact "
        "country and decade of the story (never Nazi German uniforms unless the story is about Nazi Germany). No text, no letters, no watermark. Scene: ")
COMPOSIO = shutil.which("composio") or os.path.expanduser("~/.composio/composio.exe")


def balken_weg(ziel):
    """Schneidet schwarze Balken oben/unten/links/rechts ab (Gemini liefert manchmal Letterbox)."""
    from PIL import Image
    im = Image.open(ziel).convert("RGB"); g = im.convert("L"); w, h = im.size
    def leer_zeile(y): return max(g.crop((0, y, w, y + 1)).getdata()) < 18
    def leer_spalte(x): return max(g.crop((x, 0, x + 1, h)).getdata()) < 18
    o, u, l, r = 0, h - 1, 0, w - 1
    while o < h // 3 and leer_zeile(o): o += 1
    while u > h * 2 // 3 and leer_zeile(u): u -= 1
    while l < w // 3 and leer_spalte(l): l += 1
    while r > w * 2 // 3 and leer_spalte(r): r -= 1
    if (o, u, l, r) != (0, h - 1, 0, w - 1):
        im.crop((l, o, r + 1, u + 1)).save(ziel, quality=92)


def bild(prompt, ziel):
    for _ in range(2):
        r = subprocess.run([COMPOSIO, "execute", "GEMINI_GENERATE_IMAGE", "-d", json.dumps({"prompt": prompt[:990]})],
                           capture_output=True, text=True, encoding="utf-8", timeout=300)
        try:
            d = json.loads(r.stdout[r.stdout.index("{"):])
            url = d["data"]["image"]["s3url"]
            urllib.request.urlretrieve(url, ziel)
            balken_weg(ziel)
            return True
        except Exception as e:
            print("  Bild ging nicht:", str(e)[:150], r.stdout[:200])
    return False


def folge(pfad):
    ep = json.load(open(pfad, encoding="utf-8"))
    sz = ep["szenen"]
    if ep.get("zeichnungen") == "aus":
        print(pfad, "Zeichnungen abgeschaltet"); return False
    if NEU:   # alte Zeichnungen entfernen (Stilwechsel)
        for s_ in sz:
            if s_.get("archiv"):
                s_["archiv"] = [a for a in s_["archiv"] if not a.get("zeichnung")]
    if any(a.get("zeichnung") for s in sz for a in (s.get("archiv") or [])):
        print(pfad, "hat schon Zeichnungen"); return False
    eid = os.path.splitext(os.path.basename(pfad))[0]
    if not ep.get("stil"):   # Stil reihum, damit aufeinanderfolgende Videos verschieden aussehen und klingen
        try:
            n = int(open(ZAEHLER).read().strip())
        except (OSError, ValueError):
            n = 0
        ep["stil"] = REIHE[n % len(REIHE)]
        open(ZAEHLER, "w").write(str(n + 1))
    st = STILE[ep["stil"]]
    print("  Stil:", ep["stil"])
    # Szene 1 = Hook (echtes Foto), letzte = Frage. Je nach Stil 3-4 Zeichnungen, gleichmäßig verteilt.
    innen = list(range(1, len(sz) - 1))
    k = min(st["anzahl"], len(innen))
    wahl = sorted({innen[round(j * (len(innen) - 1) / max(1, k - 1))] for j in range(k)}) if innen else []
    neu = 0
    for i in wahl:
        s = sz[i]
        text = s["text"].replace("*", "")
        kontext = f'Story "{ep.get("titel", "")}". Previous: {sz[i-1]["text"].replace("*", "")} Now: {text}'
        prompt = s.get("zeichnung_prompt") or (st["prompt"] + ZUSATZ + kontext + " Show this moment as a dramatic illustrated scene.")
        ziel = f"episoden/zeichnungen/{eid}_{i}.jpg"
        if bild(prompt, ziel):
            s.setdefault("archiv", []).insert(0, {"zeichnung": ziel, "hinweis": "Illustration"})
            neu += 1; print("  Zeichnung:", ziel)
    json.dump(ep, open(pfad, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return neu > 0


if __name__ == "__main__":
    os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    NEU = "--neu" in sys.argv
    pfade = [a for a in sys.argv[1:] if a != "--neu"] or sorted(glob.glob("episoden/warteschlange/*.json"))
    for p in pfade:
        print(p); folge(p)
