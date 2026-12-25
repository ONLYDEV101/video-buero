"""Haengt die Buch-Endkarte (assets/endkarte.png, 2,5 s, sanfte Blende) an ein Hochformat-Video.
23.12.2026 (User-Wunsch: Videos enden mit 'mehr in unserem Buch').
mit_endkarte(pfad) -> Pfad des neuen Videos (zwischengespeichert als <name>_end.mp4); bei Fehler das Original."""
import json, os, subprocess, sys

HIER = os.path.dirname(os.path.abspath(__file__))
KARTE = os.path.join(HIER, "..", "assets", "endkarte.png")
DAUER = 2.5
# Nebenfassungen, die Render/Poster selbst in out/ ablegen. out/*.mp4 erwischt sie mit -> nie als eigene Folge posten.
# 15.12. (_ig*) und 23./24.12. (_end) gingen Folgen deshalb mehrfach raus.
NEBENFASSUNGEN = ("_story.mp4", "_ig.mp4", "_ig60.mp4", "_end.mp4")


def nur_folgen(pfade):
    """Aus einer Dateiliste nur die eigentlichen Folgen (ohne Story-, Instagram- und Endkarten-Fassungen)."""
    return [p for p in pfade if p.endswith(".mp4") and not p.endswith(NEBENFASSUNGEN)]


def _info(v):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height,r_frame_rate:format=duration",
                        "-of", "json", v], capture_output=True, text=True, check=True)
    d = json.loads(r.stdout)
    vid = next(s for s in d["streams"] if s["codec_type"] == "video")
    ton = any(s["codec_type"] == "audio" for s in d["streams"])
    n, z = vid["r_frame_rate"].split("/")
    return int(vid["width"]), int(vid["height"]), float(d["format"]["duration"]), round(int(n) / max(int(z), 1)) or 30, ton


def mit_endkarte(video):
    if os.environ.get("ENDKARTE", "ja") == "nein" or not os.path.exists(KARTE):
        return video
    ziel = os.path.splitext(video)[0] + "_end.mp4"
    if os.path.exists(ziel):
        return ziel
    try:
        w, h, dauer, fps, ton = _info(video)
        if h <= w:                      # nur Hochformat (Shorts/Reels/TikTok)
            return video
        ende = max(dauer - 0.4, 0)
        filt = (f"[0:v]scale={w}:{h}:force_original_aspect_ratio=decrease,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2,setsar=1,fps={fps},format=yuv420p[v0];"
                f"[1:v]scale={w}:{h},setsar=1,fps={fps},format=yuv420p,trim=duration={DAUER + 0.4}[v1];"
                f"[v0][v1]xfade=transition=fade:duration=0.4:offset={ende:.3f}[v]")
        eing = ["-i", video, "-loop", "1", "-t", str(DAUER + 0.4), "-i", KARTE]
        if ton:
            filt += f";[0:a]aresample=44100,apad=pad_dur={DAUER},afade=t=out:st={ende:.3f}:d=0.8[a]"
        else:
            eing += ["-f", "lavfi", "-t", str(dauer + DAUER), "-i", "anullsrc=r=44100:cl=stereo"]
        cmd = ["ffmpeg", "-y", *eing, "-filter_complex", filt, "-map", "[v]", "-map", "[a]" if ton else "2:a",
               "-t", f"{dauer + DAUER:.3f}", "-c:v", "libx264", "-preset", "medium", "-crf", "21", "-c:a", "aac",
               "-b:a", "192k", "-ac", "2", "-movflags", "+faststart", ziel]
        subprocess.run(cmd, check=True, capture_output=True)
        print(f"Endkarte angehaengt: {ziel}")
        return ziel
    except Exception as e:
        print(f"Endkarte ging nicht ({e}) – nehme Original")
        return video


if __name__ == "__main__":
    for v in sys.argv[1:]:
        print(mit_endkarte(v))
