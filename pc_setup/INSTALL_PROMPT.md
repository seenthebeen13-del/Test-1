# Paste this into a Claude Code chat on your PC

Open the Claude app → **Code** tab → new chat → **Local** → pick the folder `Documents\EveryLevel\Test-1`. Then copy everything inside the box below and send it.

---

```
You're setting up my PC as the render machine for my animated YouTube channels. The project is this folder
(branch claude/gracious-babbage-cbie1w). I already ran pc_setup/setup_pc.ps1 (Git, Node 22, Python, FFmpeg,
and npm install in studio/). Read business/TIKTOK_TIPS.md first for the background.

Safety first: for every repo below, read its README and skill/plugin files BEFORE installing. Stop and tell
me if anything runs remote scripts you can't see (curl | bash, obfuscated code), asks for passwords or keys,
or sends my files anywhere. Install only from the official GitHub repos listed here.

1. Skills (clone into %USERPROFILE%\.claude\skills\<name>):
   - mromidev/claude-animated-shorts  -> folder name "cartoon-3d-short"  (main animation engine, MIT)
   - heygen-com/hyperframes           -> follow its README for the Claude Code skill install (explainers, Apache-2.0)
   - bangtutorial/bang-motion         -> openers/intros (MIT)
   - blader/humanizer                 -> makes narration sound less AI (MIT)
   - coreyhaines31/marketingskills    -> titles/SEO/copy (MIT)
   - mvanhorn/last30days-skill        -> trend research (MIT)
2. Plugins/tools that save usage (follow each README's Windows instructions):
   - thedotmack/claude-mem  (memory across chats)
   - rtk-ai/rtk             (shrinks command output)
3. GPU check: my card is a GTX 970 (4 GB). Make sure Chrome or the Remotion headless browser uses the GPU via ANGLE
   (not SwiftShader). Then, in studio/, render 4 stills of the bridge example:
   node scripts/bridge-stills.mjs out/test/x_ 100,400,900,1500 0.5
   (set CHROME to my Chrome path, GL=angle). The template's 3D props (Kenney Nature Kit, CC0) go in
   studio/public/bridge/kenney/*.glb: download the Nature Kit from kenney.nl if they're missing.
   In the cloud these stills came out as a blank sky-blue frame (only the CSS background, no 3D) even though a
   simple three.js test rendered fine, so if mine are blank too, debug it: check WebGL errors, the R3F/@remotion/three
   versions, and whether the canvas draws at all.
4. Show me the 4 stills and the time per still, and the list of what installed OK / what failed.
5. Write a short report to pc_setup/PC_REPORT.md and commit + push it on this branch so my cloud chat can read it.

Don't post anything anywhere. Don't change my NVIDIA or Windows settings without asking.
```

---

### If the "Code" tab or local chats aren't available
Update the Claude app (menu → **Help → Check for Updates**), then fully quit it from the system tray and reopen it.
