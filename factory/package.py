"""Packaging: cover image + upload metadata."""
import datetime, json, os, re, subprocess, tempfile

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from . import config

W, H = 1080, 1920


def _hex(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def _grab(src, t):
    if str(src).lower().endswith((".mp4", ".mov", ".mkv", ".webm")):
        tmp = tempfile.mktemp(suffix=".png")
        subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-ss", "%.3f" % (t if t is not None else 1.0),
                        "-i", src, "-frames:v", "1", tmp], check=True)
        im = Image.open(tmp).convert("RGB")
        im.load()
        os.remove(tmp)
        return im
    return Image.open(src).convert("RGB")


def _cover_fit(im):
    s = max(W / im.width, H / im.height)
    im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
    x, y = (im.width - W) // 2, (im.height - H) // 2
    return im.crop((x, y, x + W, y + H))


def _key_index(words):
    for i, w in enumerate(words):
        if any(c.isdigit() for c in w):
            return i
    return max(range(len(words)), key=lambda i: len(re.sub(r"\W", "", words[i])))


def cover(src_image_or_mp4, title, palette, out_jpg, t=None):
    im = _cover_fit(_grab(src_image_or_mp4, t))
    a = np.asarray(im).astype("float32")
    yy = np.linspace(0, 1, H)[:, None, None]
    dark = 0.30 + 0.25 * np.clip(1 - np.abs(yy - 0.38) / 0.4, 0, 1)      # darker band behind the title
    a = a * (1 - dark)
    im = Image.fromarray(a.astype("uint8"))
    words = title.upper().split()
    path = config.path("assets/fonts/InterDisplay-Black.otf")
    maxw, stroke = 0.84 * W, 12
    best = None
    for size in range(250 if len(words) <= 2 else 190, 80, -6):   # largest size giving <= 4 lines
        f = ImageFont.truetype(path, size)
        lines, cur = [], []
        for w in words:
            if cur and f.getlength(" ".join(cur + [w])) + 2 * stroke > maxw:
                lines.append(cur)
                cur = [w]
            else:
                cur.append(w)
        lines.append(cur)
        if len(lines) <= 4 and all(f.getlength(" ".join(l)) + 2 * stroke <= maxw for l in lines):
            best = (size, f, lines)
            if len(lines) >= 2 or len(words) <= 2 or size <= 100:
                break
    if best is None:
        f = ImageFont.truetype(path, 80)
        best = (80, f, [words[i:i + 2] for i in range(0, len(words), 2)][:4])
    size, f, lines = best
    key = _key_index(words)
    lh = size * 1.12
    top_safe, bot_safe = 0.15 * H, 0.70 * H
    cy = 0.36 * H
    cy = min(max(cy, top_safe + len(lines) * lh / 2), bot_safe - len(lines) * lh / 2)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sh = Image.new("L", (W, H), 0)
    wc, white, acc = 0, (255, 255, 255), _hex(palette["accent"])
    items = []
    for li, ln in enumerate(lines):
        space = f.getlength(" ")
        tot = sum(f.getlength(w) for w in ln) + space * (len(ln) - 1)
        x = W / 2 - tot / 2
        y = cy + (li - (len(lines) - 1) / 2) * lh + size * 0.365
        for w in ln:
            items.append((w, x, y, acc if wc == key else white))
            x += f.getlength(w) + space
            wc += 1
    dsh = ImageDraw.Draw(sh)
    for w, x, y, c in items:
        dsh.text((x, y + 9), w, font=f, fill=200, anchor="ls", stroke_width=stroke)
    sh = sh.filter(ImageFilter.GaussianBlur(10))
    lay.paste((0, 0, 0), (0, 0), sh)
    d = ImageDraw.Draw(lay)
    for w, x, y, c in items:
        d.text((x, y), w, font=f, fill=c, anchor="ls", stroke_width=stroke, stroke_fill=(0, 0, 0))
    im = Image.alpha_composite(im.convert("RGBA"), lay).convert("RGB")
    os.makedirs(os.path.dirname(os.path.abspath(out_jpg)), exist_ok=True)
    im.save(out_jpg, quality=92, subsampling=0)
    return out_jpg


def _next_publish(cfg):
    sch = cfg.get("schedule", {}) or {}
    try:
        from zoneinfo import ZoneInfo
        tz = ZoneInfo(sch.get("timezone", "UTC"))
        hh, mm = (sch.get("post_time", "17:00") + ":0").split(":")[:2]
        now = datetime.datetime.now(tz)
        dt = now.replace(hour=int(hh), minute=int(mm), second=0, microsecond=0)
        if dt <= now:
            dt += datetime.timedelta(days=1)
        return dt.isoformat()
    except Exception:
        return None


def _tags(cfg, platform, n=5, script=None):
    """3-5 hashtags per platform: the script's own (topic-specific) list wins over the channel defaults."""
    own = ((script or {}).get("hashtags") or {}).get(platform)
    tags = list(own or (cfg.get("hashtags", {}) or {}).get(platform, []))[:n]
    if platform == "youtube" and "#shorts" not in [t.lower() for t in tags]:
        tags = ["#shorts"] + tags[:n - 1]
    return tags


def metadata(script, timeline, cfg, qa, extra, out_json):
    script, timeline, cfg, qa, extra = (x or {} for x in (script, timeline, cfg, qa, extra))
    hook = script.get("hook") or {}
    yt, tt = script.get("youtube") or {}, script.get("tiktok") or {}
    title = yt.get("title") or script.get("title") or timeline.get("video_id", "")
    desc = yt.get("description") or script.get("description") or ""
    yt_tags, tt_tags = _tags(cfg, "youtube", script=script), _tags(cfg, "tiktok", script=script)
    warns = [{"line": i, "text": l.get("text"), "warn": l["warn"]}
             for i, l in enumerate(script.get("lines") or []) if l.get("warn")]
    tt_cap = tt.get("caption") or title
    meta = {
        "id": script.get("id") or timeline.get("video_id"),
        "channel": timeline.get("channel") or cfg.get("id"),
        "title": title,
        "duration_s": timeline.get("duration"),
        "seed": timeline.get("seed"),
        "hook": {"text": hook.get("text"), "formula": hook.get("formula"), "score": hook.get("score")},
        "ai_label": bool(cfg.get("ai_label", True)),
        "made_for_kids": False,
        "platforms": {
            "youtube": {"title": title[:100], "description": (desc + "\n\n" + " ".join(yt_tags)).strip(),
                        "hashtags": yt_tags, "categoryId": "28", "made_for_kids": False,
                        "contains_synthetic_media": bool(cfg.get("ai_label", True))},
            "tiktok": {"caption": (tt_cap + " " + " ".join(tt_tags)).strip(), "hashtags": tt_tags,
                       "ai_generated_content": bool(cfg.get("ai_label", True))},
        },
        "fact_warnings": warns,
        "qa": {"pass": qa.get("pass"), "failed": [c["check"] for c in qa.get("checks", []) if not c.get("pass")]},
        "render": extra.get("render", {k: v for k, v in extra.items() if k not in ("cost", "cost_usd")}),
        "cost": extra.get("cost", extra.get("cost_usd")),
        "suggested_publish_time": _next_publish(cfg),
    }
    os.makedirs(os.path.dirname(os.path.abspath(out_json)), exist_ok=True)
    json.dump(meta, open(out_json, "w"), indent=2)
    return meta
