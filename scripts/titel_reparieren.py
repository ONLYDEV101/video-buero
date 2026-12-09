"""Repariert YouTube-Titel der Shorts, die 07.-08.12.2026 mit dem ersten Caption-Satz statt dem Folgentitel hochgingen.
Ohne --los nur anzeigen. Aufruf: python scripts/titel_reparieren.py [--los]"""
import glob, json, sys, urllib.request, importlib.util

spec = importlib.util.spec_from_file_location("py", "scripts/post_youtube.py")
py = importlib.util.module_from_spec(spec); spec.loader.exec_module(py)
LOS = "--los" in sys.argv

at = py.token()
kopf = {"Authorization": f"Bearer {at}"}
for p in sorted(glob.glob("episoden/gepostet/*.json")):
    ep = json.load(open(p, encoding="utf-8"))
    satz = (ep.get("caption") or "").split("\n")[0][:40]
    if not satz or not ep.get("titel"):
        continue
    treffer = py.finde_video(at, satz)
    if not treffer or not treffer[0]:
        continue
    vid, alt = treffer
    neu = ep["titel"][:90] + " #shorts"
    if alt == neu:
        continue
    print(f"{vid}: '{alt}'  ->  '{neu}'")
    if LOS:
        info = json.load(urllib.request.urlopen(urllib.request.Request(
            f"https://www.googleapis.com/youtube/v3/videos?part=snippet&id={vid}", headers=kopf), timeout=60))
        sn = info["items"][0]["snippet"]
        body = {"id": vid, "snippet": {"title": neu, "description": sn.get("description", ""), "tags": sn.get("tags", []),
                                        "categoryId": sn.get("categoryId", "27")}}
        req = urllib.request.Request("https://www.googleapis.com/youtube/v3/videos?part=snippet", data=json.dumps(body).encode(),
                                     headers={**kopf, "Content-Type": "application/json"}, method="PUT")
        urllib.request.urlopen(req, timeout=60).read()
        print("   geändert")
