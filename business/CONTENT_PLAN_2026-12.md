# Content plan: YouTube at several lengths + a TikTok growth feed (written 2026-12-02, 23:00 UTC)

Owner ask: "high quality videos of different lengths for YouTube, and some more slop style engagement bait videos to
post on TT to grow to reach TT Shop followers". Status first, then the plan.

## Where we are
| Item | State |
|---|---|
| Postable What If Lab Shorts | **7 ready**, all QA PASS 16/16, not posted: wil-001 black hole, 002 Moon gone, 003 awake 72 h, 004 friction gone, 007 power off, 008 no water 3 days, 010 Sun gone 5 s (`out/what-if-lab/*-final/`) |
| Held / missing | wil-009 gravity off (physics, owner picks a reframe); wil-005 Earth cracked and wil-006 into Jupiter need their scenes built |
| Lost Towns (Centralia v3) | Voice, script, audio done; final render + post package open (`centralia/V3_STATUS.md`) |
| Reusable 3D | Max (poses, expressions, outfits); space: black hole, Earth/Moon, Sun/Earth; interiors: bedroom, kitchen, clock, gauge; city street (day/night, skyline, slope, close-ups, friction/gravity/power switches) |
| Cost so far | 3 GPU runs, $1.59 total for 7 finals (~$0.23 per Short) |
| Posting | **Blocked on the owner:** YouTube/TikTok accounts + Metricool connection need your login. Everything goes to Metricool "for review"; nothing posts without you. |

## YouTube: three lengths
1. **Shorts, 30-40 s (have 7):** 1 per day from tomorrow once the channel exists. New ones cost ~$0.25 GPU and
   ~1-2 h of my time when the scenes exist; +1-2 h when a new scene is needed.
2. **60-90 s "bundles" (new, near-free):** 2-3 related What-Ifs joined with a bridge line ("Friction gone. Now the
   power."), reusing the rendered stills; only new narration + edit. Candidates: "5 seconds without..." (friction,
   power, Sun, gravity once fixed), "Your body vs..." (72 h awake, 3 days without water). Needs a small `factory`
   feature: build from several scripts' cached shots.
3. **Long-form 8-12 min, horizontal, 1 per week later:** one big premise in depth (e.g. "What if the Moon
   disappeared: hour by hour"), ~120-150 shots. GPU ~2 h on a 4090 (~$1.80) as stills + moves; most of the work is
   script, fact-check and new scenes. Scenes are framed for vertical today, so each needs a 16:9 camera pass.
   Lost Towns long-form follows the Centralia research brief.

## TikTok: a cheap, high-volume growth feed
Goal: followers toward the TikTok Shop threshold (check the current number in TikTok's Creator Center; MASTER_PLAN
says ~5,000, and Seller Center has a no-minimum route). 2-3 posts a day, all cut from footage we already have, so
almost no GPU cost.
- **Formats:** 8-15 s single-punch clips (one consequence, one big caption); "which is worse?" pairs (no friction
  vs no power) that invite a comment answer; perfect loops (last line flows into the first); "wait for second 5"
  reveals; Max reaction cut-ins; 3-frame countdowns ("3 things that stop in 5 s without power").
- **Keep it original:** TikTok down-ranks pure engagement bait ("comment 1 if...") and reposted or near-duplicate
  clips, and that can hurt a Shop application. Questions that ask for a real opinion are fine; each clip gets its
  own cut, caption and hook.
- **Followers who buy:** random viral followers rarely buy. Pick the Shop niche first (MASTER_PLAN section 3) and
  bend part of the feed toward it (e.g. if the niche is gadgets or home: "what if your fridge lost power for a
  day" fits the power-off footage).

## Next steps (mine unless marked)
1. Build the "bundle" feature, then the first 2 bundles (no GPU).
2. Cut the first 10 TikTok clips from the 7 finals; script hooks/captions per clip.
3. Build wil-005 / wil-006 scenes; render with the next GPU run.
4. **Owner:** log in to create the YouTube/TikTok accounts and connect Metricool; pick the TikTok Shop niche; pick a
   wil-009 reframe (`business/FACTCHECK_BATCH2.md`).
