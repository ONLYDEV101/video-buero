# -*- coding: utf-8 -*-
"""Lädt ein fertiges Video als YouTube Short hoch (YouTube Data API v3, nur Standardbibliothek).

    python scripts/post_youtube.py out/<id>.mp4

Braucht YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN (einmalig mit tools/youtube_login.py erzeugt).
YT_PRIVACY: public | unlisted | private (Standard public; ungeprüfte API-Projekte erzwingt Google privat).
"""
import json, os, re, sys, urllib.parse, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from endkarte import mit_endkarte   # 23.12.: Buch-Endkarte


def token():
    daten = urllib.parse.urlencode({"client_id": os.environ["YT_CLIENT_ID"], "client_secret": os.environ["YT_CLIENT_SECRET"],
                                    "refresh_token": os.environ["YT_REFRESH_TOKEN"], "grant_type": "refresh_token"}).encode()
    return json.load(urllib.request.urlopen("https://oauth2.googleapis.com/token", daten, timeout=60))["access_token"]


def metadaten(video):
    basis = os.path.splitext(video)[0]
    caption = open(basis + ".txt", encoding="utf-8").read() if os.path.exists(basis + ".txt") else ""
    ep = {}
    eid = os.path.basename(basis)
    for ordner in ("episoden/warteschlange", "episoden/gepostet", "episoden", "dokus/warteschlange", "dokus/gepostet", "akten/warteschlange", "akten/gepostet"):
        p = os.path.join(ordner, eid + ".json")
        if os.path.exists(p):
            ep = json.load(open(p, encoding="utf-8"))
            break
    if not ep:
        # 09.12.: Dateiname kann von der Folgen-ID abweichen (Warteschlange umsortiert) -> über das Feld "id" suchen.
        # Ohne diesen Fallback bekam YouTube den ersten Caption-Satz als Titel (07.-08.12.: 0 Aufrufe).
        import glob
        for ordner in ("episoden/warteschlange", "episoden/gepostet", "episoden", "dokus/warteschlange", "dokus/gepostet", "akten/warteschlange", "akten/gepostet"):
            for p in glob.glob(os.path.join(ordner, "*.json")):
                try:
                    d = json.load(open(p, encoding="utf-8"))
                except Exception:
                    continue
                if d.get("id") == eid:
                    ep = d
                    break
            if ep:
                break
    if not ep.get("titel"):
        print("WARNUNG: Folge nicht gefunden – Titel aus Caption:", eid)
    titel = ep.get("yt_titel") or ep.get("titel") or caption.split("\n")[0]   # 09.12.: provokante Frage für YouTube
    lang = os.path.basename(basis).startswith(("kompilation", "doku"))   # langes Video: kein #shorts
    titel = re.sub(r"[<>]", "", titel)[:90] + ("" if lang else " #shorts")
    tags = [t.lstrip("#") for t in re.findall(r"#\w+", caption)][:10]
    beschreibung = re.sub(r"[<>]", "", caption)
    # Partnerlink (02.12.): nur wenn der User einen Amazon-Partner-Tag als Secret AMAZON_TAG hinterlegt hat
    tag, suche = os.environ.get("AMAZON_TAG", "").strip(), (ep.get("buch_suche") or "").strip()
    if tag and suche:
        domain = "amazon.de" if tag.endswith("-21") else "amazon.com"     # -21 = EU/.de-Programm, -20 = USA
        link = f"https://www.{domain}/s?" + urllib.parse.urlencode({"k": suche, "tag": tag})
        beschreibung = ("📚 Read the full story: " + link
                        + "\n(As an Amazon Associate I earn from qualifying purchases.)\n\n" + beschreibung)
    # 23.12.: Buch-Hinweis in jede Beschreibung (YouTube-Links sind klickbar)
    if "payhip.com" not in beschreibung:
        beschreibung = ("📕 More files like this in our book – The Redacted Files, Vol. 1:\n"
                        "https://payhip.com/redactedfiles\nAll stores: https://books2read.com/u/P16vdl\n\n" + beschreibung)
    beschreibung = beschreibung[:4800]
    return {"snippet": {"title": titel, "description": beschreibung, "tags": tags, "categoryId": "27"},
            "status": {"privacyStatus": os.environ.get("YT_PRIVACY", "public"), "selfDeclaredMadeForKids": False,
                       "containsSyntheticMedia": True}}   # 09.12. User: KI-Stimme/-Bilder ehrlich kennzeichnen


def hochladen(video):
    at = token()
    meta = json.dumps(metadaten(video)).encode()
    video = mit_endkarte(video)
    groesse = os.path.getsize(video)
    req = urllib.request.Request("https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status",
                                 meta, {"Authorization": f"Bearer {at}", "Content-Type": "application/json; charset=UTF-8",
                                        "X-Upload-Content-Type": "video/mp4", "X-Upload-Content-Length": str(groesse)}, method="POST")
    ziel = urllib.request.urlopen(req, timeout=60).headers["Location"]
    with open(video, "rb") as f:
        req = urllib.request.Request(ziel, f.read(), {"Content-Type": "video/mp4", "Content-Length": str(groesse)}, method="PUT")
    try:
        r = json.load(urllib.request.urlopen(req, timeout=600))
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"YouTube-Fehler {e.code}: {e.read().decode(errors='replace')[:600]}")
    print(f"YouTube: https://youtube.com/watch?v={r['id']} ({r['status']['privacyStatus']})")
    bild = os.path.splitext(video)[0] + ".jpg"
    if os.path.exists(bild):
        vorschaubild(at, r["id"], bild)
    return r["id"]


def vorschaubild(at, vid, bild):
    """Eigenes Thumbnail setzen (nur lange Videos; braucht verifizierten Kanal). Fehler brechen nichts ab."""
    try:
        req = urllib.request.Request(f"https://www.googleapis.com/upload/youtube/v3/thumbnails/set?videoId={vid}",
                                     open(bild, "rb").read(), {"Authorization": f"Bearer {at}", "Content-Type": "image/jpeg"}, method="POST")
        urllib.request.urlopen(req, timeout=120).read()
        print(f"Thumbnail gesetzt: {vid} <- {bild}")
        return True
    except urllib.error.HTTPError as e:
        print(f"Thumbnail ging nicht ({e.code}): {e.read().decode(errors='replace')[:400]}")
    return False


def finde_video(at, titel_teil):
    """Sucht in den eigenen Uploads ein Video, dessen Titel titel_teil enthält."""
    kopf = {"Authorization": f"Bearer {at}"}
    k = json.load(urllib.request.urlopen(urllib.request.Request(
        "https://www.googleapis.com/youtube/v3/channels?part=contentDetails&mine=true", headers=kopf), timeout=60))
    liste = k["items"][0]["contentDetails"]["relatedPlaylists"]["uploads"]
    seite = ""
    while True:
        d = json.load(urllib.request.urlopen(urllib.request.Request(
            f"https://www.googleapis.com/youtube/v3/playlistItems?part=snippet&maxResults=50&playlistId={liste}&pageToken={seite}", headers=kopf), timeout=60))
        for it in d.get("items", []):
            if titel_teil.lower() in it["snippet"]["title"].lower():
                return it["snippet"]["resourceId"]["videoId"], it["snippet"]["title"]
        seite = d.get("nextPageToken")
        if not seite:
            return None, None


if __name__ == "__main__":
    if not os.environ.get("YT_REFRESH_TOKEN"):
        sys.exit("Kein YT_REFRESH_TOKEN – YouTube übersprungen.")
    if sys.argv[1] == "--thumbnail":                # nachträglich: --thumbnail "Titelteil" bild.jpg
        at = token()
        vid, t = finde_video(at, sys.argv[2])
        print("Gefunden:", vid, t)
        if not vid or not vorschaubild(at, vid, sys.argv[3]):
            sys.exit(1)
        sys.exit(0)
    for v in sys.argv[1:]:
        # 16.12.: post_instagram legt _ig.mp4/_ig60.mp4 (Instagram-Fassungen) in out/ ab -> nicht mitposten
        # (15.12. ging Radium Girls deshalb 3x auf TikTok)
        if not v.endswith(("_story.mp4", "_ig.mp4", "_ig60.mp4")):
            hochladen(v)
