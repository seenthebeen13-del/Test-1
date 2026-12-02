"""Build one video end to end: script.yaml -> out/<channel>/<id>/{video.mp4, cover.jpg, metadata.json, qa_report.*}.

    python -m factory.build content/what-if-lab/<id>/script.yaml --profile draft|final [--out DIR]
                           [--cpu] [--stills] [--parallel N] [--force-render]

--cpu      run the chosen profile on CPU (OptiX -> OpenImageDenoise)
--stills   render every shot as a still + 2D move (the draft path), even with the final profile
--repackage  only redo cover.jpg + metadata.json from an existing render
--recompose  redo compose + QA + package from cached renders and mix (caption/edit changes)
--retime     re-align caption word timings to the narration (faster-whisper), then recompose
--rerender-lines 1,4  re-render only those lines' shots (current scene code), swap into the timeline, recompose
--reuse-renders [--fresh-lines 2,5]  rebuild voice/timing/audio/edit but keep this video's existing shot renders
           for unchanged shots (after wording or fact fixes); --fresh-lines forces those lines to re-render
--quick    tiny 8-spp renders at 1/4 size: tests the whole pipeline in minutes (never for review)

Steps (factory/CONTRACTS.md): validate script -> pick hook (deterministic) -> TTS per line -> timeline ->
Cycles shots (cached) -> audio mix -> compose 60 fps -> QA (auto re-run once) -> cover + metadata.
"""
import copy, json, os, sys, time

from factory import config as C
from factory import script as S
from factory import render as RN

MOVES_2D = {"push_in": "push_in", "pull_out": "pull_out", "drift_up": "drift_up", "drift_down": "drift_down",
            "crane_down": "drift_down", "orbit_left": "slide_left", "orbit_right": "slide_right",
            "slide_left": "slide_left", "slide_right": "slide_right"}
AMOUNT_2D = {"push_in": 0.12, "pull_out": 0.12, "drift_up": 0.05, "drift_down": 0.05,
             "slide_left": 0.06, "slide_right": 0.06}


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def pick_moves(lines, cfg, rng, two_d):
    """Resolve 'auto' moves and guarantee no move type repeats back to back (after 2D mapping)."""
    pool = cfg["style"]["camera"]["moves"]
    out, prev = [], None
    for l in lines:
        m = l["shot"].get("move", "auto")
        if m == "auto" or m not in MOVES_2D:
            m = rng.choice(pool)
        key = MOVES_2D[m] if two_d else m
        if key == prev:
            alts = [x for x in pool if (MOVES_2D[x] if two_d else x) != prev]
            m = alts[rng.randrange(len(alts))]
            key = MOVES_2D[m] if two_d else m
        out.append(m)
        prev = key
    return out


def word_timing(text_on, spoken, wav, vs, ve, cfg):
    """Real word onsets from the narration (faster-whisper) when the caption text is the spoken text."""
    from factory import captions
    if cfg["captions"].get("align", "whisper") == "whisper" and text_on == spoken:
        try:
            from factory import align
            return align.align_line(wav, spoken, vs, ve)
        except ImportError:
            pass
    return captions.word_times(text_on, vs, ve)


def make_timeline(s, lines, tts, cfg, style, video_id):
    v = cfg["video"]
    fps = v["fps"]
    t = 0.0
    out_lines, shots = [], []
    for i, (l, a) in enumerate(zip(lines, tts)):
        gap = v["hook_gap_s"] if l.get("hook") else v["line_gap_s"]
        slot = max(a["dur"] + gap, v["min_shot_s"])
        if i == len(lines) - 1:
            slot += v["tail_s"]
        start = round(t * fps) / fps
        end = round((t + slot) * fps) / fps
        vs, ve = start, start + a["dur"]
        text_on = l.get("onscreen") or l["text"]
        out_lines.append({"i": i, "text": l["text"], "onscreen": text_on, "start": start, "end": end,
                          "voice_start": vs, "voice_end": ve, "wav": a["wav"],
                          "words": word_timing(text_on, l["text"], a["wav"], vs, ve, cfg),
                          "label": l.get("label"), "hook": bool(l.get("hook")),
                          "warn": None if l.get("checked") else l.get("warn")})
        t += slot
    frames = int(round(t * fps))
    duration = frames / fps
    out_lines[-1]["end"] = duration
    n_hook = int(s.get("hook_lines", 2))
    return {"video_id": video_id, "channel": s["channel"], "fps": fps, "width": v["width"], "height": v["height"],
            "duration": duration, "frames": frames, "lines": out_lines, "shots": shots,
            "cuts": [l["start"] for l in out_lines[1:]],
            "label_times": [l["start"] + 0.05 for l in out_lines if l["label"]],
            "hook_end": out_lines[n_hook - 1]["end"], "seed": style["video_seed"], "palette": style["palette"]}


def borrow_shots(lines, channel):
    """Bundles: a line whose shot is {from: "<video_id>:<n>"} reuses shot n (1-based) of that video's final render
    (out/<channel>/<id>-final, else out/<channel>/<id>). Fills the line's scene/params from the source timeline and
    returns {line index: reused render entry} for the render step. Needs the source stills on disk."""
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    cache, out = {}, {}
    for i, l in enumerate(lines):
        ref = (l.get("shot") or {}).get("from")
        if not ref:
            continue
        vid, n = ref.rsplit(":", 1)
        if vid not in cache:
            for d in (vid + "-final", vid):
                tp = C.path("out", channel, d, "timeline.json")
                if os.path.exists(tp):
                    cache[vid] = json.load(open(tp))
                    break
            else:
                raise SystemExit(f"line {i + 1}: no timeline for {vid} (build it first)")
        sh = cache[vid]["shots"][int(n) - 1]
        src = sh["src"]
        if src.startswith("/workspace/repo/"):
            src = os.path.join(root, src[len("/workspace/repo/"):])
        if not os.path.exists(src):
            raise SystemExit(f"line {i + 1}: borrowed render missing: {src}")
        if sh["kind"] != "still":
            raise SystemExit(f"line {i + 1}: {ref} is a {sh['kind']} shot; only stills can be borrowed")
        l["shot"] = dict(l["shot"], scene=sh["scene"], params=sh.get("params", {}))
        out[i] = {"kind": "still", "src": src, "nframes": 1, "cached": True, "render": dict(sh.get("render") or {})}
    return out


def build(script_path, profile="draft", out=None, cpu=False, stills=False, parallel=None, force_render=False,
          quick=False, reuse=False, fresh_lines=()):
    t_all = time.time()
    s = S.load(script_path)
    cfg = C.load(s["channel"])
    vid = s["id"]
    out = out or C.path("out", s["channel"], vid)
    os.makedirs(out, exist_ok=True)
    report = {"video_id": vid, "profile": profile, "started": time.strftime("%Y-%m-%dT%H:%M:%S"), "steps": {}}

    # 1. script
    err, warn = S.validate(s, cfg)
    if err:
        raise SystemExit("script errors:\n  " + "\n  ".join(err))
    best, scored = S.pick_hook(s)
    lines = S.apply_hook(s, best["index"])
    log(f"{vid}: hook {best['index']} ({best['total']} {best['band']}, {best['formula']}): {best['hook']}")
    for w in warn:
        log("  " + w)
    borrowed = borrow_shots(lines, s["channel"])
    if borrowed:
        log(f"  borrowing {len(borrowed)} rendered shots from other videos")

    # 2. voice (cached per line)
    from factory import tts
    t0 = time.time()
    vc = cfg["voice"]
    tts_res = [tts.synth_line(l["text"], vc["voice"], vc["speed"]) for l in lines]
    report["steps"]["tts_s"] = round(time.time() - t0, 1)

    # 3. timeline
    style = C.video_style(cfg, vid)
    tl = make_timeline(s, lines, tts_res, cfg, style, vid)
    log(f"  timeline {tl['duration']:.2f}s, {tl['frames']} frames, {len(lines)} lines")

    # 4. Cycles shots
    prof = copy.deepcopy(cfg["render"]["profiles"][profile])
    if cpu:
        prof["device"] = "CPU"
        if prof.get("denoiser") == "OPTIX":
            prof["denoiser"] = "OPENIMAGEDENOISE"
    if quick:      # pipeline smoke test: tiny, noisy renders (never for review or posting)
        prof.update(samples=8, oversize=0.25, adaptive_threshold=0.1)
    native_mode = prof.get("motion_mode") == "native" and not stills
    rng = C.rng_for(style["seed"], vid, "moves")
    moves = pick_moves(lines, cfg, rng, two_d=not native_mode)
    deadline = float(os.environ.get("FACTORY_DEADLINE", "0") or 0)
    jobs = []
    for i, (l, ln, mv) in enumerate(zip(lines, tl["lines"], moves)):
        sh = l["shot"]
        native = native_mode and sh.get("motion", "native") != "still"
        nfr = int(round((ln["end"] - ln["start"]) * tl["fps"])) if native else 1
        jobs.append({"scene": sh["scene"], "params": sh.get("params", {}), "style": style,
                     "seed": C.seed_for(style["seed"], vid, i, sh["scene"]), "profile": prof,
                     "width": tl["width"], "height": tl["height"], "fps": tl["fps"], "frames": nfr,
                     "move": {"type": mv, "amount": 1.0} if native else None,
                     "quality": "final" if profile == "final" else "draft", "threads": 0})
    # --reuse-renders: keep this video's existing shot renders where the shot itself did not change (same scene and,
    # when recorded, same params), e.g. after a wording/fact fix that only changes the voice and timing.
    reused = dict(borrowed)
    old_p = os.path.join(out, "timeline.json")
    if reuse and os.path.exists(old_p):
        old = json.load(open(old_p))
        if len(old.get("shots", [])) == len(jobs):
            for i, (osh, j) in enumerate(zip(old["shots"], jobs)):
                same = osh.get("scene") == j["scene"] and ("params" not in osh or osh["params"] == j["params"])
                if i not in borrowed and same and (i + 1) not in fresh_lines and osh.get("kind") == ("still" if j["frames"] <= 1 else "frames") \
                        and os.path.exists(osh["src"]):
                    reused[i] = {"kind": osh["kind"], "src": osh["src"], "nframes": osh["nframes"], "cached": True,
                                 "render": dict(osh.get("render") or {})}
        log(f"  reusing {len(reused)} of {len(jobs)} existing shot renders")
    t0 = time.time()
    results = []
    par = parallel or (1 if prof.get("device") == "GPU" else 2)
    if reused:
        todo = [j for i, j in enumerate(jobs) if i not in reused]
        for j in todo:
            j["threads"] = max(1, (os.cpu_count() or 4) // par)
        done = iter(RN.render_many(todo, parallel=par, log=log) if todo else [])
        results = [reused[i] if i in reused else next(done) for i in range(len(jobs))]
    elif par > 1 and not deadline:
        for j in jobs:
            j["threads"] = max(1, (os.cpu_count() or 4) // par)
        results = RN.render_many(jobs, parallel=par, log=log)
    else:
        spf = None
        for i, j in enumerate(jobs):
            if deadline and j["frames"] > 1 and spf:
                remaining = sum(x["frames"] for x in jobs[i:]) * spf + 240
                if time.time() + remaining > deadline:
                    log(f"  deadline: shot {i}+ fall back to stills + 2D moves")
                    for k in range(i, len(jobs)):
                        jobs[k]["frames"], jobs[k]["move"] = 1, None
            r = RN.render_shot(j, force=force_render, log=log)
            if r["kind"] == "frames" and not r.get("cached"):
                spf = r["render"].get("seconds_per_frame", spf)
            results.append(r)
    report["steps"]["render_s"] = round(time.time() - t0, 1)
    for i, (r, mv, ln) in enumerate(zip(results, moves, tl["lines"])):
        m2 = MOVES_2D[mv]
        tl["shots"].append({"i": i, "line": i, "start": ln["start"], "end": ln["end"], "kind": r["kind"],
                            "src": r["src"], "nframes": r["nframes"],
                            "move": {"type": m2, "amount": AMOUNT_2D[m2]} if r["kind"] == "still" else None,
                            "move3d": mv if r["kind"] == "frames" else None,
                            "punch": bool(ln["hook"]), "scene": jobs[i]["scene"], "params": jobs[i]["params"],
                            "render": {k: r["render"].get(k) for k in ("seconds_per_frame", "device", "samples", "res", "backend")}})
    json.dump(tl, open(os.path.join(out, "timeline.json"), "w"), indent=1)

    # 5. audio + compose + QA (auto re-run once on failure, then flag)
    from factory import audio, compose, qa, package
    qa_res = None
    for attempt in (1, 2):
        t0 = time.time()
        mix = audio.mix(tl, cfg, os.path.join(out, "mix.wav"))
        report["steps"][f"audio_s_{attempt}"] = round(time.time() - t0, 1)
        t0 = time.time()
        comp = compose.render(tl, os.path.join(out, "mix.wav"), os.path.join(out, "video.mp4"), cfg)
        report["steps"][f"compose_s_{attempt}"] = round(time.time() - t0, 1)
        qa_res = qa.run(os.path.join(out, "video.mp4"), tl, cfg, out)
        ok = qa_res.get("pass", qa_res.get("ok", False))
        log(f"  QA attempt {attempt}: {'PASS' if ok else 'FAIL'} {qa_res.get('summary', '')}")
        if ok:
            break
        if attempt == 1:
            log("  re-running audio + compose once (QA failed)")
    report["qa_pass"] = bool(qa_res.get("pass", qa_res.get("ok", False)))

    # 6. package
    cv = s.get("cover", {})
    ci = min(len(tl["shots"]) - 1, max(0, int(cv.get("shot", 1)) - 1))
    first = tl["shots"][ci]
    cover_src = first["src"] if first["kind"] == "still" else os.path.join(first["src"], f"{max(1, first['nframes'] // 2):04d}.png")
    # /yt-package rule: cover text <= 3 words and never repeats the title
    package.cover(cover_src, cv.get("text") or s.get("youtube", {}).get("title", s["title"]), tl["palette"],
                  os.path.join(out, "cover.jpg"))
    render_secs = sum((r["render"].get("seconds_total") or 0) for r in results if not r.get("cached"))
    extra = {"profile": profile, "device": results[0]["render"].get("device") if results else None,
             "render_seconds": round(render_secs, 1), "shots_native": sum(1 for r in results if r["kind"] == "frames"),
             "shots_still": sum(1 for r in results if r["kind"] == "still"), "hook_scores": scored,
             "build_seconds": round(time.time() - t_all, 1), "cost_usd": None,
             "notes": "cost_usd is filled by factory.cloud.up for pod renders; local renders cost $0"}
    s_meta = dict(s, hook={"text": best["hook"], "formula": best["formula"], "score": best["total"]})
    package.metadata(s_meta, tl, cfg, qa_res, extra, os.path.join(out, "metadata.json"))
    report.update(extra, finished=time.strftime("%Y-%m-%dT%H:%M:%S"))
    json.dump(report, open(os.path.join(out, "build_report.json"), "w"), indent=1, default=str)
    log(f"{vid}: done in {time.time() - t_all:.0f}s -> {out}  QA {'PASS' if report['qa_pass'] else 'FAIL'}")
    return report


def repackage(script_path, out=None):
    """Redo cover.jpg + metadata.json from an existing render (after a title/hashtag/cover edit)."""
    from factory import package
    s = S.load(script_path)
    cfg = C.load(s["channel"])
    out = out or C.path("out", s["channel"], s["id"])
    tl = json.load(open(os.path.join(out, "timeline.json")))
    qa_res = json.load(open(os.path.join(out, "qa_report.json")))
    rep = json.load(open(os.path.join(out, "build_report.json"))) if os.path.exists(os.path.join(out, "build_report.json")) else {}
    best, scored = S.pick_hook(s)
    cv = s.get("cover", {})
    ci = min(len(tl["shots"]) - 1, max(0, int(cv.get("shot", 1)) - 1))
    sh = tl["shots"][ci]
    src = sh["src"] if sh["kind"] == "still" else os.path.join(sh["src"], f"{max(1, sh['nframes'] // 2):04d}.png")
    package.cover(src, cv.get("text") or s["title"], tl["palette"], os.path.join(out, "cover.jpg"))
    extra = {k: rep.get(k) for k in ("profile", "device", "render_seconds", "shots_native", "shots_still",
                                     "build_seconds", "cost_usd", "notes")}
    extra["hook_scores"] = scored
    package.metadata(dict(s, hook={"text": best["hook"], "formula": best["formula"], "score": best["total"]}),
                     tl, cfg, qa_res, extra, os.path.join(out, "metadata.json"))
    log(f"repackaged {s['id']} -> {out}")


def recompose(script_path, out=None):
    """Re-run compose + QA + package from the cached renders, timeline and mix (after an edit/caption change)."""
    from factory import compose, qa
    s = S.load(script_path)
    cfg = C.load(s["channel"])
    out = out or C.path("out", s["channel"], s["id"])
    tl = json.load(open(os.path.join(out, "timeline.json")))
    compose.render(tl, os.path.join(out, "mix.wav"), os.path.join(out, "video.mp4"), cfg)
    q = qa.run(os.path.join(out, "video.mp4"), tl, cfg, out)
    log(f"recomposed {s['id']}: QA {'PASS' if q.get('pass', q.get('ok')) else 'FAIL'}")
    repackage(script_path, out)


def rerender_lines(script_path, line_nums, profile="draft", out=None, cpu=False):
    """Re-render only the given (1-based) lines' shots with the current scene code + script params, swap them into
    the existing timeline (same timing, same 2D moves) and recompose. For targeted fixes without a full rebuild."""
    s = S.load(script_path)
    cfg = C.load(s["channel"])
    out = out or C.path("out", s["channel"], s["id"])
    p = os.path.join(out, "timeline.json")
    tl = json.load(open(p))
    best, _ = S.pick_hook(s)
    lines = S.apply_hook(s, best["index"])
    style = C.video_style(cfg, s["id"])
    prof = copy.deepcopy(cfg["render"]["profiles"][profile])
    if cpu and prof.get("denoiser") == "OPTIX":
        prof["denoiser"] = "OPENIMAGEDENOISE"
    if cpu:
        prof["device"] = "CPU"
    for k in line_nums:
        i = k - 1
        sh = lines[i]["shot"]
        job = {"scene": sh["scene"], "params": sh.get("params", {}), "style": style,
               "seed": C.seed_for(style["seed"], s["id"], i, sh["scene"]), "profile": prof,
               "width": tl["width"], "height": tl["height"], "fps": tl["fps"], "frames": 1, "move": None,
               "quality": "final" if profile == "final" else "draft", "threads": 0}
        r = RN.render_shot(job, force=True, log=log)
        tl["shots"][i].update(kind=r["kind"], src=r["src"], nframes=r["nframes"], scene=sh["scene"])
        log(f"  line {k}: re-rendered {sh['scene']} {sh.get('params')}")
    json.dump(tl, open(p, "w"), indent=1)
    recompose(script_path, out)


def retime(script_path, out=None):
    """Re-align caption word timings of an existing video to its narration, then recompose."""
    s = S.load(script_path)
    cfg = C.load(s["channel"])
    out = out or C.path("out", s["channel"], s["id"])
    p = os.path.join(out, "timeline.json")
    tl = json.load(open(p))
    for ln in tl["lines"]:
        ln["words"] = word_timing(ln.get("onscreen") or ln["text"], ln["text"], ln["wav"], ln["voice_start"],
                                  ln["voice_end"], cfg)
    json.dump(tl, open(p, "w"), indent=1)
    log(f"retimed {s['id']} captions to the narration")
    recompose(script_path, out)


def main():
    a = sys.argv[1:]
    if not a:
        print(__doc__); sys.exit(1)
    opt = lambda k, d=None: a[a.index(k) + 1] if k in a else d
    if "--repackage" in a:
        repackage(a[0], opt("--out")); return
    if "--recompose" in a:
        recompose(a[0], opt("--out")); return
    if "--retime" in a:
        retime(a[0], opt("--out")); return
    if "--rerender-lines" in a:
        rerender_lines(a[0], [int(x) for x in opt("--rerender-lines").split(",")], opt("--profile", "draft"),
                       opt("--out"), cpu="--cpu" in a); return
    build(a[0], profile=opt("--profile", "draft"), out=opt("--out"), cpu="--cpu" in a, stills="--stills" in a,
          parallel=int(opt("--parallel", 0)) or None, force_render="--force-render" in a, quick="--quick" in a,
          reuse="--reuse-renders" in a,
          fresh_lines=tuple(int(x) for x in opt("--fresh-lines", "").split(",") if x))


if __name__ == "__main__":
    main()
