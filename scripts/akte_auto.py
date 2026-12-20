# -*- coding: utf-8 -*-
"""Akten-Warteschlange (20.12.2026): naechste faellige Akte vorbereiten.
akten/warteschlange/<id>.json: {"id","datum":"JJJJ-MM-TT","titel","yt_titel","caption"}
Video: Release-Asset 'akten-videos' / <id>.mp4 (zu gross fuers Repo).
Schreibt out/<id>.mp4 + out/<id>.txt und gibt die id auf stdout aus (leer = nichts faellig)."""
import datetime, glob, json, os, subprocess, sys

heute = os.environ.get("HEUTE") or datetime.date.today().isoformat()
faellig = []
for p in sorted(glob.glob("akten/warteschlange/*.json")):
    d = json.load(open(p, encoding="utf-8"))
    if d.get("datum", "9999") <= heute:
        faellig.append((d["datum"], p, d))
if not faellig:
    print("Nichts faellig am", heute, file=sys.stderr)
    sys.exit(0)
_, p, d = sorted(faellig)[0]
os.makedirs("out", exist_ok=True)
subprocess.run(["gh", "release", "download", "akten-videos", "-p", d["id"] + ".mp4", "-D", "out", "--clobber"], check=True)
open(f"out/{d['id']}.txt", "w", encoding="utf-8").write(d["caption"])
print(d["id"])
