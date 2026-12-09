# -*- coding: utf-8 -*-
"""Diagnose: Sind die letzten Reels eingeschränkt? (Copyright-Prüfung, Status, Reichweite, Posting-Limit)"""
import json, os, sys, urllib.parse
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))
from post_instagram import anfrage, konto_finden, GRAPH, TOKEN

def q(pfad, **p):
    p["access_token"] = TOKEN
    try:
        return anfrage(f"{GRAPH}/{pfad}?" + urllib.parse.urlencode(p))
    except RuntimeError as e:
        return {"FEHLER": str(e)[:300]}

uid = konto_finden(TOKEN)
print("KONTO", q(uid, fields="username,name,biography,website,followers_count,follows_count,media_count,profile_picture_url"))
print("LIMIT", q(f"{uid}/content_publishing_limit", fields="config,quota_usage"))
medien = q(f"{uid}/media", fields="id,timestamp,media_product_type,is_shared_to_feed,permalink,like_count,comments_count", limit=14)
for m in medien.get("data", []):
    cr = q(m["id"], fields="copyright_check_information,status_code,is_comment_enabled")
    ins = q(f"{m['id']}/insights", metric="views,reach,ig_reels_avg_watch_time,total_interactions")
    werte = {x["name"]: x["values"][0]["value"] for x in ins.get("data", [])} if "data" in ins else ins
    print(m["timestamp"][:16], m.get("media_product_type"), "feed" if m.get("is_shared_to_feed") else "-",
          json.dumps(werte), json.dumps({k: v for k, v in cr.items() if k != "id"})[:300], m.get("permalink"))
