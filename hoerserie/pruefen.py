"""Folge pruefen, bevor sie gebaut wird: python pruefen.py 4 (im Ordner hoerserie/)"""
import json,os,sys
F=sys.argv[1]; J=json.load(open(f"folgen/{F}.json",encoding="utf-8")); f=[]
SP=set("NEMLRKDOFG"); SFX={"klingel","klick","schlag","bandstart","klopfen","strom","schritte","schritte_nah","tuer","herz","tasten","uhr","schuss","papier","spieluhr","band_an","band_aus"}
MU={"still","spannung","bedrohung","flucht","geheim","finale","aus"}
S=J["szenen"]; neu=J.get("neue_bilder",{})
for k in("name","naechste"):
    if not J.get(k): f.append(f"Feld {k} fehlt")
if len(neu)>6: f.append("hoechstens 6 neue Bilder")
w=sum(len(e[1].split()) for e in S if e[0] in SP)
if not 480<=w<=820: f.append(f"{w} Woerter (soll 480-820)")
if sum(e[0]=="titel" for e in S)!=1: f.append("genau ein titel noetig")
if not any(e[0]=="bild" for e in S[:4]): f.append("am Anfang fehlt ein bild")
for i,e in enumerate(S):
    k=e[0]
    if k in SP:
        if not isinstance(e[1],str) or not e[1].strip(): f.append(f"Zeile {i}: leerer Text")
    elif k=="sfx":
        if e[1] not in SFX: f.append(f"Zeile {i}: Geraeusch {e[1]} gibt es nicht")
    elif k=="musik":
        if e[1] not in MU: f.append(f"Zeile {i}: Musik {e[1]} gibt es nicht")
    elif k=="bild":
        if str(e[1]) not in neu and not os.path.exists(f"bilder/{int(e[1])}.jpg"): f.append(f"Zeile {i}: Bild {e[1]} fehlt")
    elif k in("pause","titel"):
        if not 0<float(e[1])<8: f.append(f"Zeile {i}: Dauer")
    else: f.append(f"Zeile {i}: {k} unbekannt")
    if k in SP|{"sfx"} and len(e)>2 and not 0<=float(e[2])<=8: f.append(f"Zeile {i}: Pause zu lang")
if not any(e[0] in SP and "This story is fiction" in e[1] for e in S[-4:]): f.append("Schlusssatz 'This story is fiction' fehlt")
print("\n".join(f) if f else f"OK {w} Woerter"); sys.exit(bool(f))
