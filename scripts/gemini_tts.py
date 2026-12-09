"""Gemini-Sprachausgabe (eigener Schluessel in ~/.gemini_key).
sprechen(text, regie, aus.wav, stimme) -> WAV 24 kHz mono.
Emotion ueber Tags im Text, z. B. "[whispers] ...", "[long pause]", "[gasps]"; regie optional (aeltere Modelle)."""
import base64, json, os, urllib.request, wave

MODELL = "gemini-3.8-flash-tts"


def sprechen(text, regie, aus, stimme="Charon", modell=None):
    k = (os.environ.get("GEMINI_API_KEY") or open(os.path.expanduser("~/.gemini_key"), encoding="utf-8-sig").read()).strip()
    inhalt = f'{regie}:\n"{text}"' if regie else text
    koerper = {"contents": [{"parts": [{"text": inhalt}]}],
               "generationConfig": {"responseModalities": ["AUDIO"],
                                    "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": stimme}}}}}
    r = urllib.request.Request(f"https://generativelanguage.googleapis.com/v1beta/models/{modell or MODELL}:generateContent",
                               data=json.dumps(koerper).encode(),
                               headers={"x-goog-api-key": k, "Content-Type": "application/json"})
    d = json.load(urllib.request.urlopen(r, timeout=300))
    pcm = b"".join(base64.b64decode(t["inlineData"]["data"]) for t in d["candidates"][0]["content"]["parts"] if "inlineData" in t)
    with wave.open(aus, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(24000); w.writeframes(pcm)
    return aus
