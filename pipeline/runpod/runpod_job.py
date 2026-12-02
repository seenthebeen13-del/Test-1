#!/usr/bin/env python3
"""Run Cycles renders on a RunPod GPU, fully hands-off, from a Claude Code cloud session.

  python3 pipeline/runpod/runpod_job.py list                      # your pods and what they cost per hour
  python3 pipeline/runpod/runpod_job.py render <spec.json>... [--gpu "NVIDIA GeForce RTX 4090"] [--samples 256]
                                         [--community] [--max-minutes 120] [--branch <repo branch>] [--yes]
  python3 pipeline/runpod/runpod_job.py fetch <run_id>             # pull a run's results again
  python3 pipeline/runpod/runpod_job.py delete <pod_id>            # stop billing for a pod now

`render` starts a pod that runs pod_render.sh, waits for its results branch (runpod/<run_id>) on GitHub,
copies the results into pipeline/out/runpod/<run_id>/, then deletes the pod and the results branch.

Keys (none of them live in this repo):
  RunPod API key  - saved on the cloud environment as a network secret for api.runpod.io (the proxy adds it),
                    or as the environment variable RUNPOD_API_KEY.
  GitHub token    - saved in RunPod (Settings > Secrets) as `github_token`; only the pod ever reads it.
"""
import json, os, shlex, shutil, subprocess, sys, time, urllib.error, urllib.request

API = "https://api.runpod.io/graphql"
REPO = "https://github.com/seenthebeen13-del/Test-1.git"
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
IMAGE = "nvidia/cuda:12.4.1-base-ubuntu22.04"


def gql(query, variables=None):
    key = os.environ.get("RUNPOD_API_KEY", "placeholder-injected-by-proxy")
    req = urllib.request.Request(API, data=json.dumps({"query": query, "variables": variables or {}}).encode(),
                                 headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            out = json.loads(r.read())
    except urllib.error.HTTPError as e:
        sys.exit(f"RunPod API: HTTP {e.code} {e.read().decode(errors='replace')[:500]}")
    if out.get("errors"):
        sys.exit(f"RunPod API error: {out['errors']}")
    return out["data"]


POD_FIELDS = "id name desiredStatus costPerHr machine { gpuDisplayName }"


def get_pod(pid):
    return gql(f"query($id: String!) {{ pod(input: {{podId: $id}}) {{ {POD_FIELDS} }} }}", {"id": pid}).get("pod") or {}


def terminate(pid):
    gql("mutation($id: String!) { podTerminate(input: {podId: $id}) }", {"id": pid})


def git(*a, check=True):
    return subprocess.run(["git", "-C", ROOT, *a], capture_output=True, text=True, check=check)


def current_branch():
    return git("rev-parse", "--abbrev-ref", "HEAD").stdout.strip()


def cmd_list():
    pods = gql(f"query {{ myself {{ pods {{ {POD_FIELDS} }} }} }}")["myself"]["pods"]
    if not pods:
        print("No pods."); return
    for p in pods:
        print(f"{p['id']}  {(p.get('name') or '')[:30]:30s}  {p.get('desiredStatus','?'):10s}  "
              f"${p.get('costPerHr', '?')}/h  {(p.get('machine') or {}).get('gpuDisplayName', '')}")


def fetch(run_id):
    ref = f"runpod/{run_id}"
    if not git("ls-remote", "--heads", REPO, ref).stdout.strip():
        return None
    git("fetch", "-q", REPO, f"+refs/heads/{ref}:refs/remotes/runpod/{run_id}")
    dest = os.path.join(ROOT, "pipeline", "out", "runpod", run_id)
    shutil.rmtree(dest, ignore_errors=True); os.makedirs(dest)
    tar = subprocess.run(["git", "-C", ROOT, "archive", f"refs/remotes/runpod/{run_id}"], capture_output=True, check=True).stdout
    subprocess.run(["tar", "-x", "-C", dest], input=tar, check=True)
    status = open(os.path.join(dest, "STATUS")).read().strip() if os.path.exists(os.path.join(dest, "STATUS")) else "?"
    return dest, status


def cmd_render(a):
    specs = [x for x in a if x.endswith(".json")]
    opt = lambda k, d=None: a[a.index(k) + 1] if k in a else d
    if not specs:
        sys.exit("give at least one spec .json")
    for s in specs:
        if not os.path.exists(os.path.join(ROOT, s)):
            sys.exit(f"no such spec in the repo: {s}")
    branch = opt("--branch", current_branch())
    if git("ls-remote", "--heads", REPO, branch).stdout.strip() == "":
        sys.exit(f"branch {branch} is not on GitHub yet: push it first (the pod clones from GitHub)")
    run_id = time.strftime("%Y%m%d-%H%M%S")
    gpu = opt("--gpu", "NVIDIA GeForce RTX 4090")
    minutes = int(opt("--max-minutes", "120"))
    env = {"SPECS": " ".join(specs), "RUN_ID": run_id, "REPO_BRANCH": branch, "MAX_MINUTES": str(minutes),
           "GH_TOKEN": "{{ RUNPOD_SECRET_github_token }}", "NVIDIA_DRIVER_CAPABILITIES": "all"}
    if opt("--samples"):
        env["CYCLES_SAMPLES"] = opt("--samples")
    start = ("apt-get update -qq && apt-get install -y -qq curl >/dev/null && "
             f"curl -fsSL https://raw.githubusercontent.com/seenthebeen13-del/Test-1/{branch}/pipeline/runpod/pod_render.sh | bash")
    inp = {"name": f"render-{run_id}", "imageName": IMAGE, "gpuTypeId": gpu, "gpuCount": 1,
           "cloudType": "COMMUNITY" if "--community" in a else "SECURE", "containerDiskInGb": 40, "volumeInGb": 0,
           "env": [{"key": k, "value": v} for k, v in env.items()], "dockerArgs": f"bash -c {shlex.quote(start)}"}
    print(f"Run {run_id}: {len(specs)} Short(s) on 1x {gpu}, branch {branch}, hard limit {minutes} min")
    if "--yes" not in a and input("Start the pod (this costs money while it runs)? [y/N] ").strip().lower() != "y":
        sys.exit("cancelled")
    pod = gql(f"mutation($i: PodFindAndDeployOnDemandInput) {{ podFindAndDeployOnDemand(input: $i) {{ {POD_FIELDS} }} }}",
              {"i": inp})["podFindAndDeployOnDemand"]
    pid = (pod or {}).get("id") or sys.exit(f"no pod id in the reply (that GPU may be sold out; try another --gpu): {pod}")
    print(f"pod {pid} started (${pod.get('costPerHr', '?')}/h). Waiting for results on branch runpod/{run_id} ...")
    t0, res = time.time(), None
    try:
        while time.time() - t0 < (minutes + 15) * 60:
            time.sleep(60)
            res = fetch(run_id)
            if res:
                break
            st = get_pod(pid)
            print(f"  {int((time.time()-t0)/60)} min: pod {st.get('desiredStatus', '?')}", flush=True)
            if (not st or st.get("desiredStatus") in ("TERMINATED", "EXITED")) and not fetch(run_id):
                print("  pod ended without results"); break
    finally:
        try:
            terminate(pid); print(f"pod {pid} deleted (billing stopped)")
        except SystemExit as e:
            print(f"WARNING: could not delete pod {pid}: {e}. Delete it in the RunPod console!")
    if not res:
        sys.exit(f"no results after {int((time.time()-t0)/60)} min")
    dest, status = res
    git("push", "-q", REPO, "--delete", f"runpod/{run_id}", check=False)
    print(f"RESULT {status}: {dest}  ({int((time.time()-t0)/60)} min incl. setup)")
    for root, _, files in os.walk(dest):
        for f in files:
            if f.endswith(".mp4"):
                print("  video:", os.path.join(root, f))


def main():
    a = sys.argv[1:]
    if not a or a[0] in ("-h", "--help"):
        print(__doc__); return
    if a[0] == "list":
        cmd_list()
    elif a[0] == "render":
        cmd_render(a[1:])
    elif a[0] == "fetch":
        print(fetch(a[1]) or "no results branch for that run")
    elif a[0] == "delete":
        terminate(a[1]); print("deleted", a[1])
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
