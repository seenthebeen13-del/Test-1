# TikTok research: 34 videos, every tip, and what we do about it

All 34 videos are covered below. How I watched them: for each video, the full spoken transcript (TikTok's captions, or my own transcription when there were none), the caption text, and a frame sheet of 18–42 frames across the whole video. Raw notes and frames are in the session scratchpad, not in this public repo.

Verdicts: ✅ **DO** (install or adopt) · 🟡 **LATER** (useful once something else is in place) · ❌ **SKIP** (with the reason).

---

## The 5 things that matter most

1. **The style you want already has an open-source recipe.** (#21, #24, #20)
   Rick's Clips–style shorts are *flat 2D cartoon characters in a painted 3D world*, built in code with **Three.js inside Remotion**, not Blender or AI video.
   **mromidev/claude-animated-shorts** (MIT, 5.8k★) is a complete skill measured from 20 reference shorts: style bible, camera rules, ink outlines, lens blur, lighting presets, character drawing kit, synthesized music and sound effects, and frame QA. ✅ **This replaces our Blender still-image pipeline as the main engine.**

2. **Quality before quantity.** (#20, the creator who grew a 2-video channel to 50k views)
   - He spent 3–4 weeks and six versions before posting anything.
   - He compared every version to the reference frame by frame, using separate agents for characters, lighting, camera and finding mistakes.
   - The number YouTube rewarded was **shares** (851 on the first video), not the hook or retention.
   - His three rules: real effort, get better every video (post 3, get feedback, improve), stay original.
   → Matches your call to go back to the drawing board. **Plan change: no daily posting until the new engine hits "version 6" quality.**

3. **Shorts alone won't reach $2,000/month.** (#15)
   - Shorts RPM: **$0.10–0.20** per 1,000 views.
   - Regular long-form (8–30 min): **$5–9**.
   - "Ultra long-form" (1.5–10 hour fall-asleep videos): **$25–40**. The example channel made $2,200 in 2 weeks from fewer than 3,000 views a day.
   → For $2k/month: Shorts would need **10–20 million views/month**; sleep-length videos at $30 RPM need about **67,000**.
   - **Use Shorts to grow, long-form to earn.** A natural fit: "Every Level of ___" and "What If ___" full-length versions, plus 1–3 hour "to fall asleep to" compilations built from our own episodes.
   - ⚠️ #15 uses Harry Potter images and franchise topics. That risks copyright claims and "reused content" demonetization, so we use only our own visuals and stories.

4. **Make the video in code, then check it with agents.** (#24, #20, #18, #14)
   Every serious workflow does the same loop: script → voice with word timings → shot plan → render → agents compare frames against a measured style guide → fix → final render. That's the loop the animated-shorts skill already has.

5. **Vet everything before installing.** (#1)
   NVIDIA found about 1 in 20 public Claude skills is malicious. I only recommend tools with high stars, an open license, recent updates, and a known author, and I read the skill files before using them.

---

## Every video

| # | Creator | What it's about | Tips | Verdict |
|---|---|---|---|---|
| 1 | nathanhodgson.ai | 5 skills to 10x Claude | claude-mem (memory), Headroom (−20% tokens), Claude Code Setup, OmniRoute (free models), Task Observer. Warning: 1 in 20 skills is malicious | ✅ claude-mem on the PC (121k★, Apache). ❌ OmniRoute/Headroom (see "Power and token savers") |
| 2 | johann_andre | YouTube Agent Skill | 11 YouTube skills: hooks, titles, comments, weekly plan, virality | ✅ **Already installed** (it's the `/yt-*` set we use) |
| 3 | appswithkenn | Composio connector | 1,000+ apps incl. YouTube through one MCP link | 🟡 We already have Windsor.ai + Metricool for YouTube. Add only if those fall short |
| 4 | austinrabinyt | AI dropshipping | AI store builder, ImportYeti for suppliers, adlibrary.io winning ads → Claude scripts → image ads | 🟡 For the TikTok Shop account later |
| 5 | jp.middleton | "Find Skills" skill search | Search engine for skills | ❌ I can search GitHub directly and vet each result |
| 6 | nocode.joshua | 5 beginner skills | Humanizer, Skill Creator, Grill Me, Caveman, Marketing Skills | ✅ Humanizer (narration sounds less AI). ✅ Marketing Skills (titles, SEO). 🟡 Grill Me. Skill Creator is already built in |
| 7 | benkimball.ai | 5 MCPs | Perplexity, Playwright, Firecrawl, HyperFrames, Chrome MCP | ✅ HyperFrames. Playwright/Chrome: already have. ❌ Perplexity/Firecrawl (paid, overlaps web search) |
| 8 | noahdoesresearch | Higgsfield MCP | Screenshot a viral channel → Higgsfield generates the videos | ❌ Paid AI video, generic look; the opposite of #20's advice |
| 9 | grundstrombiz | Vox-style explainers with HyperFrames | Topic → script → voice → coded scenes → MP4, text stays sharp | ✅ For **What If Lab** (explainer style) |
| 10 | turnerfinance | AI TikTok Shop videos | 8-second product videos remade from top sellers; Trending tab | 🟡 For the TikTok Shop account later |
| 11 | saraevarchive | Nexlev MCP | Find channels under 100k subs with viral videos, estimated revenue, competitor check | 🟡 Free to start. Good for niche picking once channels are running |
| 12 | ray_fu | Higgsfield "$10k/month" | Run 3–5 channels; pick high-RPM niches (tech, finance); ElevenLabs MCP for voice | ❌ Higgsfield (paid). ✅ Takeaway kept: niche RPM matters |
| 13 | nicksaraevdaily | 20 free animation tools | Remotion Skills, Motion Canvas, Manim, Blender (rigging), Matter.js (2D physics) | ✅ Remotion (core engine). 🟡 Matter.js for physics gags in What If |
| 14 | jackroberts____ | 3 repos for videos that don't look AI | Vox Explainer (needs paid voice/visual key), Claude Drawing Skill (83 painted styles in code), Bang Motion (camera-moving openers) | ✅ Bang Motion (MIT) for channel intros. 🟡 Drawing Skill for thumbnails and backgrounds. ❌ Vox Explainer (needs a paid key) |
| 15 | blakeryan052 | $5k/month ultra-long-form channel (18 min) | RPM by format (see #3 above); copy a niche's best videos and thumbnails; produce.io for 2-hour scripts and slideshow videos | ✅ **Revenue insight adopted.** ❌ Copying franchise channels and paid produce.io |
| 16 | sebintel | 5 Claude Code plugins | OmniRoute, Superpowers, Caveman, Claude Code Setup, Claude Security | Superpowers: already installed. Others are for programmers |
| 17 | ai.gustas | 4 token savers | Ponytail, Graphify, RTK (−60–90% on terminal output), UI UX Pro Max | ✅ RTK on the PC. ❌ Graphify/Ponytail/UI UX (built for software projects) |
| 18 | viralex.aii | AI video editor in Claude Code | Folder setup (raw/references/done); install FFmpeg+libass, faster-whisper, Remotion, HyperFrames; build style.md from reels you like; "take inspiration, don't copy" | ✅ Same toolset as ours. We'll add a measured `style.md` per channel. ❌ yt-dlp for YouTube (we don't download YouTube) |
| 19 | chase_ai_ | 5 free plugins | Impeccable, Claudex Loop, Playwright, HyperFrames, Last 30 Days | ✅ HyperFrames. ✅ Last 30 Days (trend research for topics, 79k★, MIT). ❌ Impeccable/Claudex (web design and coding) |
| 20 | mrbombastic_53 | Real stats: growing an AI animation channel (8 min) | See "The 5 things," #2 | ✅ **Adopted as our quality rule** |
| 21 | mrbombastic_53 | 3D cartoon shorts with Opus + Three.js | Rick's Clips and "iFology" style; long-form 3D cartoons pulling hundreds of thousands of views; Three.js code, no video models | ✅ Engine choice confirmed |
| 22 | dropship | AI built a store overnight | Dropship.io MCP → Shopify → ads → Meta MCP | 🟡 TikTok Shop / e-commerce later |
| 23 | realdavidmar | TikTok Shop for beginners | Mostly a pitch for a live class | ❌ Little usable content |
| 24 | duncanrogoff | Claude Animated Shorts skill | Topic → facts → script → voice → shot plan → render in code → agents check frames against a style guide from 20 viral shorts; end on a cliffhanger so comments vote on the next episode | ✅ **The core tool.** ✅ Cliffhanger and vote format for episodes |
| 25 | user6315886658801 | "Claude built a $10k/month channel" (15 min) | Long-form animated history/science channel made in Claude Code: monetized 7 days after the first post, about $100/day, plus **ebook sales from the description link** (Shorts can't carry links). Shows several channels under a month old with 1–4.6M-view videos. **"Style remix"**: take a topic that got millions of views years ago and remake it with your own script in the new animation style. **Warning: everyone is now copying "What if" videos**; apply the style to a niche nobody animates yet. Expect the first ~10 videos to flop | ✅ Style-remix method for topic picking. ⚠️ **What If Lab needs a twist** (a narrower, less-crowded angle) before launch. ✅ Long-form + description links |
| 26 | user6315886658801 | $410k from one faceless channel | Pick niches that (1) allow **longer videos** (more ad slots), (2) attract **US/Australian** viewers, (3) attract **viewers over 40** (more spending money). Second income: **sell a digital product** (a PDF guide) built from what the comments ask for. The tool shown (Solo) is paid | ✅ Niche rules adopted. 🟡 Digital product once a channel has an audience. ❌ Solo (paid) |
| 27 | user6315886658801 | 33 ways YouTubers use Claude (14 min) | **Stickman-explainer channel built entirely in code** (Remotion, coded visuals per line, SFX, original music): ~5M long-form views, $1k+/day from ads; **3 thumbnails per video** with YouTube's built-in A/B test; **dub into other languages** as extra audio tracks (same video, new countries); mine competitors' comments for unanswered questions and the exact words to use in titles; line the retention graph up with the script to find the line that loses people; turn our best scripts into a "voice" skill; flag videos with below-average CTR and re-title them; Claude in Chrome to sort and draft comment replies | ✅ Thumbnail A/B, comment mining, retention check, low-CTR re-titles (our `/yt-*` skills already do retention, comments and packaging). ✅ **Dubbing** once a video works in English (cheap reach). ✅ Confirms code-made animation earns |
| 28 | mrbombastic_53 | Faceless Shorts with Claude + ChatGPT | Shown: $60k profit from 369M Shorts views in 90 days, i.e. **≈ $0.16 per 1,000 views**. Claims Shorts pay ~$0.20 per 1,000 now (up from $0.05–0.09 a year ago) and that fewer people are starting faceless channels than in 2023–25 | ✅ Used for the revenue math: $2,000/month from Shorts alone ≈ 10M+ views/month |
| 29 | kallaway.marketing | Claude as a content machine | Audience Bullseye (6 questions → competitor topics ranked top/middle/bottom of funnel), Hook Machine (study top hooks, write variations), Content Strategy Audit | ✅ We'll run these three as recurring steps (our `/yt-viral` and `/yt-script` cover most of it) |
| 30 | benkimball.ai | OpenMontage | Open-source "production studio": researcher, scriptwriter, voice, editor agents; 12 pipelines | 🟡 AGPL license, 85k★. Overlaps what we're building; worth a look later for B-roll and music steps |
| 31 | samdespo | Beginner plugins | Impeccable, Ponytail, Playwright, HyperFrames/Remotion, Grill Me | Same tools as above. The creator prefers Remotion's motion-graphics quality over HyperFrames |
| 32 | nicksaraev.extra | 5 free repos for 3D with Claude | Three.js (scenes, lights, cameras), Blender (model, rig, render), a "3D Animator" skill (motion capture, lip sync), Ammo.js (real physics), FFmpeg (encode) | ✅ Three.js and FFmpeg are already core; Blender kept for special shots. 🟡 Ammo.js only for physics-heavy What If scenes. ❌ The "3D Animator" skill: I couldn't find a well-known, licensed repo by that name (only small unlicensed copies), so we skip it. Lip sync for our flat cartoon characters can be driven from the voice's word timings we already make |
| 33 | benkimball.ai | Top 5 Claude skills for YouTube | Outliers (find videos beating their channel → adapt the topic), Packaging (5 scored title+thumbnail pairs → A/B test), Script (hook and retention-focused), Retention (timestamps where viewers leave), Comments → ideas | ✅ **Already installed**: our `/yt-viral`, `/yt-package`, `/yt-script`, `/yt-retention` and `/yt-comment` do exactly these five |
| 34 | vibecodingiseasy | 11 skills and repos | Grill Me, Superpowers, Office skills (Word/Excel/PowerPoint), Frontend Design, web-app testing, deploy to Vercel, Planning with Files (plans survive a cleared chat), Co-authoring, Skill Creator, "Awesome Claude Skills" list, a collection of video-making prompts | Already have: Superpowers, Office files, Frontend Design, Skill Creator, browser testing. ❌ Vercel, web-app testing and co-authoring (for building websites and docs, not videos). 🟡 Grill Me before big new formats. Our project notes already do the "plan survives a new chat" job |

---

## The new production stack

| Job | Tool | Why |
|---|---|---|
| **Animated story shorts** (Every Level, Blocky Life) | **claude-animated-shorts** (Three.js in Remotion) | The exact look we want, with measured rules; renders on your GPU through Chrome |
| **Explainers** (What If Lab) | **HyperFrames** + Remotion | Sharp text, diagrams, motion graphics |
| **Intros and openers** | **Bang Motion** | A distinct opener per channel |
| Captions, cuts, mixing | FFmpeg + faster-whisper (already set up) | Word-level captions |
| Voice | ElevenLabs (you still need to sign up) or vidIQ voices | |
| Research | `/yt-viral`, Last 30 Days, Nexlev (later) | Topics backed by data |
| Writing polish | Humanizer, Marketing Skills | Less AI-sounding narration, better titles |
| Blender | Kept for special 3D shots only | No longer the main engine |

## Power and token savers (for the Claude Code chat on your PC)
- ✅ **RTK**: compresses command output before Claude reads it. Saves usage on long render sessions.
- ✅ **claude-mem**: remembers past sessions, so a new PC chat doesn't start from zero (your GPU chat closed, and that context was lost).
- ❌ **Caveman**: makes replies terse to the point of being hard to follow for non-programmers. Not worth it for you.
- ❌ **OmniRoute / 9router**: sends your work through third-party free models. Quality drops and it may break providers' terms.
- Rendering power: render stills at half resolution while designing (3–8 s each); do full 2K renders only for finals.
