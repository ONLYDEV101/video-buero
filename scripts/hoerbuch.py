# -*- coding: utf-8 -*-
"""Hoerbuch aus einem Auftrag (Liste von {kapitel, name, text, stimme, regie}) mit OpenAI-TTS.
Ergebnis: out/hoerbuch/<kapitel>.mp3 (44,1 kHz, 128 kbit/s, Lautheit ~ -19 LUFS, Stille am Anfang/Ende)."""
import json, os, subprocess, sys, time, urllib.request
from collections import OrderedDict

KEY = os.environ["OPENAI_API_KEY"]
AUS = "out/hoerbuch"; TMP = "out/hb_tmp"
os.makedirs(AUS, exist_ok=True); os.makedirs(TMP, exist_ok=True)


def sprich(a, ziel):
    for versuch in range(5):
        try:
            r = urllib.request.Request("https://api.openai.com/v1/audio/speech", json.dumps({
                "model": "gpt-4o-mini-tts", "voice": a.get("stimme", "onyx"), "input": a["text"],
                "instructions": a.get("regie", ""), "response_format": "wav"}).encode(),
                {"Authorization": "Bearer " + KEY, "Content-Type": "application/json"})
            open(ziel, "wb").write(urllib.request.urlopen(r, timeout=600).read()); return
        except Exception as e:
            print("Fehler", a["name"], e, "- neuer Versuch"); time.sleep(10 * (versuch + 1))
    raise SystemExit("TTS fehlgeschlagen: " + a["name"])


def main():
    auftrag = json.load(open(sys.argv[1], encoding="utf-8"))
    kap = OrderedDict()
    for a in auftrag:
        w = f"{TMP}/{a['name']}.wav"
        if not os.path.exists(w):
            sprich(a, w); print("ok", a["name"], len(a["text"]), "Zeichen")
        kap.setdefault(a["kapitel"], []).append(w)
    still = f"{TMP}/pause.wav"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "anullsrc=r=24000:cl=mono", "-t", "0.9", still], check=True)
    for name, teile in kap.items():
        liste = f"{TMP}/{name}.txt"
        open(liste, "w").write("".join(f"file '{os.path.abspath(p)}'\nfile '{os.path.abspath(still)}'\n" for p in teile))
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", liste,
                        "-af", "adelay=1000,apad=pad_dur=2,loudnorm=I=-19:TP=-3:LRA=11", "-ar", "44100", "-ac", "1",
                        "-c:a", "libmp3lame", "-b:a", "128k", f"{AUS}/{name}.mp3"], check=True)
        print("Kapitel", name)
    print("fertig:", len(kap), "Kapitel")


if __name__ == "__main__":
    main()
