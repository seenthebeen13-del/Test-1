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
3. **Spot-check the facts (optional).** A fact-check pass verified all 22 claims in batch 1 against NASA, NOAA, JPL
   and peer-reviewed sources (URLs are in each script's `warn:` field). Six lines were corrected and re-voiced:
   - Moon: tides shrink by about **half** (a third only vs spring tides).
   - Moon: coral loses **a cue**.
   - Moon: the Moon **helps** keep the tilt steady.
   - Moon: the tilt could **wander far more** (Lissauer 2012).
   - Moon: seasons could grow **far more extreme**.
   - Sleep: you **may** not notice microsleeps.

   Together with the reworded lines, the Moon hook became "Why do your oceans feel it first?".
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
| Flagship at final-profile quality on CPU (stills + eased moves) | `out/what-if-lab/wil-001-black-hole-final-cpu/` | QA PASS (details at the end of this file) |
| Draft vs final render quality, same shots side by side | `out/what-if-lab/compare/wil-001_draft_vs_final.jpg` | made |
| Batch 2 scripts (7) | `what-if/batch2_scripts.md` | drafted for your review |

Each video folder has `video.mp4` (1080x1920, native 60 fps, H.264 High, BT.709, CRF 18, AAC 320k, -14 LUFS),
`cover.jpg`, `metadata.json` (title, description, 3-5 hashtags per platform, AI label on), `qa_report.md/json`
and `contact_sheet.jpg`.

## How it was made
- **Hooks:** 3-5 variants per video, picked by the deterministic scorer (sleep 78.9 STRONG, Moon 64.8 after the
  fact-check rewrite, black hole 62.8).
- **Visuals:** Blender 5.3 **Cycles** only. The library has 16 parameterised scene functions (black hole, astronaut fall, Earth, Earth + Moon, night coast, reef, night sky, bedroom, clock, brain, gauge, character close-up and more) and the series character Max
  (16 expressions, hoodie/pajamas/astronaut, spaghettification stretch, redshift tint). The seeded randomizer
  jitters palette, camera and light per video.
- **Voice:** Kokoro `af_heart` (free, local), synthesised line by line and cached.
- **Music:** procedural cinematic bed, original per video seed, ducked under the voice; whoosh on every cut, pop on
  labels, impact at the end of the hook.
- **Edit:** one shot per line (1.5-3.5 s), hard cuts, zoom punch on the hook, eased 2D moves never repeated back to
  back. Kinetic captions: 2-4 word phrases, spoken word in cyan, numbers in amber, inside the safe zone.
- **QA:** every check passes for all 3 videos: size, exact 60/1 fps, frame count, colour tags, audio, loudness,
  true peak, black, freeze, duplicates, caption safe zone, and (new) caption words never touching in any frame.
- **Draft vs final:** tonight's videos use the **draft** profile (CPU, 24 spp, stills + 2D moves) because the GPU
  pods could not start. The **final** profile (GPU, native 3D camera animation per shot) is wired and waiting on
  RunPod funds.

## Spend
RunPod: **$0.00** (no pod ever started: account balance $0). vidIQ / ElevenLabs / paid APIs: **$0** (not used).
GitHub: everything is pushed to branch `claude/confident-ramanujan-dxnud0` (no PR opened).

## Improvements made after the first renders (all three videos re-checked, QA PASS)
- **Captions follow the real voice.** Word timings now come from the narration audio (faster-whisper). Before, the
  estimate lagged by 0.15 s on average (max 0.47 s).
- **Captions break at natural phrases** ("WHY DO YOUR FEET | DIE BEFORE YOUR HEAD?"). Only real numbers are amber.
- **Caption words never collide.** A long spoken word used to pop into its neighbour ("ONBORROWED", "SHADOWSMOVE").
  The layout now reserves room for the pop and caps it. A per-frame check of all three videos found 184-368
  overlapping word pairs before the fix and 0 after; all three were re-edited and pass QA again. QA now replays
  the caption layout for every frame and fails on any collision.
- **No more tiny caption lines.** "Scientists actually call it spaghettification." was squeezed into one group at
  58 % size because SPAGHETTIFICATION is too wide for a normal group. Now only that word's small group shrinks
  (82 %); the rest of the line stays full size.
- **Sleep hook:** now a bedside close-up with Max wide awake beside the glowing 11:59 (was a wide room).
- **Moon low tide:** lit by town lights on the far shore, with a stranded boat and a pier (was too dark).
- **Flagship:** real crew in the ship-window shot; the "4 million Suns" hole now overflows the frame.
- **Metadata:** topic-specific hashtags per video (no more #space on the sleep video); bigger short cover texts.
- **Tooling:** the render cache is keyed per scene module, and `--rerender-lines` / `--reuse-renders` let a fix
  re-render one shot instead of a whole video.

## Known weak spots
- Label badges overlap Max's hair in the sleep video's close-ups (readable, but busy).
- Max: faint dark rings around the eyes, and mitten hands at full-body distance.
- Audio was verified by measurement only (loudness, peaks, clicks), not by ear. Please listen to the voice and music.

## Flagship at final-profile quality (finished Dec 2, 15:44 UTC)
`out/what-if-lab/wil-001-black-hole-final-cpu/` uses the same edit, voice and music as the draft. Every shot was
rendered with the final settings (512 samples, 1.5x oversize at 1620x2880, 12 bounces, AgX Punchy, OIDN) on this
container's CPU, as stills with eased 2D moves.
- **Time:** 13 shots in 4.3 h, two at a time. Each shot took 16-119 min; the ship-window shot (three characters
  behind glass) took 2 h on its own.
- **QA:** PASS, 16/16. The first QA run failed on the new caption check, because that build had loaded the
  caption code at 11:21, before the collision fix (401 overlapping word pairs). The check worked as intended.
  Re-syncing the captions to the voice and re-editing fixed it (0 overlaps).
- **Versus the draft:** cleaner fine detail and textures, but the difference is small at phone size (see
  `out/what-if-lab/compare/wil-001_draft_vs_final.jpg`). Only the GPU finals add native 3D camera motion in every
  shot plus motion blur. That needs RunPod funds.
