"""Gemini-Sprachausgabe (Schluessel: GEMINI_API_KEY oder ~/.gemini_key).
sprechen(text, regie, aus.wav, stimme, modell) -> WAV 24 kHz mono.
Regie-Format (gemini-2.5-pro-preview-tts): 'Anweisung:' + Zeilenumbruch + '"Text"'.
Jede Aufnahme wird zwischengespeichert (User 09.12.: Geld sparen) -> gleicher Text kostet nur einmal."""
import base64, hashlib, json, os, shutil, urllib.request, wave

CACHE = os.environ.get("GEMINI_CACHE", os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "stimmen_cache"))
MODELL = "gemini-2.5-pro-preview-tts"


def _inhalt(text, regie):
    return f'{regie}:\n"{text}"' if regie else text


def _merk(text, regie, stimme, modell):
    h = hashlib.sha1(f"{modell or MODELL}|{stimme}|{_inhalt(text, regie)}".encode()).hexdigest()
    return os.path.join(CACHE, h + ".wav")


def sprechen(text, regie, aus, stimme="Charon", modell=None):
    merk = _merk(text, regie, stimme, modell)
    if os.path.exists(merk) and os.path.getsize(merk) > 2000:
        shutil.copy(merk, aus)
        return aus
    k = (os.environ.get("GEMINI_API_KEY") or open(os.path.expanduser("~/.gemini_key"), encoding="utf-8-sig").read()).strip()
    koerper = {"contents": [{"parts": [{"text": _inhalt(text, regie)}]}],
               "generationConfig": {"responseModalities": ["AUDIO"],
                                    "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": stimme}}}}}
    r = urllib.request.Request(f"https://generativelanguage.googleapis.com/v1beta/models/{modell or MODELL}:generateContent",
                               data=json.dumps(koerper).encode(),
                               headers={"x-goog-api-key": k, "Content-Type": "application/json"})
    d = json.load(urllib.request.urlopen(r, timeout=300))
    pcm = b"".join(base64.b64decode(t["inlineData"]["data"]) for t in d["candidates"][0]["content"]["parts"] if "inlineData" in t)
    with wave.open(aus, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(24000); w.writeframes(pcm)
    if len(pcm) > 2000:
        os.makedirs(CACHE, exist_ok=True)
        shutil.copy(aus, merk)
    return aus


def vergessen(text, regie, stimme="Charon", modell=None):
    """Abgeschnittene Aufnahme aus dem Zwischenspeicher werfen (wird dann neu erzeugt)."""
    merk = _merk(text, regie, stimme, modell)
    if os.path.exists(merk):
        os.remove(merk)
