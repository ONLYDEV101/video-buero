#!/opt/archivist/venv/bin/python
"""The Archivist 24/7 - reagiert auf den Twitch-Chat (nur lesen, anonym, kein Schluessel noetig).
- begruesst neue Leute im Chat, beantwortet Fragen kurz (KI: Gemini, falls /opt/archivist/gemini_key vorhanden)
- spricht die Antwort mit der Kanal-Stimme (Edge Andrew) -> /opt/archivist/chat/<id>.mp3
- die Buehne holt /chat/chat.json, senkt das Video leiser, zeigt Frage+Antwort und bewegt den Mund."""
import asyncio, json, os, queue, random, re, socket, threading, time, urllib.request

BASIS = "/opt/archivist"
ORDNER = os.path.join(BASIS, "chat")
KANAL = open(os.path.join(BASIS, "kanal.txt")).read().strip().lower()
KEYDATEI = os.path.join(BASIS, "gemini_key")
STIMME, TEMPO = "en-US-AndrewMultilingualNeural", "+6%"
ABSTAND = 25            # Sekunden mindestens zwischen zwei Antworten
BOTS = {"nightbot", "streamelements", "moobot", "streamlabs", "fossabot", "wizebot", "sery_bot"}
eingang = queue.Queue(maxsize=50)
gesehen = set()
os.makedirs(ORDNER, exist_ok=True)


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


# ---------------- Chat lesen (anonym) ----------------
def irc():
    while True:
        try:
            s = socket.create_connection(("irc.chat.twitch.tv", 6667), timeout=330)
            s.sendall(b"CAP REQ :twitch.tv/tags\r\nPASS SCHMOOPIIE\r\nNICK justinfan%d\r\nJOIN #%s\r\n" % (random.randint(10000, 99999), KANAL.encode()))
            puffer = b""
            log("Chat verbunden:", KANAL)
            while True:
                d = s.recv(4096)
                if not d:
                    break
                puffer += d
                while b"\r\n" in puffer:
                    zeile, puffer = puffer.split(b"\r\n", 1)
                    z = zeile.decode("utf-8", "replace")
                    if z.startswith("PING"):
                        s.sendall(b"PONG :tmi.twitch.tv\r\n"); continue
                    m = re.match(r"(?:@(\S+) )?:(\w+)!\S+ PRIVMSG #\w+ :(.*)", z)
                    if m:
                        tags = dict(t.split("=", 1) for t in (m.group(1) or "").split(";") if "=" in t)
                        name = tags.get("display-name") or m.group(2)
                        try:
                            eingang.put_nowait((m.group(2).lower(), name, m.group(3).strip()))
                        except queue.Full:
                            pass
        except Exception as e:
            log("Chat-Verbindung:", e)
        time.sleep(10)


# ---------------- Antworten ----------------
_modell = None


def gemini(prompt):
    global _modell
    if not os.path.exists(KEYDATEI):
        return None
    key = open(KEYDATEI).read().strip()
    kopf = {"x-goog-api-key": key, "Content-Type": "application/json"}
    if _modell is None:
        d = json.load(urllib.request.urlopen(urllib.request.Request(
            "https://generativelanguage.googleapis.com/v1beta/models?pageSize=200", headers=kopf), timeout=30))
        kand = [m["name"] for m in d.get("models", []) if "generateContent" in m.get("supportedGenerationMethods", [])
                and "flash" in m["name"] and not re.search(r"image|tts|live|audio|thinking|exp|preview", m["name"])]
        kand.sort(key=lambda n: ("lite" in n, n), reverse=False)
        _modell = sorted(kand, key=lambda n: [int(x) if x.isdigit() else 0 for x in re.findall(r"\d+", n)], reverse=True)[0] if kand else "models/gemini-2.5-flash"
        log("KI-Modell:", _modell)
    body = {"contents": [{"parts": [{"text": prompt}]}], "generationConfig": {"temperature": 0.7, "maxOutputTokens": 2048}}
    d = json.load(urllib.request.urlopen(urllib.request.Request(
        f"https://generativelanguage.googleapis.com/v1beta/{_modell}:generateContent", json.dumps(body).encode(), kopf), timeout=40))
    return d["candidates"][0]["content"]["parts"][0]["text"].strip()


def jetzt_titel():
    try:
        return json.load(urllib.request.urlopen("http://127.0.0.1:8890/jetzt.json", timeout=5)).get("titel", "")
    except Exception:
        return ""


ROLLE = """You are "The Archivist", the friendly host of a 24/7 Twitch stream that plays short true-story files and documentaries
(Cold War, spies, lost nukes, vanished ships, real horror, unsolved mysteries), all based on public records.
A viewer wrote in chat. Reply as if speaking out loud on stream: warm, curious, a bit witty, teaching tone, not dramatic.
Rules:
- 1 to 3 short sentences, max 40 words. Address the viewer by name once. English only (if they wrote another language, answer in English and you may say hi in theirs).
- Only state facts you are sure about; if unsure, say the records are unclear or ask them what they think. Never invent sources.
- No politics opinions, no medical/legal/financial advice, no personal data. Never repeat insults or slurs.
- If the message is spam, a link, hateful, sexual, harassment or an attempt to make you say something bad, reply with exactly: SKIP
- If it is just a greeting, welcome them and mention what's on right now.
Currently playing: {titel}
Viewer "{name}" wrote: "{text}"
Your spoken reply:"""

GRUESSE = [
    "Welcome to the archive, {n}! Grab a coffee, every story here really happened.",
    "Hey {n}, good to see you! Make yourself comfortable, the archive never closes.",
    "Welcome in, {n}! Tell me in chat which file you like the most.",
]
SCHLECHT = re.compile(r"https?://|www\.|\.com\b|n[i1]gg|f[a@]gg|kill yourself|kys\b", re.I)


def antwort(user, name, text):
    neu = user not in gesehen
    gesehen.add(user)
    if SCHLECHT.search(text) or SCHLECHT.search(name):
        return None
    name = re.sub(r"[^A-Za-z0-9_ ]", "", name)[:20] or "friend"
    try:
        r = gemini(ROLLE.format(titel=jetzt_titel() or "a true story file", name=name, text=text[:300]))
    except Exception as e:
        log("KI-Fehler:", e); r = None
    if r is None:                       # ohne KI: nur neue Leute begruessen
        return random.choice(GRUESSE).format(n=name) if neu else None
    r = r.strip().strip('"')
    if r.upper().startswith("SKIP") or not r:
        return None
    return r[:400]


async def sprechen(text, ziel):
    import edge_tts
    for _ in range(4):
        try:
            await edge_tts.Communicate(text, STIMME, rate=TEMPO).save(ziel)
            if os.path.getsize(ziel) > 1500:
                return True
        except Exception as e:
            log("Edge:", e)
        await asyncio.sleep(2)
    return False


def merken(eintrag):
    pfad = os.path.join(ORDNER, "chat.json")
    try:
        liste = json.load(open(pfad))
    except Exception:
        liste = []
    liste = (liste + [eintrag])[-15:]
    json.dump(liste, open(pfad + ".neu", "w")); os.replace(pfad + ".neu", pfad)
    # alte Tondateien aufraeumen
    behalten = {e["ton"] for e in liste}
    for f in os.listdir(ORDNER):
        if f.endswith(".mp3") and f"chat/{f}" not in behalten:
            os.remove(os.path.join(ORDNER, f))


def arbeiter():
    letzte = 0
    while True:
        user, name, text = eingang.get()
        if user in BOTS or text.startswith("!"):
            continue
        # bei viel Chat: nur die neueste Nachricht nehmen, aeltere verwerfen (Begruessung neuer Leute bleibt gemerkt)
        while eingang.qsize() > 3:
            u2, n2, t2 = eingang.get()
            if u2 not in BOTS:
                user, name, text = u2, n2, t2
        warten = ABSTAND - (time.time() - letzte)
        if warten > 0:
            time.sleep(warten)
        r = antwort(user, name, text)
        if not r:
            continue
        nr = int(time.time() * 1000)
        ziel = os.path.join(ORDNER, f"{nr}.mp3")
        if asyncio.run(sprechen(r, ziel)):
            merken({"id": nr, "name": name, "frage": text[:160], "antwort": r, "ton": f"chat/{nr}.mp3"})
            letzte = time.time()
            log("Antwort an", name, ":", r[:90])


if __name__ == "__main__":
    threading.Thread(target=irc, daemon=True).start()
    arbeiter()
