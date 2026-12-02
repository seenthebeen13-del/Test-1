# Cloud stage (RunPod)

Renders queued videos on rented GPUs. One video job per pod; results come back as git branches.

## Use
```
python -m factory.queue add content/what-if-lab/<id>/script.yaml --profile final
python -m factory.cloud.up --dry-run          # plan, prices, caps; deploys nothing
python -m factory.cloud.up --yes [--jobs N] [--run-budget USD] [--branch B]
factory/cloud/down.sh [--all]                 # emergency: terminate factory-* pods (all pods with --all)
```
The branch must be pushed to GitHub (pods clone it and fetch `pod_entry.sh` from it).

## How it works
`up` takes pending jobs, plans `pods = min(max_pods, jobs)`, and deploys pods `factory-<run_id>-<idx>` trying
`gpu_preference` in order (sold out -> next). Each pod runs `pod_entry.sh`: installs deps (~10-15 min), builds its
videos, pushes outputs to branch `runpod/<run_id>-<idx>`, self-terminates. `up` polls every 60 s, fetches the
results into `out/<channel>/<id>/`, terminates every pod in a `finally` (also on Ctrl-C/SIGTERM) and confirms via
the API. Pod is given up on at its minute cap + 10 min.

## Caps (channels/_defaults.yaml `cloud_gpu`, overridable per channel)
per_run_usd, per_month_usd, max_pods, max_minutes, gpu_preference, image, container_disk_gb. Per-pod minute cap =
min(max_minutes, remaining budget / (pods * $/h)). Exit code 3 = refused by a cap. Month-to-date comes from `logs/cost.csv`.

## Logs
`logs/cost.csv` (real elapsed time x $/h), `logs/bench.csv` (seconds per frame per GPU), `logs/runs/<run_id>.json`,
`logs/runs/<run_id>/pod<i>/` (pod log.txt, STATUS, bench.json). Queue jobs move to queue/done or queue/failed.

## Owner setup
RunPod secret `github_token` (token with push access to this repo): done. `RUNPOD_API_KEY` in the controller env.
Optional later: build `Dockerfile` into a registry image to cut ~10 min of setup per pod.

## Troubleshooting
- No results, pod exited: read `logs/runs/<run_id>/pod<i>/log.txt` if pushed; otherwise the token was unresolved
  (pod log says so) or setup failed; open the pod's logs in the RunPod console.
- Sold out everywhere: add GPUs to `gpu_preference`.
- Always check `factory/cloud/down.sh` output says `remaining pods: none` after a crash.
