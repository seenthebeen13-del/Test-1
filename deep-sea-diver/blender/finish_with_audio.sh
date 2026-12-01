#!/usr/bin/env bash
# Mux rendered frames + burned captions + voiceover + music into the final MP4.
# Usage: finish_with_audio.sh <frames_dir> <captions.ass> <voice.mp3> <music.mp3> <out.mp4> [title_card_start_s]
# Music sits low under the narration, swells for the title card, and fades out at the end.
set -euo pipefail
FPS="${FPS:-24}"
FR="$1"; ASS="$2"; VO="$3"; MU="$4"; OUT="$5"; TC="${6:-8.6}"
ls "$FR"/s*_*.png | sort -V | sed "s/^/file '/; s/$/'/" > "$FR/list.txt"
DUR=$(python3 -c "print(len(open('$FR/list.txt').read().splitlines())/$FPS)")
ffmpeg -v error -y -r "$FPS" -f concat -safe 0 -i "$FR/list.txt" -i "$VO" -i "$MU" -filter_complex \
 "[0:v]ass=$ASS,format=yuv420p[v];\
  [2:a]atrim=0:$DUR,volume='if(lt(t,$TC-0.3),0.28,0.9)':eval=frame,afade=t=out:st=$(python3 -c "print($DUR-0.6)"):d=0.6[m];\
  [1:a]volume=1.0[vo];[vo][m]amix=inputs=2:normalize=0:duration=longest,atrim=0:$DUR[a]" \
 -map "[v]" -map "[a]" -c:v libx264 -crf 18 -preset medium -c:a aac -b:a 192k -movflags +faststart "$OUT"
echo "DONE $OUT"
