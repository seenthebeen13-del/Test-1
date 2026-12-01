# PC render machine: setup report (2026-12-01)

PC: Windows 10 Pro, NVIDIA GeForce GTX 970 (4 GB, driver 32.0.15.8278), Chrome 158.0.8127.88, Node 22, Python 3.12.10, FFmpeg.

## Result: the bridge renders on the GPU

`node scripts/bridge-stills.mjs out/test/x_ 100,400,900,1500 0.5` with `CHROME=C:/Program Files/Google/Chrome/Application/chrome.exe`, `GL=angle`:

| Frame | Time (540x960) |
|---|---|
| 100 | 5.2 s |
| 400 | 5.3 s |
| 900 | 4.9 s |
| 1500 | 4.4 s |

The bundle step runs once, before the first still. The four stills side by side are in [`pc_test_stills.jpg`](pc_test_stills.jpg).

**GPU check:** headless Chrome with `gl: "angle"` reports `ANGLE (NVIDIA, NVIDIA GeForce GTX 970 Direct3D11 vs_5_0 ps_5_0, D3D11)`, max texture 16384. SwiftShader only appears when it is forced (`gl: "swangle"`). No NVIDIA or Windows settings were changed.

## Why the stills were blank (cloud and PC): fixed

**Cause:** `@react-three/postprocessing` 3.1.0 and later (we had `^3.2.2` → 3.2.2) build the `EffectComposer` in a `useEffect` and store it with `setState`. Its `useFrame` returns early until that state is set, but it still claims render priority 1, so R3F skips its own default render. Remotion renders each still with a **single** `advance()`, and that one tick runs before the composer exists. Nothing is drawn, the WebGL canvas stays transparent, and only the CSS background `#cfe3f2` shows.

**Evidence:** a probe inside the canvas at frame 400 showed 402 meshes in the scene, the camera posed correctly, the kit loaded (26/26), no WebGL errors, but `renderer.info.render.calls = 0` and every pixel `0,0,0,0`. Turning off ink/lens/bloom/grade did not help, because the composer itself never ran. Version 3.0.4 creates the composer synchronously in `useMemo`, and with it the same code renders the full scene.

**Fix (committed):** `studio/package.json` pins `"@react-three/postprocessing": "3.0.4"` (exact), and `package-lock.json` is updated. No source changes. **Don't let it float back to `^3.x`.** If a later version is needed, the alternative is to trigger a second `advance()` once the composer is ready.

Two harmless console warnings with three 0.187: `THREE.Clock deprecated`, and `PCFSoftShadowMap has been removed, using PCFShadowMap`. The second means shadow edges are a little harder than with the three version the template was built on. Compare against the reference if shadows look off.

## Kenney props

`studio/public/` did not exist. Downloaded from kenney.nl (CC0) and copied the 26 models `world.ts` asks for into `studio/public/bridge/kenney/`:
- **Nature Kit:** tree_oak, tree_default, tree_detailed, tree_fat, tree_cone, plant_bush*, flower_*A, grass, grass_large, lily_large, canoe
- **Fantasy Town Kit** (also Kenney, CC0; the template uses it for these): tree-high-round, tree, hedge, lantern, cart, stall-red/green/bench, banner-red/green, windmill, plus its `Textures/colormap.png`

`public/` is git-ignored, so the cloud copy still won't have these files.

## Installed OK

Skills in `%USERPROFILE%\.claude\skills\`, each read before installing (README, SKILL.md and scripts scanned for remote execution, obfuscation and credential requests):

| Skill(s) | Source (commit) | How | Notes |
|---|---|---|---|
| `cartoon-3d-short` | mromidev/claude-animated-shorts (e3b817b), MIT | git clone | `references/` holds frames from the private style study: never upload or publish them |
| `hyperframes`, `hyperframes-cli`, `hyperframes-registry`, `media-use`, `reverse-any-video`, `style-sampling` | heygen-com/hyperframes (e023664), Apache-2.0 | copied the "Core Skills" set from the repo's `skills/` | Did not run `npx skills add` (third-party installer). `media-use` can call HeyGen/Gemini only if you give it a key; the free local tools work without one |
| `bang-motion` | bangtutorial/bang-motion (c1aa65e), MIT | git clone | Written in Indonesian. Deliverables load GSAP and fonts from a CDN |
| `humanizer` | blader/humanizer (a32f244), MIT | git clone | Prompt only, no code |
| `copywriting`, `copy-editing`, `seo-audit`, `ai-seo`, `content-strategy`, `social`, `video`, `marketing-psychology`, `marketing-ideas`, `customer-research`, `product-marketing` | coreyhaines31/marketingskills (68882ca), MIT | copied 11 of 49 skills | Only the ones for titles/SEO/copy/content, so ~49 skill descriptions don't use up context in every chat. Copy more from the repo when needed |
| `last30days` | mvanhorn/last30days-skill (d82c139), MIT | copied `skills/last30days` | Needs Python 3.12+ (now installed). Works with no keys. All API keys are optional, and it asks before reading browser cookies. Don't give it keys unless you want paid sources |

Tools:
- **rtk 1.3.0** (rtk-ai/rtk) via `winget install rtk-ai.rtk`. That is the official GitHub release zip, SHA256 verified by winget. `rtk init -g` added a `PreToolUse` Bash hook to `~/.claude/settings.json` (backup: `settings.json.pre-rtk.bak`) and `~/.claude/RTK.md`. Telemetry is **off** (opt-in only, never enabled). Restart the Claude app so the hook and the new PATH take effect.
- **Python 3.12.10** via winget. **`setup_pc.ps1` has a bug:** its `Have python` check is fooled by the Microsoft Store `python.exe` stub in `WindowsApps`, so it skipped installing Python. Fix the check (e.g. run `python --version` and check it succeeds) before using the script on another PC.

## Not installed (stopped, per the safety rules)

- **claude-mem** (thedotmack/claude-mem). Its installer asks you to sign in to claude-mem with an email. The recommended "observer" option starts a 30-day trial **that asks for a payment method**. Anonymous usage analytics are **on by default**, cloud sync to cmem.ai is opt-in, and screenshots are kept by default. The free option runs memory compression on your Anthropic plan, which uses up usage instead of saving it. Its README also says the agent must not make these choices for you. It installs through `npx` (npm), not directly from GitHub. **Your call:** if you want it, run `npx claude-mem install` yourself, choose your Anthropic plan as provider, skip sign-in, and run `npx claude-mem telemetry disable`.

## claude-hud: installed (with the user's OK)

jarrodwatts/claude-hud v0.17.2 @ 579dbbf (MIT), the same commit that was reviewed. The review was clean: no telemetry, no sign-in or payment, network access blocked by its own import fence, and it only runs `git`/`jj`.
- This PC has no `claude` command on PATH, so the install used the CLI bundled with the desktop app (`Claude-Data\...\claude-code\2.1.332\claude.exe`): `plugin marketplace add jarrodwatts/claude-hud`, then `plugin install claude-hud@claude-hud` (user scope, enabled).
- The status line was set with the plugin's own `hud install`, which is what `/hud` runs. It writes `statusLine` → `~/.claude/plugins/claude-hud/statusline.cmd`, which runs Node 26.14 (supported). Backups: `settings.json.pre-hud.bak` and `settings.json.bak.20261201T222642`. The rtk hook is still there. No other status line was replaced, and ccstatusline is not installed.
- **Test:** `hud preview` renders `[Opus 5.5] │ my-project / Context █████░░░░░ 45%`. `hud doctor` reports no problems apart from "Claude Code hasn't run the HUD yet".
- **Desktop Code tab:** not seen yet. The session that ran the install never called the status line (`lastRender: null`). Restart the Claude app, send a message, and run `hud doctor` again: `lastRender` filled in means the app ran it. Status lines are a terminal UI feature, so the Code tab may never show it. It does show in `claude` run in a terminal.

## Other notes
- `npm` on this PC holds back package install scripts (`esbuild` postinstall was not approved). Renders work anyway. Only change this if a build complains.
- Remotion bundles go to `%TEMP%` (C: has 107 GB free, D: 146 GB). Set `REMOTION_TMP=D:/remotion-tmp` for long sessions. Each bundle copies `public/`, which is small for now.
