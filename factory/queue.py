"""Folder job queue: queue/{pending,running,done,failed}/<job_id>.json (format: factory/CONTRACTS.md)."""
import argparse, datetime, json, os, shutil, socket, subprocess, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
QDIR = os.path.join(ROOT, "queue")
STATES = ("pending", "running", "done", "failed")


def _p(state, job_id=None):
    d = os.path.join(QDIR, state)
    os.makedirs(d, exist_ok=True)
    return os.path.join(d, job_id + ".json") if job_id else d


def now():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _write(path, job):
    tmp = path + ".tmp"
    json.dump(job, open(tmp, "w"), indent=1)
    os.replace(tmp, path)


def add(script, profile="final", channel=None, job_id=None):
    parts = os.path.normpath(script).split(os.sep)
    if not channel:
        try:
            import yaml
            channel = yaml.safe_load(open(script)).get("channel")
        except Exception:
            channel = None
    channel = channel or (parts[1] if len(parts) > 2 and parts[0] == "content" else "what-if-lab")
    vid = parts[-2] if len(parts) >= 2 else os.path.splitext(parts[-1])[0]
    job = {"job_id": job_id or f"{vid}-{profile}", "script": script, "channel": channel, "profile": profile, "created": now()}
    for s in STATES:
        if os.path.exists(_p(s, job["job_id"])) and s in ("pending", "running"):
            raise SystemExit(f"job {job['job_id']} already {s}")
    _write(_p("pending", job["job_id"]), job)
    return job


def list_jobs(state, channel=None, profile=None):
    out = []
    for f in sorted(os.listdir(_p(state))):
        if f.endswith(".json"):
            try:
                j = json.load(open(os.path.join(_p(state), f)))
            except Exception:
                continue
            if (channel is None or j.get("channel") == channel) and (profile is None or j.get("profile") == profile):
                out.append(j)
    return out


def claim(job_id, host=None):
    """Atomic pending -> running. Returns the job or None if someone else got it."""
    try:
        os.rename(_p("pending", job_id), _p("running", job_id))
    except FileNotFoundError:
        return None
    job = json.load(open(_p("running", job_id)))
    job.update(host=host or socket.gethostname(), started_at=now())
    _write(_p("running", job_id), job)
    return job


def complete(job, ok, result=None):
    job = dict(job, finished_at=now(), ok=bool(ok), result=result or {})
    dest = _p("done" if ok else "failed", job["job_id"])
    _write(dest, job)
    try:
        os.remove(_p("running", job["job_id"]))
    except FileNotFoundError:
        pass
    return job


def requeue(job_id):
    """running -> pending (e.g. a pod died before doing anything)."""
    try:
        os.rename(_p("running", job_id), _p("pending", job_id))
    except FileNotFoundError:
        pass


def work(profile=None, once=False, channel=None, poll=10):
    while True:
        did = False
        for j in list_jobs("pending", channel=channel):
            job = claim(j["job_id"])
            if not job:
                continue
            did = True
            prof = profile or job["profile"]
            out = os.path.join("out", job["channel"], os.path.basename(os.path.dirname(job["script"])))
            print(f"[work] {job['job_id']} profile={prof}", flush=True)
            t = time.time()
            r = subprocess.run([sys.executable, "-m", "factory.build", job["script"], "--profile", prof, "--out", out], cwd=ROOT)
            complete(job, r.returncode == 0, {"out": out, "rc": r.returncode, "seconds": round(time.time() - t, 1)})
            print(f"[work] {job['job_id']} -> {'done' if r.returncode == 0 else 'failed'}", flush=True)
            if once:
                return
        if once and not did:
            print("[work] queue empty"); return
        if not did:
            time.sleep(poll)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="factory.queue")
    sp = ap.add_subparsers(dest="cmd", required=True)
    a = sp.add_parser("add"); a.add_argument("script"); a.add_argument("--profile", default="final"); a.add_argument("--channel")
    sp.add_parser("list")
    w = sp.add_parser("work"); w.add_argument("--profile"); w.add_argument("--once", action="store_true"); w.add_argument("--channel")
    n = ap.parse_args(argv)
    if n.cmd == "add":
        j = add(n.script, n.profile, n.channel); print("queued", j["job_id"])
    elif n.cmd == "list":
        for s in STATES:
            for j in list_jobs(s):
                print(f"{s:8s} {j['job_id']:40s} {j['channel']:14s} {j['profile']}")
    else:
        work(n.profile, n.once, n.channel)


if __name__ == "__main__":
    main()
