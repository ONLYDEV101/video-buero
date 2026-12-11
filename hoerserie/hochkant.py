"""Hochkant-Teaser (Shorts/Reels/TikTok) + YouTube-Vorschaubild einer Folge.
Im Ordner hoerserie/, nach bauen.py N: python hochkant.py N -> aus/filenine_N.mp4/.txt + aus/doku_filenine_N.jpg/.txt"""
import json,os,subprocess,sys
F=sys.argv[1]; D=f"folge{F}"; J=json.load(open(f"folgen/{F}.json",encoding="utf-8")); P=json.load(open(f"{D}/plan.json",encoding="utf-8"))
os.makedirs("aus",exist_ok=True)
t0=P["titel"][0]
# Schnitt: genau vor der Titelkarte; ist das zu lang/kurz, dann am Satzende zwischen 22 und 48 s
if 15<=t0<=52: E=t0
else: E=max([u[1]+.3 for u in P["unt"] if u[1]<=48] or [40])
KARTE=5.0; GES=E+KARTE
def z(s): return "0:%02d:%05.2f"%(s//60,s%60)
L=["[Script Info]","PlayResX: 1080","PlayResY: 1920","[V4+ Styles]","Format: Name,Fontname,Fontsize,PrimaryColour,OutlineColour,BackColour,Bold,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV",
"Style: U,Anton,82,&H00FFFFFF,&H00000000,&H00000000,0,1,6,3,2,110,150,560","Style: K,Anton,40,&H00D7EAF3,&H00000000,&H00000000,0,1,3,1,8,0,0,150","Style: T,Anton,180,&H00D7EAF3,&H00000000,&H00000000,0,1,6,4,5,60,60,0","[Events]","Format: Layer,Start,End,Style,Text"]
for a,b,_,x in P["unt"]:
    if a>=E: continue
    w=x.split(); n=max(1,-(-len(w)//4)); k=-(-len(w)//n); d=(min(b,E)-a)/len(w)
    for i in range(0,len(w),k): L.append(f"Dialogue: 0,{z(a+i*d)},{z(min(b,E,a+(i+k)*d))},U,"+" ".join(w[i:i+k]).upper())
L.append(f"Dialogue: 0,{z(0)},{z(GES)},K,FICTION  ·  AUDIO DRAMA")
L.append(f"Dialogue: 0,{z(E)},{z(GES)},T,"+"{\\fad(150,0)}FILE NINE\\N{\\fs70}EPISODE "+F+"\\N{\\fs56\\c&H00D7FF&}FULL EPISODE ON YOUTUBE\\N{\\c&HF3EAD7&}THE ARCHIVIST")
open(f"{D}/t.ass","w",encoding="utf-8").write("\n".join(L))
MITTE={1:.5,16:.36,9:.45,3:.42,6:.4,2:.5,12:.72}
b=[x for x in P["bild"] if x[0]<E-1]; seg=[(b[i][1],b[i][0],b[i+1][0] if i+1<len(b) else E) for i in range(len(b))]+[(2,E,GES)]
# lange Standbilder teilen (neuer Ausschnitt alle ~7 s), damit sich immer etwas bewegt
B=[]
for n,a,e in seg:
    m=max(1,round((e-a)/6)); B+=[(n,a+(e-a)*i/m,a+(e-a)*(i+1)/m,i) for i in range(m)]
# jedes zweite Stueck zeigt ein anderes Motiv der Folge (Vorschau), sonst steht 40 s dasselbe Bild
andere=list(dict.fromkeys(x[1] for x in P["bild"] if x[1]!=2 and x[1]!=seg[0][0]))[:4]
for i in range(1,len(B)-1,2):
    if andere: B[i]=(andere[(i//2)%len(andere)],)+B[i][1:]
ein=[];fl=[]
for i,(n,a,e,v) in enumerate(B):
    fr=round(e*30)-round(a*30); ein+=["-i",f"bilder/{n}.jpg"]
    zo=f"1+0.14*on/{fr}" if v%2==0 else f"1.3-0.14*on/{fr}"
    fl.append(f"[{i}:v]scale=-2:3840,crop=2160:3840:(iw-2160)*{MITTE.get(n,.5)}:0,zoompan=z='{zo}':x='iw/2-iw/zoom/2':y='(ih-ih/zoom)*0.4':d={fr}:s=1080x1920:fps=30,setsar=1,format=yuv420p[v{i}]")
N=len(B); fl.append("".join(f"[v{i}]" for i in range(N))+f"concat=n={N}:v=1:a=0,subtitles={D}/t.ass:fontsdir=../fonts[v]")
# Ton: bis zum Schnitt, danach der Titelschlag (liegt im Original an der Titelkarte)
fl.append(f"[{N}:a]asplit[x][y];[x]atrim=0:{E:.3f},asetpts=N/SR/TB[p];[y]atrim={t0:.3f}:{t0+KARTE:.3f},asetpts=N/SR/TB,afade=t=out:st={KARTE-1}:d=1[q];[p][q]concat=n=2:v=0:a=1,loudnorm=I=-14:TP=-1.5[a]")
Z=f"aus/filenine_{F}.mp4"
subprocess.run(["ffmpeg","-v","error","-y",*ein,"-i",f"{D}/ton.wav","-filter_complex",";".join(fl),"-map","[v]","-map","[a]","-c:v","libx264","-preset","veryfast","-crf","20","-maxrate","8M","-bufsize","16M","-pix_fmt","yuv420p","-ar","48000","-c:a","aac","-b:a","192k","-t",f"{GES:.2f}","-movflags","+faststart",Z],check=True)
haken=next(u[3] for u in P["unt"])
open(f"aus/filenine_{F}.txt","w",encoding="utf-8").write(f"{haken}\n\nFILE NINE, episode {F}: {J['name']}. A fictional audio drama, new episode every day. Full episode on our YouTube channel The Archivist, and every hour live on Twitch: heyserhat.\n\nThis story is fiction. AI voices & images.\n\n#audiodrama #fiction #mystery #thriller #storytime")
open(f"aus/doku_filenine_{F}.txt","w",encoding="utf-8").write(f"{haken}\n\nFILE NINE is a fictional audio drama. Episode {F}: {J['name']}. New episode every day. Next: {J['naechste']}.\n\nListen live, every hour: https://www.twitch.tv/heyserhat\n\nThis story is FICTION. All characters and events are invented. AI voices & images.\n\n#audiodrama #fiction #mystery #thriller #fictionpodcast")
# Vorschaubild: zweites Motiv der Folge (nicht die Titelkarte)
m=next((n for _,n in P["bild"][::-1] if n!=2),1)
open(f"{D}/v.ass","w",encoding="utf-8").write("\n".join(["[Script Info]","PlayResX: 1280","PlayResY: 720","WrapStyle: 0","[V4+ Styles]",L[4],"Style: T,Anton,120,&H00FFFFFF,&H00000000,&H00000000,0,1,7,3,1,40,420,30","Style: K,Anton,46,&H00D7FF,&H00000000,&H00000000,0,1,4,2,7,40,40,30","[Events]",L[9],f"Dialogue: 0,0:00:00.00,0:00:09.00,T,{J['name'].upper()}",f"Dialogue: 0,0:00:00.00,0:00:09.00,K,FILE NINE  ·  EPISODE {F}"]))
subprocess.run(["ffmpeg","-v","error","-y","-i",f"bilder/{m}.jpg","-vf",f"scale=1280:720:force_original_aspect_ratio=increase,crop=1280:720,subtitles={D}/v.ass:fontsdir=../fonts","-frames:v","1","-q:v","3",f"aus/doku_filenine_{F}.jpg"],check=True)
print("Teaser %.1f s, Schnitt bei %.1f"%(GES,E))
