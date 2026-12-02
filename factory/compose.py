"""Compose: 2D moves on oversized stills (or native frames) + kinetic captions -> H.264 mp4 (spec in CONTRACTS.md)."""
import bisect, json, os, subprocess, tempfile, threading, time
from collections import deque
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import soundfile as sf
from PIL import Image

from .captions import CaptionRenderer

W, H, FPS, SR = 1080, 1920, 60, 48000
# Pure smootherstep stalls (velocity -> 0) at both ends of a shot, which yields near-duplicate frames
# (mpdecimate > 0.5 %) and a "dead" cut. A linear component keeps a minimum drift speed while staying eased.
EASE_LINEAR_MIX = 0.35


def smootherstep(x):
    x = min(1.0, max(0.0, x))
    return x * x * x * (x * (x * 6 - 15) + 10)


def _eo3(x):
    x = min(1.0, max(0.0, x))
    return 1 - (1 - x) ** 3


def view_box(sw, sh, move, local, punch_t=None):
    """Float crop box (x0,y0,x1,y1) inside a source of sw x sh. local in [0,1] = progress in the shot.
    Window width = sw/z. push_in z:1->1+a, pull_out reverse, drifts/slides use z=1+a and pan the full
    free range (= amount*H in output px). Always clamped inside the source."""
    mt = (move or {}).get("type", "push_in")
    a = float((move or {}).get("amount", 0.10))
    p = (1 - EASE_LINEAR_MIX) * smootherstep(local) + EASE_LINEAR_MIX * min(1.0, max(0.0, local))
    z = 1.0
    fx = fy = 0.5            # window position as a fraction of its free range
    if mt == "none":
        z = 1.0
    elif mt == "push_in":
        z = 1 + a * p
    elif mt == "pull_out":
        z = 1 + a * (1 - p)
    else:
        z = 1 + a
        if mt == "drift_up":
            fy = p
        elif mt == "drift_down":
            fy = 1 - p
        elif mt == "slide_left":
            fx = p
        elif mt == "slide_right":
            fx = 1 - p
    cxf, cyf = None, None
    if punch_t is not None and punch_t < 0.3:
        z *= 1.12 - 0.12 * _eo3(punch_t / 0.3)
    w, h = sw / z, sh / z
    if mt in ("push_in", "pull_out", "none"):
        x0, y0 = (sw - w) / 2, (sh - h) / 2
    else:
        x0, y0 = (sw - w) * fx, (sh - h) * fy
    x0 = min(max(0.0, x0), sw - w)
    y0 = min(max(0.0, y0), sh - h)
    return (x0, y0, x0 + w, y0 + h)


def _fit_audio(wav, n_samples, out_path):
    data, sr = sf.read(wav, dtype="float32", always_2d=True)
    if sr != SR:
        from scipy.signal import resample_poly
        from math import gcd
        g = gcd(sr, SR)
        data = resample_poly(data, SR // g, sr // g, axis=0).astype("float32")
    if data.shape[1] == 1:
        data = np.repeat(data, 2, axis=1)
    data = data[:, :2]
    if len(data) >= n_samples:
        data = data[:n_samples]
    else:
        data = np.vstack([data, np.zeros((n_samples - len(data), 2), "float32")])
    sf.write(out_path, data, SR, subtype="FLOAT")


class _Sources:
    def __init__(self, shots):
        self.shots, self.cache, self.lock = shots, {}, threading.Lock()

    def still(self, si):
        with self.lock:
            im = self.cache.get(si)
            if im is None:
                im = Image.open(self.shots[si]["src"]).convert("RGB")
                im.load()
                for k in [k for k in self.cache if isinstance(k, int) and k < si - 1]:
                    del self.cache[k]
                self.cache[si] = im
            return im

    def frame(self, si, idx):
        sh = self.shots[si]
        d = sh["src"]
        n = int(sh.get("nframes") or 0)
        if n:
            idx = min(idx, n)
        key = (si, idx)
        with self.lock:
            im = self.cache.get(key)
        if im is None:
            im = Image.open(os.path.join(d, "%04d.png" % idx)).convert("RGB")
            im.load()
            with self.lock:
                for k in [k for k in self.cache if isinstance(k, tuple) and k[0] == si and k[1] < idx - 2]:
                    del self.cache[k]
                self.cache[key] = im
        return im


def render(timeline, audio_wav, out_mp4, cfg):
    t_start = time.time()
    w, h = timeline.get("width", W), timeline.get("height", H)
    fps = timeline.get("fps", FPS)
    assert (w, h, fps) == (W, H, FPS), "compose is fixed to 1080x1920 @ 60 fps"
    nframes = int(timeline["frames"])
    shots = timeline["shots"]
    lines = timeline["lines"]
    enc = cfg.get("encode", {})
    out_dir = os.path.dirname(os.path.abspath(out_mp4))
    os.makedirs(out_dir, exist_ok=True)

    cap = CaptionRenderer(cfg, timeline["palette"], W, H)
    for i, ln in enumerate(lines):
        cap.prepare_line(i, ln)
    src = _Sources(shots)
    shot_starts = [s["start"] for s in shots]
    line_starts = [l["start"] for l in lines]

    def make(k):
        t = k / FPS
        si = max(0, bisect.bisect_right(shot_starts, t + 1e-9) - 1)
        sh = shots[si]
        dur = max(1e-6, sh["end"] - sh["start"])
        local_t = max(0.0, t - sh["start"])
        punch_t = local_t if sh.get("punch") else None
        if sh["kind"] == "frames":
            idx = max(1, int((t - sh["start"]) * FPS + 1e-6) + 1)
            im = src.frame(si, idx)
            box = view_box(im.width, im.height, {"type": "none"}, 0, punch_t)
            move = None
        else:
            im = src.still(si)
            box = view_box(im.width, im.height, sh.get("move"), local_t / dur, punch_t)
        if im.size == (W, H) and box == (0, 0, W, H):
            out = im.copy()
        else:
            out = im.resize((W, H), Image.LANCZOS, box=box)
        li = max(0, bisect.bisect_right(line_starts, t + 1e-9) - 1)
        cap.draw(out, t, li, lines[li])
        return out.tobytes()

    # audio: exactly nframes/60 s
    tmp = tempfile.mkdtemp(prefix="compose_")
    wav_fit = os.path.join(tmp, "audio_fit.wav")
    _fit_audio(audio_wav, nframes * SR // FPS, wav_fit)
    dur = nframes / FPS
    cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", "60", "-i", "-",
           "-i", wav_fit,
           "-map", "0:v:0", "-map", "1:a:0",
           "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p",
           "-c:v", "libx264", "-profile:v", "high", "-preset", enc.get("preset", "slow"),
           "-crf", str(enc.get("crf", 18)), "-g", "30", "-keyint_min", "30", "-sc_threshold", "0",
           "-pix_fmt", "yuv420p", "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
           "-color_range", "tv", "-r", "60",
           "-c:a", "aac", "-b:a", enc.get("abitrate", "320k"), "-ar", "48000", "-ac", "2",
           "-t", f"{dur:.6f}", "-movflags", "+faststart"]
    if enc.get("threads"):
        cmd += ["-threads", str(enc["threads"])]
    cmd.append(out_mp4)
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    workers = int(enc.get("compose_workers", 3))
    try:
        with ThreadPoolExecutor(workers) as ex:
            q = deque()
            for k in range(nframes):
                q.append(ex.submit(make, k))
                if len(q) >= workers * 3:
                    proc.stdin.write(q.popleft().result())
            while q:
                proc.stdin.write(q.popleft().result())
        proc.stdin.close()
        rc = proc.wait()
    except BrokenPipeError:
        rc = proc.wait()
    if rc != 0:
        raise RuntimeError("ffmpeg failed rc=%s" % rc)
    try:
        os.remove(wav_fit)
        os.rmdir(tmp)
    except OSError:
        pass
    secs = time.time() - t_start
    boxes = cap.box_list()
    with open(os.path.join(out_dir, "caption_boxes.json"), "w") as f:
        json.dump({"width": W, "height": H, "boxes": boxes}, f, indent=1)
    return {"frames": nframes, "seconds": round(secs, 2), "fps": round(nframes / secs, 2), "caption_boxes": boxes}
