# TOOLS.md: every tool, model and skill in use (cost + speed)

Updated 2026-12-02. Monthly scout (1st Monday) appends an adopt / try / ignore list with measured before/after.

## Pipeline tools
| Stage | Tool | Version | Cost | Speed (measured) |
|---|---|---|---|---|
| 3D render | Blender Cycles via `bpy` (pip wheel, CUDA/OptiX/HIP kernels included) | 5.3.0 | free | CPU preview 270x480 @16 spp: ~11 s; GPU: see Benchmarks |
| Denoise | OptiX (GPU final) / OpenImageDenoise (CPU draft) | bundled | free | |
| TTS | Kokoro ONNX (`kokoro-onnx`), voice `af_heart` (What If Lab) | 0.6.1 / model v1.0 | free | ~0.7 s per line on CPU, cached by hash(text+voice+speed) |
| Music + SFX | procedural synth in `factory/audio.py` (numpy/scipy) | in-repo | free | 30 s bed ~1.7 s; full 30 s mix incl. AAC check ~8.7 s |
| Loudness | pyloudnorm + 4x oversampled true-peak limiter; verified with ffmpeg ebur128 | | free | -14.0 LUFS / -1.5 dBTP after AAC |
| Edit / captions | `factory/compose.py` + `captions.py` (Pillow, Inter Display Black) -> ffmpeg pipe | | free | see build reports |
| Encode | ffmpeg libx264 High, CRF 18, GOP 30, AAC 320k | system | free | |
| QA | ffprobe + ffmpeg (blackdetect, freezedetect, ebur128) + exact-duplicate frame check in `factory/qa.py` | | free | ~1 min per video |
| Caption sync | faster-whisper base.en via `factory/align.py` (HF_HUB_DISABLE_XET=1 in the cloud session) | 1.2.1 | free | ~1.3 s per line on 1 CPU thread, cached |
| Hook scoring | `factory/hookscore.py` (wraps /yt-script hookscore.py + data/hook_weights.json) | | free | instant |
| Research | yt-dlp flat listings (public, read-only) + /yt-viral `swipe.py` | 2026.x | free | 45 channels / 1,232 Shorts in ~5 min |
| Cloud GPU | RunPod on-demand pods via GraphQL (`factory/cloud/`) | | RTX 4090 $0.34/h community, $0.89/h secure; L40S $0.79/$1.09; A6000 $0.33/$0.69 | pod setup ~10-15 min (apt + uv + bpy wheel + models) |

## Models (LLM) and when to use them
| Task | Model | Why |
|---|---|---|
| Titles, hashtags, tagging | Haiku (claude-haiku-5-5) | cheapest that passes |
| Scripts (batches of 7+, cached system prompt) | Sonnet (claude-sonnet-5-5) | quality/cost |
| New formats | Opus (claude-opus-5-5) | only when inventing a format |
| Sub-agents building code | Sonnet | owner: "most efficient model" |

## Skills in use
`/yt-viral` (outliers by multiple of channel median), `/yt-script` (hooks + hookscore), `/yt-package` (title +
thumbnail pairing), `/yt-seo` (description, tags), `/yt-plan` (weekly plan). `/yt-retention`, `/yt-comment`,
`/yt-audit`, `/yt-chapters`, `/yt-shorts`, `/yt-edit` need uploaded videos, comments or long recordings first.

## Connectors available (not yet used by the factory)
Metricool (schedule "for review"), Windsor.ai (analytics + uploads), vidIQ (credits cost money: ask first),
Composio (owner's preferred connector platform).

## Benchmarks (seconds per frame; filled from logs/bench.csv after each GPU run)
| Date | GPU | Cloud | Scene | Resolution | Samples | s/frame | Notes |
|---|---|---|---|---|---|---|---|
| 2026-12-02 | none (CPU, 2 threads, shared) | local | preview, all scene families | 360x640 | 24 | 15-56 | look-dev previews by the scene builders |
| 2026-12-02 | none (CPU, 2 of 4 cores, shared) | local | interior.bedroom / clock (draft stills) | 1080x1920 | 24 | ~300-500 | draft profile, while 2-3 other renders shared the CPU |
| 2026-12-02 | none (CPU, 2 threads per job, 2 jobs on 4 shared cores) | local | space.* final stills (wil-001) | 1620x2880 (1.5x oversize) | 512, adaptive 0.005, OIDN | 937-7116 (median 1935) | final profile on CPU, stills only; 13 shots in 4.3 h; ship_watch (3 characters behind glass) 7116 s alone |
| 2026-12-02 | RTX 4090 (450 W, driver 595) | secure $0.89/h | all 38 shots of wil-001..003, final profile, 1 frame each | 1620x2880 (1.5x) | 512, adaptive 0.005, OptiX denoise | 5.9-74.2 (space 6-9, ship_watch 19, earth.reef 44, interior.bedroom 34-74) | ~100x the CPU final. Native 60 fps for all 3 = est. 21.5 h (~$19): wil-001 4.1 h, wil-002 6.0 h, wil-003 11.4 h. Finals shipped as stills + 2D moves; per-shot rows in logs/bench.csv |

## Scout log
### 2026-12-02 (first baseline; next scout: 1st Monday of January)
Searched SearchSkills, SearchPlugins, SearchMcpRegistry and COMPOSIO_SEARCH_SKILLS for blender, video editing,
captions, tts, shorts, tiktok, render and animation. Versions checked: bpy 5.3.0, kokoro-onnx 0.6.1 and pyloudnorm
0.2.0 are the latest on PyPI (in use); faster-whisper 1.2.1 is available (not used yet); ffmpeg 6.1.1 (system).
| Verdict | Tool | Why | Measured |
|---|---|---|---|
| try | Remotion plugin (Anthropic directory, community) | its captions/render skills: compare caption timing ideas; does not replace Cycles | n/a yet |
| **adopted** | faster-whisper 1.2.1 (base.en, int8, CPU) | caption word onsets from the narration audio (factory/align.py) | before: syllable estimate lagged the voice 0.147 s mean / 0.47 s max (wil-001, 13 lines); after: whisper onsets (~0.02-0.05 s); cost 16 s per video on 1 thread |
| try (TikTok Shop phase) | AfterShip Channels for TikTok Shop (connector) | product sync + order data for the Shop account | n/a |
| try | Windsor.ai for Social Media (connector) | organic posting + per-post analytics feeding ingest_stats | n/a |
| ignore | animation-studio plugin | hand-drawn 2D look; our rule is Cycles 3D | - |
| ignore | Social Media Skills (106 skills) | overlaps the installed /yt-* skills; broad privileged reach | - |
| ignore | Render, BioRender, Adaption, oleander, Hyper Marketing, Riverside, TikTok for Business (ads) | not production tools for this factory | - |
| none found | claude.ai skills / Composio skills | no matches for these keywords | - |
