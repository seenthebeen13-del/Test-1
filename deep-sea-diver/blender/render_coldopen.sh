#!/usr/bin/env bash
# Render the cold open (shots 1-4) and assemble an MP4 with burned-in captions.
# Usage: render_coldopen.sh <frames_dir> <out.mp4>
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
FR="$1"; OUTMP4="$2"
mkdir -p "$FR"
for s in 1 2 3 4; do
  t0=$(date +%s)
  xvfb-run -a blender -b --factory-startup -P "$HERE/coldopen.py" -- "$s" "$FR" 2>&1 | grep -E "RENDER_OK|rror:" || true
  echo "shot $s: $(( $(date +%s) - t0 ))s"
done
python3 "$HERE/make_ass.py" "$HERE/../script/captions_v3.srt" 11.1 "$FR/captions.ass"
ls "$FR"/s*_*.png | sort -V | sed "s/^/file '/; s/$/'/" > "$FR/list.txt"
ffmpeg -v error -y -r 24 -f concat -safe 0 -i "$FR/list.txt" -vf "ass=$FR/captions.ass,format=yuv420p" \
  -c:v libx264 -crf 18 -preset medium -movflags +faststart "$OUTMP4"
echo "DONE $OUTMP4"
