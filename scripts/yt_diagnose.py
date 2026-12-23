# -*- coding: utf-8 -*-
"""Nur lesen: Status der letzten YouTube-Videos (Sperren, Altersgrenze, Region, Verarbeitung)."""
import json, os, sys, urllib.parse, urllib.request
sys.path.insert(0, os.path.dirname(__file__))
from post_youtube import token
kopf = {"Authorization": "Bearer " + token()}
yt = lambda pfad, **p: json.load(urllib.request.urlopen(urllib.request.Request(
    "https://www.googleapis.com/youtube/v3/" + pfad + "?" + urllib.parse.urlencode(p), headers=kopf), timeout=60))
k = yt("channels", part="status,contentDetails,brandingSettings,statistics", mine="true")["items"][0]
print("KANAL status:", json.dumps(k.get("status")))
liste = k["contentDetails"]["relatedPlaylists"]["uploads"]
ids = [i["contentDetails"]["videoId"] for i in yt("playlistItems", part="contentDetails", playlistId=liste, maxResults=25)["items"]]
for v in yt("videos", part="snippet,status,contentDetails,statistics", id=",".join(ids))["items"]:
    st, cd = v["status"], v["contentDetails"]
    print(v["snippet"]["publishedAt"][:16], v["statistics"].get("viewCount"), v["snippet"]["title"][:45], "|",
          {k2: st.get(k2) for k2 in ("uploadStatus", "privacyStatus", "rejectionReason", "failureReason", "madeForKids",
                                     "selfDeclaredMadeForKids", "embeddable", "license", "containsSyntheticMedia")},
          "dauer", cd.get("duration"), "rating", cd.get("contentRating"), "region", cd.get("regionRestriction"))

# Live-Status (nur lesen)
print("KANAL id:", k.get("id"), "| handle:", k.get("brandingSettings", {}).get("channel", {}).get("title"))
for st in ("active", "upcoming"):
    try:
        for b in yt("liveBroadcasts", part="snippet,status,contentDetails", broadcastStatus=st, broadcastType="all", maxResults=10)["items"]:
            print("LIVE", st, b["id"], b["snippet"]["title"][:50], "|", b["status"].get("lifeCycleStatus"), b["status"].get("privacyStatus"),
                  "kids", b["status"].get("madeForKids"), "stream", b["contentDetails"].get("boundStreamId"))
    except Exception as e:
        print("LIVE fehler", st, e)
try:
    for s in yt("liveStreams", part="snippet,status", mine="true", maxResults=10)["items"]:
        print("STREAM", s["id"], s["snippet"]["title"][:40], s["status"].get("streamStatus"), s["status"].get("healthStatus", {}).get("status"))
except Exception as e:
    print("STREAM fehler", e)
