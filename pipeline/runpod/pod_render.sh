#!/usr/bin/env bash
# Runs INSIDE a RunPod GPU pod (started by runpod_job.py). Renders Shorts with Cycles on the pod's GPU,
# pushes the results to a branch of its own on GitHub, then deletes the pod so billing stops.
#
# Env (set by runpod_job.py):
#   SPECS            space-separated spec paths, e.g. "pipeline/specs/every-level-stories/eli_first_paycheck.json"
#   RUN_ID           name of this run; results go to branch runpod/<RUN_ID>
#   REPO_BRANCH      branch of the repo to render from
#   GH_TOKEN         GitHub token that can push to the repo (from RunPod secret github_token; never in this repo)
#   CYCLES_SAMPLES   optional, default from the spec / render_still.py (256)
#   MAX_MINUTES      hard time limit for the whole job (default 120)
#   BLENDER_VERSION  default 4.2.3 (LTS)
set -uo pipefail
REPO_URL="github.com/seenthebeen13-del/Test-1.git"
MARK=/workspace/.runpod_job_done          # survives a container restart, so a finished job is never re-run
LOG=/tmp/pod_render.log
mkdir -p /workspace; exec > >(tee -a "$LOG") 2>&1
log() { echo "[pod $(date -u +%H:%M:%S)] $*"; }

self_delete() {                           # best effort; runpod_job.py also deletes the pod when it sees the results
  [ -n "${RUNPOD_POD_ID:-}" ] || return 0
  if [ -n "${RUNPOD_API_KEY:-}" ]; then
    curl -fsS https://api.runpod.io/graphql -H "Authorization: Bearer $RUNPOD_API_KEY" -H "Content-Type: application/json" \
      -d "{\"query\":\"mutation { podTerminate(input: {podId: \\\"$RUNPOD_POD_ID\\\"}) }\"}" && return 0
  fi
  command -v runpodctl >/dev/null && runpodctl remove pod "$RUNPOD_POD_ID"
}

if [ -f "$MARK" ]; then log "job already finished; waiting to be deleted"; self_delete; sleep infinity; fi

push_results() {                          # always runs, success or failure, so the log comes back either way
  local status=$1 R=/tmp/results
  rm -rf "$R"; mkdir -p "$R"
  cp "$LOG" "$R/pod_render.log" 2>/dev/null
  nvidia-smi > "$R/nvidia-smi.txt" 2>&1
  echo "$status" > "$R/STATUS"
  if [ -d /work/repo/pipeline/out ]; then cp -r /work/repo/pipeline/out "$R/out"; fi
  if [ -d /work/repo/pipeline/build ]; then        # stills as high-quality JPEG (PNG at 2160x3840 is ~10x bigger)
    find /work/repo/pipeline/build -name 's*.png' | while read -r f; do
      d="$R/stills/${f#/work/repo/pipeline/build/}"; mkdir -p "$(dirname "$d")"
      ffmpeg -v error -y -i "$f" -q:v 2 "${d%.png}.jpg"
    done
  fi
  cd "$R" && git init -q -b "runpod/$RUN_ID" && git add -A \
    && git -c user.name="RunPod render" -c user.email="runpod@localhost" commit -qm "RunPod render $RUN_ID: $status" \
    && git push -q "https://x-access-token:${GH_TOKEN}@${REPO_URL}" "HEAD:refs/heads/runpod/$RUN_ID" \
    && log "results pushed to branch runpod/$RUN_ID" || log "PUSH FAILED (check the RunPod secret github_token)"
}

main() {
  export DEBIAN_FRONTEND=noninteractive
  log "installing tools"
  apt-get update -qq && apt-get install -y -qq git curl xz-utils xvfb ffmpeg python3 fonts-dejavu-core \
    libxi6 libxxf86vm1 libxfixes3 libxrender1 libxkbcommon0 libsm6 libice6 libgl1 libegl1 >/dev/null || return 1
  local BV=${BLENDER_VERSION:-4.2.3}
  log "downloading Blender $BV"
  curl -fsSL "https://download.blender.org/release/Blender${BV%.*}/blender-$BV-linux-x64.tar.xz" | tar -xJ -C /opt || return 1
  ln -sf "/opt/blender-$BV-linux-x64/blender" /usr/local/bin/blender
  log "cloning ${REPO_BRANCH}"
  git clone -q --depth 1 -b "$REPO_BRANCH" "https://$REPO_URL" /work/repo || return 1
  cd /work/repo
  export ENGINE=cycles
  local fails=0
  for spec in $SPECS; do
    local id; id=$(python3 -c "import json;print(json.load(open('$spec'))['id'])")
    log "== $id"; local t=$SECONDS
    if [ -d "pipeline/voices/$id" ]; then          # real voice lines exist: make the finished Short here
      pipeline/make_short.sh "$spec" files "pipeline/voices/$id" || fails=$((fails+1))
    else                                           # no voice files on the pod: stills only, assembled in the cloud session
      STILLS_ONLY=1 pipeline/make_short.sh "$spec" || fails=$((fails+1))
    fi
    log "== $id took $((SECONDS-t)) s"
  done
  return $fails
}

timeout "$(( ${MAX_MINUTES:-120} * 60 ))" bash -c "$(declare -f log main); main"; rc=$?
case $rc in 0) st=OK ;; 124) st="TIMED_OUT after ${MAX_MINUTES:-120} min" ;; *) st="FAILED (exit $rc)" ;; esac
log "job $st"
push_results "$st"
touch "$MARK"
self_delete
sleep infinity                             # never exit: RunPod would restart the container and bill for it
