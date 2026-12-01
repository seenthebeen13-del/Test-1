# Where we left off (2026-12-01)

## Project
YouTube/TikTok channel test: animated "Your Life at Every Level of ___" videos.
Pilot episode: **Your Life at Every Level of Deep Sea Diver** (~6:41, vertical 9:16).
Reference format studied: green-banner "Your Life at Every Level of Living Paycheck to Paycheck"
(structure only; do not copy its art, script or narration).

## Done
- YouTube skills installed in `.claude/skills/` (`/yt-script`, `/yt-package`, `/yt-viral`, ...).
- Script locked: `script/script_v3.py` (154 shots, max 3.4 s per shot, max 8 words per line).
  - Arc: cold open -> backstory -> dive school -> 6 levels (harbor mistake, offshore crack find,
    saturation/mom in hospital, the slip, supervisor ego, instructor) -> retirement -> close.
  - Cast: Eli (lead), Hank (mentor), Trent (nemesis), Denise (mom), Maya (sister), Jonah, the car wash kid.
  - Decompression changed to 1 day at the user's request (real saturation decompression takes days).
- Shot list + captions: `script/shot_list_v3.csv`, `script/captions_v3.srt`.
- Blender pipeline (Workbench flat style, outlines): `blender/chars.py` (cast), `blender/coldopen.py` (shots 1-4),
  `blender/render_coldopen.sh` (render + burn captions), `blender/make_ass.py` (caption/banner styling).
- Character lineup approved for testing: `renders/character_lineup.png`.
- Cold open test render: `renders/cold_open_test.mp4` (silent; no voiceover yet).

## Next
1. User sets up their PC: GTX 970 (4 GB), 16 GB RAM.
   - Install Blender 4.x and the latest NVIDIA driver.
   - Claude desktop app -> Settings -> Claude Code -> Remote Control -> add a folder (e.g. Documents\DeepSeaDiver).
   - Then Claude requests that folder and renders there with EEVEE (soft shadows, lamp glow, light rays, depth).
2. Get feedback on the cold open test (motion, style, captions, banner).
3. Upgrade the look for EEVEE on the GPU, then build the ~25 locations shot by shot.
4. Voiceover: pick a licensed TTS voice (or the user's own), generate narration, time to captions.
5. Thumbnail + title via `/yt-package`; upload as private for review. Nothing publishes without approval.

## Open items
- Verify salary/diving figures before publishing ($25/hr start, pay doubling offshore,
  several thousand $/week in saturation, $4,000 camera, $9,000 school loan).
- Higgsfield (cloud AI video) discussed: possible later for backgrounds, not for the consistent cast.
- Topics ruled out for the channel: drug dealer, cartel (demonetization/removal risk); politician only as clear fiction.
