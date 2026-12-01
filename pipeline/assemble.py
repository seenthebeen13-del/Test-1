#!/usr/bin/env python3
"""Turn stills + per-line narration into a finished vertical Short (v2 editing).

  python3 assemble.py <spec.json> <stills_dir> <voice_dir> <out.mp4>

Editing rules (tuned to top animated-story Shorts):
  * Each shot lasts as long as its line (+ a breath), never under MIN_SHOT.
  * Camera motion is chosen per shot (override with "move" on a shot):
      punch  - the hook: fast eased push-in that settles (grabs attention in the first second)
      push   - slow eased push-in (close-ups, emotional beats, phone screens)
      pull   - slow pull-back (reveals, the end card)
      left/right/up/down - slow eased drifts (wide shots), rotated so neighbours never repeat
  * Hard cuts by default; a soft fade only where a shot sets "transition": "fade" (time jumps).
  * Captions: word-by-word karaoke. The whole line shows, the spoken word turns yellow and pops.
    Word timing comes from speech-to-text on each narration line when the model is present,
    otherwise from syllable-weighted estimates.
  * A quiet whoosh plays whenever the location (set) changes.
"""
import json, os, re, subprocess, sys

FPS, W, H = 30, 1080, 1920
MIN_SHOT, BREATH, END_HOLD, FADE = 1.6, 0.25, 0.9, 0.25
HERE = os.path.dirname(os.path.abspath(__file__))
WHISPER_DIR = os.environ.get("WHISPER_DIR", "/home/user/models")

E = "(3*pow(on/{N},2)-2*pow(on/{N},3))"            # smoothstep
EO = "(1-pow(1-min(on/({N}*0.45),1),3))"           # fast ease-out, done by 45% of the shot
CX, CY = "iw/2-(iw/zoom/2)", "ih/2-(ih/zoom/2)"
MOVES = {
    "punch": ("1+0.16*" + EO, CX, CY),
    "push":  ("1+0.08*" + E, CX, CY),
    "pull":  ("1.09-0.09*" + E, CX, CY),
    "left":  ("1.10", "(iw-iw/zoom)*(1-" + E + ")", CY),
    "right": ("1.10", "(iw-iw/zoom)*" + E, CY),
    "up":    ("1.10", CX, "(ih-ih/zoom)*(1-" + E + ")"),
    "down":  ("1.10", CX, "(ih-ih/zoom)*" + E),
}
DRIFTS = ["right", "up", "left", "down"]

def run(cmd):
    subprocess.run(cmd, check=True)

def ass_time(t):
    h = int(t // 3600); m = int(t % 3600 // 60); s = t % 60
    return f"{h}:{m:02d}:{s:05.2f}"

def syllables(w):
    w = re.sub(r"[^a-z]", "", w.lower()) or "x"
    return max(1, len(re.findall(r"[aeiouy]+", w)) - (1 if w.endswith("e") and len(w) > 3 else 0))

_model = None
def word_times(wav, text, dur):
    """Start/end of each word of `text` inside the line's audio."""
    words = text.split()
    global _model
    try:
        if _model is None:
            from faster_whisper import WhisperModel
            _model = WhisperModel("small.en", device="cpu", compute_type="int8", download_root=WHISPER_DIR, local_files_only=True)
        segs, _ = _model.transcribe(wav, word_timestamps=True, language="en")
        heard = [w for s in segs for w in (s.words or [])]
        if len(heard) == len(words):
            return [(w.start, w.end) for w in heard]
    except Exception:
        pass
    weights = [syllables(w) + 0.5 for w in words]
    tot = sum(weights); t = 0.05; out = []
    span = max(0.3, dur - 0.1)
    for wgt in weights:
        d = span * wgt / tot; out.append((t, t + d)); t += d
    return out

def pick_move(i, n, shot):
    if shot.get("move"): return shot["move"]
    sc = shot.get("scene", {})
    if i == 1: return "punch"
    if i == n or sc.get("set") == "end_card": return "pull"
    lens = sc.get("camera", {}).get("lens", 35)
    phone = any(p.get("type") == "phone" for p in sc.get("props", []))
    if lens >= 50 or phone: return "push"
    return DRIFTS[(i - 2) % len(DRIFTS)]

def whoosh(path):
    if not os.path.exists(path):
        run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "anoisesrc=d=0.45:c=pink:a=0.6",
             "-af", "highpass=f=400,lowpass=f=5000,afade=t=in:d=0.18,afade=t=out:st=0.2:d=0.25,volume=0.5", path])
    return path

AMBIENCE = {   # set -> ffmpeg noise recipe (background bed under the voice)
    "underwater":     "anoisesrc=c=brown:a=0.9,lowpass=f=420,volume=0.30",
    "bedroom_night":  "anoisesrc=c=pink:a=0.5,lowpass=f=700,highpass=f=60,volume=0.05",
    "kitchen_dawn":   "anoisesrc=c=pink:a=0.5,lowpass=f=2200,highpass=f=180,volume=0.04",
    "kitchen_night":  "anoisesrc=c=pink:a=0.5,lowpass=f=900,highpass=f=80,volume=0.04",
    "offshore_deck":  "anoisesrc=c=pink:a=0.8,lowpass=f=1100,highpass=f=120,tremolo=f=0.25:d=0.6,volume=0.16",
    "pool":           "anoisesrc=c=pink:a=0.5,lowpass=f=3000,highpass=f=300,volume=0.05",
    "porch_sunset":   "anoisesrc=c=pink:a=0.4,lowpass=f=2500,highpass=f=400,volume=0.04",
    "town":           "anoisesrc=c=pink:a=0.5,lowpass=f=3000,highpass=f=250,volume=0.05",
    "beach":          "anoisesrc=c=pink:a=0.8,lowpass=f=1400,highpass=f=100,tremolo=f=0.15:d=0.7,volume=0.14",
    "space":          "anoisesrc=c=brown:a=0.9,lowpass=f=110,volume=0.22",
}
SFX = {        # name -> ffmpeg recipe for a short effect
    "buzz": "sine=f=175:d=0.9,volume=2.0,aeval=val(0)*gt(sin(2*PI*t*3.2)\\,0)",
    "thud": "sine=f=60:d=0.35,afade=t=out:st=0.05:d=0.3,volume=0.9",
}

def make_audio(recipe, dur, path):
    run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", recipe if "d=" in recipe.split(",")[0] else recipe.split(",")[0] + f":d={dur:.3f}",
         "-af", ",".join(recipe.split(",")[1:] + [f"afade=t=in:d=0.12", f"afade=t=out:st={max(0, dur-0.15):.3f}:d=0.15"]) if "," in recipe else
                f"afade=t=in:d=0.12,afade=t=out:st={max(0, dur-0.15):.3f}:d=0.15",
         "-ar", "44100", "-ac", "2", path])
    return path

def main():
    spec_path, stills, voice_dir, out = sys.argv[1:5]
    spec = json.load(open(spec_path))
    ch = json.load(open(os.path.join(HERE, "channels", spec["channel"] + ".json")))
    timings = {t["shot"]: t["seconds"] for t in json.load(open(os.path.join(voice_dir, "timings.json")))}
    work = os.path.join(os.path.dirname(os.path.abspath(out)), "_work_" + spec["id"]); os.makedirs(work, exist_ok=True)
    shots = spec["shots"]; n = len(shots)

    # ---- timing
    starts, durs, t = [], [], 0.0
    for i, shot in enumerate(shots, 1):
        d = max(MIN_SHOT, timings.get(i, 0) + BREATH) + (END_HOLD if i == n else 0)
        d = round(d * FPS) / FPS
        starts.append(t); durs.append(d); t += d
    total = t
    fades = [shots[i].get("transition") == "fade" for i in range(n)]        # fade INTO shot i

    # ---- clips with motion (each clip runs on by FADE when the next shot fades in)
    clips = []
    for i, shot in enumerate(shots, 1):
        extra = FADE if i < n and fades[i] else 0
        NC = round((durs[i-1] + extra) * FPS)
        z, x, y = (e.replace("{N}", str(NC)) for e in MOVES[pick_move(i, n, shot)])
        clip = os.path.join(work, f"clip_{i:02d}.mp4")
        run(["ffmpeg", "-v", "error", "-y", "-loop", "1", "-i", os.path.join(stills, f"s{i}.png"),
             "-vf", f"scale={W*2}:{H*2}:flags=lanczos,zoompan=z='{z}':x='{x}':y='{y}':d={NC}:s={W}x{H}:fps={FPS},format=yuv420p",
             "-frames:v", str(NC), "-c:v", "libx264", "-crf", "14", "-preset", "fast", clip])
        clips.append(clip)

    # ---- karaoke captions
    st = ch.get("caption_style", {})
    hi = st.get("highlight", "&H0033D7FF")          # ASS BGR: warm yellow
    ev = []
    for i, shot in enumerate(shots, 1):
        line = shot.get("narration", "").strip()
        if not line or i == n: continue
        words = line.split()
        wav = os.path.join(voice_dir, f"line_{i:02d}.wav")
        wt = word_times(wav, line, timings.get(i, 1.0)) if os.path.exists(wav) else word_times("", line, timings.get(i, 1.0))
        s0, s1 = starts[i-1], starts[i-1] + durs[i-1]
        for k, (a, b) in enumerate(wt):
            ws = s0 + a; we = s0 + (wt[k+1][0] if k + 1 < len(wt) else durs[i-1])
            we = min(we, s1)
            txt = " ".join((f"{{\\c{hi}\\fscx112\\fscy112\\t(0,90,\\fscx100\\fscy100)}}{w}{{\\r}}" if j == k else w) for j, w in enumerate(words))
            ev.append(f"Dialogue: 0,{ass_time(ws)},{ass_time(we)},Caption,,0,0,0,,{txt}")
        if wt and wt[0][0] > 0.02:     # line visible (unhighlighted) before the first word lands
            ev.append(f"Dialogue: 0,{ass_time(s0)},{ass_time(s0 + wt[0][0])},Caption,,0,0,0,,{line}")
    if ch.get("banner"):
        ev.append(f"Dialogue: 0,{ass_time(0)},{ass_time(starts[-1])},Banner,,0,0,0,,{ch['banner']}")
    ass = os.path.join(work, "captions.ass")
    open(ass, "w").write(f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Caption,Inter Display,{st.get('size', 84)},&H00FFFFFF,&H00FFFFFF,&H00000000,&H78000000,-1,0,0,0,100,100,0,0,1,7,3,2,90,90,{st.get('margin_v', 560)},1
Style: Banner,Inter Display,56,&H00FFFFFF,&H00FFFFFF,&H00000000,&HB4000000,-1,0,0,0,100,100,0,0,3,14,0,8,60,60,110,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
""" + "\n".join(ev) + "\n")

    # ---- video: hard cuts, fades only where asked
    video = os.path.join(work, "video.mp4")
    ins = sum((["-i", c] for c in clips), [])
    chain, prev, acc = [], "[0:v]", durs[0] + (FADE if n > 1 and fades[1] else 0)
    for k in range(1, n):
        lab = f"[x{k}]"
        if fades[k]:
            chain.append(f"{prev}[{k}:v]xfade=transition=fade:duration={FADE}:offset={starts[k]:.4f}{lab}")
        else:
            chain.append(f"{prev}[{k}:v]concat=n=2:v=1:a=0{lab}")
        prev = lab
    chain.append(f"{prev}ass={ass},format=yuv420p[v]")
    run(["ffmpeg", "-v", "error", "-y"] + ins + ["-filter_complex", ";".join(chain), "-map", "[v]",
         "-c:v", "libx264", "-crf", "16", "-preset", "slow", "-r", str(FPS), "-t", f"{total:.3f}", video])

    # ---- audio: narration lines + whooshes on location changes + music bed
    inputs, parts, k = [], [], 0
    for i in range(1, n + 1):
        wav = os.path.join(voice_dir, f"line_{i:02d}.wav")
        if timings.get(i, 0) > 0:
            inputs += ["-i", wav]; ms = int(starts[i-1] * 1000)
            parts.append(f"[{k+1}:a]adelay={ms}|{ms}[v{k}]"); k += 1
    wh = whoosh(os.path.join(work, "whoosh.wav"))
    for i in range(2, n + 1):
        a, b = shots[i-2].get("scene", {}).get("set"), shots[i-1].get("scene", {}).get("set")
        if a != b:
            inputs += ["-i", wh]; ms = max(0, int((starts[i-1] - 0.18) * 1000))
            parts.append(f"[{k+1}:a]volume=0.35,adelay={ms}|{ms}[v{k}]"); k += 1
    if ch.get("ambience", True):
        for i, shot in enumerate(shots, 1):
            st_ = shot.get("scene", {}).get("set")
            if st_ in AMBIENCE:
                amb = make_audio(AMBIENCE[st_], durs[i-1], os.path.join(work, f"amb_{i:02d}.wav"))
                inputs += ["-i", amb]; ms = int(starts[i-1] * 1000)
                parts.append(f"[{k+1}:a]adelay={ms}|{ms}[v{k}]"); k += 1
            for fx in shot.get("sfx", []):
                if fx in SFX:
                    f_ = make_audio(SFX[fx], 0.9, os.path.join(work, f"sfx_{i:02d}_{fx}.wav"))
                    inputs += ["-i", f_]; ms = int(starts[i-1] * 1000)
                    parts.append(f"[{k+1}:a]adelay={ms}|{ms}[v{k}]"); k += 1
    labels = "".join(f"[v{j}]" for j in range(k))
    fc = ";".join(parts) + f";{labels}amix=inputs={k}:normalize=0,apad[voice]"
    extra, out_label = [], "[voice]"
    music = ch.get("music"); music_path = os.path.join(HERE, music) if music else None
    if music_path and os.path.exists(music_path):
        extra = ["-stream_loop", "-1", "-i", music_path]
        fc += f";[{k+1}:a]volume={ch.get('music_volume', 0.2)},afade=t=out:st={max(0, total-1.2):.2f}:d=1.2[m];[voice][m]amix=inputs=2:normalize=0[mix]"
        out_label = "[mix]"
    run(["ffmpeg", "-v", "error", "-y", "-i", video] + inputs + extra +
        ["-filter_complex", fc + f";{out_label}alimiter=limit=0.95,atrim=0:{total:.3f}[a]", "-map", "0:v", "-map", "[a]",
         "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-t", f"{total:.3f}", "-movflags", "+faststart", out])
    print(f"ASSEMBLE_OK {out} {total:.1f}s {n} shots")

if __name__ == "__main__":
    main()
