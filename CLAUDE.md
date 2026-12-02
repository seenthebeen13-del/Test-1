# CLAUDE.md: Shorts factory (read first, every session)

Multi-channel short-form video business (YouTube Shorts + TikTok, TikTok Shop later). The owner supplies ideas;
the factory turns each into a finished vertical video. Master brief: business/MASTER_PROMPT.md (summary below).
**Latest handoff (state, blockers, next steps): business/HANDOFF_2026-12-02.md.** Render results (gitignored
here) are backed up on branch `renders/2026-12-02-batch1`.

## Owner rules (only the owner's own messages override these)
- **Originality:** unique script, voice track and visuals per video; seeded randomizer varies palette, camera,
  light, moves, music per video (`factory/config.py: video_style`). Same video may go to TikTok + Shorts + Reels;
  never the same video to two channels on one platform. `ai_label: true` on every upload.
- **Ask the owner before:** spending money other than cloud GPUs within caps (vidIQ credits, ElevenLabs, any paid
  API), logging in to an account, publishing anything, opening a PR, or changing the goal.
- **Allowed without asking (owner, 2026-12-02):** pushing to GitHub (code + render results); renting RunPod GPU/CPU
  pods within `cloud_gpu` caps (default $10/run, $50/month, 4 pods; tonight's hard cap $10 total). Always stop pods
  when the queue drains, log cost per video, report spend.
- Nothing posts without the owner (Metricool "for review" only).

## Layout
| Path | What |
|---|---|
| `channels/_defaults.yaml`, `channels/<name>/config.yaml` | Everything that varies: profiles, encode, audio, captions, caps, style, voice, hashtags |
| `channels/<name>/voice.md` | Narrator voice profile (used when writing scripts) |
| `content/<channel>/<id>/script.yaml` | One video: hooks (3-5), lines (<=8 words), labels, WARN facts, shot list |
| `factory/` | The pipeline (see `factory/CONTRACTS.md` for every interface) |
| `factory/scenes/*.py` | Cycles scene library: `base.py` toolkit, `character.py` (Max), `space.py`, `space_earth.py`, `earth.py`, `interior.py` |
| `prompts/*.md` | Versioned LLM prompt templates (never edit a used version; copy to _v2) |
| `data/hook_weights.json` | Hook-scorer weights (feedback loop nudges them) |
| `queue/{pending,running,done,failed}` | Folder job queue |
| `out/<channel>/<id>/` | video.mp4, cover.jpg, metadata.json, qa_report.json/.md (gitignored) |
| `cache/` | tts/, renders/ (content-hash cache, gitignored) |
| `logs/cost.csv`, `logs/bench.csv` | Spend per pod/video, seconds per frame per GPU |
| `pipeline/`, `deep-sea-diver/`, `studio/` | Older pipelines (Every Level Stories); not used by the factory |

## Commands
```bash
/opt/sv/bin/python -m factory.script content/what-if-lab/*/script.yaml        # validate + hook scores
/opt/sv/bin/python -m factory.preview space.black_hole '{"size":"giant"}' /tmp/x.png --res 360x640 --spp 24 --threads 2
/opt/sv/bin/python -m factory.build content/what-if-lab/<id>/script.yaml --profile draft      # CPU, stills + 2D moves
/opt/sv/bin/python -m factory.build content/what-if-lab/<id>/script.yaml --profile final      # GPU, native 60 fps
/opt/sv/bin/python -m factory.qa out/what-if-lab/<id>/video.mp4 out/what-if-lab/<id>/timeline.json
/opt/sv/bin/python -m factory.build content/what-if-lab/<id>/script.yaml --recompose   # re-edit only; also --retime, --repackage, --rerender-lines 1,4
/opt/sv/bin/python -m factory.queue add content/what-if-lab/<id>/script.yaml --profile final
/opt/sv/bin/python -m factory.cloud.up --dry-run        # then --yes; factory/cloud/down.sh to stop everything
```

## Environment facts (don't re-derive)
- Cloud session env "test-1": `RUNPOD_API_KEY` is set (never print it). api.runpod.io GraphQL works;
  rest.runpod.io returns 502; `*.proxy.runpod.net` and RunPod S3 are blocked by the proxy, so pod results come
  back as git branches `runpod/<run_id>-<idx>` pushed with the RunPod secret `github_token`.
- Verified GraphQL: `myself{pods{...}}`, `pod(input:{podId})`, `podFindAndDeployOnDemand(input: PodFindAndDeployOnDemandInput)`
  (name,imageName,gpuTypeId,gpuCount,cloudType,containerDiskInGb,volumeInGb,env,dockerArgs), `podTerminate`,
  `gpuTypes{id securePrice communityPrice}`, `deployCpuPod(input: deployCpuPodInput!)` exists (needs instanceId).
  Introspection is disabled: validate inputs by adding a bogus field (request is rejected, nothing created).
- Python venv `/opt/sv` (3.13): `pip install bpy==5.3.0 kokoro-onnx soundfile pyloudnorm numpy pillow scipy pyyaml yt-dlp`.
  Kokoro models in `/opt/models` (kokoro-v1.0.onnx, voices-v1.0.bin from github.com/thewh1teagle/kokoro-onnx releases
  model-files-v1.0). download.blender.org is blocked here; the bpy wheel ships CUDA + OptiX kernels.
- bpy 5.3 quirks: set `scene.render.compositor_device='CPU'` (GPU compositing aborts headless); AgX + looks exist
  only after `read_factory_settings(use_empty=True)`; Glare node type is a menu input ("Bloom", "Fog Glow");
  compositor = `scene.compositing_node_group` with a NodeGroupOutput; sky types SINGLE/MULTIPLE_SCATTERING,
  PREETHAM, HOSEK_WILKIE; `Material/World.use_nodes` is deprecated but works.
- A running build keeps the captions/compose code it started with: after fixing either, `--retime`/`--recompose`
  outputs whose build started earlier. In wait loops use `kill -0 <pid>`, not `pgrep -f` (it matches itself).
- Container: 4 CPU cores, no GPU. Cycles CPU preview 360x640 @ 16-24 spp ~ 10-60 s; a draft still at
  1080x1920 @ 24 spp ~ 5-10 min on shared cores. Final settings (1620x2880, 512 spp) are GPU-only in practice.
- RunPod account (2026-12-02): `myself.clientBalance` was $0 -> every deploy fails ("balance is too low";
  community 4090 reports SUPPLY_CONSTRAINT). `factory.cloud.up` now checks the balance first and refuses with
  "add funds". GPU finals need the owner to add funds in the RunPod console (Billing).
  The env key's account is registered under a different Gmail than the owner's Claude account; the owner's $10
  may sit in another RunPod account (checked 2026-12-02 16:51 UTC: balance $0, no pods, $0 ever spent).
- YouTube public listings are readable with yt-dlp `--flat-playlist -J` (used by /yt-viral research).

## Conventions
- Every 3D frame = Cycles. Profiles: `draft` (CPU, 24 spp + OIDN, stills + 2D moves) and `final` (GPU OptiX,
  512 spp adaptive 0.005, OptiX denoiser, 12 bounces, light tree, AgX, 1.5x oversize, motion blur, native 60 fps
  camera animation per shot). A shot can opt out of native motion with `motion: still`.
- Deterministic code for hook scoring, timing, QA, naming, metadata. LLM only for creative text (scripts, hooks,
  titles), batched with prompt caching (prompts/*.md).
- Scenes never contain readable text the viewer needs (captions/labels are 2D); in-world signage is fine.
- Fact claims carry `warn:` in script.yaml until `checked: true`.
- Write research and decisions to business/*.md so threads don't redo them.
