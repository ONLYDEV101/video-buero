#!/usr/bin/env python3
"""The Archivist 24/7 - kleiner Webserver fuer die Buehne (Chrome auf :1).
- liefert /opt/archivist (Buehne, Bilder, Videos) auf 127.0.0.1:8890
- /playlist.json: alle Akten mit Gewicht (lernt aus Twitch-Zuschauern: was Zuschauer haelt, laeuft oefter)
- /jetzt?datei=...: Buehne meldet, was gerade laeuft
Zuschauerzahl kommt jede Minute von decapi.me (oeffentlich, ohne Schluessel)."""
import json, os, re, threading, time, urllib.parse, urllib.request
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler

BASIS = "/opt/archivist"
KANAL_DATEI = os.path.join(BASIS, "kanal.txt")      # Twitch-Benutzername (aendert sich evtl.)
STATS = os.path.join(BASIS, "stats.json")
ORDNER = {"videos": 1.0, "kompilation": 0.5, "doku": 0.35}   # Grundgewicht: Shorts oft, lange Dokus seltener
jetzt = {"datei": None, "seit": 0}
lock = threading.Lock()


def stats_laden():
    try:
        return json.load(open(STATS))
    except Exception:
        return {}


def titel_von(mp4):
    for kand in (mp4[:-4] + ".txt", mp4[:-4] + ".json"):
        if os.path.exists(kand):
            roh = open(kand, encoding="utf-8", errors="replace").read()
            if kand.endswith(".json"):
                try:
                    d = json.loads(roh); return d.get("titel") or d.get("title") or ""
                except Exception:
                    pass
            zeile = next((z for z in roh.splitlines() if z.strip() and not z.startswith("#")), "")
            zeile = re.sub(r"#\S+", "", zeile).strip()
            # erster Satz reicht
            m = re.match(r"(.{20,160}?[.!?])(\s|$)", zeile)
            return (m.group(1) if m else zeile[:160]).strip()
    name = os.path.basename(mp4)[:-4]
    name = re.sub(r"^\d{8}-\d+_", "", name).replace("_", " ")
    return name.title()


def playlist():
    st = stats_laden()
    liste = []
    for ordner, grund in ORDNER.items():
        pfad = os.path.join(BASIS, ordner)
        if not os.path.isdir(pfad):
            continue
        for f in sorted(os.listdir(pfad)):
            if not f.endswith(".mp4") or f.endswith("_story.mp4") or f.startswith(".") or f == "intro.mp4" or f.endswith("_de.mp4") or f.upper().startswith("TEST"):
                continue
            rel = f"{ordner}/{f}"
            s = st.get(rel, {})
            proben, summe = s.get("proben", 0), s.get("zuschauer", 0)
            schnitt = summe / proben if proben else None
            # Lernen: Akten mit mehr Zuschauern laufen oefter (bis 4x), neue/unbekannte bekommen eine Chance
            faktor = 1.3 if schnitt is None else max(0.4, min(4.0, 0.6 + schnitt))
            # neuere Folgen (Archivfotos, Archivar-Stil) etwas oefter als die ersten Stockclip-Folgen
            m = re.match(r"(\d{8})", f)
            alter = 1.0
            if m:
                alter = 1.3 if m.group(1) >= "20261201" else (0.6 if m.group(1) < "20261126" else 1.0)
            e = {"datei": rel, "titel": titel_von(os.path.join(pfad, f)), "gewicht": round(grund * faktor * alter, 3)}
            a = os.path.join(BASIS, "ansagen", f[:-4])
            if os.path.exists(a + ".mp3"):
                e["ansage"] = "ansagen/" + f[:-4] + ".mp3"
                try:
                    e["ansage_text"] = open(a + ".txt", encoding="utf-8").read().strip()
                except Exception:
                    pass
            liste.append(e)
    return liste


def zuschauer_messen():
    while True:
        time.sleep(60)
        try:
            kanal = open(KANAL_DATEI).read().strip()
            n = urllib.request.urlopen(f"https://decapi.me/twitch/viewercount/{kanal}", timeout=20).read().decode().strip()
            n = int(n) if n.isdigit() else 0
            with lock:
                if jetzt["datei"]:
                    st = stats_laden()
                    s = st.setdefault(jetzt["datei"], {"proben": 0, "zuschauer": 0, "laeufe": 0})
                    s["proben"] += 1; s["zuschauer"] += n
                    json.dump(st, open(STATS + ".neu", "w"), indent=1); os.replace(STATS + ".neu", STATS)
        except Exception as e:
            print("Zuschauer-Messung:", e, flush=True)


class H(SimpleHTTPRequestHandler):
    def __init__(self, *a, **k):
        super().__init__(*a, directory=BASIS, **k)

    def log_message(self, *a):
        pass

    def do_GET(self):
        u = urllib.parse.urlparse(self.path)
        if u.path == "/playlist.json":
            daten = json.dumps(playlist()).encode()
            self.send_response(200); self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(daten))); self.end_headers(); self.wfile.write(daten); return
        if u.path == "/jetzt.json":
            d = jetzt.get("datei") or ""
            titel = titel_von(os.path.join(BASIS, d)) if d else ""
            daten = json.dumps({"datei": d, "titel": titel}).encode()
            self.send_response(200); self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(daten))); self.end_headers(); self.wfile.write(daten); return
        if u.path == "/jetzt":
            datei = urllib.parse.parse_qs(u.query).get("datei", [""])[0]
            with lock:
                jetzt.update(datei=datei, seit=time.time())
                st = stats_laden(); s = st.setdefault(datei, {"proben": 0, "zuschauer": 0, "laeufe": 0}); s["laeufe"] += 1
                json.dump(st, open(STATS + ".neu", "w"), indent=1); os.replace(STATS + ".neu", STATS)
            print(time.strftime("%H:%M"), "laeuft:", datei, flush=True)
            self.send_response(204); self.end_headers(); return
        return super().do_GET()


if __name__ == "__main__":
    threading.Thread(target=zuschauer_messen, daemon=True).start()
    ThreadingHTTPServer(("127.0.0.1", 8890), H).serve_forever()
