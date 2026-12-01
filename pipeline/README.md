# Shorts pipeline — one command per video

```bash
pipeline/make_short.sh pipeline/specs/<channel>/<id>.json [elevenlabs|files|espeak] [files-dir]
```
→ `pipeline/out/<channel>/<id>.mp4` (1080×1920, 30 fps, captions, banner, voice, music).

Steps it runs:
1. **Stills**: `blender/render_still.py` renders each shot's `scene` (skips stills that already exist).
2. **Voice**: `voice.py` makes one narration clip per shot (`elevenlabs` API, pre-made `files`, or `espeak` placeholder for timing tests only).
3. **Assembly**: `assemble.py` times each shot to its line, adds a slow camera move per still, burns captions + banner, mixes music under the voice.

## Files
| Path | What |
|---|---|
| `channels/<id>.json` | Channel name, banner, voice id, music bed, upload account ids |
| `specs/<channel>/<id>.json` | One Short: title, description, tags, shots (narration + scene) |
| `blender/scenes_lib.py` | Sets, cast, props, phone screens, camera, expressions |
| `music/` | Music beds |
| `build/`, `out/` | Generated, not committed |

## Shot `scene` schema
```json
{
 "set": "kitchen_dawn | bedroom_night | underwater | studio | end_card",
 "set_args": {"density": 0.07},
 "cast": [{"name": "Eli", "as": "Eli", "look": {"shirt": "#3F8F8A"}, "pos": [0,1,0], "rot": -8,
           "expr": "neutral|smile|tear|shock|frown", "arms": {"1": [y_deg, x_deg], "-1": [y_deg]}}],
 "diver": {"pos": [0,0.5,-0.6], "rot": [0,-6,8], "arms": {"1": [-40]}},
 "props": [{"type": "box|sphere|cylinder|text|phone|light", "...": "..."}],
 "bubbles": 25,
 "camera": {"pos": [x,y,z], "target": [x,y,z], "lens": 40, "fstop": 2.0}
}
```
Rules carried from the series: max 8 words per narration line, every shot short (≈1.6–3.5 s), last shot is the end card.

## Voice
- **ElevenLabs** (default in channel config): the API key is saved once through Claude's secure credential form for `api.elevenlabs.io`; the proxy injects it, so no key lives in this repo.
- **files**: per-line MP3s (`line_01.mp3` …), e.g. generated with vidIQ.
- **espeak**: robotic placeholder. **Never publish a video voiced with espeak.**

## Posting
Nothing posts automatically. Finished videos are reviewed in the weekly batch, then uploaded/scheduled through Windsor.ai or Metricool to the channel in `channels/<id>.json`.
