# -*- coding: utf-8 -*-
"""Bild-Karussell auf Instagram posten. Bilder muessen oeffentlich erreichbar sein (Instagram holt sie per URL).
python post_karussell.py <caption.txt> <url1> <url2> ... [--nur-test]
--nur-test: Container anlegen und pruefen, aber NICHT veroeffentlichen."""
import os, sys, time, urllib.parse
sys.path.insert(0, os.path.dirname(__file__))
from post_instagram import anfrage, konto_finden, GRAPH, TOKEN

args = [a for a in sys.argv[1:] if not a.startswith("--")]
nur_test = "--nur-test" in sys.argv
caption = open(args[0], encoding="utf-8").read().strip()
urls = args[1:]
assert 2 <= len(urls) <= 10, "Karussell braucht 2-10 Bilder"
nutzer = os.environ.get("IG_USER_ID") or konto_finden(TOKEN)
post = lambda pfad, **f: anfrage(f"{GRAPH}/{pfad}", urllib.parse.urlencode({**f, "access_token": TOKEN}).encode())

kinder = []
for u in urls:
    r = post(f"{nutzer}/media", image_url=u, is_carousel_item="true")
    kinder.append(r["id"]); print("Bild:", u.rsplit("/", 1)[-1], "->", r["id"])
c = post(f"{nutzer}/media", media_type="CAROUSEL", children=",".join(kinder), caption=caption)
cid = c["id"]
for _ in range(30):
    s = anfrage(f"{GRAPH}/{cid}?" + urllib.parse.urlencode({"fields": "status_code", "access_token": TOKEN}))
    if s.get("status_code") == "FINISHED":
        break
    if s.get("status_code") == "ERROR":
        raise SystemExit(f"Instagram meldet Fehler: {s}")
    time.sleep(5)
print("Karussell-Container bereit:", cid)
if nur_test:
    print("Nur Test – nicht veroeffentlicht.")
else:
    p = post(f"{nutzer}/media_publish", creation_id=cid)
    print("VEROEFFENTLICHT:", p.get("id"))
