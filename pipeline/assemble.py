#!/usr/bin/env python3
"""Turn stills + per-line narration into a finished vertical Short.

  python3 assemble.py <spec.json> <stills_dir> <voice_dir> <out.mp4>

Each shot lasts as long as its narration line (+ a short breath), never less than MIN_SHOT.
Every still gets a slow camera move (zoom in, zoom out, drift up, drift down, in rotation) so the
video never sits on a frozen frame. Captions are burned in, the channel banner sits on top, and the
channel's music bed plays under the voice.
"""
import json, os, subprocess, sys

FPS, W, H = 30, 1080, 1920
MIN_SHOT, BREATH, END_HOLD = 1.6, 0.2, 0.8
HERE = os.path.dirname(os.path.abspath(__file__))

XFADE = 0.2   # seconds of crossfade between shots
E = "(3*pow(on/{N},2)-2*pow(on/{N},3))"   # smoothstep easing: starts and ends gently, no jolt at cuts
MOVES = [  # zoompan expressions; N = frames in the clip
    ("1+0.09*" + E, "iw/2-(iw/zoom/2)", "ih/2-(ih/zoom/2)"),            # slow push in
    ("1.09-0.09*" + E, "iw/2-(iw/zoom/2)", "ih/2-(ih/zoom/2)"),         # slow pull out
    ("1.08", "iw/2-(iw/zoom/2)", "(ih-ih/zoom)*(1-" + E + ")"),          # drift up
    ("1.08", "iw/2-(iw/zoom/2)", "(ih-ih/zoom)*" + E),                   # drift down
]

def run(cmd):
    subprocess.run(cmd, check=True)

def ass_time(t):
    h = int(t // 3600); m = int(t % 3600 // 60); s = t % 60
    return f"{h}:{m:02d}:{s:05.2f}"

def main():
    spec_path, stills, voice_dir, out = sys.argv[1:5]
    spec = json.load(open(spec_path))
    ch = json.load(open(os.path.join(HERE, "channels", spec["channel"] + ".json")))
    timings = {t["shot"]: t["seconds"] for t in json.load(open(os.path.join(voice_dir, "timings.json")))}
    work = os.path.join(os.path.dirname(os.path.abspath(out)), "_work_" + spec["id"]); os.makedirs(work, exist_ok=True)

    clips, starts, durs, t = [], [], [], 0.0
    n_shots = len(spec["shots"])
    for i, shot in enumerate(spec["shots"], 1):
        d = max(MIN_SHOT, timings.get(i, 0) + BREATH) + (END_HOLD if i == n_shots else 0)
        N = round(d * FPS); d = N / FPS
        NC = N + (round(XFADE * FPS) if i < n_shots else 0)        # clip runs on into the next shot's crossfade
        z, x, y = (e.replace("{N}", str(NC)) for e in MOVES[(i - 1) % len(MOVES)])
        clip = os.path.join(work, f"clip_{i:02d}.mp4")
        run(["ffmpeg", "-v", "error", "-y", "-loop", "1", "-i", os.path.join(stills, f"s{i}.png"),
             "-vf", f"scale={W*2}:{H*2}:flags=lanczos,zoompan=z='{z}':x='{x}':y='{y}':d={NC}:s={W}x{H}:fps={FPS},format=yuv420p",
             "-frames:v", str(NC), "-c:v", "libx264", "-crf", "14", "-preset", "fast", clip])
        clips.append(clip); starts.append(t); durs.append(d); t += d
    total = t

    # captions + banner
    style = ch.get("caption_style", {})
    ass = os.path.join(work, "captions.ass")
    ev = []
    for i, shot in enumerate(spec["shots"], 1):
        line = shot.get("narration", "").strip()
        if line and i < n_shots:
            ev.append(f"Dialogue: 0,{ass_time(starts[i-1])},{ass_time(starts[i-1] + durs[i-1])},Caption,,0,0,0,,{line}")
    if ch.get("banner"):
        ev.append(f"Dialogue: 0,{ass_time(0)},{ass_time(starts[-1])},Banner,,0,0,0,,{ch['banner']}")
    open(ass, "w").write(f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Caption,Inter Display,{style.get('size', 80)},{style.get('color', '&H00FFFFFF')},&H00FFFFFF,&H00000000,&H64000000,-1,0,0,0,100,100,0,0,1,6,2,2,80,80,{style.get('margin_v', 560)},1
Style: Banner,Inter Display,56,&H00FFFFFF,&H00FFFFFF,&H00000000,&HB4000000,-1,0,0,0,100,100,0,0,3,14,0,8,60,60,110,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
""" + "\n".join(ev) + "\n")

    # video track
    video = os.path.join(work, "video.mp4")
    ins = sum((["-i", c] for c in clips), [])
    chain, prev = [], "[0:v]"
    for k in range(1, len(clips)):
        lab = f"[x{k}]"
        chain.append(f"{prev}[{k}:v]xfade=transition=fade:duration={XFADE}:offset={starts[k]:.4f}{lab}")
        prev = lab
    chain.append(f"{prev}ass={ass},format=yuv420p[v]")
    run(["ffmpeg", "-v", "error", "-y"] + ins + ["-filter_complex", ";".join(chain), "-map", "[v]",
         "-c:v", "libx264", "-crf", "16", "-preset", "slow", "-r", str(FPS), video])

    # audio: each line placed at its shot start, music bed underneath
    inputs, parts = [], []
    for i in range(1, n_shots + 1):
        wav = os.path.join(voice_dir, f"line_{i:02d}.wav")
        if timings.get(i, 0) > 0:
            inputs += ["-i", wav]
            k = len(inputs) // 2 - 1
            ms = int(starts[i-1] * 1000)
            parts.append(f"[{k+1}:a]adelay={ms}|{ms}[v{k}]")
    music = ch.get("music")
    music_path = os.path.join(HERE, music) if music else None
    labels = "".join(f"[v{k}]" for k in range(len(parts)))
    fc = ";".join(parts) + f";{labels}amix=inputs={len(parts)}:normalize=0,apad[voice]"
    extra = []
    if music_path and os.path.exists(music_path):
        extra = ["-stream_loop", "-1", "-i", music_path]
        mi = len(inputs) // 2 + 1
        fc += f";[{mi}:a]volume={ch.get('music_volume', 0.22)},afade=t=out:st={max(0, total-1.0):.2f}:d=1.0[m];[voice][m]amix=inputs=2:normalize=0[mix]"
        out_label = "[mix]"
    else:
        out_label = "[voice]"
    run(["ffmpeg", "-v", "error", "-y", "-i", video] + inputs + extra +
        ["-filter_complex", fc + f";{out_label}atrim=0:{total:.3f}[a]", "-map", "0:v", "-map", "[a]",
         "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-t", f"{total:.3f}", "-movflags", "+faststart", out])
    print(f"ASSEMBLE_OK {out} {total:.1f}s {n_shots} shots")

if __name__ == "__main__":
    main()
