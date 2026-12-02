"""TikTok/Reels clips cut from finished videos: whole narration lines only (no chopped words), a hook banner at
the top, short audio/video fades, one or more segments per clip.

    python -m factory.clips content/what-if-lab/_clips/<batch>.yaml        -> out/<channel>/_clips/<batch>/<name>.mp4

<batch>.yaml:
    channel: what-if-lab
    clips:
      - name: bh_spaghetti
        hook: "Your feet die before your head"
        caption: "..."                       # TikTok caption, written to captions.md
        segments: [{video: wil-001-black-hole, lines: "3-6"}]
Segments come from out/<channel>/<video>-final/{video.mp4,timeline.json}; lines are 1-based and inclusive.
"""
import json, os, subprocess, sys, tempfile
import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONT = "assets/fonts/InterDisplay-Black.otf"


def seg_times(channel, video, lines):
    tl = json.load(open(os.path.join(ROOT, "out", channel, video + "-final", "timeline.json")))
    a, b = (int(x) for x in str(lines).split("-")) if "-" in str(lines) else (int(lines), int(lines))
    L = tl["lines"]
    return os.path.join(ROOT, "out", channel, video + "-final", "video.mp4"), L[a - 1]["start"], L[b - 1]["end"]


def cut(channel, clip, out_dir, tmp):
    parts = []
    for k, sg in enumerate(clip["segments"]):
        src, t0, t1 = seg_times(channel, sg["video"], sg["lines"])
        d = t1 - t0
        p = os.path.join(tmp, f"{clip['name']}_{k}.mp4")
        vf = f"fade=t=in:st=0:d=0.12,fade=t=out:st={d - 0.15:.3f}:d=0.15"
        af = f"afade=t=in:st=0:d=0.08,afade=t=out:st={d - 0.25:.3f}:d=0.25"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t0:.3f}", "-t", f"{d:.3f}", "-i", src, "-vf", vf,
                        "-af", af, "-c:v", "libx264", "-crf", "16", "-preset", "medium", "-pix_fmt", "yuv420p",
                        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", p], check=True)
        parts.append(p)
    joined = parts[0]
    if len(parts) > 1:
        lst = os.path.join(tmp, clip["name"] + ".txt")
        open(lst, "w").write("".join(f"file '{p.replace(os.sep, '/')}'\n" for p in parts))
        joined = os.path.join(tmp, clip["name"] + "_j.mp4")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", joined],
                       check=True)
    # hook banner: wrapped to <=18 chars a line, each line centred, kept above the in-video labels (y>=350)
    rows = []
    for w in clip["hook"].upper().split():
        if rows and len(rows[-1]) + 1 + len(w) <= 18:
            rows[-1] += " " + w
        else:
            rows.append(w)
    fs = 70 if len(rows) <= 2 else 58
    fl = []
    for i, r in enumerate(rows[:3]):
        tf = os.path.join(tmp, f"{clip['name']}_hook{i}.txt")
        open(tf, "w", encoding="utf-8").write(r)
        rel = os.path.relpath(tf, ROOT).replace(os.sep, "/")
        fl.append(f"drawtext=fontfile={FONT}:textfile={rel}:expansion=none:fontsize={fs}:fontcolor=0xFFE14D:borderw=7:"
                  f"bordercolor=black@0.92:x=(w-text_w)/2:y={150 + i * int(fs * 1.12)}")
    banner = ",".join(fl)
    dst = os.path.join(out_dir, clip["name"] + ".mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", joined, "-vf", banner, "-c:v", "libx264", "-crf", "18",
                    "-preset", "medium", "-pix_fmt", "yuv420p", "-movflags", "+faststart", "-c:a", "copy", dst],
                   check=True, cwd=ROOT)
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", dst],
                               capture_output=True, text=True).stdout)
    return dst, dur


def main():
    spec_p = sys.argv[1]
    spec = yaml.safe_load(open(spec_p, encoding="utf-8"))
    batch = os.path.splitext(os.path.basename(spec_p))[0]
    out_dir = os.path.join(ROOT, "out", spec["channel"], "_clips", batch)
    os.makedirs(out_dir, exist_ok=True)
    only = set(sys.argv[2:])
    rows = []
    with tempfile.TemporaryDirectory(dir=os.path.join(ROOT, "cache")) as tmp:
        for c in spec["clips"]:
            if only and c["name"] not in only:
                continue
            dst, dur = cut(spec["channel"], c, out_dir, tmp)
            rows.append(f"## {c['name']} ({dur:.1f} s)\nHook: {c['hook']}\nCaption: {c.get('caption', '')}\n"
                        f"Hashtags: {' '.join(c.get('hashtags', spec.get('hashtags', [])))}\n")
            print(f"{c['name']}: {dur:.1f}s -> {dst}", flush=True)
    if not only:
        open(os.path.join(out_dir, "captions.md"), "w", encoding="utf-8").write(
            f"# TikTok clips: {batch} (not posted; AI-generated label on)\n\n" + "\n".join(rows))


if __name__ == "__main__":
    main()
