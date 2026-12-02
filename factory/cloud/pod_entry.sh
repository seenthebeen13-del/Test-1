#!/usr/bin/env bash
# Runs ON a RunPod pod (Ubuntu 22.04 CUDA image, root). Builds the queued videos, pushes outputs to
# branch runpod/<RUN_ID>-<POD_INDEX>, then terminates the pod. Env comes from factory.cloud.up.
set -euo pipefail
mkdir -p /workspace
LOG=/workspace/log.txt
exec > >(tee -a "$LOG") 2>&1
START=$(date +%s)
REPO_SLUG="seenthebeen13-del/Test-1"
MAX_MINUTES=${MAX_MINUTES:-120}
RUN_ID=${RUN_ID:-manual}; POD_INDEX=${POD_INDEX:-0}; PROFILE=${PROFILE:-final}
REPO_BRANCH=${REPO_BRANCH:-main}
log() { echo "[pod $(date -u +%H:%M:%S)] $*" | sed -e "s#${GH_TOKEN:-@@none@@}#***#g"; }

terminate_self() {
  [ -n "${RUNPOD_POD_ID:-}" ] || { log "no RUNPOD_POD_ID; exiting"; return 1; }
  local q="{\"query\":\"mutation { podTerminate(input: {podId: \\\"$RUNPOD_POD_ID\\\"}) }\"}"
  if [ -n "${RUNPOD_API_KEY:-}" ]; then
    curl -fsS -m 30 https://api.runpod.io/graphql -H "Authorization: Bearer $RUNPOD_API_KEY" -H "Content-Type: application/json" -d "$q" >/dev/null 2>&1 && return 0
    curl -fsS -m 30 "https://api.runpod.io/graphql?api_key=$RUNPOD_API_KEY" -H "Content-Type: application/json" -d "$q" >/dev/null 2>&1 && return 0
  fi
  log "self-terminate failed; exiting so the controller sees it"; return 1
}

# restart guard: if this pod's results branch already exists (container restarted after a successful run),
# do not redo (and re-bill) the work: terminate immediately.
if curl -fsS -m 20 -o /dev/null "https://api.github.com/repos/$REPO_SLUG/branches/runpod%2F$RUN_ID-$POD_INDEX" 2>/dev/null; then
  log "results already pushed for $RUN_ID-$POD_INDEX; terminating"; terminate_self; sleep 60; exit 0
fi

# watchdog: hard stop after MAX_MINUTES
( sleep $((MAX_MINUTES * 60)); echo "[watchdog] time limit reached"; terminate_self || kill -9 1 2>/dev/null || true ) &

export DEBIAN_FRONTEND=noninteractive
log "installing packages"
apt-get update -qq
apt-get install -y -qq git curl ca-certificates ffmpeg libx11-6 libxi6 libxxf86vm1 libxfixes3 libxrender1 \
  libxkbcommon0 libsm6 libice6 libgl1 libegl1 libxext6 libxcb1 libbsd0 >/dev/null
log "installing uv + python env"
curl -LsSf https://astral.sh/uv/install.sh | sh >/dev/null
export PATH="$HOME/.local/bin:$HOME/.cargo/bin:$PATH"
uv venv -q -p 3.13 /opt/sv
uv pip install -q --python /opt/sv/bin/python bpy==5.3.0 kokoro-onnx soundfile pyloudnorm numpy pillow scipy pyyaml faster-whisper
mkdir -p /opt/models
B=https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0
curl -fsSL -o /opt/models/kokoro-v1.0.onnx "$B/kokoro-v1.0.onnx"
curl -fsSL -o /opt/models/voices-v1.0.bin "$B/voices-v1.0.bin"
log "cloning $REPO_BRANCH"
git clone -q --depth 1 -b "$REPO_BRANCH" "https://github.com/$REPO_SLUG" /workspace/repo
cd /workspace/repo
nvidia-smi || log "nvidia-smi failed"
export FACTORY_DEADLINE=$(( START + (MAX_MINUTES - 12) * 60 ))
export FACTORY_MODELS=/opt/models

: > /workspace/jobs.tsv
for j in ${JOBS:-}; do
  script="$j"
  if [[ "$j" == queue/* ]]; then script=$(/opt/sv/bin/python -c "import json,sys;print(json.load(open(sys.argv[1]))['script'])" "$j"); fi
  ch=$(echo "$script" | cut -d/ -f2); id=$(basename "$(dirname "$script")")
  log "== build $id ($PROFILE)"; t=$SECONDS
  if /opt/sv/bin/python -m factory.build "$script" --profile "$PROFILE" --out "out/$ch/$id"; then s=ok; else s=failed; fi
  log "== $id $s in $((SECONDS - t)) s"
  printf '%s\t%s\n' "$id" "$s" >> /workspace/jobs.tsv
done

# results
/opt/sv/bin/python - <<'PY'
import glob, json, os
rows = []
for f in glob.glob("cache/renders/*/render.json"):
    try: r = json.load(open(f))
    except Exception: continue
    d = os.path.dirname(f)
    rows.append({"video_id": r.get("video_id", ""), "shot": r.get("shot", os.path.basename(d)),
                 "kind": "frames" if os.path.isdir(os.path.join(d, "frames")) else "still",
                 "seconds_per_frame": r.get("seconds_per_frame", r.get("sec_per_frame", "")),
                 "samples": r.get("samples", ""), "resolution": f"{r.get('width','')}x{r.get('height','')}",
                 "device": r.get("device", "")})
gpu = os.popen("nvidia-smi --query-gpu=name --format=csv,noheader 2>/dev/null | head -1").read().strip()
json.dump({"gpu": gpu, "rows": rows}, open("/workspace/bench.json", "w"), indent=1)
jobs = dict(l.rstrip("\n").split("\t") for l in open("/workspace/jobs.tsv") if "\t" in l)
json.dump(jobs, open("/workspace/jobs.json", "w"))
st = "failed" if not jobs or all(v != "ok" for v in jobs.values()) else ("ok" if all(v == "ok" for v in jobs.values()) else "partial")
open("/workspace/STATUS", "w").write(st + "\n")
PY

R=/workspace/results; rm -rf "$R"; mkdir -p "$R"
for d in out/*/*/; do
  [ -d "$d" ] || continue; mkdir -p "$R/$d"
  for f in video.mp4 cover.jpg metadata.json qa_report.json qa_report.md contact_sheet.jpg timeline.json build_report.json caption_boxes.json; do
    if [ -f "$d$f" ]; then
      if [ "$(stat -c %s "$d$f")" -lt 99000000 ]; then cp "$d$f" "$R/$d$f"; else log "skip $d$f (>95MB)"; fi
    fi
  done
done
cp /workspace/STATUS /workspace/bench.json /workspace/jobs.json "$R/"
log "status: $(cat /workspace/STATUS)"
cp "$LOG" "$R/log.txt"

pushed=0
if [ -z "${GH_TOKEN:-}" ] || [[ "$GH_TOKEN" == *"{{"* ]]; then
  log "GH_TOKEN missing/unresolved (RunPod secret github_token?); results stay in /workspace/out only, NOT pushed"
  mkdir -p /workspace/out && cp -r "$R"/. /workspace/out/
else
  URL="https://x-access-token:${GH_TOKEN}@github.com/$REPO_SLUG.git"
  cd "$R"
  git init -q -b "runpod/$RUN_ID-$POD_INDEX"
  git add -A
  git -c user.name="factory pod" -c user.email="pod@localhost" commit -qm "factory results $RUN_ID-$POD_INDEX"
  for i in 1 2 3 4; do
    if git -c credential.helper= push -q "$URL" "HEAD:refs/heads/runpod/$RUN_ID-$POD_INDEX" 2>&1 | sed "s#$GH_TOKEN#***#g"; then
      if git ls-remote --heads "https://github.com/$REPO_SLUG" "runpod/$RUN_ID-$POD_INDEX" | grep -q .; then pushed=1; break; fi
    fi
    log "push attempt $i failed"; sleep $((i * 15))
  done
  [ "$pushed" = 1 ] && log "results pushed to runpod/$RUN_ID-$POD_INDEX" || log "PUSH FAILED"
fi

terminate_self || exit 1
sleep 120   # termination is asynchronous
exit 0
