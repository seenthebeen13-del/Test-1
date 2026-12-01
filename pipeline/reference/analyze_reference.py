#!/usr/bin/env python3
"""Frame-by-frame study of a reference video (screen recordings of Shorts).

  python3 analyze_reference.py <video> <out_dir> [--no-ocr] [--whisper-model DIR]

Every frame is processed at the source frame rate:
  * crop      - removes phone UI / black bars (ffmpeg cropdetect)
  * cuts      - shot boundaries from histogram correlation + pixel difference spikes
  * shots     - per shot: start/end/duration, camera move between first and last frame
                (zoom %, pan in px/s, rotation) from ORB feature matching, motion energy
                per frame, brightness / contrast / saturation, 4 dominant colours
  * captions  - burned-in text every 0.2 s with tesseract: words, timing, position, size
  * speech    - optional local faster-whisper transcript (needs a model directory)
  * visuals   - first/middle/last frame of every shot + a contact sheet for human review
Writes report.md (readable) and data.json (everything).
"""
import json, os, subprocess, sys, statistics as st
import cv2, numpy as np

def sh(cmd):
    return subprocess.run(cmd, capture_output=True, text=True).stdout + subprocess.run(cmd, capture_output=True, text=True).stderr

def probe(path):
    out = subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                                   "stream=width,height,r_frame_rate,nb_frames:format=duration", "-of", "json", path])
    j = json.loads(out); s = j["streams"][0]; n, d = s["r_frame_rate"].split("/")
    return {"width": s["width"], "height": s["height"], "fps": float(n) / float(d), "duration": float(j["format"]["duration"])}

def cropdetect(path):
    out = subprocess.run(["ffmpeg", "-hide_banner", "-i", path, "-vf", "cropdetect=limit=24:round=2:reset=0", "-an", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    crops = [l.split("crop=")[-1].strip() for l in out.splitlines() if "crop=" in l]
    if not crops: return None
    w, h, x, y = map(int, max(set(crops[-50:]), key=crops[-50:].count).split(":"))
    return {"w": w, "h": h, "x": x, "y": y}

def dominant_colors(img, k=4):
    small = cv2.resize(img, (48, 85)).reshape(-1, 3).astype(np.float32)
    _, labels, centers = cv2.kmeans(small, k, None, (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 20, 1.0), 3, cv2.KMEANS_PP_CENTERS)
    counts = np.bincount(labels.flatten(), minlength=k)
    order = np.argsort(-counts)
    return [{"hex": "#%02X%02X%02X" % tuple(int(c) for c in centers[i][::-1]), "share": round(float(counts[i] / counts.sum()), 2)} for i in order]

def camera_move(a, b, seconds):
    """Similarity transform between two frames -> zoom %, pan px/s, rotation deg."""
    orb = cv2.ORB_create(1500)
    ga, gb = cv2.cvtColor(a, cv2.COLOR_BGR2GRAY), cv2.cvtColor(b, cv2.COLOR_BGR2GRAY)
    ka, da = orb.detectAndCompute(ga, None); kb, db = orb.detectAndCompute(gb, None)
    if da is None or db is None or len(ka) < 12 or len(kb) < 12: return None
    m = sorted(cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True).match(da, db), key=lambda x: x.distance)[:300]
    if len(m) < 12: return None
    pa = np.float32([ka[x.queryIdx].pt for x in m]); pb = np.float32([kb[x.trainIdx].pt for x in m])
    M, inl = cv2.estimateAffinePartial2D(pa, pb, method=cv2.RANSAC, ransacReprojThreshold=3)
    if M is None or inl is None or inl.sum() < 10: return None
    scale = float(np.hypot(M[0, 0], M[1, 0])); rot = float(np.degrees(np.arctan2(M[1, 0], M[0, 0])))
    s = max(seconds, 1e-3)
    zoom = round((scale - 1) * 100, 1)
    kind = "push in" if zoom > 2 else "pull out" if zoom < -2 else ""
    pan = (round(float(M[0, 2]) / s, 1), round(float(M[1, 2]) / s, 1))
    if abs(pan[0]) > 15 or abs(pan[1]) > 15:
        kind = (kind + " + " if kind else "") + ("pan " + ("left" if pan[0] > 0 else "right") if abs(pan[0]) >= abs(pan[1]) else "tilt " + ("up" if pan[1] > 0 else "down"))
    return {"zoom_pct": zoom, "pan_px_per_s": pan, "rotation_deg": round(rot, 2), "matches": int(inl.sum()), "move": kind or "static"}

def main():
    a = sys.argv[1:]
    src, out = a[0], a[1]
    do_ocr = "--no-ocr" not in a
    wmodel = a[a.index("--whisper-model") + 1] if "--whisper-model" in a else None
    os.makedirs(os.path.join(out, "frames"), exist_ok=True)
    info = probe(src); crop = cropdetect(src); info["crop"] = crop
    cap = cv2.VideoCapture(src); fps = cap.get(cv2.CAP_PROP_FPS) or info["fps"]

    frames_small, hists, diffs, motion, lum = [], [], [], [], []
    keep = {}                      # frame index -> full-res frame (only the ones we need later)
    prev_small = prev_hist = None
    i = 0
    while True:
        ok, f = cap.read()
        if not ok: break
        if crop: f = f[crop["y"]:crop["y"] + crop["h"], crop["x"]:crop["x"] + crop["w"]]
        small = cv2.resize(f, (90, 160))
        g = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)
        hsv = cv2.cvtColor(small, cv2.COLOR_BGR2HSV)
        h = cv2.calcHist([hsv], [0, 1], None, [32, 16], [0, 180, 0, 256]); cv2.normalize(h, h)
        if prev_small is None:
            diffs.append(0.0); hists.append(1.0); motion.append(0.0)
        else:
            diffs.append(float(np.mean(cv2.absdiff(g, prev_small))))
            hists.append(float(cv2.compareHist(prev_hist, h, cv2.HISTCMP_CORREL)))
            flow = cv2.calcOpticalFlowFarneback(prev_small, g, None, 0.5, 2, 9, 2, 5, 1.1, 0)
            motion.append(float(np.mean(np.linalg.norm(flow, axis=2))))
        lum.append(float(g.mean()))
        prev_small, prev_hist = g, h
        i += 1
    n = i
    cap.release()
    # ---- cuts: a frame is a cut when colour similarity drops AND pixel change spikes above the local level
    cuts = [0]
    for k in range(1, n):
        local = st.median(diffs[max(1, k - 15):k + 15]) if k > 1 else 0
        if (hists[k] < 0.55 and diffs[k] > 12) or (diffs[k] > max(30, 4 * local + 8)):
            if k - cuts[-1] >= max(3, int(fps * 0.15)): cuts.append(k)
    cuts.append(n)

    # ---- second pass: keep only the frames needed (shot first/middle/last + OCR samples), so any length works
    want = set()
    for s_i in range(len(cuts) - 1):
        a0, b0 = cuts[s_i], cuts[s_i + 1] - 1
        if b0 >= a0: want |= {a0, (a0 + b0) // 2, b0}
    ocr_step = max(1, int(round(fps * 0.2)))
    if do_ocr: want |= set(range(0, n, ocr_step))
    allframes = {}
    cap = cv2.VideoCapture(src); k = 0
    while True:
        ok, f = cap.read()
        if not ok: break
        if k in want:
            if crop: f = f[crop["y"]:crop["y"] + crop["h"], crop["x"]:crop["x"] + crop["w"]]
            allframes[k] = f
        k += 1
    cap.release()

    shots = []
    for s_i in range(len(cuts) - 1):
        a0, b0 = cuts[s_i], cuts[s_i + 1] - 1
        if b0 < a0: continue
        mid = (a0 + b0) // 2
        fa, fm, fb = allframes.get(a0), allframes.get(mid), allframes.get(b0)
        dur = (b0 - a0 + 1) / fps
        rec = {"shot": len(shots) + 1, "start_s": round(a0 / fps, 3), "end_s": round((b0 + 1) / fps, 3), "seconds": round(dur, 3),
               "frames": b0 - a0 + 1, "motion_energy": round(float(np.mean(motion[a0:b0 + 1])), 3)}
        if fa is not None and fb is not None:
            rec["camera"] = camera_move(fa, fb, dur)
            g = cv2.cvtColor(fm, cv2.COLOR_BGR2GRAY); hsv = cv2.cvtColor(fm, cv2.COLOR_BGR2HSV)
            rec["light"] = {"brightness": round(float(g.mean()), 1), "contrast": round(float(g.std()), 1),
                            "saturation": round(float(hsv[..., 1].mean()), 1)}
            rec["colors"] = dominant_colors(fm)
            for tag, fr in (("a", fa), ("m", fm), ("b", fb)):
                p = os.path.join(out, "frames", f"shot{rec['shot']:03d}_{tag}.jpg")
                cv2.imwrite(p, cv2.resize(fr, (360, int(360 * fr.shape[0] / fr.shape[1]))), [cv2.IMWRITE_JPEG_QUALITY, 85])
        shots.append(rec)

    # ---- contact sheet (middle frame of every shot)
    mids = [cv2.imread(os.path.join(out, "frames", f"shot{s['shot']:03d}_m.jpg")) for s in shots if os.path.exists(os.path.join(out, "frames", f"shot{s['shot']:03d}_m.jpg"))]
    if mids:
        w = 8; th = [cv2.resize(m, (180, int(180 * m.shape[0] / m.shape[1]))) for m in mids]
        hgt = max(t.shape[0] for t in th); th = [cv2.copyMakeBorder(t, 0, hgt - t.shape[0], 2, 2, cv2.BORDER_CONSTANT, value=(255, 255, 255)) for t in th]
        rows = [np.hstack(th[r:r + w] + [np.full_like(th[0], 255)] * (w - len(th[r:r + w]))) for r in range(0, len(th), w)]
        cv2.imwrite(os.path.join(out, "contact_sheet.jpg"), np.vstack(rows))

    # ---- captions via OCR every 0.2 s
    captions = []
    if do_ocr:
        last = None
        for k in range(0, n, ocr_step):
            f = allframes.get(k)
            if f is None: continue
            g = cv2.cvtColor(f, cv2.COLOR_BGR2GRAY)
            g = cv2.resize(g, (g.shape[1] * 2, g.shape[0] * 2))
            tsv = subprocess.run(["tesseract", "stdin", "stdout", "--psm", "11", "tsv"], input=cv2.imencode(".png", g)[1].tobytes(),
                                 capture_output=True).stdout.decode(errors="ignore").splitlines()[1:]
            words = []
            for row in tsv:
                c = row.split("\t")
                if len(c) == 12 and c[11].strip() and float(c[10]) > 70 and len(c[11].strip()) > 1:
                    words.append({"t": c[11].strip(), "x": int(c[6]) / 2 / f.shape[1], "y": int(c[7]) / 2 / f.shape[0], "h": int(c[9]) / 2 / f.shape[0]})
            text = " ".join(w["t"] for w in words)
            if text and text != last:
                captions.append({"t": round(k / fps, 2), "text": text,
                                 "y_center": round(float(np.mean([w["y"] + w["h"] / 2 for w in words])), 2),
                                 "text_height": round(float(np.median([w["h"] for w in words])), 3)})
            last = text

    speech = None
    if wmodel:
        from faster_whisper import WhisperModel
        segs, _ = WhisperModel(wmodel, device="cpu", compute_type="int8").transcribe(src, word_timestamps=True)
        speech = [{"start": round(s.start, 2), "end": round(s.end, 2), "text": s.text.strip()} for s in segs]

    durs = [s["seconds"] for s in shots]
    summary = {"duration_s": round(n / fps, 2), "fps": round(fps, 2), "frames": n, "shots": len(shots),
               "avg_shot_s": round(st.mean(durs), 2) if durs else None, "median_shot_s": round(st.median(durs), 2) if durs else None,
               "cuts_per_10s": round(len(shots) / (n / fps) * 10, 1) if n else None,
               "moves": {m: sum(1 for s in shots if (s.get("camera") or {}).get("move") == m) for m in sorted({(s.get("camera") or {}).get("move", "unknown") for s in shots})},
               "avg_brightness": round(st.mean(s["light"]["brightness"] for s in shots if "light" in s), 1) if shots else None}
    data = {"source": os.path.basename(src), "info": info, "summary": summary, "shots": shots, "captions": captions, "speech": speech,
            "per_frame": {"diff": [round(x, 2) for x in diffs], "hist_corr": [round(x, 3) for x in hists], "motion": [round(x, 3) for x in motion], "luma": [round(x, 1) for x in lum]}}
    json.dump(data, open(os.path.join(out, "data.json"), "w"))

    L = [f"# Reference: {os.path.basename(src)}", "",
         f"- **Length:** {summary['duration_s']} s at {summary['fps']} fps ({n} frames analysed){'; cropped ' + str(crop) if crop else ''}",
         f"- **Shots:** {summary['shots']} | avg {summary['avg_shot_s']} s | median {summary['median_shot_s']} s | {summary['cuts_per_10s']} cuts per 10 s",
         f"- **Camera moves:** {summary['moves']}", f"- **Average brightness:** {summary['avg_brightness']} / 255", "",
         "## Shots", "| # | start | len (s) | camera | zoom % | brightness | contrast | sat | top colours |", "|---|---|---|---|---|---|---|---|---|"]
    for s in shots:
        c = s.get("camera") or {}; l = s.get("light", {})
        L.append(f"| {s['shot']} | {s['start_s']} | {s['seconds']} | {c.get('move', '?')} | {c.get('zoom_pct', '')} | {l.get('brightness', '')} | {l.get('contrast', '')} | {l.get('saturation', '')} | {' '.join(x['hex'] for x in s.get('colors', [])[:3])} |")
    if captions:
        L += ["", "## On-screen text (OCR, every 0.2 s)", "| t (s) | y position | text |", "|---|---|---|"]
        L += [f"| {c['t']} | {c['y_center']} | {c['text']} |" for c in captions]
    if speech:
        L += ["", "## Narration (speech-to-text)"] + [f"- [{s['start']}–{s['end']}] {s['text']}" for s in speech]
    open(os.path.join(out, "report.md"), "w").write("\n".join(L) + "\n")
    print(f"ANALYSE_OK {src}: {summary}")

if __name__ == "__main__":
    main()
