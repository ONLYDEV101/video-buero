"""Hoerserie: Skript -> Ton (Stimmen, Geraeusche, Musik, alles selbst erzeugt) + Video 1920x1080.
Im Ordner hoerserie/: python bauen.py 4 [--nurton] (liest folgen/4.json, Format siehe FORMAT.md)"""
import asyncio,hashlib,json,os,subprocess,sys,types
import numpy as np
from scipy.signal import butter,sosfilt,fftconvolve
F=sys.argv[1]; D=f"folge{F}"; SR=44100; rng=np.random.default_rng(9)
J=json.load(open(f"folgen/{F}.json",encoding="utf-8")); S=J["szenen"]
mod=types.SimpleNamespace(TITEL="FILE NINE",UNTER=f"EPISODE {F}: {J['name'].upper()}",VOR=(f"EPISODE {int(F)+1}",J["naechste"].upper()))
SCHRIFT="Georgia" if os.name=="nt" else "Liberation Serif"
os.makedirs(D+"/stimmen",exist_ok=True); BILD="bilder"
V={"N":("en-US-AndrewMultilingualNeural","-5%","-2Hz"),"E":("en-US-AndrewMultilingualNeural","-3%","-1Hz"),
"M":("en-GB-SoniaNeural","-9%","-4Hz"),"L":("en-GB-SoniaNeural","-14%","-6Hz"),"R":("en-US-ChristopherNeural","-12%","-9Hz"),"K":("en-US-AnaNeural","-18%","+0Hz"),"D":("en-US-AnaNeural","-12%","+0Hz"),
"O":("en-US-AndrewMultilingualNeural","-20%","-16Hz"),"F":("en-US-AriaNeural","-8%","-2Hz"),"G":("en-GB-RyanNeural","-8%","-3Hz")}
FARBE={"N":"&HFFFFFF&","E":"&HFFFFFF&","M":"&H8FD8FF&","L":"&H8FD8FF&","R":"&H7A7AFF&","K":"&HFFE0A0&","D":"&HFFE0A0&","O":"&HC8C8C8&","F":"&HB0E0B0&","G":"&HB0E0B0&"}
NAME={"M":"MARA","L":"MARA","R":"COL. REESE","K":"VOICE ON THE PHONE","E":"ELIAS","D":"THE GIRL","O":"THE OLD MAN"}; NAME.update(J.get("namen",{}))
def f(x,lo=None,hi=None,o=3):
    if lo: x=sosfilt(butter(o,lo,"hp",fs=SR,output="sos"),x,axis=0)
    if hi: x=sosfilt(butter(o,hi,"lp",fs=SR,output="sos"),x,axis=0)
    return x
def t(s): return np.arange(int(s*SR))/SR
def rausch(s): return rng.standard_normal(int(s*SR))
def st(x,pan=0): return np.stack([x*min(1,1-pan),x*min(1,1+pan)],1)
def lade(sp,text):
    import edge_tts
    v,r,p=V[sp]; z=f"{D}/stimmen/"+hashlib.md5((v+r+p+text).encode()).hexdigest()+".mp3"
    for n in range(12):
        if os.path.exists(z) and os.path.getsize(z)>1500: break
        try: asyncio.run(asyncio.wait_for(edge_tts.Communicate(text,v,rate=r,pitch=p).save(z),40))
        except Exception as e: print("Edge",str(e)[:80])
    x=np.frombuffer(subprocess.run(["ffmpeg","-v","error","-i",z,"-f","f32le","-ac","1","-ar",str(SR),"-"],capture_output=True,check=True).stdout,np.float32).astype(float)
    laut=np.where(np.abs(x)>0.012)[0]; x=x[max(0,laut[0]-1200):laut[-1]+4500].copy()
    x[:300]*=np.linspace(0,1,300); x[-1500:]*=np.linspace(1,0,1500)
    l=np.abs(x); return x*0.1/np.sqrt(np.mean(x[l>0.02]**2))
def hall(x,s,w):
    ir=rausch(s)*np.exp(-t(s)*6/s); ir=f(ir,200,5000); ir/=np.sqrt(np.sum(ir**2))
    n=np.concatenate([x,np.zeros(len(ir))]); return n+w*fftconvolve(n,ir)[:len(n)]
def stimme(sp,x):
    if sp=="N": return st(f(x,70))
    if sp=="E": return st(hall(x,.5,.25))
    if sp=="R": return st(hall(x,.7,.3),.18)
    if sp=="L": return st(hall(x,.9,.3))*1.15
    if sp in "DFG": return st(hall(x,.6,.25),.12)
    if sp=="O": return st(hall(x,.8,.35),-.1)*1.1
    if sp=="K": y=f(np.tanh(x*4)/3,380,3000); return st(hall(y,.4,.15))*1.1
    # Band: Eiern + Bandbreite + Saettigung
    n=np.arange(len(x)); y=np.interp(n+26*np.sin(2*np.pi*.9*n/SR)+5*np.sin(2*np.pi*7*n/SR),n,x)
    return st(f(np.tanh(y*3.5)/3,260,4200),-.08)*1.15
def ton(fr,s,ab): return np.sin(2*np.pi*fr*t(s))*np.exp(-t(s)*ab)
def schritt(g): return f(rausch(.16)*np.exp(-t(.16)*38),60,900)*g*1.1
def sfx(n):
    if n=="klingel":
        x=t(1.9); y=sum(a*np.sin(2*np.pi*q*x) for q,a in((1180,.5),(1480,.4),(2960,.2),(3730,.12)))*(.55+.45*np.sign(np.sin(2*np.pi*21*x)))
        return st(hall(f(y,600,5500)*np.where(x<1.7,1,np.exp(-(x-1.7)*25))*.09,1.6,.7),-.3)
    if n=="klick": return st(hall(f(rausch(.05)*np.exp(-t(.05)*120),500,6000)*.5,.3,.3))
    if n=="schlag": return st(hall((ton(43,2.4,1.5)+.5*ton(86,2.4,3))*.5+f(rausch(2.4)*np.exp(-t(2.4)*14),None,400)*.5,2.2,.35))
    if n=="bandstart":
        x=t(1.0); return st(f(rausch(1.0),300,5000)*.03+np.sin(2*np.pi*np.cumsum(60+340*np.minimum(1,x*1.6))/SR)*.03*np.exp(-x*3)) + np.pad(sfx("klick"),((0,0),(0,0)))[:1].mean()
    if n=="klopfen":
        y=np.zeros(int(2.2*SR))
        for k in range(3):
            o=(f(rausch(.25)*np.exp(-t(.25)*45),80,700)*1.6+ton(140,.25,30)*.5); i=int((.1+k*.5)*SR); y[i:i+len(o)]+=o
        return st(hall(y*.8,.8,.35),.3)
    if n=="strom":
        x=t(2.0); y=np.sin(2*np.pi*np.cumsum(120*np.exp(-x*1.6))/SR)*np.exp(-x*1.5)*.5; y[:4000]+=rausch(1)[:4000]*np.exp(-np.arange(4000)/500)*.8
        return st(hall(f(y,None,3500),1.8,.5))
    if n in("schritte","schritte_nah"):
        nah=n=="schritte_nah"; y=np.zeros((int((4.2 if nah else 2.6)*SR),2)); z=8 if nah else 11; ab=.48 if nah else .2
        for k in range(z):
            p=(-.8+1.6*k/(z-1)) if nah else (.1 if k%2 else -.1); g=(1.1-.2*abs(k-3.5)) if nah else .65
            o=st(schritt(g),p); i=int((.1+k*ab)*SR); o=o[:max(0,len(y)-i)]; y[i:i+len(o)]+=o
        return y
    if n=="tuer":
        x=t(2.4); y=f(rausch(2.4),70,420)*np.sin(np.pi*x/2.4)*1.1+.06*np.sin(2*np.pi*np.cumsum(230+60*np.sin(x*9)+rausch(2.4)*25)/SR)*np.sin(np.pi*x/2.4)
        return st(hall(y,1.8,.5))
    if n=="herz":
        y=np.zeros(int(3.4*SR))
        for k in range(3):
            for a,g in((0,.8),(.28,.55)):
                o=ton(52,.3,16)*g; i=int((.1+k*1.0+a)*SR); y[i:i+len(o)]+=o
        return st(y)
    if n=="tasten":
        y=np.zeros(int(1.8*SR))
        for k in range(13):
            o=f(rausch(.06)*np.exp(-t(.06)*90),900,6000)*(.35+.2*rng.random()); i=int((.05+k*.1+rng.random()*.05)*SR); y[i:i+len(o)]+=o
        return st(hall(y,.4,.3))
    if n=="uhr":
        y=np.zeros(int(2.4*SR))
        for k in range(4):
            o=(f(rausch(.04)*np.exp(-t(.04)*150),1500,5000)*.6+ton(900 if k%2 else 1150,.04,90)*.15); i=int((.1+k*.5)*SR); y[i:i+len(o)]+=o
        return st(hall(y,.6,.4))
    if n=="schuss":
        x=t(2.5); return st(hall(np.tanh((rausch(2.5)*np.exp(-x*22)+ton(65,2.5,9)*1.5)*2)*.65,2.4,.5))
    if n=="papier":
        x=t(2.6); return st(f(rausch(2.6),1200,7000)*np.abs(f(rausch(2.6),None,14))*9*np.sin(np.pi*x/2.6)*.6)
    if n=="spieluhr":
        y=np.zeros(int(4.2*SR))
        for k,q in enumerate((1318.5,1567.98,1975.5,1760,1567.98,1318.5,0,1174.7)):
            if not q: continue   # die fehlende Note
            o=ton(q,1.6,3.2)*.16+ton(q*2.76,1.6,7)*.05; i=int((.1+k*.42)*SR); o=o[:len(y)-i]; y[i:i+len(o)]+=o
        return st(hall(y,1.4,.4),.15)
    raise KeyError(n)
# ---- Zeitleiste
pos=.6; teile=[]; unt=[]; bild=[]; musik=[]; band=[]; stimmspur=[]
for e in S:
    k=e[0]
    if k=="musik": musik.append((pos,e[1]))
    elif k=="bild": bild.append((pos if bild else 0,e[1]))
    elif k=="pause": pos+=e[1]
    elif k=="titel": titel=(pos,pos+e[1]-.3); teile.append((pos,sfx("schlag"))); pos+=e[1]
    elif k=="sfx":
        if e[1] in("band_an","band_aus"): band.append((pos,e[1]=="band_an"))
        else: teile.append((pos,sfx(e[1]))); pos+=e[2] if len(e)>2 else 1
    else:
        x=lade(k,e[1]); teile.append((pos,stimme(k,x))); stimmspur.append((pos,len(x)/SR)); unt.append((pos,pos+len(x)/SR,k,e[1])); pos+=len(x)/SR+(e[2] if len(e)>2 else .45)
ENDE=pos; N=int((ENDE+1)*SR); mix=np.zeros((N,2))
for p,x in teile:
    i=int(p*SR); x=x[:N-i]; mix[i:i+len(x)]+=x
# ---- Regen + Bandrauschen
regen=np.stack([f(rausch(N/SR+.1)[:N],400,6500),f(rausch(N/SR+.1)[:N],400,6500)],1)*.008
regen*=(1+.3*np.sin(2*np.pi*.07*np.arange(N)/SR))[:,None]; bett=regen
for n,(p,an) in enumerate(band):
    if an:
        q=next((x for x,a in band[n+1:] if not a),p+5); i,j=int(p*SR),min(N,int(q*SR)); r=f(rausch((j-i)/SR+.1)[:j-i],900,7000)*.010
        r+=.005*np.sin(2*np.pi*50*np.arange(j-i)/SR); bett[i:j]+=st(r)
# ---- Musik: Flaechen + Puls
def flaeche(s,toene,g=.02):
    x=t(s); y=np.zeros((len(x),2))
    for k,q in enumerate(toene):
        for d,pan in((-.18,-.5),(.18,.5)):
            o=sum(np.sin(2*np.pi*(q+d)*h*x+k)/h**1.6 for h in(1,2,3,4,5)); y+=st(o*(.7+.3*np.sin(2*np.pi*(.05+.013*k)*x+k)),pan)
    return f(y,30,1400)*g
def puls(s,bpm,q,g):
    y=np.zeros(int(s*SR)); ab=60/bpm/2
    for k in range(int(s/ab)):
        o=f(ton(q*(1 if k%8<6 else 1.189),.3,11)+.5*ton(q*2,.3,18),40,900)*(1 if k%4==0 else .55); i=int(k*ab*SR); o=o[:len(y)-i]; y[i:i+len(o)]+=o
    return st(y*g)
M={"still":([55,82.4,110,130.8],None),"spannung":([55,82.4,116.5,130.8],(66,55,.04)),"bedrohung":([49,73.4,98,103.8],(58,49,.06)),
"flucht":([55,58.3,110,116.5],(132,55,.13)),"geheim":([58.3,87.3,130.8,155.6],None),"finale":([55,77.8,116.5,155.6],(80,55,.08)),"aus":None}
mus=np.zeros((N,2))
for n,(p,m) in enumerate(musik):
    if not M[m]: continue
    q=musik[n+1][0] if n+1<len(musik) else ENDE+1; hart=n+1<len(musik) and musik[n+1][1]=="aus"
    s=q-p+(0 if hart else 2); y=flaeche(s,M[m][0])
    if M[m][1]: pu=puls(s,*M[m][1]); y[:len(pu)]+=pu[:len(y)]
    e=np.minimum(1,t(len(y)/SR+.01)[:len(y)]/2.5); a=np.minimum(1,(len(y)-np.arange(len(y)))/SR/(.15 if hart else 2)); y*=(e*a)[:,None]
    if m=="finale": y*=np.linspace(.8,1.9,len(y))[:,None]
    i=int(p*SR); y=y[:N-i]; mus[i:i+len(y)]+=y
duck=np.ones(N)
for p,l in stimmspur: duck[int(p*SR):int((p+l+.2)*SR)]=.5
kern=int(.25*SR); cs=np.cumsum(np.insert(duck,0,np.ones(kern))); duck=((cs[kern:]-cs[:-kern])/kern)[:N]
mix+=bett+mus*1.3*duck[:len(mus),None]
fi=int(2.5*SR); mix[-fi:]*=np.linspace(1,0,fi)[:,None]; mix[:SR]*=np.linspace(0,1,SR)[:,None]
mix/=max(1,np.abs(mix).max()/.95)
roh=f"{D}/roh.wav"
subprocess.run(["ffmpeg","-v","error","-y","-f","f32le","-ac","2","-ar",str(SR),"-i","-",roh],input=mix.astype(np.float32).tobytes(),check=True)
subprocess.run(["ffmpeg","-v","error","-y","-i",roh,"-af","acompressor=threshold=-20dB:ratio=2.5:attack=8:release=180,loudnorm=I=-15:TP=-1.5:LRA=11","-ar","48000",f"{D}/ton.wav"],check=True)
print("Dauer %.1f s, Woerter %d"%(N/SR,sum(len(u[3].split()) for u in unt)))
# ---- Untertitel
def z(s): return "%d:%02d:%05.2f"%(s//3600,s%3600//60,s%60)
L=["[Script Info]","PlayResX: 1920","PlayResY: 1080","WrapStyle: 0","[V4+ Styles]",
"Format: Name,Fontname,Fontsize,PrimaryColour,OutlineColour,BackColour,Bold,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV",
f"Style: U,{SCHRIFT},50,&H00FFFFFF,&H00000000,&H80000000,0,1,3,2,2,220,220,96","Style: T,Anton,190,&H00D7EAF3,&H00000000,&H00000000,0,1,4,4,5,0,0,0",
"Style: K,Anton,40,&H00D7EAF3,&H00000000,&H80000000,0,1,2,1,9,0,50,40","[Events]","Format: Layer,Start,End,Style,Text"]
def ev(a,b,s,x): L.append(f"Dialogue: 0,{z(a)},{z(b)},{s},{x}")
for a,b,k,x in unt:   # lange Absaetze satzweise zeigen
    w=x.split(); ch=[]; c=[]
    for wo in w:
        c.append(wo)
        if (wo[-1] in ".?!" and len(c)>=5) or len(" ".join(c))>80: ch.append(" ".join(c)); c=[]
    if c:
        if ch and len(c)<4: ch[-1]+=" "+" ".join(c)
        else: ch.append(" ".join(c))
    ges=sum(len(q)+6 for q in ch); s=a
    for q in ch:
        d=(b-a)*(len(q)+6)/ges; nm=f"{{\\fnAnton\\fs30\\c{FARBE[k]}}}{NAME[k]}\\N{{\\r}}" if k in NAME else ""
        ev(s,s+d+(.15 if q is ch[-1] else 0),"U",nm+(f"{{\\i1}}" if k=="M" else "")+q); s+=d
ev(0,ENDE+1,"K","FICTION  ·  AUDIO DRAMA")
ev(*titel,"T","{\\fad(250,500)\\t(0,6000,\\fscx108\\fscy108)}"+mod.TITEL); ev(titel[0]+1.2,titel[1],"U","{\\fad(400,400)\\fnAnton\\fs44}"+mod.UNTER)
ev(ENDE-5.5,ENDE+1,"T","{\\fad(400,400)\\fs110}"+mod.VOR[0]+"\\N{\\fs64}"+mod.VOR[1])
open(f"{D}/u.ass","w",encoding="utf-8").write("\n".join(L))
json.dump({"bild":bild,"titel":titel,"ende":N/SR,"unt":unt},open(f"{D}/plan.json","w",encoding="utf-8"))   # fuer hochkant.py
if "--nurton" in sys.argv: sys.exit()
# ---- Video
FPS=30; seg=[]
for n,(p,b) in enumerate(bild):
    q=bild[n+1][0] if n+1<len(bild) else N/SR; a0=round(p*FPS); a1=round(q*FPS); fr=a1-a0; o=f"{D}/seg{n}.mp4"; seg.append(o)
    r=n%4; zo=f"1.02+0.16*on/{fr}" if r in(0,2) else f"1.18-0.16*on/{fr}"; xx=["iw/2-iw/zoom/2",f"(iw-iw/zoom)*(0.2+0.6*on/{fr})","iw/2-iw/zoom/2",f"(iw-iw/zoom)*(0.8-0.6*on/{fr})"][r]
    subprocess.run(["ffmpeg","-v","error","-y","-i",f"{BILD}/{b}.jpg","-vf",f"scale=5760:3240:flags=lanczos,zoompan=z='{zo}':x='{xx}':y='(ih-ih/zoom)*0.4':d={fr}:s=1920x1080:fps={FPS},fade=t=in:st=0:d=0.5,fade=t=out:st={max(0,fr/FPS-.4):.2f}:d=0.4,vignette=PI/5,format=yuv420p","-frames:v",str(fr),"-c:v","libx264","-preset","veryfast","-crf","16",o],check=True)
    print("Bild",b,"%.1f s"%(fr/FPS),flush=True)
open(f"{D}/l.txt","w").write("".join(f"file '{os.path.basename(s)}'\n" for s in seg))
an=titel[0]; 
subprocess.run(["ffmpeg","-v","error","-y","-f","concat","-i",f"{D}/l.txt","-i",f"{D}/ton.wav","-filter_complex",
 f"[0:v]eq=brightness='-0.02+0.012*sin(7*t)*sin(2.3*t)':eval=frame[b];[1:a]aformat=channel_layouts=mono,showwaves=s=1920x70:mode=cline:rate={FPS}:colors=white,format=rgba,lutrgb=r=val*0.88:g=val*0.7:b=val*0.29[w];[b][w]overlay=0:H-72:shortest=1,subtitles={D}/u.ass:fontsdir=../fonts[v]",
 "-map","[v]","-map","1:a","-c:v","libx264","-preset","veryfast","-crf","21","-maxrate","6M","-bufsize","12M","-pix_fmt","yuv420p","-c:a","aac","-b:a","192k","-movflags","+faststart","-shortest",f"File_Nine_Folge{F}.mp4"],check=True)
