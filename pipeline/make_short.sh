#!/usr/bin/env bash
# One command: spec -> stills -> narration -> finished Short.
#   pipeline/make_short.sh pipeline/specs/<channel>/<id>.json [voice-provider] [files-dir]
# Stills already rendered are reused, so re-running after a script tweak is fast.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
SPEC="$(cd "$(dirname "$1")" && pwd)/$(basename "$1")"
PROVIDER="${2:-}"; FILES="${3:-}"
ID=$(python3 -c "import json;print(json.load(open('$SPEC'))['id'])")
CH=$(python3 -c "import json;print(json.load(open('$SPEC'))['channel'])")
N=$(python3 -c "import json;print(len(json.load(open('$SPEC'))['shots']))")
WORK="${WORK_DIR:-$HERE/build}/$CH/$ID"; mkdir -p "$WORK/stills" "$WORK/voice"
OUT_DIR="$HERE/out/$CH"; mkdir -p "$OUT_DIR"

echo "== $ID: $N shots"
for i in $(seq 1 "$N"); do
  [ -s "$WORK/stills/s$i.png" ] && continue
  xvfb-run -a -s "-screen 0 1920x1080x24" blender -b --factory-startup -P "$HERE/blender/render_still.py" -- "$SPEC" "$i" "$WORK/stills/s$i.png" 2>&1 \
    | grep -E "RENDER_OK|rror:" | grep -v "^WARN" || true
done
[ -n "${STILLS_ONLY:-}" ] && { echo "== stills only: $WORK/stills"; exit 0; }
ARGS=("$SPEC" "$WORK/voice"); [ -n "$PROVIDER" ] && ARGS+=(--provider "$PROVIDER"); [ -n "$FILES" ] && ARGS+=(--files-dir "$FILES")
python3 "$HERE/voice.py" "${ARGS[@]}"
python3 "$HERE/assemble.py" "$SPEC" "$WORK/stills" "$WORK/voice" "$OUT_DIR/$ID.mp4"
