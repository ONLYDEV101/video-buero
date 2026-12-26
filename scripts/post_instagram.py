# -*- coding: utf-8 -*-
"""Lädt ein fertiges Video als Reel auf Instagram hoch (offizielle Instagram-Graph-API).

    python scripts/post_instagram.py out/<id>.mp4

Braucht die Umgebungsvariablen IG_TOKEN (langlebiger Zugriffstoken) und IG_USER_ID
(ID des Instagram-Creator/Business-Kontos). Caption kommt aus out/<id>.txt.
API-Version über IG_API_VERSION änderbar (Standard v24.0).
"""
import json, os, sys, time, urllib.parse, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from endkarte import mit_endkarte, nur_folgen   # 23.12.: Buch-Endkarte

VERSION = os.environ.get("IG_API_VERSION", "v24.0")
TOKEN = os.environ.get("IG_TOKEN", "")
# Token aus "Instagram-Login" (beginnt mit IG...) -> graph.instagram.com, sonst Facebook-Login -> graph.facebook.com
GRAPH = f"https://graph.{'instagram' if TOKEN.startswith('IG') else 'facebook'}.com/{VERSION}"


def anfrage(url, daten=None, kopf=None, methode=None):
    req = urllib.request.Request(url, data=daten, headers=kopf or {}, method=methode)
    try:
        return json.load(urllib.request.urlopen(req, timeout=300))
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"Instagram-Fehler {e.code}: {e.read().decode(errors='replace')[:800]}")


def konto_finden(token):
    """Instagram-Konto-ID selbst ermitteln (Instagram-Login-Token oder Systemnutzer-/Facebook-Token)."""
    q = lambda pfad, felder: anfrage(f"{GRAPH}/{pfad}?" + urllib.parse.urlencode({"fields": felder, "access_token": token}))
    if token.startswith("IG"):
        me = q("me", "user_id,username")
        print(f"Konto: @{me.get('username')}")
        return str(me.get("user_id") or me["id"])
    try:   # Facebook-Seiten mit verknüpftem Instagram-Konto
        for seite in q("me/accounts", "instagram_business_account{id,username}").get("data", []):
            ig = seite.get("instagram_business_account")
            if ig:
                print(f"Konto: @{ig.get('username')}")
                return ig["id"]
    except RuntimeError as e:
        print("me/accounts:", str(e)[:200])
    portfolios = [{"id": os.environ["IG_BUSINESS_ID"], "name": "IG_BUSINESS_ID"}] if os.environ.get("IG_BUSINESS_ID") else []
    try:
        portfolios += q("me/businesses", "id,name").get("data", [])
    except RuntimeError as e:
        print("me/businesses:", str(e)[:200])
    for b in portfolios:   # Business-Portfolio (Systemnutzer)
        for feld in ("instagram_accounts", "owned_instagram_accounts"):
            try:
                daten = q(f"{b['id']}/{feld}", "id,username").get("data", [])
            except RuntimeError:
                continue
            if daten:
                print(f"Konto: @{daten[0].get('username')} (Portfolio {b.get('name')})")
                return daten[0]["id"]
    raise RuntimeError("Kein Instagram-Konto zum Token gefunden – Secret IG_USER_ID setzen")


def kleiner(video):
    """12.12.: Meta lehnt manche laengeren/groesseren Videos dauerhaft ab (ProcessingFailedError,
    z. B. 69-76 s bei ~28 MB). Dann neu kodieren: kleinere Bitrate, 48 kHz Ton, sauberer Farbraum."""
    import subprocess
    ziel = os.path.splitext(video)[0] + "_ig.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", video, "-c:v", "libx264", "-profile:v", "high",
                    "-level", "4.1", "-preset", "medium", "-crf", "24", "-maxrate", "2500k", "-bufsize", "5000k",
                    "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
                    "-r", "30", "-c:a", "aac", "-b:a", "128k", "-ar", "48000", "-movflags", "+faststart", ziel], check=True)
    print(f"Neu kodiert fuer Instagram: {os.path.getsize(video)//1000000} MB -> {os.path.getsize(ziel)//1000000} MB")
    return ziel


def dauer(video):
    import subprocess
    try:
        return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", video],
                                    capture_output=True, text=True, check=True).stdout.strip())
    except Exception:
        return 0.0


def ig_kurz(video, grenze=59.0, max_tempo=1.2, ende=9.0):
    """15.12. (User-OK): Instagram lehnt Reels ab ~65 s ab (ProcessingFailedError, Giant Lance, Philadelphia).
    Lange Folgen bekommen fuer IG eine Fassung <= 59 s; TikTok/YouTube behalten die volle Laenge.
    1) leicht beschleunigen (max. 1,2x, Stimme bleibt natuerlich), 2) reicht das nicht: Anfang + die letzten
    `ende` Sekunden (Schlussfrage) mit kurzer Ueberblendung zusammensetzen."""
    import subprocess
    d = dauer(video)
    if d <= grenze:
        return video
    ziel = os.path.splitext(video)[0] + "_ig60.mp4"
    tempo = min(d / grenze, max_tempo)
    nd = d / tempo
    enc = ["-c:v", "libx264", "-preset", "medium", "-crf", "22", "-pix_fmt", "yuv420p", "-r", "30",
           "-c:a", "aac", "-b:a", "128k", "-ar", "48000", "-movflags", "+faststart"]
    if nd <= grenze:
        f = f"[0:v]setpts=PTS/{tempo:.4f}[v];[0:a]atempo={tempo:.4f}[a]"
    else:
        x = 0.5                                     # Ueberblendung
        kopf = grenze - ende + x                    # Laenge Anfangsteil (nach Tempo)
        start_ende = nd - ende
        f = (f"[0:v]setpts=PTS/{tempo:.4f},split[v1][v2];[0:a]atempo={tempo:.4f},asplit[a1][a2];"
             f"[v1]trim=0:{kopf:.2f},setpts=PTS-STARTPTS[va];[v2]trim={start_ende:.2f},setpts=PTS-STARTPTS[vb];"
             f"[a1]atrim=0:{kopf:.2f},asetpts=PTS-STARTPTS[aa];[a2]atrim={start_ende:.2f},asetpts=PTS-STARTPTS[ab];"
             f"[va][vb]xfade=transition=fade:duration={x}:offset={kopf - x:.2f}[v];[aa][ab]acrossfade=d={x}[a]")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", video, "-filter_complex", f, "-map", "[v]", "-map", "[a]",
                    *enc, ziel], check=True)
    print(f"Instagram-Fassung: {d:.1f} s -> {dauer(ziel):.1f} s (Tempo {tempo:.2f}x)")
    return ziel


def hochladen(token, nutzer, video, felder, versuche=6):   # 26.12.: Versuch 3 klappte erst, vorher 3x = Abbruch
    """Mit Wiederholung: Meta meldet gelegentlich ProcessingFailedError beim Upload.
    Ab dem 2. Fehlschlag wird eine kleiner kodierte Fassung hochgeladen."""
    for i in range(versuche):
        try:
            return _hochladen(token, nutzer, video, felder)
        except RuntimeError as e:
            if i == versuche - 1:
                raise
            print(f"Upload-Versuch {i+1} fehlgeschlagen ({str(e)[:160]}), neuer Versuch in 60 s")
            if i == 0 and "ProcessingFailed" in str(e) and not video.endswith("_ig.mp4"):
                try:
                    video = kleiner(video)
                except Exception as k:
                    print(f"Neu kodieren ging nicht: {k}")
            time.sleep(60)


def _hochladen(token, nutzer, video, felder):
    """Video als Container hochladen (resumable), warten, veröffentlichen. Gibt Medien-ID zurück."""
    c = anfrage(f"{GRAPH}/{nutzer}/media", urllib.parse.urlencode({**felder, "upload_type": "resumable",
                "access_token": token}).encode())
    cid = c["id"]
    groesse = os.path.getsize(video)
    with open(video, "rb") as f:
        r = anfrage(f"https://rupload.facebook.com/ig-api-upload/{VERSION}/{cid}", f.read(),
                    {"Authorization": f"OAuth {token}", "offset": "0", "file_size": str(groesse),
                     "Content-Type": "application/octet-stream", "Content-Length": str(groesse)}, "POST")
    if not r.get("success", True):
        raise RuntimeError(f"Upload fehlgeschlagen: {r}")
    for _ in range(60):
        s = anfrage(f"{GRAPH}/{cid}?" + urllib.parse.urlencode({"fields": "status_code,status", "access_token": token}))
        if s.get("status_code") == "FINISHED":
            break
        if s.get("status_code") == "ERROR":
            raise RuntimeError(f"Instagram konnte das Video nicht verarbeiten: {s}")
        time.sleep(10)
    else:
        raise RuntimeError("Zeitüberschreitung bei der Verarbeitung")
    p = anfrage(f"{GRAPH}/{nutzer}/media_publish", urllib.parse.urlencode({"creation_id": cid, "access_token": token}).encode())
    return p.get("id")


def posten(video):
    token, nutzer = TOKEN, os.environ.get("IG_USER_ID", "")
    if not nutzer:
        nutzer = konto_finden(token)
    basis = os.path.splitext(video)[0]
    caption = open(basis + ".txt", encoding="utf-8").read() if os.path.exists(basis + ".txt") else ""
    if "payhip" not in caption.lower():   # 23.12.: Buch-Hinweis (Link steht im Profil)
        caption = caption.rstrip() + "\n\n📕 There's more in our book – link in bio."
    try:
        if os.environ.get("IG_KURZ", "ja") != "nein":     # 20.12.: Akten-Videos (bis 90 s) unverkuerzt posten
            video = ig_kurz(video)
    except Exception as e:
        print(f"Instagram-Kurzfassung ging nicht ({e}) – lade Original")
    video = mit_endkarte(video)
    mid = hochladen(token, nutzer, video, {"media_type": "REELS", "caption": caption[:2200], "share_to_feed": "true"})
    print(f"Veröffentlicht: {video} -> Medien-ID {mid}")
    # Storys: erst Quiz-Karte ("TRUE or FAKE?"), dann das Reel selbst. Fehler hier stoppen nichts.
    modus = os.environ.get("STORIES", "true")
    if modus == "auto":   # nur jedes zweite Reel (Posts um 01/05/09/13/17/21 UTC -> Storys um 01, 09, 17)
        import datetime
        if datetime.datetime.utcnow().hour % 8 >= 4:
            print("Story diesmal ausgelassen (nur jedes zweite Reel)")
            return
    elif modus != "true":
        return
    for datei in (basis + "_story.mp4", video):
        if not os.path.exists(datei):
            continue
        try:
            sid = hochladen(token, nutzer, datei, {"media_type": "STORIES"})
            print(f"Story: {datei} -> {sid}")
        except Exception as e:
            print(f"Story übersprungen ({datei}): {str(e)[:300]}")


if __name__ == "__main__":
    for v in nur_folgen(sys.argv[1:]):
        posten(v)
