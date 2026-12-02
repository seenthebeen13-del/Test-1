"""Feedback loop (master prompt step 8): stats exports -> one table -> winners -> hook-weight nudge.

    python -m factory.ingest_stats <export.csv> [more.csv ...] [--channel what-if-lab] [--apply]

Reads YouTube Studio "Content" CSV exports, Metricool CSV exports and Windsor.ai CSV exports (column names are
matched loosely), joins them to our videos by title or video id (out/<channel>/*/metadata.json), and writes:
  data/stats/videos.csv      one row per video: views, % stayed to watch, avg % viewed, shares, follows + tags
  data/stats/winners.md      videos at >= 2x the channel median views, with 3 variant-idea slots each
With --apply, nudges data/hook_weights.json toward the hook properties of the winners (small, bounded steps).
Everything here is deterministic code: no LLM calls.
"""
import csv, glob, json, os, re, statistics, sys

from factory import config as C
from factory import hookscore

ALIASES = {
    "views": ["views", "video views", "plays", "view count", "impressions views"],
    "stayed_pct": ["stayed to watch", "% stayed to watch", "viewed vs swiped away", "viewed (vs. swiped away)"],
    "avg_pct_viewed": ["average percentage viewed", "avg % viewed", "average percentage viewed (%)", "avg. % viewed"],
    "shares": ["shares"],
    "follows": ["subscribers", "subscribers gained", "follows", "new followers", "followers gained"],
    "title": ["video title", "title", "content", "post title", "caption"],
    "video_id": ["content", "video id", "video_id", "id", "post id"],
    "published": ["video publish time", "published", "publish time", "date", "post date"],
}


def _norm(s):
    return re.sub(r"[^a-z0-9%]+", " ", (s or "").lower()).strip()


def _num(v):
    if v is None:
        return None
    v = str(v).replace(",", "").replace("%", "").strip()
    try:
        return float(v)
    except ValueError:
        return None


def read_export(path):
    rows = list(csv.DictReader(open(path, encoding="utf-8-sig")))
    if not rows:
        return []
    cols = {_norm(c): c for c in rows[0].keys()}
    pick = {}
    for key, names in ALIASES.items():
        for n in names:
            if _norm(n) in cols:
                pick[key] = cols[_norm(n)]
                break
    out = []
    for r in rows:
        if (r.get(pick.get("title", ""), "") or "").strip().lower() in ("total", ""):
            continue
        out.append({k: r.get(c) for k, c in pick.items()} | {"_source": os.path.basename(path)})
    return out


def our_videos(channel):
    vids = {}
    for p in glob.glob(C.path("out", channel, "*", "metadata.json")):
        m = json.load(open(p))
        title = (m.get("youtube", {}) or {}).get("title") or m.get("title", "")
        vids[_norm(title)] = m
    return vids


def ingest(paths, channel):
    ours = our_videos(channel)
    table = []
    for p in paths:
        for r in read_export(p):
            m = ours.get(_norm(r.get("title")))
            hook = (m or {}).get("hook", {})
            table.append({
                "title": r.get("title"), "video_id": (m or {}).get("video_id") or r.get("video_id"),
                "views": _num(r.get("views")), "stayed_pct": _num(r.get("stayed_pct")),
                "avg_pct_viewed": _num(r.get("avg_pct_viewed")), "shares": _num(r.get("shares")),
                "follows": _num(r.get("follows")), "source": r["_source"],
                "hook_formula": hook.get("formula"), "hook_text": hook.get("text"),
                "niche": (m or {}).get("niche") or channel, "style_seed": (m or {}).get("seed"),
                "length_s": (m or {}).get("duration"), "ours": bool(m)})
    return table


def winners(table, k=2.0):
    v = [r["views"] for r in table if r["views"] is not None]
    if len(v) < 3:
        return [], None
    med = statistics.median(v)
    return [r for r in table if r["views"] is not None and med > 0 and r["views"] >= k * med], med


def nudge_weights(win_rows, step=0.03, lo=0.7, hi=1.3):
    """Move each hook property's weight toward what winners score high on (bounded, small steps)."""
    w = hookscore.weights()
    hooks = [r["hook_text"] for r in win_rows if r.get("hook_text")]
    if not hooks:
        return w, "no winner hooks to learn from"
    parts = [hookscore.score([h])["parts"] for h in hooks]
    means = {k: statistics.mean(p[k] for p in parts) for k in parts[0]}
    overall = statistics.mean(means.values())
    for k, v in means.items():
        cur = w["properties"].get(k, 1.0)
        delta = step if v > overall + 5 else (-step if v < overall - 5 else 0.0)
        w["properties"][k] = round(min(hi, max(lo, cur + delta)), 3)
    return w, f"learned from {len(hooks)} winner hook(s): " + ", ".join(f"{k} {v:.0f}" for k, v in means.items())


def main():
    a = sys.argv[1:]
    channel = a[a.index("--channel") + 1] if "--channel" in a else "what-if-lab"
    paths = [x for x in a if x.endswith(".csv")]
    if not paths:
        print(__doc__); sys.exit(1)
    table = ingest(paths, channel)
    os.makedirs(C.path("data", "stats"), exist_ok=True)
    keys = ["title", "video_id", "views", "stayed_pct", "avg_pct_viewed", "shares", "follows", "hook_formula",
            "niche", "style_seed", "length_s", "ours", "source"]
    with open(C.path("data", "stats", "videos.csv"), "w", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=keys, extrasaction="ignore")
        wr.writeheader(); wr.writerows(table)
    win, med = winners(table)
    lines = [f"# Winners (>= 2x median views; median {med})", ""]
    for r in sorted(win, key=lambda r: -(r["views"] or 0)):
        lines += [f"## {r['title']}  ({int(r['views'])} views, {r['views'] / med:.1f}x)",
                  f"hook formula: {r.get('hook_formula')}; stayed {r.get('stayed_pct')}%; shares {r.get('shares')}",
                  "Variant ideas for next week (fill in the Tuesday script session):", "1. ", "2. ", "3. ", ""]
    open(C.path("data", "stats", "winners.md"), "w").write("\n".join(lines))
    print(f"{len(table)} rows ({sum(r['ours'] for r in table)} matched to our videos); {len(win)} winner(s) at 2x median {med}")
    if "--apply" in a:
        w, note = nudge_weights(win)
        json.dump(w, open(hookscore.WEIGHTS_PATH, "w"), indent=2)
        print("hook weights updated:", note)


if __name__ == "__main__":
    main()
