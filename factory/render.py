"""Shot rendering: one factory.blender_job subprocess per shot, cached by content hash.

Cache key = hash(scene + params + style + profile + size + frames + move + seed + scene-code version), so a
render is reused whenever nothing that affects its pixels changed, and redone when the scene code changes.
"""
import concurrent.futures as cf
import glob, hashlib, json, os, re, subprocess, sys, time

from factory import config as C

_DEP_CACHE = {}


def _scene_deps(module):
    """The scene module plus every factory.scenes module it imports (transitively)."""
    seen, todo = set(), [module]
    while todo:
        m = todo.pop()
        if m in seen:
            continue
        f = C.path("factory", "scenes", m + ".py")
        if not os.path.exists(f):
            continue
        seen.add(m)
        src = open(f).read()
        todo += re.findall(r"from factory\.scenes(?:\.| import )(\w+)", src)
        todo += re.findall(r"from \.(\w+) import", src)
        todo += re.findall(r"import factory\.scenes\.(\w+)", src)
        todo += re.findall(r"import_module\(\s*[\"']factory\.scenes\.(\w+)", src)
    return sorted(seen)


def code_version(scene="test_scene.x"):
    """Hash of the code that can change this shot's pixels: its scene module (+ imported scene modules),
    base.py and blender_job.py. Editing an unrelated scene module no longer invalidates the cache."""
    module = scene.split(".")[0]
    if module not in _DEP_CACHE:
        hsh = hashlib.sha1()
        files = [C.path("factory", "scenes", m + ".py") for m in _scene_deps(module)]
        files += [C.path("factory", "scenes", "base.py"), C.path("factory", "blender_job.py")]
        for f in sorted(set(files)):
            hsh.update(os.path.basename(f).encode())
            hsh.update(open(f, "rb").read())
        _DEP_CACHE[module] = hsh.hexdigest()[:12]
    return _DEP_CACHE[module]


def shot_key(job):
    st = job.get("style", {})
    return C.h(job["scene"], job.get("params", {}), st.get("palette"), st.get("lighting"), job["profile"],
               job["width"], job["height"], job["frames"], job.get("move"), job["seed"], code_version(job["scene"]), n=20)


def cache_dir(job):
    return os.path.join(C.CACHE, "renders", shot_key(job))


def is_done(out, frames):
    if not os.path.exists(os.path.join(out, "DONE")):
        return False
    if frames <= 1:
        return os.path.exists(os.path.join(out, "still.png"))
    return len(glob.glob(os.path.join(out, "frames", "*.png"))) >= frames


def render_shot(job, force=False, timeout=None, log=print):
    """Render (or reuse) one shot. Returns {src, kind, nframes, out, render, cached}."""
    out = cache_dir(job)
    frames = int(job["frames"])
    res = {"out": out, "kind": "still" if frames <= 1 else "frames", "nframes": max(1, frames),
           "src": os.path.join(out, "still.png") if frames <= 1 else os.path.join(out, "frames")}
    if not force and is_done(out, frames):
        res["render"] = json.load(open(os.path.join(out, "render.json")))
        res["cached"] = True
        return res
    os.makedirs(out, exist_ok=True)
    for f in glob.glob(os.path.join(out, "frames", "*.png")):
        os.remove(f)
    job = dict(job, out=out)
    jp = os.path.join(out, "job.json")
    json.dump(job, open(jp, "w"), indent=1)
    t0 = time.time()
    p = subprocess.run([sys.executable, "-m", "factory.blender_job", jp], cwd=C.ROOT, capture_output=True,
                       text=True, timeout=timeout)
    open(os.path.join(out, "blender.log"), "w").write(p.stdout[-20000:] + "\n--- stderr ---\n" + p.stderr[-20000:])
    if p.returncode != 0 or not os.path.exists(os.path.join(out, "render.json")):
        tail = (p.stderr or p.stdout)[-1500:]
        raise RuntimeError(f"render failed for {job['scene']} {job.get('params')}: {tail}")
    open(os.path.join(out, "DONE"), "w").write(str(time.time()))
    res["render"] = json.load(open(os.path.join(out, "render.json")))
    res["cached"] = False
    log(f"  rendered {job['scene']} {res['kind']} x{res['nframes']} in {time.time() - t0:.1f}s "
        f"({res['render'].get('seconds_per_frame')} s/frame, {res['render'].get('device')})")
    return res


def render_many(jobs, parallel=1, log=print, timeout=None):
    """Render jobs (list) with `parallel` workers. Returns results in order."""
    if parallel <= 1:
        return [render_shot(j, log=log, timeout=timeout) for j in jobs]
    with cf.ThreadPoolExecutor(parallel) as ex:
        futs = [ex.submit(render_shot, j, False, timeout, log) for j in jobs]
        return [f.result() for f in futs]
