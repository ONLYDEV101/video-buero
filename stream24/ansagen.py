#!/usr/bin/env python3
"""The Archivist 24/7: gesprochene Ansagen des Moderators fuer jede Akte erzeugen (Edge Andrew, wie in den Videos)
und auf den Stream-Server laden. Laeuft auf dem PC; erzeugt nur fehlende Ansagen.
Ergebnis: /opt/archivist/ansagen/<videoname>.mp3 + .txt (Text fuer die Sprechblase)."""
import asyncio, hashlib, json, os, random, subprocess, sys

SSH = ["ssh", "-o", "ConnectTimeout=20", "-i", os.path.expanduser("~/.ssh/twitchplays_ed25519"), "root@46.224.210.119"]
SCP = ["scp", "-q", "-i", os.path.expanduser("~/.ssh/twitchplays_ed25519")]
HIER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ansagen")
STIMME, TEMPO = "en-US-AndrewMultilingualNeural", "+4%"

KURZ = [
    "Next file. {t} Let's take a look.",
    "Pulling a new file from the archive. {t}",
    "This one really happened. {t} Here's what the records say.",
    "Okay, next one. {t} Let's open it.",
    "Here's a file most people have never heard of. {t}",
    "Back to the archive. {t} Watch closely.",
]
LANG = [
    "Time for a longer file. {t} Get comfortable.",
    "Grab a coffee, this is a long one. {t}",
    "Now a full documentary from the archive. {t}",
]
EXTRA = [
    " New here? Hit follow, the archive never closes.",
    " Tell me in chat what you think.",
    " Could this happen again today? Let me know in chat.",
    "",
    "",
    "",
]


def text_fuer(eintrag):
    r = random.Random(hashlib.md5(eintrag["datei"].encode()).hexdigest())
    t = eintrag["titel"].strip()
    if t and t[-1] not in ".!?":
        t += "."
    vorlage = r.choice(LANG if eintrag["datei"].startswith("doku") else KURZ)
    return vorlage.format(t=t) + r.choice(EXTRA)


async def sprechen(text, ziel):
    import edge_tts
    for _ in range(5):
        try:
            await edge_tts.Communicate(text, STIMME, rate=TEMPO).save(ziel)
            if os.path.getsize(ziel) > 2000:
                return True
        except Exception as e:
            print("Edge:", e)
        await asyncio.sleep(2)
    return False


def main():
    os.makedirs(HIER, exist_ok=True)
    roh = subprocess.run(SSH + ["mkdir -p /opt/archivist/ansagen; curl -s 127.0.0.1:8890/playlist.json; echo; ls /opt/archivist/ansagen"],
                         capture_output=True, text=True, timeout=60).stdout.split("\n", 1)
    liste = json.loads(roh[0])
    schon = set(roh[1].split()) if len(roh) > 1 else set()
    neu = []
    for e in liste:
        name = os.path.basename(e["datei"])[:-4]
        if name + ".mp3" in schon:
            continue
        text = text_fuer(e)
        mp3 = os.path.join(HIER, name + ".mp3")
        if asyncio.run(sprechen(text, mp3)):
            # leiser Anfang/Ende, gleiche Lautheit wie die Videos
            norm = mp3[:-4] + "_n.mp3"
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", mp3, "-af", "adelay=300,apad=pad_dur=0.4,loudnorm=I=-14:TP=-1.5",
                            "-ar", "44100", "-b:a", "128k", norm], check=True)
            os.replace(norm, mp3)
            open(os.path.join(HIER, name + ".txt"), "w", encoding="utf-8").write(text)
            neu += [mp3, os.path.join(HIER, name + ".txt")]
            print("Ansage:", name, "-", text[:70])
    if neu:
        subprocess.run(SCP + neu + ["root@46.224.210.119:/opt/archivist/ansagen/"], check=True)
        subprocess.run(SSH + ["chown -R stream:stream /opt/archivist/ansagen"])
    print(len(neu) // 2, "neue Ansagen")


if __name__ == "__main__":
    sys.exit(main())
