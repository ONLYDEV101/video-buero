r"""Astra-Prüfung (19.12.2026, User-Wunsch): GPT-6.3 Astra bewertet den Einstieg jedes fertigen Videos.

python scripts/astra_pruefen.py out/*.mp4
- Ohne OPENAI_API_KEY: überspringt still (Exit 0).
- Holt 4 Standbilder aus den ersten 4 s + Szene-1-Text/Titel aus der Episoden-JSON, fragt Astra nach
  einer Hook-Bewertung (1-10) und einem besseren Einstieg. Ergebnis -> statistik/astra.jsonl + Log.
- Nur BERICHT, blockiert nichts. Sperren erst, wenn der User es freigibt (ASTRA_SPERRE=1 + Mindestnote).
"""
import base64, glob, json, os, subprocess, sys, tempfile, time, urllib.request

KEY = os.environ.get("OPENAI_API_KEY", "").strip()
MODELL = os.environ.get("ASTRA_MODELL", "gpt-6.3-astra")
SPERRE = os.environ.get("ASTRA_SPERRE") == "1"
MINDEST = int(os.environ.get("ASTRA_MINDEST", "6"))
STIL = open("STIL.md", encoding="utf-8").read().split("## NEU 13.12.")[0][:6000] if os.path.exists("STIL.md") else ""


def episode_zu(video):
    stamm = os.path.splitext(os.path.basename(video))[0]
    for muster in (f"episoden/**/{stamm}.json", f"episoden/**/{stamm.split('_en')[0]}*.json"):
        treffer = glob.glob(muster, recursive=True)
        if treffer:
            return json.load(open(treffer[0], encoding="utf-8"))
    return {}


def bilder(video):
    out = []
    with tempfile.TemporaryDirectory() as d:
        for i, t in enumerate((0.3, 1.0, 2.0, 4.0)):
            f = os.path.join(d, f"{i}.jpg")
            subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-ss", str(t), "-i", video, "-frames:v", "1",
                            "-vf", "scale=540:-2", f], check=False)
            if os.path.exists(f):
                out.append(base64.b64encode(open(f, "rb").read()).decode())
    return out


def frage(video, ep):
    sz = ep.get("szenen") or [{}]
    text = (f"You review the OPENING of a vertical short (Instagram Reels) for the channel 'The Archivist – true secret files'.\n"
            f"Channel data: reels either reach 60-165 views or under 20; it is decided by the first 2-3 seconds.\n"
            f"Style guide excerpt (German):\n{STIL}\n\n"
            f"On-screen title: {ep.get('titel', '')}\nHook word: {ep.get('hook_kurz', '')}\n"
            f"Scene 1 narration: {sz[0].get('text', '')}\nScene 2 narration: {sz[1].get('text', '') if len(sz) > 1 else ''}\n"
            "The images are frames at 0.3s, 1s, 2s and 4s.\n"
            'Answer ONLY with JSON: {"note": 1-10 (hook strength for a cold viewer), "bild_klar": true/false, '
            '"problem": "max 20 words", "besserer_satz1": "max 12 words, true facts only", "besserer_titel": "max 6 words"}')
    inhalt = [{"type": "text", "text": text}] + [
        {"type": "image_url", "image_url": {"url": "data:image/jpeg;base64," + b}} for b in bilder(video)]
    body = json.dumps({"model": MODELL, "messages": [{"role": "user", "content": inhalt}],
                       "response_format": {"type": "json_object"}}).encode()
    req = urllib.request.Request("https://api.openai.com/v1/chat/completions", data=body,
                                 headers={"Authorization": "Bearer " + KEY, "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=120) as r:
        antwort = json.load(r)
    return json.loads(antwort["choices"][0]["message"]["content"]), antwort.get("usage", {})


def main():
    if not KEY:
        print("Astra: kein OPENAI_API_KEY – übersprungen.")
        return 0
    schlecht = []
    for video in sys.argv[1:]:
        ep = episode_zu(video)
        try:
            urteil, usage = frage(video, ep)
        except Exception as e:                       # Guthaben leer, Limit, Netz: nie die Pipeline stoppen
            print(f"Astra: Fehler bei {video}: {str(e)[:200]} – weiter ohne Prüfung.")
            continue
        print(f"Astra {os.path.basename(video)}: Note {urteil.get('note')} | {urteil.get('problem')}")
        print(f"   besser: {urteil.get('besserer_titel')} / {urteil.get('besserer_satz1')}")
        os.makedirs("statistik", exist_ok=True)
        with open("statistik/astra.jsonl", "a", encoding="utf-8") as f:
            f.write(json.dumps({"zeit": time.strftime("%Y-%m-%dT%H:%M"), "video": os.path.basename(video),
                                "id": ep.get("id"), "modell": MODELL, **urteil, "tokens": usage.get("total_tokens")},
                               ensure_ascii=False) + "\n")
        if isinstance(urteil.get("note"), int) and urteil["note"] < MINDEST:
            schlecht.append(video)
    if SPERRE and schlecht:
        print("Astra-Sperre: Einstieg zu schwach ->", schlecht)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
