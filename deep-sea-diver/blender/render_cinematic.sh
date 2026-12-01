#!/usr/bin/env bash
# Render the cold open in the cinematic (EEVEE) look at 30 fps and mux voice, music and captions.
# Usage: render_cinematic.sh <frames_dir> <captions.ass> <voice.mp3> <music.mp3> <out.mp4>
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
FR="$1"; ASS="$2"; VO="$3"; MU="$4"; OUT="$5"
mkdir -p "$FR"
for s in 1 2 3 4; do
  t0=$(date +%s)
  LOOK=cinematic xvfb-run -a -s "-screen 0 1920x1080x24" blender -b --factory-startup -P "$HERE/coldopen.py" -- "$s" "$FR" 2>&1 \
    | grep -E "RENDER_OK|rror:" | grep -v "^WARN" || true
  echo "shot $s done in $(( $(date +%s) - t0 ))s, frames so far: $(ls "$FR"/s*_*.png | wc -l)"
done
FPS=30 "$HERE/finish_with_audio.sh" "$FR" "$ASS" "$VO" "$MU" "$OUT" 8.6
