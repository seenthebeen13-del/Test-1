# What If Lab: scripts v2 (generated from content/what-if-lab/*/script.yaml; edit the YAML, then regenerate)

Hooks are scored by `factory/hookscore.py` (deterministic); the top one is used. Lines marked WARN are fact claims that stay flagged until checked.

## What If You Fell Into a Black Hole?  (`wil-001-black-hole`)

13 lines, 94 words, ~38 s at 150 wpm. Format: what_if_pov_timeline.

**Hook variants**

| Score | Band | Formula | Hook |
|---|---|---|---|
| 62.8 | WORKABLE | The Question | You fall into a black hole feet first. Why do your feet die before your head? ✅ |
| 57.2 | WORKABLE | The Question | You fall into a black hole feet first. Why would a giant one never kill you? |
| 43.2 | WEAK | The Impossible Claim | Never fall into a small black hole. Pick the giant one. Here's why. |
| 37.5 | WEAK | Unclassified | You just fell into a black hole. Your feet are already being stretched. |
| 32.7 | WEAK | Unclassified | Bigger black holes are safer to fall into. Here's why you'd survive the giant one. |

| # | Line | On screen | Visual (scene + params) | Fact |
|---|---|---|---|---|
| 1 | You fall into a black hole feet first. |  | `space.black_hole` size=giant, view=wide, astronaut=far · push_in |  |
| 2 | Why do your feet die before your head? |  | `space.astronaut_fall` expr=worried, stretch=1.0, bh=giant, view=front · orbit_left |  |
| 3 | Start with a small one: ten Suns heavy. | 10 SUNS | `space.black_hole` size=small, view=close, astronaut=none · pull_out | ⚠️ Stellar-mass black holes are roughly 5-20 solar masses; 10 is typical | NASA black hole basics |
| 4 | Gravity pulls your feet harder than your head. |  | `space.astronaut_fall` expr=scared, stretch=1.3, bh=small, view=side, arrows=True · slide_right | ⚠️ Tidal force = difference in gravity between head and feet | any GR textbook / NASA |
| 5 | That difference rips you into a noodle. |  | `space.astronaut_fall` expr=shock, stretch=2.8, bh=small, view=side · push_in |  |
| 6 | Scientists actually call it spaghettification. | SPAGHETTIFICATION | `space.noodle_spiral`  · orbit_right | ⚠️ Term popularised by Stephen Hawking, A Brief History of Time (1988) | Hawking 1988 |
| 7 | Now try a giant: four million Suns. | 4,000,000 SUNS | `space.black_hole` size=giant, view=wide, astronaut=tiny · pull_out | ⚠️ Sagittarius A* ~4.3 million solar masses | GRAVITY Collaboration 2019; EHT 2022 |
| 8 | The stretch at its edge is gentle. |  | `space.astronaut_fall` expr=calm, stretch=1.0, bh=giant, view=front · drift_up | ⚠️ Tidal force at the horizon scales as 1/M^2: weak for supermassive holes | Taylor & Wheeler, Exploring Black Holes |
| 9 | You float across the edge in one piece. |  | `space.horizon_cross`  · push_in | ⚠️ Nothing local marks the event horizon of a supermassive hole | Taylor & Wheeler |
| 10 | But your friends outside see something stranger. |  | `space.ship_watch` astronaut=frozen_red · slide_left |  |
| 11 | You slow down, turn red, and fade. |  | `space.astronaut_fall` expr=calm, stretch=1.0, bh=giant, view=front, tint=#FF4A2A, fade=0.55 · pull_out | ⚠️ Distant observers see infalling objects slow, redshift and dim (gravitational time dilation) | NASA / Thorne |
| 12 | To them, you never fall in. |  | `space.black_hole` size=giant, view=wide, astronaut=frozen_red, ship=True · orbit_left | ⚠️ Outside observers never see the crossing; the image freezes and fades at the horizon | Thorne, Black Holes & Time Warps |
| 13 | So which black hole would you jump into? |  | `space.two_holes`  · push_in |  |

**YouTube title:** What If You Fell Into a Black Hole?  
**TikTok caption:** Small black hole or giant one: which would you jump into? 🕳️

## What If the Moon Disappeared Tonight?  (`wil-002-moon-gone`)

13 lines, 84 words, ~34 s at 150 wpm. Format: what_if_pov_timeline.

**Hook variants**

| Score | Band | Formula | Hook |
|---|---|---|---|
| 67.9 | WORKABLE | The Question | You lose the Moon tonight. Why would your seasons never recover? ✅ |
| 64.8 | WORKABLE | The Question | Tonight, you lose the Moon. Why do your oceans feel it first? |
| 41.9 | WEAK | The Impossible Claim | Delete the Moon for one night. Earth would never be the same. |
| 39.2 | WEAK | Unclassified | You look up. The Moon is gone. Here's what breaks first. |
| 38.9 | WEAK | Unclassified | Tonight, the Moon just vanishes. Your oceans feel it first. |

| # | Line | On screen | Visual (scene + params) | Fact |
|---|---|---|---|---|
| 1 | You lose the Moon tonight. |  | `earth.night_coast` moon=True, moon_fade=True, max=look_up, tide=high · push_in |  |
| 2 | Why would your seasons never recover? |  | `space_earth.earth` view=wide, axis=True, tilt=23.4, climate=normal · orbit_left |  |
| 3 | The Moon drives most of your tides. |  | `space_earth.earth_moon` bulge=True · slide_right | ⚠️ Moon's tidal force is about 2.2x the Sun's | NOAA Tides & Currents |
| 4 | Without it, tides shrink to about a third. | TIDES: 1/3 | `earth.night_coast` moon=False, max=none, tide=low · drift_down | ⚠️ Solar tides ~46% of lunar; Sun-only range ~1/3 of today's spring range | NOAA |
| 5 | Coral that spawns by moonlight loses its clock. |  | `earth.reef` spawning=True, moonlight=False · push_in | ⚠️ Great Barrier Reef mass spawning is timed by the lunar cycle | AIMS; Babcock et al. 1986 |
| 6 | Your nights go truly dark. |  | `earth.night_coast` moon=False, max=flashlight, tide=high, stars=1.6 · pull_out |  |
| 7 | Only starlight. Every single night. |  | `earth.night_sky` milky_way=True · crane_down |  |
| 8 | But the real danger is slower. |  | `space_earth.earth` view=lonely, axis=False, climate=normal · push_in |  |
| 9 | The Moon keeps Earth's tilt steady. | TILT: 23.4° | `space_earth.earth_moon` axis=True, orbit_ring=True · orbit_right | ⚠️ The Moon stabilises Earth's obliquity | Laskar, Joutel & Robutel 1993 (Nature) |
| 10 | Without it, the tilt could swing wildly. |  | `space_earth.earth` view=close, axis=True, tilt=52, wobble=True, climate=normal · slide_left | ⚠️ Without the Moon obliquity could vary chaotically (0-85 deg) over millions of years | Laskar et al. 1993; later work suggests smaller swings |
| 11 | Ice ages. Scorching summers. Seasons gone wild. |  | `space_earth.earth` view=close, axis=False, climate=split · orbit_left | ⚠️ Large obliquity swings drive extreme seasonal climate | Laskar et al. 1993 |
| 12 | And the Moon drifts away right now. | 3.8 CM / YEAR | `space_earth.earth_moon` recede=True · pull_out | ⚠️ Lunar recession ~3.8 cm/yr measured by Apollo laser ranging | NASA LLR |
| 13 | So look up tonight, while it's there. |  | `earth.night_coast` moon=True, moon_fade=False, max=look_up, tide=high · drift_up |  |

**YouTube title:** What If the Moon Disappeared Tonight?  
**TikTok caption:** Would you even notice the tides first? 🌙

## What If You Stayed Awake for 72 Hours?  (`wil-003-awake-72h`)

12 lines, 76 words, ~30 s at 150 wpm. Format: what_if_pov_timeline.

**Hook variants**

| Score | Band | Formula | Hook |
|---|---|---|---|
| 78.9 | STRONG | I Tried It | You skip sleep for 3 days. Why do you lose time before you notice? ✅ |
| 72.1 | STRONG | The Question | You stay awake for 72 hours. Why does your brain lose time first? |
| 72.1 | STRONG | The Question | You skip sleep for 72 hours. Why do you never notice the blackouts? |
| 63.9 | WORKABLE | The Question | You stay awake 72 hours. Why are you legally drunk by hour 24? |
| 44.8 | WEAK | Unclassified | Hour 24 awake, you're legally drunk. And you haven't had a single drink. |

| # | Line | On screen | Visual (scene + params) | Fact |
|---|---|---|---|---|
| 1 | You skip sleep for 3 days. |  | `interior.bedroom` time=night, clock=11:59, max=awake_bed, view=wide · push_in |  |
| 2 | Why do you lose time before you notice? |  | `interior.clock` text=3:47, glitch=True · orbit_left |  |
| 3 | Hour 17: you react like you're tipsy. | HOUR 17 | `character.lookdev` outfit=hoodie, expr=tipsy, shot=bust, bg=warm · slide_right | ⚠️ 17-19 h awake impairs like ~0.05% BAC | Williamson & Feyer 2000 (Occup Environ Med) |
| 4 | Hour 24: legally drunk. Zero drinks. | HOUR 24 | `interior.gauge` value=0.86 · push_in | ⚠️ 24 h awake impairs like ~0.10% BAC (US legal limit 0.08%) | Dawson & Reid 1997 (Nature) |
| 5 | Then the microsleeps start. |  | `character.lookdev` outfit=hoodie, expr=sleepy, shot=bust, bg=warm · drift_down |  |
| 6 | Seconds-long blackouts. You won't even notice. |  | `interior.brain` power=0.2 · push_in | ⚠️ Microsleeps last ~0.5-15 s and often go unnoticed | NIH / Poudel et al. 2014 |
| 7 | Day two: you laugh, then you cry. | DAY 2 | `character.lookdev` outfit=hoodie, expr=tear, shot=bust, bg=night · orbit_right | ⚠️ Sleep loss amplifies emotional reactivity | Yoo et al. 2007 (Current Biology) |
| 8 | Day three: the walls start breathing. | DAY 3 | `interior.bedroom` time=night, max=none, warp=0.6, mood=hallucination, view=wide · orbit_left | ⚠️ Perceptual distortions/hallucinations appear around 48-72 h | Waters et al. 2018 (Frontiers in Psychiatry) |
| 9 | Shadows move. Faces appear. None are real. |  | `interior.bedroom` time=night, max=none, view=door, shadow_figure=True, mood=hallucination · push_in | ⚠️ Visual hallucinations reported with prolonged sleep loss | Waters et al. 2018 |
| 10 | Your brain is running on borrowed sleep. |  | `interior.brain` battery=0.08 · pull_out |  |
| 11 | Only real sleep pays it back. |  | `interior.bedroom` time=dawn, max=asleep, view=wide · drift_up | ⚠️ Recovery sleep is longer and deeper; performance recovers over 1+ nights | Belenky et al. 2003 |
| 12 | So, how long could you last? |  | `interior.clock` text=72:00:00, glitch=False · push_in |  |

**YouTube title:** What If You Stayed Awake for 72 Hours?  
**TikTok caption:** Be honest: which hour would you tap out? 😵
