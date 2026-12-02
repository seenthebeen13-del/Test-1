"""QA gate for a rendered video. `python -m factory.qa video.mp4 [timeline.json] [out_dir]`."""
import json, os, re, subprocess, sys, tempfile

from PIL import Image, ImageDraw, ImageFont

from . import config


def _run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True)


def _probe(mp4):
    r = _run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", mp4])
    return json.loads(r.stdout)


def _count_frames(mp4):
    r = _run(["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v:0",
              "-show_entries", "stream=nb_read_frames", "-of", "json", mp4])
    try:
        return int(json.loads(r.stdout)["streams"][0]["nb_read_frames"])
    except Exception:
        return -1


def _ff(mp4, vf=None, af=None):
    cmd = ["ffmpeg", "-hide_banner", "-nostats", "-i", mp4]
    if vf:
        cmd += ["-an", "-vf", vf]
    if af:
        cmd += ["-vn", "-af", af]
    cmd += ["-f", "null", "-"]
    return _run(cmd).stderr


def _row(name, ok, value, limit=""):
    return {"check": name, "pass": bool(ok), "value": value, "limit": limit}



def _exact_duplicates(mp4, w=270, h=480, tol=2):
    """Frames identical to the previous one (max abs luma diff <= tol, i.e. encoder noise). Slow smooth moves
    are NOT duplicates (mpdecimate's near-duplicate thresholds flag them, so it is not used here)."""
    import numpy as np
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", mp4, "-vf", f"scale={w}:{h}:flags=area,format=gray",
                          "-f", "rawvideo", "-"], stdout=subprocess.PIPE)
    n, dups, prev = 0, 0, None
    size = w * h
    while True:
        buf = p.stdout.read(size)
        if len(buf) < size:
            break
        cur = np.frombuffer(buf, np.uint8).astype(np.int16)
        if prev is not None and int(np.abs(cur - prev).max()) <= tol:
            dups += 1
        prev = cur
        n += 1
    p.wait()
    return dups, n

def _caption_overlaps(timeline, cfg, W, H, fps=60):
    """Replay the caption layout for every frame (no drawing) and measure the outline gap between words of the
    same row. Returns (overlapping word pairs, tightest gap in px). Catches a pop that runs into its neighbour."""
    from .captions import CaptionRenderer

    class _Null:
        def paste(self, *a, **k):
            pass
    cr = CaptionRenderer(cfg, timeline["palette"], W, H)
    frame = []
    cr._record = lambda key, kind, line, text, box: frame.append(box) if kind == "word" else None
    bad, tight = 0, float("inf")
    for i, ln in enumerate(timeline.get("lines", [])):
        for f in range(int(ln["start"] * fps), int(ln["end"] * fps)):
            frame.clear()
            cr.draw(_Null(), f / fps, i, ln)
            for a, A in enumerate(frame):
                for B in frame[a + 1:]:
                    if min(A[3], B[3]) - max(A[1], B[1]) < 0.5 * min(A[3] - A[1], B[3] - B[1]):
                        continue                                    # different rows
                    gap = max(A[0] - B[2], B[0] - A[2])
                    tight = min(tight, gap)
                    bad += gap < 0
    return bad, tight


def run(mp4, timeline, cfg, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    if isinstance(timeline, str):
        timeline = json.load(open(timeline))
    timeline = timeline or {}
    cfg = cfg or {}
    W, H = timeline.get("width", 1080), timeline.get("height", 1920)
    vid = cfg.get("video", {})
    rows = []
    info = _probe(mp4)
    vs = next((s for s in info.get("streams", []) if s["codec_type"] == "video"), {})
    as_ = next((s for s in info.get("streams", []) if s["codec_type"] == "audio"), None)

    rows.append(_row("video codec h264", vs.get("codec_name") == "h264", vs.get("codec_name"), "h264"))
    rows.append(_row("profile High", vs.get("profile") == "High", vs.get("profile"), "High"))
    rows.append(_row("pix_fmt yuv420p", vs.get("pix_fmt") == "yuv420p", vs.get("pix_fmt"), "yuv420p"))
    tags = [vs.get(k) for k in ("color_primaries", "color_transfer", "color_space")]
    rows.append(_row("colour tags bt709", all(t == "bt709" for t in tags) and vs.get("color_range") == "tv",
                     "/".join(str(t) for t in tags) + "/" + str(vs.get("color_range")), "bt709 x3, tv"))
    rows.append(_row("resolution", (vs.get("width"), vs.get("height")) == (W, H),
                     f"{vs.get('width')}x{vs.get('height')}", f"{W}x{H}"))
    rows.append(_row("frame rate 60/1", vs.get("r_frame_rate") == "60/1" and vs.get("avg_frame_rate") == "60/1",
                     f"r={vs.get('r_frame_rate')} avg={vs.get('avg_frame_rate')}", "60/1"))

    nread = _count_frames(mp4)
    vdur = float(vs.get("duration") or info.get("format", {}).get("duration") or 0)
    exp = vdur * 60
    ok = abs(nread - exp) <= 1
    detail = f"{nread} frames, duration {vdur:.4f}s -> {exp:.1f}"
    if timeline.get("frames"):
        ok = ok and abs(nread - int(timeline["frames"])) <= 1
        detail += f", timeline {timeline['frames']}"
    rows.append(_row("frame count", ok, detail, "|n - dur*60| <= 1"))

    # audio
    if as_ is None:
        rows.append(_row("audio present", False, "none"))
    else:
        rows.append(_row("audio aac 48 kHz stereo",
                         as_.get("codec_name") == "aac" and as_.get("sample_rate") == "48000" and as_.get("channels") == 2,
                         f"{as_.get('codec_name')} {as_.get('sample_rate')} Hz {as_.get('channels')} ch", "aac 48000 2"))
        adur = float(as_.get("duration") or 0)
        rows.append(_row("audio/video length", abs(adur - vdur) <= 0.05, f"a={adur:.3f}s v={vdur:.3f}s", "<= 50 ms"))
        err = _ff(mp4, af="ebur128=peak=true")
        summ = err.split("Summary:")[-1]
        mi = re.search(r"I:\s+(-?[\d.]+)\s+LUFS", summ)
        mp = re.search(r"True peak:\s+Peak:\s+(-?[\d.]+)\s+dBFS", summ.replace("\n", " "))
        lufs = float(mi.group(1)) if mi else None
        tp = float(mp.group(1)) if mp else None
        tgt = cfg.get("audio", {}).get("lufs", -14.0)
        rows.append(_row("loudness", lufs is not None and abs(lufs - tgt) <= 1.0,
                         f"{lufs} LUFS", f"{tgt} +/- 1"))
        rows.append(_row("true peak", tp is not None and tp <= cfg.get("audio", {}).get("true_peak_db", -1.0),
                         f"{tp} dBTP", "<= -1.0"))

    # picture checks
    err = _ff(mp4, vf="blackdetect=d=0.1:pix_th=0.06,freezedetect=n=-60dB:d=1.0")
    blacks = re.findall(r"black_start:([\d.]+).*?black_duration:([\d.]+)", err)
    rows.append(_row("no black frames", not blacks, f"{len(blacks)} segment(s) {blacks[:3]}", "0 (> 0.1 s)"))
    freezes = re.findall(r"freeze_duration: ([\d.]+)", err)
    rows.append(_row("no freeze", not freezes, f"{len(freezes)} segment(s) {freezes[:3]}", "none > 1.0 s"))
    ndup, nfr = _exact_duplicates(mp4)
    dup = ndup / nfr * 100 if nfr else 0.0
    rows.append(_row("duplicate frames", dup <= 0.5, f"{dup:.2f} % ({ndup} of {nfr})", "<= 0.5 % (max pixel diff <= 2)"))

    # caption safe zones
    cb = None
    for d in (out_dir, os.path.dirname(os.path.abspath(mp4))):
        p = os.path.join(d, "caption_boxes.json")
        if os.path.exists(p):
            cb = json.load(open(p))
            break
    if cb is None:
        rows.append(_row("caption safe zone", False, "caption_boxes.json missing"))
    else:
        top, bot = vid.get("safe_top", 0.15) * H, (1 - vid.get("safe_bottom", 0.30)) * H
        mx = 0.08 * W
        bad = [b for b in cb["boxes"] if b["y0"] < top - 0.5 or b["y1"] > bot + 0.5 or b["x0"] < mx - 0.5 or b["x1"] > W - mx + 0.5]
        rows.append(_row("caption safe zone", not bad,
                         f"{len(cb['boxes'])} boxes, {len(bad)} outside" + (f" e.g. {bad[0]}" if bad else ""),
                         f"y {top:.0f}-{bot:.0f}, x {mx:.0f}-{W - mx:.0f}"))
    if timeline.get("lines") and timeline.get("palette"):
        try:
            nov, tight = _caption_overlaps(timeline, cfg, W, H, int(round(float(timeline.get("fps", 60)))))
            rows.append(_row("caption words never touch", nov == 0,
                             f"{nov} overlapping word pairs, tightest gap {tight:.1f} px", "0 overlaps (every frame)"))
        except Exception as e:                                      # noqa: BLE001 - report, never crash QA
            rows.append(_row("caption words never touch", False, f"check error: {type(e).__name__}: {e}"))

    sheet = _contact_sheet(mp4, vdur, os.path.join(out_dir, "contact_sheet.jpg"))
    rep = {"pass": all(r["pass"] for r in rows), "checks": rows, "contact_sheet": sheet, "mp4": os.path.abspath(mp4)}
    json.dump(rep, open(os.path.join(out_dir, "qa_report.json"), "w"), indent=1)
    md = ["# QA report: %s" % os.path.basename(mp4), "", "**%s**" % ("PASS" if rep["pass"] else "FAIL"), "",
          "| check | result | value | limit |", "|---|---|---|---|"]
    for r in rows:
        md.append("| %s | %s | %s | %s |" % (r["check"], "PASS" if r["pass"] else "FAIL", str(r["value"]).replace("|", "/"), r["limit"]))
    open(os.path.join(out_dir, "qa_report.md"), "w").write("\n".join(md) + "\n")
    return rep


def _contact_sheet(mp4, dur, out_jpg, cols=4, rows_n=5, tw=270, th=480):
    n = cols * rows_n
    sheet = Image.new("RGB", (cols * tw, rows_n * th), (16, 16, 16))
    try:
        font = ImageFont.truetype(config.path("assets/fonts/Inter-Bold.otf"), 26)
    except Exception:
        font = ImageFont.load_default()
    tmp = tempfile.mkdtemp(prefix="qa_")
    for i in range(n):
        t = max(0.0, min(dur - 0.05, (i + 0.5) * dur / n))
        f = os.path.join(tmp, "f%02d.png" % i)
        _run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-ss", "%.3f" % t, "-i", mp4,
              "-frames:v", "1", "-vf", "scale=%d:%d" % (tw, th), f])
        if os.path.exists(f):
            im = Image.open(f).convert("RGB")
            d = ImageDraw.Draw(im)
            d.rectangle((0, 0, 112, 36), fill=(0, 0, 0))
            d.text((6, 4), "%.2fs" % t, font=font, fill=(255, 255, 255))
            sheet.paste(im, ((i % cols) * tw, (i // cols) * th))
            os.remove(f)
    sheet.save(out_jpg, quality=88)
    try:
        os.rmdir(tmp)
    except OSError:
        pass
    return out_jpg


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a:
        sys.exit("usage: python -m factory.qa video.mp4 [timeline.json] [out_dir]")
    tl = json.load(open(a[1])) if len(a) > 1 else {}
    od = a[2] if len(a) > 2 else os.path.dirname(os.path.abspath(a[0]))
    try:
        cfg = config.load(tl.get("channel", "what-if-lab"))
    except Exception:
        cfg = {}
    rep = run(a[0], tl, cfg, od)
    print(open(os.path.join(od, "qa_report.md")).read())
    sys.exit(0 if rep["pass"] else 1)
