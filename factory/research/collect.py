"""Monday research step (master prompt A). Usage: python -m factory.research.collect [out_dir]
Then: python3 .claude/skills/yt-viral/swipe.py <out_dir>/collected.json --min 3

Collect public YouTube Shorts listings for the 'what if' niche (read-only, flat listings, no downloads).
Writes collected.json in swipe.py format plus channels.json with sizes."""
import json, subprocess, sys, os, urllib.parse, collections, time

OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "data", "research")
os.makedirs(OUT, exist_ok=True)
YTDLP = os.environ.get("YTDLP", "/opt/sv/bin/yt-dlp")
QUERIES = [
    "what if disappeared for 5 seconds", "what if for 5 seconds shorts", "what actually happens if you",
    "what if shorts animation science", "what if earth shorts", "what if human body shorts",
    "what if you fell into a black hole shorts", "what if the moon disappeared shorts",
    "what if you stayed awake shorts", "what if space shorts animation", "what would happen if shorts",
    "what if gravity disappeared shorts", "what if animation 3d shorts", "science explained shorts animation",
    "what if you never slept", "what if the sun disappeared shorts", "what if you were", "what happens to your body if",
]


def ytdlp(url, n):
    try:
        r = subprocess.run([YTDLP, "--flat-playlist", "-J", "--playlist-end", str(n), url],
                           capture_output=True, text=True, timeout=180)
        return (json.loads(r.stdout) or {}) if r.stdout.strip() else {}
    except Exception as e:
        print("ERR", url, e, file=sys.stderr); return {}


chans = collections.Counter(); names = {}
for q in QUERIES:
    d = ytdlp("https://www.youtube.com/results?search_query=" + urllib.parse.quote(q), 30)
    for e in [x for x in (d.get("entries") or []) if x]:
        cid = e.get("channel_id")
        if cid:
            chans[cid] += 1; names[cid] = e.get("channel")
    print(f"search '{q}': {len(d.get('entries', []) or [])} results", flush=True)

rows, meta = [], {}
for cid, hits in chans.most_common(45):
    d = ytdlp(f"https://www.youtube.com/channel/{cid}/shorts", 45)
    ents = [e for e in (d.get("entries") or []) if e and e.get("view_count") is not None]
    meta[cid] = {"channel": names[cid], "search_hits": hits, "subs": d.get("channel_follower_count"), "shorts": len(ents)}
    for e in ents:
        rows.append({"channel": names[cid], "title": e.get("title", ""), "views": e.get("view_count") or 0,
                     "url": e.get("url") or f"https://www.youtube.com/shorts/{e.get('id')}", "duration": e.get("duration")})
    print(f"{names[cid]}: {len(ents)} shorts, subs {d.get('channel_follower_count')}", flush=True)
    time.sleep(1)

json.dump(rows, open(os.path.join(OUT, "collected.json"), "w"), indent=0)
json.dump(meta, open(os.path.join(OUT, "channels.json"), "w"), indent=1)
print("DONE", len(rows), "videos", len(meta), "channels")
