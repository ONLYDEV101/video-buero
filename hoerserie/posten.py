"""File Nine auf YouTube (ganze Folge + Short), Instagram (Reel) und TikTok. Im Hauptordner: python hoerserie/posten.py naechste | N
Merkt jeden Schritt in hoerserie/gepostet.json, damit nichts doppelt hochgeht. User-Freigabe 11.12.2026."""
import datetime,json,os,re,sys
sys.path.insert(0,"scripts"); M="hoerserie/gepostet.json"
stand=json.load(open(M,encoding="utf-8")) if os.path.exists(M) else {}
# 12.12.: kein File-Nine-Short mehr auf YouTube (YT drosselt, Teaser hielt nur 1,7 s) -> nur volle Folge
SCHRITTE=("yt","ig","tt"); heute=datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d")
if sys.argv[1]=="naechste":
    gebaut=int(open("hoerserie/gebaut.txt").read()); n=""
    for i in range(1,gebaut+1):
        s=stand.get(str(i),{})
        if all(s.get(k) for k in SCHRITTE) or s.get("versuche",0)>=3: continue
        if not s and any(x.get("tag")==heute for x in stand.values()): break   # hoechstens eine neue Folge am Tag
        n=i; break
    print(n); sys.exit()
N=sys.argv[1]; J=json.load(open(f"hoerserie/folgen/{N}.json",encoding="utf-8"))
s=stand.setdefault(N,{"tag":heute}); s["versuche"]=s.get("versuche",0)+1
def merk(): json.dump(stand,open(M,"w",encoding="utf-8"),indent=1)
merk(); A="hoerserie/aus/"; GANZ,KURZ=A+f"doku_filenine_{N}.mp4",A+f"filenine_{N}.mp4"
import post_youtube as Y
haken=next(e[1] for e in J["szenen"] if len(e[0])==1)
haken=re.split(r"(?<=[.!?]) ",haken)[0].rstrip(".")
def meta(v):
    lang="doku_" in v; b=open(os.path.splitext(v)[0]+".txt",encoding="utf-8").read()
    if not lang and s.get("yt"): b=f"Full episode: https://www.youtube.com/watch?v={s['yt']}\n\n"+b
    if lang: t=f"{J['name']} | FILE NINE Ep. {N} (Fiction Audio Drama)"
    else: t=(haken if len(haken)<=70 else J["name"])+" | Fiction #shorts"
    return {"snippet":{"title":t[:100],"description":b,"tags":["audio drama","fiction podcast","mystery","thriller","file nine"],"categoryId":"24"},
            "status":{"privacyStatus":"public","selfDeclaredMadeForKids":False,"containsSyntheticMedia":True}}
Y.metadaten=meta
def schritt(k,f):
    if s.get(k): return
    try: s[k]=f() or True; print(k,"ok",s[k])
    except BaseException as e: print("::warning::File Nine",k,"ging nicht:",str(e)[:400])
    merk()
def ig():
    # 12.12. (User-OK): Teaser lief auf IG schlecht (3-9 Aufrufe) -> Teil 1 der Folge wie auf TikTok; fehlt er -> Teaser
    import post_instagram as I
    # 13.12.: Teil 1 sagt "Part 2 on my profile" -> Teil 2 direkt danach auch auf IG
    t1,t2=A+f"teil_{N}_1.mp4",A+f"teil_{N}_2.mp4"
    if os.path.exists(t1) and os.path.exists(t2):
        try:
            if not s.get("ig1"): I.posten(t1); s["ig1"]=True; merk()
        except Exception as e:
            print("::warning::IG nimmt Teil 1 nicht an, nehme Teaser:",str(e)[:200]); I.posten(KURZ); return
        if not s.get("ig2"):
            import time; time.sleep(120)
            try: I.posten(t2); s["ig2"]=True; merk()
            except Exception as e: print("::warning::IG Teil 2 ging nicht:",str(e)[:200])
        return
    I.posten(KURZ)
def tt():
    # 12.12. (User-OK): ganze Folge in 2 Teilen (je >1 min), Teil 2 zehn Minuten spaeter; fehlt etwas -> Teaser
    import post_tiktok as T
    t1,t2=A+f"teil_{N}_1.mp4",A+f"teil_{N}_2.mp4"
    if not (os.path.exists(t1) and os.path.exists(t2)): T.posten(KURZ); return
    if not s.get("tt1"): T.posten(t1); s["tt1"]=True; merk()
    if not s.get("tt2"):
        os.environ["TIKTOK_ZEIT"]=(datetime.datetime.now(datetime.timezone.utc)+datetime.timedelta(minutes=10)).strftime("%Y-%m-%dT%H:%M:%SZ")
        try: T.posten(t2)
        finally: os.environ.pop("TIKTOK_ZEIT",None)
        s["tt2"]=True; merk()
schritt("yt",lambda:Y.hochladen(GANZ)); schritt("ig",ig); schritt("tt",tt)
sys.exit(not all(s.get(k) for k in SCHRITTE))
