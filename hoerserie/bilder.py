"""Neue Bilder einer Folge malen (Nano Banana 3, ca. 3 ct je Bild). python bilder.py 4 - hoechstens MAX neue je Folge."""
import json,os,subprocess,sys
sys.path.insert(0,"../scripts")
import nb3
MAX=6; F=sys.argv[1]; J=json.load(open(f"folgen/{F}.json",encoding="utf-8"))
REF={"elias":"../moderator/m_ernst.png","mara":"bilder/9.jpg","reese":"bilder/5.jpg","kind":"bilder/19.jpg"}
ST=" High-end hand-drawn 2D animated thriller film still, ink line art, painterly background, dramatic noir lighting, teal shadows and warm amber light. Wide 16:9 framing filling the whole frame edge to edge, lower fifth dark and uncluttered. No text, no letters, no numbers, no watermark, no borders, no blood."
neu=0
for n,b in J.get("neue_bilder",{}).items():
    z=f"bilder/{int(n)}.jpg"
    if os.path.exists(z): continue
    if neu>=MAX: sys.exit(f"mehr als {MAX} neue Bilder - abgebrochen")
    neu+=1; refs=[REF[r] if isinstance(r,str) else f"bilder/{int(r)}.jpg" for r in b.get("refs",[])]
    for v in range(3):
        try:
            nb3.erzeugen(b["text"]+ST,"neu.png",refs,"16:9")
            subprocess.run(["ffmpeg","-v","error","-y","-i","neu.png","-q:v","3",z],check=True); os.remove("neu.png"); print("ok",n,flush=True); break
        except Exception as e: print(n,str(e)[:150],flush=True)
    else: sys.exit(f"Bild {n} nicht erzeugt")
