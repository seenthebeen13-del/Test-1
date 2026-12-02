# Overnight report: Dec 2, 2026 (What If Lab factory)

## Your decisions (in order of impact)
1. **Add funds to RunPod** (console → Billing). Your balance is **$0.00**, so every pod start was refused ("balance
   is too low"). Nothing was spent. With $10+ added, one command renders the GPU finals (native 60 fps camera
   animation, 512 spp, 1.5x oversize, motion blur):
   ```
   /opt/sv/bin/python -m factory.queue add content/what-if-lab/wil-001-black-hole/script.yaml --profile final
   /opt/sv/bin/python -m factory.queue add content/what-if-lab/wil-002-moon-gone/script.yaml --profile final
   /opt/sv/bin/python -m factory.queue add content/what-if-lab/wil-003-awake-72h/script.yaml --profile final
   /opt/sv/bin/python -m factory.cloud.up --yes       # 3 pods, capped at $10 total; pods delete themselves
   ```
2. **Review batch 1** (3 videos below) and say approve / change. Nothing is posted anywhere.
3. **Check the fact flags.** Every factual claim carries a source to check (22 in batch 1); they stay WARN until you
   or a fact-check pass marks them `checked: true`.
4. **Create the What If Lab YouTube channel and TikTok account** (needs your login; kit in CHANNEL_SETUP.md).
5. **Review batch 2:** 7 more scripts in `what-if/batch2_scripts.md` (best hooks 71-77). They need 5 new scenes,
   which I build once you approve the scripts.

## What exists now
| Deliverable | Where | Status |
|---|---|---|
| Factory (steps 1-6 + feedback loop step 8) | `factory/`, `channels/`, `prompts/`, `CLAUDE.md`, `TOOLS.md` | built, tested end to end |
| Research (/yt-viral, /yt-script, /yt-package, /yt-seo, /yt-plan) | `business/RESEARCH_whatif_2026-12-02.md`, `WEEK_PLAN_whatif_2026-12-03.md` | done |
| Scripts v2 (batch 1) | `what-if/what_if_scripts_v2.md`, `content/what-if-lab/wil-00{1,2,3}*/script.yaml` | validated |
| Test video 1: What If You Stayed Awake for 72 Hours? | `out/what-if-lab/wil-003-awake-72h/` | draft profile, QA PASS |
| Test video 2 (flagship): What If You Fell Into a Black Hole? | `out/what-if-lab/wil-001-black-hole/` | draft profile, QA PASS |
| Test video 3: What If the Moon Disappeared Tonight? | `out/what-if-lab/wil-002-moon-gone/` | draft profile, QA PASS |
| Flagship at final-profile quality on CPU (stills + eased moves) | `out/what-if-lab/wil-001-black-hole-final-cpu/` | see the end of this file |
| Batch 2 scripts (7) | `what-if/batch2_scripts.md` | drafted for your review |

Each video folder has `video.mp4` (1080x1920, native 60 fps, H.264 High, BT.709, CRF 18, AAC 320k, -14 LUFS),
`cover.jpg`, `metadata.json` (title, description, 3-5 hashtags per platform, AI label on), `qa_report.md/json`
and `contact_sheet.jpg`.

## How it was made
- **Hooks:** 5 variants per video, picked by the deterministic scorer (sleep 78.9 STRONG, Moon 67.9, black hole 62.8).
- **Visuals:** Blender 5.3 **Cycles** only. The library has 16 parameterised scene functions (black hole, astronaut fall, Earth, Earth + Moon, night coast, reef, night sky, bedroom, clock, brain, gauge, character close-up and more) and the series character Max
  (16 expressions, hoodie/pajamas/astronaut, spaghettification stretch, redshift tint). The seeded randomizer
  jitters palette, camera and light per video.
- **Voice:** Kokoro `af_heart` (free, local), synthesised line by line and cached.
- **Music:** procedural cinematic bed, original per video seed, ducked under the voice; whoosh on every cut, pop on
  labels, impact at the end of the hook.
- **Edit:** one shot per line (1.5-3.5 s), hard cuts, zoom punch on the hook, eased 2D moves never repeated back to
  back. Kinetic captions: 2-4 word phrases, spoken word in cyan, numbers in amber, inside the safe zone.
- **QA:** every check passes for all 3 videos: size, exact 60/1 fps, frame count, colour tags, audio, loudness,
  true peak, black, freeze, duplicates, caption safe zone.
- **Draft vs final:** tonight's videos use the **draft** profile (CPU, 24 spp, stills + 2D moves) because the GPU
  pods could not start. The **final** profile (GPU, native 3D camera animation per shot) is wired and waiting on
  RunPod funds.

## Spend
RunPod: **$0.00** (no pod ever started: account balance $0). vidIQ / ElevenLabs / paid APIs: **$0** (not used).
GitHub: everything is pushed to branch `claude/confident-ramanujan-dxnud0` (no PR opened).

## Known weak spots (fixing next)
- Moon video, "tides shrink to a third": the low-tide beach is still dark at phone size.
- Sleep video: the opening shot is wide (Max is small), and the label badges overlap Max's hair in close-ups.
- Max: faint dark rings around the eyes, and mitten hands at full-body distance.
- Audio was verified by measurement only (loudness, peaks, clicks), not by ear. Please listen to the voice and music.
