"""Start RunPod GPU pods for pending queue jobs, wait for results (git branches), fetch, log cost, terminate.

  python -m factory.cloud.up [--jobs N] [--dry-run] [--yes] [--channel what-if-lab] [--branch B] [--run-budget USD]

Exit codes: 0 ok, 1 some video failed, 2 usage/API error, 3 refused by a spending cap.
"""
import argparse, csv, datetime, json, math, os, shlex, shutil, signal, subprocess, sys, tempfile, time

from factory import config, queue
from factory.cloud import runpod

ROOT = config.ROOT
REPO = "https://github.com/seenthebeen13-del/Test-1.git"
RAW = "https://raw.githubusercontent.com/seenthebeen13-del/Test-1"
COST_CSV = os.path.join(ROOT, "logs", "cost.csv")
BENCH_CSV = os.path.join(ROOT, "logs", "bench.csv")
COST_COLS = ["date", "run_id", "pod_id", "gpu", "cloud", "usd_per_h", "minutes", "usd", "jobs", "video_ids", "usd_per_video"]
BENCH_COLS = ["date", "run_id", "gpu", "cloud", "video_id", "shot", "kind", "seconds_per_frame", "samples", "resolution", "device"]
MIN_MINUTES = 30          # a pod needs ~15 min to set up; below this a run is pointless
POLL_S = 60
GRACE_MIN = 10


def git(*a, check=False):
    return subprocess.run(["git", "-C", ROOT, *a], capture_output=True, text=True, check=check)


def mtd_spend():
    if not os.path.exists(COST_CSV):
        return 0.0
    ym = datetime.date.today().strftime("%Y-%m")
    tot = 0.0
    for r in csv.DictReader(open(COST_CSV)):
        if (r.get("date") or "").startswith(ym):
            try:
                tot += float(r["usd"])
            except (ValueError, KeyError, TypeError):
                pass
    return tot


def append_csv(path, cols, rows):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    new = not os.path.exists(path)
    with open(path, "a", newline="") as f:
        w = csv.DictWriter(f, cols)
        if new:
            w.writeheader()
        w.writerows(rows)


def price_of(prices, gpu_id, cloud):
    p = (prices.get(gpu_id) or {}).get("secure" if cloud == "SECURE" else "community")
    return float(p) if p else None


def video_id(script):
    return os.path.basename(os.path.dirname(script)) or os.path.splitext(os.path.basename(script))[0]


def docker_args(branch):
    cmd = (f"(command -v curl >/dev/null || (apt-get update -qq && apt-get install -y -qq curl ca-certificates)) && "
           f"curl -fsSL {RAW}/{branch}/factory/cloud/pod_entry.sh | bash")
    return f"bash -c {shlex.quote(cmd)}"


def fetch_branch(ref, dest_tmp):
    """Fetch results branch into a temp dir. Returns dir or None when absent."""
    if not git("ls-remote", "--heads", REPO, ref).stdout.strip():
        return None
    r = git("fetch", "-q", REPO, f"+refs/heads/{ref}:refs/remotes/{ref}")
    if r.returncode:
        return None
    tar = subprocess.run(["git", "-C", ROOT, "archive", f"refs/remotes/{ref}"], capture_output=True)
    if tar.returncode:
        return None
    subprocess.run(["tar", "-x", "-C", dest_tmp], input=tar.stdout, check=True)
    return dest_tmp


def ingest(ref, run_id, idx, pod_jobs, meta):
    """Fetch a finished pod's results into out/<channel>/<id>/ and logs/runs/<run_id>/pod<idx>/. Returns per-job status dict."""
    tmp = tempfile.mkdtemp(prefix="factory-res-")
    try:
        if not fetch_branch(ref, tmp):
            return None
        rundir = os.path.join(ROOT, "logs", "runs", run_id, f"pod{idx}")
        os.makedirs(rundir, exist_ok=True)
        for f in ("STATUS", "bench.json", "jobs.json", "log.txt"):
            if os.path.exists(os.path.join(tmp, f)):
                shutil.copy(os.path.join(tmp, f), rundir)
        if os.path.isdir(os.path.join(tmp, "out")):
            shutil.copytree(os.path.join(tmp, "out"), os.path.join(ROOT, "out"), dirs_exist_ok=True)
        jobs_status = {}
        try:
            jobs_status = json.load(open(os.path.join(tmp, "jobs.json")))
        except Exception:
            pass
        res = {}
        for j in pod_jobs:
            vid = video_id(j["script"])
            vp = os.path.join(ROOT, "out", j["channel"], vid, "video.mp4")
            res[j["job_id"]] = bool(jobs_status.get(vid, "ok" if os.path.exists(vp) else "failed") in ("ok", True)) and os.path.exists(vp)
        try:
            b = json.load(open(os.path.join(tmp, "bench.json")))
            rows = []
            for r in b.get("rows", []):
                rows.append({"date": datetime.date.today().isoformat(), "run_id": run_id, "gpu": meta["gpu"], "cloud": meta["cloud"],
                             "video_id": r.get("video_id", ""), "shot": r.get("shot", ""), "kind": r.get("kind", ""),
                             "seconds_per_frame": r.get("seconds_per_frame", ""), "samples": r.get("samples", ""),
                             "resolution": r.get("resolution", ""), "device": r.get("device", "")})
            if rows:
                append_csv(BENCH_CSV, BENCH_COLS, rows)
        except Exception:
            pass
        return res
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="factory.cloud.up")
    ap.add_argument("--jobs", type=int, help="max number of pending jobs to take")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--yes", action="store_true")
    ap.add_argument("--channel", default="what-if-lab")
    ap.add_argument("--branch", default=None)
    ap.add_argument("--run-budget", type=float, help="USD cap for this run (<= channel per_run_usd)")
    n = ap.parse_args(argv)

    cfg = config.load(n.channel)["cloud_gpu"]
    branch = n.branch or git("rev-parse", "--abbrev-ref", "HEAD").stdout.strip()
    pending = queue.list_jobs("pending", channel=n.channel)
    if n.jobs:
        pending = pending[:n.jobs]
    if not pending:
        print("No pending jobs for channel", n.channel); return 0

    budget = min(n.run_budget if n.run_budget is not None else cfg["per_run_usd"], cfg["per_run_usd"])
    if n.run_budget is not None and n.run_budget > cfg["per_run_usd"]:
        print(f"REFUSED: --run-budget {n.run_budget} exceeds per_run_usd {cfg['per_run_usd']}"); return 3
    month = mtd_spend()
    left_month = cfg["per_month_usd"] - month
    if left_month <= 0:
        print(f"REFUSED: month-to-date ${month:.2f} already at monthly cap ${cfg['per_month_usd']:.2f}"); return 3
    budget = min(budget, left_month)

    try:
        prices = runpod.gpu_prices()
    except runpod.RunPodError as e:
        print("ERROR:", e); return 2
    prefs = [(p["id"], p["cloud"], price_of(prices, p["id"], p["cloud"])) for p in cfg["gpu_preference"]]
    prefs = [p for p in prefs if p[2]]
    if not prefs:
        print("ERROR: no gpu_preference entry has a live price"); return 2
    pods_n = min(cfg["max_pods"], len(pending))
    gpu0, cloud0, price0 = prefs[0]
    per_pod_budget = budget / pods_n
    minutes = min(cfg["max_minutes"], math.floor(per_pod_budget / price0 * 60))
    worst = pods_n * minutes * price0 / 60
    print(f"Plan: {len(pending)} job(s) on {pods_n} pod(s), branch {branch}")
    print(f"  first choice {gpu0} ({cloud0}) ${price0:.2f}/h; minute cap {minutes}; worst case ${worst:.2f} "
          f"(run budget ${budget:.2f}, month-to-date ${month:.2f}/{cfg['per_month_usd']:.2f})")
    for i, p in enumerate(prefs):
        print(f"  pref {i}: {p[0]} {p[1]} ${p[2]:.2f}/h")
    for j in pending:
        print(f"  job {j['job_id']}  {j['script']}  [{j['profile']}]")
    if minutes < MIN_MINUTES:
        print(f"REFUSED: budget allows only {minutes} min per pod (< {MIN_MINUTES}); raise per_run_usd/per_month_usd or reduce pods"); return 3
    if worst + month > cfg["per_month_usd"] + 1e-9:
        print("REFUSED: worst case would exceed the monthly cap"); return 3
    try:
        bal = runpod.balance()
        print(f"  RunPod balance ${bal:.2f}")
    except runpod.RunPodError as e:
        bal = None
        print(f"  (could not read balance: {e})")
    if bal is not None and bal < min(worst, price0 * 0.5):
        print("REFUSED: RunPod balance is too low for this run. The owner must add funds in the RunPod console "
              "(Billing). Nothing was started."); return 4
    if n.dry_run:
        print("(dry run: nothing deployed)"); return 0
    if not git("ls-remote", "--heads", REPO, branch).stdout.strip():
        print(f"ERROR: branch {branch} is not on GitHub (pods clone it); push it first"); return 2
    if not n.yes and input("Start pods (costs money)? [y/N] ").strip().lower() != "y":
        print("cancelled"); return 2

    run_id = time.strftime("%Y%m%d-%H%M%S")
    claimed = [queue.claim(j["job_id"]) for j in pending]
    claimed = [j for j in claimed if j]
    assign = [[] for _ in range(pods_n)]
    for k, j in enumerate(claimed):
        assign[k % pods_n].append(j)
    pods = []            # dicts: idx, id, jobs, t0, gpu, cloud, price, minutes, done, res
    deadline_min = lambda m: max(m - 12, 5)

    def stop(*_):
        raise KeyboardInterrupt
    signal.signal(signal.SIGTERM, stop)
    t_run = time.time()
    summary = []
    try:
        for idx, jobs in enumerate(assign):
            if not jobs:
                continue
            placed = None
            for gid, cloud, price in prefs:
                mins = min(cfg["max_minutes"], math.floor(per_pod_budget / price * 60))
                if mins < MIN_MINUTES:
                    continue
                env = {"JOBS": " ".join(j["script"] for j in jobs), "RUN_ID": run_id, "POD_INDEX": str(idx),
                       "REPO_BRANCH": branch, "MAX_MINUTES": str(mins), "PROFILE": jobs[0]["profile"],
                       "FACTORY_DEADLINE_MIN": str(deadline_min(mins)),
                       "GH_TOKEN": "{{ RUNPOD_SECRET_github_token }}", "NVIDIA_DRIVER_CAPABILITIES": "all"}
                try:
                    pod = runpod.deploy(f"factory-{run_id}-{idx}", cfg["image"], gid, cloud, cfg["container_disk_gb"],
                                        env, docker_args(branch))
                except runpod.NoCapacity as e:
                    print(f"  pod {idx}: {gid} {cloud} unavailable, trying next"); continue
                placed = dict(idx=idx, id=pod["id"], jobs=jobs, t0=time.time(), gpu=gid, cloud=cloud,
                              price=float(pod.get("costPerHr") or price), minutes=mins, done=False, res=None, t_end=None)
                pods.append(placed)
                print(f"  pod {idx} {pod['id']} started on {gid} {cloud} ${placed['price']:.2f}/h, cap {mins} min, jobs: "
                      + ", ".join(j["job_id"] for j in jobs), flush=True)
                break
            if not placed:
                print(f"  pod {idx}: no GPU available in any preference; requeueing its jobs")
                for j in jobs:
                    queue.requeue(j["job_id"])
        while any(not p["done"] for p in pods):
            time.sleep(POLL_S)
            for p in pods:
                if p["done"]:
                    continue
                el = (time.time() - p["t0"]) / 60
                ref = f"runpod/{run_id}-{p['idx']}"
                res = ingest(ref, run_id, p["idx"], p["jobs"], p)
                if res is not None:
                    p["res"], p["done"] = res, True
                    print(f"  pod {p['idx']}: results received after {el:.0f} min", flush=True); continue
                try:
                    st = runpod.get_pod(p["id"])
                except runpod.RunPodError as e:
                    print("  (status check failed:", e, ")"); st = {"desiredStatus": "?"}
                state = st.get("desiredStatus", "?") if st else "TERMINATED"
                print(f"  pod {p['idx']}: {el:.0f} min, {state}", flush=True)
                if state in ("EXITED", "TERMINATED"):
                    p["res"] = ingest(ref, run_id, p["idx"], p["jobs"], p) or {j["job_id"]: False for j in p["jobs"]}
                    p["done"] = True; print(f"  pod {p['idx']}: ended")
                elif el > p["minutes"] + GRACE_MIN:
                    print(f"  pod {p['idx']}: past cap + {GRACE_MIN} min, giving up"); p["res"] = {j["job_id"]: False for j in p["jobs"]}; p["done"] = True
            for p in pods:
                if p["done"] and p["t_end"] is None:
                    try:
                        runpod.terminate(p["id"])
                    except runpod.RunPodError as e:
                        print("  terminate error:", e)
                    p["t_end"] = time.time()
    except KeyboardInterrupt:
        print("Interrupted; terminating pods")
    finally:
        for p in pods:
            if p["t_end"] is None:
                for _ in range(3):
                    try:
                        runpod.terminate(p["id"]); break
                    except runpod.RunPodError as e:
                        print("  terminate retry:", e); time.sleep(3)
                p["t_end"] = time.time()
        ids = {p["id"] for p in pods}
        for _ in range(5):
            try:
                alive = [x for x in runpod.list_pods() if x["id"] in ids]
            except runpod.RunPodError:
                alive = []
            if not alive:
                break
            for x in alive:
                try: runpod.terminate(x["id"])
                except runpod.RunPodError: pass
            time.sleep(5)
        else:
            print("WARNING: pods may still be running:", [x["id"] for x in alive], "- run factory/cloud/down.sh")

        rows, total, bad = [], 0.0, 0
        for p in pods:
            mins = (p["t_end"] - p["t0"]) / 60
            usd = mins / 60 * p["price"]
            total += usd
            res = p["res"] or {j["job_id"]: False for j in p["jobs"]}
            vids = [video_id(j["script"]) for j in p["jobs"]]
            nok = sum(1 for v in res.values() if v)
            rows.append({"date": datetime.date.today().isoformat(), "run_id": run_id, "pod_id": p["id"], "gpu": p["gpu"],
                         "cloud": p["cloud"], "usd_per_h": f"{p['price']:.3f}", "minutes": f"{mins:.1f}", "usd": f"{usd:.3f}",
                         "jobs": len(p["jobs"]), "video_ids": " ".join(vids),
                         "usd_per_video": f"{usd / nok:.3f}" if nok else ""})
            for j in p["jobs"]:
                ok = bool(res.get(j["job_id"]))
                queue.complete(j, ok, {"run_id": run_id, "pod": p["id"], "gpu": p["gpu"], "out": f"out/{j['channel']}/{video_id(j['script'])}"})
                bad += not ok
                summary.append((video_id(j["script"]), "OK" if ok else "FAILED", mins, usd / len(p["jobs"])))
        if rows:
            append_csv(COST_CSV, COST_COLS, rows)
        os.makedirs(os.path.join(ROOT, "logs", "runs"), exist_ok=True)
        json.dump({"run_id": run_id, "branch": branch, "total_usd": round(total, 3), "pods": rows,
                   "videos": [dict(zip(("video", "status", "minutes", "usd"), s)) for s in summary]},
                  open(os.path.join(ROOT, "logs", "runs", f"{run_id}.json"), "w"), indent=1)
        print("\nSummary")
        for v, s, m, u in summary:
            print(f"  {v:36s} {s:7s} {m:5.1f} min  ${u:.2f}")
        print(f"  run total ${total:.2f}; month-to-date ${mtd_spend():.2f} / ${cfg['per_month_usd']:.2f}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
