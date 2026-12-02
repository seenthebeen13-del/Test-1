# Factory contracts (read before changing any module)

All modules are plain Python run with the venv `/opt/sv/bin/python` (Python 3.13, `bpy` 5.3 = Blender 5.3 as a
module, kokoro-onnx, numpy, pillow, scipy, soundfile, pyloudnorm, pyyaml). Run from the repo root so
`import factory...` works. ffmpeg/ffprobe are on PATH. Config comes from `factory.config.load(channel)`.

## Data flow for one video

```
content/<channel>/<video_id>/script.yaml
   │ factory.script      validate, pick hook (hookscore), WARN report
   ▼
tts (factory.tts)        one wav per line, cached by hash(text+voice+speed)
   ▼
timeline.json            exact timing of lines, words, shots (factory.build writes it)
   ▼
render (factory.render → subprocess factory.blender_job)   Cycles stills or native 60 fps frames per shot, cached
   ▼
audio (factory.audio)    voice + procedural music bed + SFX, ducked, -14 LUFS, true peak <= -1 dBTP → mix.wav
   ▼
compose (factory.compose) 2D moves (stills) / frames, kinetic captions, labels → video.mp4 (H.264 spec below)
   ▼
qa (factory.qa)          qa_report.json + qa_report.md (+ contact sheet); auto re-render once on failure
   ▼
package (factory.package) cover.jpg + metadata.json
```

Output folder per video: `out/<channel>/<video_id>/{video.mp4, cover.jpg, metadata.json, qa_report.json, qa_report.md, timeline.json, mix.wav, contact_sheet.jpg}`.

## timeline.json (written by factory.build, read by audio, compose, qa)

```json
{
  "video_id": "wil-003-black-hole", "channel": "what-if-lab",
  "fps": 60, "width": 1080, "height": 1920,
  "duration": 31.25,              // seconds, == frames / fps exactly
  "frames": 1875,
  "lines": [
    {"i": 0, "text": "You fall into a black hole feet first.",
     "start": 0.0, "end": 2.05,               // the line's slot on the timeline (cut to cut)
     "voice_start": 0.0, "voice_end": 1.93,   // where the trimmed voice clip plays (absolute seconds)
     "wav": "/abs/path/cache/tts/<hash>.wav",  // 48 kHz mono float wav, silence-trimmed
     "words": [{"w": "You", "t0": 0.0, "t1": 0.18, "num": false}, ...],   // filled by captions.word_times
     "label": "HOUR 17",                     // optional on-screen text for this line (or null)
     "hook": true, "warn": null}
  ],
  "shots": [
    {"i": 0, "line": 0, "start": 0.0, "end": 2.05,
     "kind": "still",                         // "still" = one Cycles image + 2D move; "frames" = native 60 fps
     "src": "/abs/cache/renders/<key>/still.png",     // or ".../frames/" with 0001.png ... (nframes files)
     "nframes": 123,
     "move": {"type": "push_in", "amount": 0.10},     // 2D move for stills; ignored for frames
     "punch": true}                                    // zoom punch at shot start (hook only)
  ],
  "cuts": [2.05, 4.1, ...],                   // shot boundaries (for whooshes)
  "label_times": [6.2, ...],                  // when labels pop in (for pops)
  "hook_end": 4.1,                            // end of the hook (impact/riser)
  "seed": 123456,                             // per-video seed (music key/tempo, caption variant, moves)
  "palette": {"bg": "#..", "primary": "#..", "accent": "#..", "danger": "#..", "skin": "#.."}
}
```
2D move types: push_in, pull_out, drift_up, drift_down, slide_left, slide_right (eased, never the same type twice in a row).

## Scene functions (factory/scenes/*.py, run inside bpy)

```python
def black_hole(ctx, size="small", astronaut=True, ...) -> dict
```
* Called on an EMPTY scene (factory settings already reset, Cycles already selected).
* Build world, lights, objects, and the camera with `base.camera(pos, target, lens, fstop)`.
* `ctx` fields: `style` (dict: palette hex colours + lighting key/rim/fill + camera prefs), `rng` (random.Random,
  seeded per shot), `frames` (1 for stills, N for native animation), `fps`, `native` (bool), `quality`
  ("draft"|"final"), `jitter` (dict: cam_az_deg, light_az_deg drawn from the seed; blender_job applies them).
* Return `{"camera": cam, "target": tgt, "subject": (x,y,z), "move_scale": metres, "glare": {...} or None}`.
  blender_job animates the camera for native shots (push/pull/orbit/drift/slide/crane around `subject`),
  scaled by `move_scale`. Scenes may animate their own objects over frames 1..ctx.frames when ctx.native.
* Units: metres, Z up, the camera normally looks along +Y. Characters face -Y (towards the camera).
* Text the viewer must read is NOT modelled in 3D (captions/labels are 2D, crisp). In-world signage is fine.
* Quality bar: PBR materials with micro-variation (base.pbr etc.), physical sky or star world, three-point
  lighting with a rim light, DOF on close-ups (fstop 1.8-2.8), volumetrics where they help.

## blender_job (one shot)

`/opt/sv/bin/python -m factory.blender_job job.json` with
```json
{"scene": "space.black_hole", "params": {...}, "style": {...}, "seed": 1, "profile": {...render profile...},
 "width": 1080, "height": 1920, "fps": 60, "frames": 1, "move": {"type": "orbit_left", "amount": 1.0},
 "out": "/abs/cache/renders/<key>", "threads": 0}
```
Writes `still.png` (frames == 1) or `frames/0001.png...`, plus `render.json` (seconds per frame, device, samples).

## Build CLI

```
python -m factory.build content/<channel>/<id>/script.yaml --profile draft|final [--out out/<channel>/<id>]
```

## Queue job (queue/pending/<job_id>.json)

```json
{"job_id": "wil-003-final", "script": "content/what-if-lab/wil-003-black-hole/script.yaml",
 "channel": "what-if-lab", "profile": "final", "created": "2026-12-02T10:00:00Z"}
```
Worker: claim = atomic rename pending → running (adds host + started), then done/ or failed/ with result fields.

## Encode spec (compose) and QA thresholds (qa)

1080x1920, exactly 60/1 fps (never interpolate), H.264 High, yuv420p, BT.709 (primaries/trc/matrix tagged, tv
range), CRF 18, GOP 30 (`-g 30 -keyint_min 30 -sc_threshold 0`), preset slow, `+faststart`, AAC 48 kHz 320k.
QA fails on: wrong size/fps/codec/profile/pix_fmt/colour tags, |frames - duration*60| > 1, no audio, audio not
48 kHz AAC, integrated loudness outside -14 ± 1 LUFS, true peak > -1.0 dBTP, blackdetect hit (> 0.1 s), freeze >
1.0 s, duplicate frames > 0.5 % (max pixel diff <= 2), a caption box outside the safe zone (top 15 %, bottom
30 %, 8 % side margins), or two caption words of one row touching in any frame (layout replayed per frame).
