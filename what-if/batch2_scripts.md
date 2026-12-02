# What If Lab: scripts v2 (generated from content/what-if-lab/*/script.yaml; edit the YAML, then regenerate)

Hooks are scored by `factory/hookscore.py` (deterministic); the top one is used. Lines marked WARN are fact claims that stay flagged until checked.

## What If Friction Disappeared for 5 Seconds?  (`wil-004-friction-gone`)

14 lines, 100 words, ~40 s at 150 wpm. Format: what_if_pov_timeline.

**Hook variants**

| Score | Band | Formula | Hook |
|---|---|---|---|
| 73.6 | STRONG | The Mistake | You're standing when friction vanishes. Why can't you stop sliding for 5 seconds? ✅ |
| 59.5 | WORKABLE | The Impossible Claim | You can't walk without friction. Here's what else you never knew it held. |
| 57.0 | WORKABLE | The Stack | You lose friction for 5 seconds. Everything you never noticed holding together lets go. |
| 53.2 | WEAK | The Question | Friction vanishes for just 5 seconds. Why do your shoelaces untie themselves? |
| 50.4 | WEAK | The Question | You won't notice friction until it's gone. How does it hold your whole world together? |

| # | Line | On screen | Visual (scene + params) | Fact |
|---|---|---|---|---|
| 1 | You're standing when friction vanishes. |  | `earth.street` time=day, friction=zero, view=street, max=stand · push_in |  |
| 2 | Why can't you stop sliding for 5 seconds? | SECOND 1 | `character.lookdev` outfit=hoodie, expr=shock, shot=full, bg=studio · slide_left | ⚠️ Walking relies on friction between shoe and ground pushing you forward | any physics textbook (Newton's laws, friction) |
| 3 | You can't walk. Every push just slides. |  | `earth.street` time=day, friction=zero, view=street, max=slip, focus=shoe · orbit_left |  |
| 4 | Cars keep rolling. They can't brake or steer. |  | `earth.street` time=day, friction=zero, view=street, focus=car · drift_up | ⚠️ Tyre grip (friction) is what brakes and steering use | NHTSA / physics textbook |
| 5 | Second two: screws and nails lose their grip. | SECOND 2 | `earth.street` time=day, friction=zero, view=street, focus=screw · push_in | ⚠️ Screws, nails and bolts are held by friction against the material | mechanical engineering handbook |
| 6 | Your shoelaces slip open. Knots hold by friction. |  | `earth.street` time=day, friction=zero, view=street, focus=knot · slide_right | ⚠️ Knots hold only because of friction between the rope's fibres | Warner/Ashley knot physics; physics textbook |
| 7 | Thread and fabric are friction too. |  | `character.lookdev` outfit=hoodie, expr=worried, shot=medium, bg=warm · pull_out | ⚠️ Yarn and woven cloth are held together by fibre-to-fibre friction | textile engineering texts |
| 8 | Anything on a slope starts sliding downhill. |  | `earth.street` time=day, friction=zero, view=slope, max=slip · crane_down |  |
| 9 | Second four: nothing you push ever slows. | SECOND 4 | `earth.street` time=day, friction=zero, view=street, focus=car · slide_left | ⚠️ With no friction, a moving object keeps its speed (Newton's first law) | any physics textbook |
| 10 | Your atoms stay together. That's not friction. |  | `character.lookdev` outfit=hoodie, expr=awe, shot=bust, bg=studio · orbit_right | ⚠️ Chemical and molecular bonds are electromagnetic, not friction | chemistry textbook |
| 11 | Second five: friction snaps back. Everything jams. | SECOND 5 | `earth.street` time=day, friction=normal, view=street, max=stand, focus=shoe · push_in |  |
| 12 | Loose bolts, sliding cars, you flat on pavement. |  | `earth.street` time=day, friction=normal, view=street, max=slip · drift_down |  |
| 13 | You never noticed what friction was holding. |  | `character.lookdev` outfit=hoodie, expr=tired, shot=bust, bg=night · pull_out |  |
| 14 | So what else is holding you up? |  | `earth.street` time=day, friction=zero, view=street, max=stand · orbit_left |  |

**YouTube title:** What If Friction Disappeared for 5 Seconds?  
**TikTok caption:** Friction gone for 5 seconds: what would you notice first? 🛞

## What If Earth Cracked in Half?  (`wil-005-earth-cracked`)

14 lines, 101 words, ~40 s at 150 wpm. Format: what_if_pov_timeline.

**Hook variants**

| Score | Band | Formula | Hook |
|---|---|---|---|
| 72.8 | STRONG | The Question | You fall 6,371 kilometers through Earth. Why do you never reach the middle? ✅ |
| 63.3 | WORKABLE | The Question | You stand as Earth splits open. Why do you lose the gap in minutes? |
| 62.3 | WORKABLE | The Question | Earth cracks in half. You stand on it. How deep before you hit fire? |
| 57.9 | WORKABLE | The Question | You stand on the crack as Earth splits. Why would it never stay split? |
| 57.9 | WORKABLE | The Question | Earth is split. You never reach the middle. Why does the planet heal itself? |

| # | Line | On screen | Visual (scene + params) | Fact |
|---|---|---|---|---|
| 1 | You fall 6,371 kilometers through Earth. |  | `space_earth.earth_cracked` crack=thin, view=wide · push_in |  |
| 2 | Why do you never reach the middle? | CRUST | `space_earth.earth_cracked` crack=wide, view=close · crane_down | ⚠️ Crust thickness ~5 km (oceanic) to ~70 km (under mountains) | USGS Earth's layers |
| 3 | Under it, 2,900 kilometers of hot rock. | MANTLE | `space_earth.earth_cracked` crack=magma, view=cutaway · drift_down | ⚠️ Mantle ~2,900 km thick | USGS / NASA Earth layers |
| 4 | The oceans pour straight into the gap. |  | `space_earth.earth_cracked` crack=wide, view=close, ocean=pouring · slide_left |  |
| 5 | Water meets magma and flashes to steam. |  | `space_earth.earth_cracked` crack=magma, view=close, steam=True · pull_out | ⚠️ Water contacting magma boils explosively (steam explosions seen at volcanoes) | USGS Volcano Hazards |
| 6 | Next: the outer core, liquid metal. | OUTER CORE | `space_earth.earth_cracked` crack=halves, view=cutaway, layer=outer_core · orbit_right | ⚠️ Outer core is liquid iron-nickel ~2,200 km thick | USGS / NASA Earth layers |
| 7 | At the center, a solid ball of iron. | INNER CORE | `space_earth.earth_cracked` crack=halves, view=cutaway, layer=inner_core · push_in | ⚠️ Inner core is solid iron-nickel, radius ~1,220 km | USGS / NASA Earth layers |
| 8 | It's about as hot as the Sun's surface. |  | `space_earth.earth_cracked` crack=halves, view=cutaway, layer=inner_core, glow=1.0 · drift_up | ⚠️ Inner core boundary ~5,000-6,000 C, comparable to Sun's surface ~5,500 C | Anzellini et al. 2013 (Science); NASA |
| 9 | But now the two halves start to fall. |  | `space_earth.earth_cracked` crack=halves, view=wide, pull=True · slide_right |  |
| 10 | Gravity pulls every piece toward the center. |  | `space_earth.earth_cracked` crack=halves, view=wide, pull=True, arrows=True · pull_out | ⚠️ Gravity attracts all mass toward the common center of mass | any physics textbook |
| 11 | Anything this big pulls itself back round. |  | `space_earth.earth` view=wide, axis=False, tilt=23.4, climate=normal · orbit_left | ⚠️ Bodies above a few hundred km across are rounded by their own gravity | NASA / IAU planet definition |
| 12 | The gap closes. You never reach the middle. |  | `space_earth.earth_cracked` crack=thin, view=close · push_in |  |
| 13 | Earth would reform. Just lumpy and scorched. |  | `space_earth.earth` view=lonely, axis=False, climate=ice · drift_down |  |
| 14 | So how far would you fall? |  | `space_earth.earth_cracked` crack=wide, view=cutaway · crane_down |  |

**YouTube title:** What If Earth Cracked in Half?  
**TikTok caption:** Earth splits and you fall in: how far down do you get? 🌍

## What If You Fell Into Jupiter?  (`wil-006-into-jupiter`)

14 lines, 95 words, ~38 s at 150 wpm. Format: what_if_pov_timeline.

**Hook variants**

| Score | Band | Formula | Hook |
|---|---|---|---|
| 71.4 | WORKABLE | The Warning | You fall into Jupiter. How far down before you stop falling? ✅ |
| 66.3 | WORKABLE | The Question | You fall into Jupiter. Why will you never hit the ground? |
| 61.2 | WORKABLE | The Warning | You lose all sight of the Sun. Jupiter swallows you before you touch anything. |
| 55.2 | WORKABLE | The Impossible Claim | Jupiter has no surface. You never land. Here's what happens instead. |
| 50.6 | WEAK | The Question | You jump into Jupiter feet first. Why does your sky turn black first? |

| # | Line | On screen | Visual (scene + params) | Fact |
|---|---|---|---|---|
| 1 | You fall into Jupiter. |  | `space_earth.planet` kind=jupiter, view=wide, astronaut=tiny · push_in |  |
| 2 | How far down before you stop falling? |  | `space_earth.planet` kind=jupiter, view=close, astronaut=tiny · orbit_left | ⚠️ Jupiter is a gas giant with no solid surface | NASA Jupiter overview |
| 3 | It's mostly hydrogen and helium. |  | `space_earth.planet` kind=jupiter, view=close · slide_right | ⚠️ Jupiter is ~90% hydrogen, ~10% helium by number of atoms | NASA Jupiter facts |
| 4 | More than twice every other planet combined. | 2.5x ALL PLANETS | `space_earth.planet` kind=jupiter, view=wide · pull_out | ⚠️ Jupiter's mass is more than twice the mass of all other planets combined | NASA Jupiter facts |
| 5 | Its gravity pulls you 2.5 times harder. | 2.5x GRAVITY | `character.lookdev` outfit=astronaut, expr=scared, shot=bust, bg=night · drift_up | ⚠️ Gravity at the cloud tops ~24.8 m/s2 vs Earth 9.8 | NASA planetary fact sheet |
| 6 | You hit the clouds. Winds tear past. |  | `space_earth.planet` kind=jupiter, view=storm, astronaut=tiny · push_in | ⚠️ Jupiter's winds exceed hundreds of km/h (Galileo probe measured ~640 km/h) | NASA Galileo probe results |
| 7 | Lightning flashes far brighter than Earth's. |  | `space_earth.planet` kind=jupiter, view=storm, lightning=True · slide_left | ⚠️ Jupiter's lightning has been seen by Voyager, Galileo and Juno; Juno found it is stronger on average than Earth's | NASA Juno / Brown et al. 2018 (Nature) |
| 8 | The sky above you slowly fades to dark. |  | `space_earth.planet` kind=jupiter, view=deep, astronaut=tiny · crane_down |  |
| 9 | A probe fell in. It lasted an hour. | GALILEO, 1995 | `space_earth.planet` kind=jupiter, view=deep · drift_down | ⚠️ Galileo probe entered Dec 7 1995, transmitted ~58 min to ~150 km depth before pressure ended contact | NASA Galileo mission |
| 10 | Pressure builds. Your suit begins to crush. |  | `character.lookdev` outfit=astronaut, expr=shock, shot=bust, bg=night · push_in | ⚠️ Pressure rises quickly with depth in Jupiter's atmosphere (~22 bar reached by Galileo probe) | NASA Galileo probe results |
| 11 | Deeper still, the hydrogen acts like liquid metal. |  | `space_earth.planet` kind=jupiter, view=core · orbit_right | ⚠️ Models predict hydrogen turns to liquid metal at high pressure deep inside | NASA Juno / Guillot et al. |
| 12 | Scientists think there may be a fuzzy core. |  | `space_earth.planet` kind=jupiter, view=core, glow=1.0 · pull_out | ⚠️ Juno gravity data suggest a diluted/fuzzy core | Wahl et al. 2017; NASA Juno |
| 13 | You never land. You just keep sinking. |  | `space_earth.planet` kind=jupiter, view=deep, astronaut=tiny · drift_up |  |
| 14 | So where would you stop falling? |  | `space_earth.planet` kind=jupiter, view=wide, astronaut=tiny · orbit_left |  |

**YouTube title:** What If You Fell Into Jupiter?  
**TikTok caption:** Jupiter has no ground. How long could you keep falling? 🪐

## What If All Electricity Stopped for 5 Seconds?  (`wil-007-power-off`)

14 lines, 105 words, ~42 s at 150 wpm. Format: what_if_pov_timeline.

**Hook variants**

| Score | Band | Formula | Hook |
|---|---|---|---|
| 72.1 | STRONG | The Question | You lose power for 5 seconds. Why can't you fix it for hours? ✅ |
| 70.8 | WORKABLE | The Question | You never lose power for just 5 seconds. How does it wreck your whole night? |
| 68.2 | WORKABLE | The Question | You lose all power for 5 seconds. Why does the damage last all night? |
| 68.2 | WORKABLE | The Question | You lose all power for 5 seconds. Why won't it come back for hours? |
| 51.7 | WEAK | The Question | Power cuts out for just 5 seconds. How does that ruin your whole day? |

| # | Line | On screen | Visual (scene + params) | Fact |
|---|---|---|---|---|
| 1 | You lose power for 5 seconds. |  | `earth.street` time=night, power=False, view=skyline, max=stand · push_in |  |
| 2 | Why can't you fix it for hours? | SECOND 1 | `earth.street` time=night, power=False, view=street, max=stand · pull_out |  |
| 3 | Traffic lights die. Every junction is a gamble. |  | `earth.street` time=night, power=False, view=street, focus=car · slide_left | ⚠️ Dark signals are treated as all-way stops, but many drivers don't know it | US DOT FHWA |
| 4 | Second two: your fridge and Wi-Fi stop. | SECOND 2 | `interior.kitchen` power=False, glass=full · orbit_right |  |
| 5 | Computers without backup battery reboot instantly. |  | `interior.clock` text=00:00, glitch=True · push_in | ⚠️ Desktops without a UPS lose power and restart; unsaved data is lost | IEEE / UPS manufacturer docs |
| 6 | Hospitals and planes carry on. They have backups. |  | `character.lookdev` outfit=hoodie, expr=calm, shot=bust, bg=night · drift_up | ⚠️ Hospitals must start emergency generators within 10 s (NFPA 99); aircraft generate power from their own engines | NFPA 99 / FAA |
| 7 | Lifts and trains stop where they are. |  | `earth.street` time=night, power=False, view=skyline, focus=none · crane_down |  |
| 8 | Second five: power comes back. It's not over. | SECOND 5 | `earth.street` time=night, power=True, view=skyline, max=stand · slide_right |  |
| 9 | The grid must match supply and demand constantly. |  | `interior.gauge` value=0.2, label=GRID BALANCE · orbit_left | ⚠️ Grid frequency must be balanced second-by-second or protection systems trip | NERC / DOE grid basics |
| 10 | Flip everything back at once, and it trips. |  | `interior.gauge` value=0.95, label=GRID SURGE · push_in | ⚠️ Sudden demand surges can trip protection and cascade | NERC / US-Canada Power System Outage Task Force 2004 |
| 11 | In 2003, one fault darkened 50 million people. | 50,000,000 PEOPLE | `earth.street` time=night, power=False, view=skyline, max=none · pull_out | ⚠️ August 2003 Northeast blackout affected ~50 million people in US and Canada | US-Canada Power System Outage Task Force 2004 |
| 12 | Restarting a dead grid takes hours or days. |  | `interior.bedroom` time=night, max=awake_bed, view=wide, mood=normal · drift_down | ⚠️ Black-start recovery takes hours to days depending on scale | DOE / NERC |
| 13 | Five seconds. A whole night in the dark. |  | `earth.street` time=night, power=False, view=skyline, max=stand · orbit_right |  |
| 14 | So what would you do in the dark? |  | `interior.kitchen` power=False, glass=full · push_in |  |

**YouTube title:** What If All Electricity Stopped for 5 Seconds?  
**TikTok caption:** Five seconds of no power: what's the first thing you'd lose? 💡

## What If You Drank Nothing for 3 Days?  (`wil-008-no-water-3-days`)

14 lines, 95 words, ~38 s at 150 wpm. Format: what_if_pov_timeline.

**Hook variants**

| Score | Band | Formula | Hook |
|---|---|---|---|
| 72.1 | STRONG | The Mistake | You stop drinking for 3 days. Why does your brain suffer first? ✅ |
| 72.1 | STRONG | The Question | You drink nothing for 72 hours. How does your body start to fail? |
| 66.3 | WORKABLE | The Statistic | You lose 2% of your water. Your focus drops before you feel thirsty. |
| 57.9 | WORKABLE | The Mistake | You stop drinking and never notice the warnings. Why does day three become dangerous? |
| 53.3 | WEAK | Unclassified | You drink nothing. Day three is dangerous. Here's what happens before it. |

| # | Line | On screen | Visual (scene + params) | Fact |
|---|---|---|---|---|
| 1 | You stop drinking for 3 days. |  | `interior.kitchen` power=True, glass=empty · push_in |  |
| 2 | Why does your brain suffer first? | ~60% WATER | `interior.gauge` value=0.6, label=BODY WATER · orbit_left | ⚠️ Adult bodies are roughly 50-60% water | USGS Water Science School |
| 3 | Thirst starts when your blood gets saltier. |  | `character.lookdev` outfit=hoodie, expr=neutral, shot=bust, bg=warm · slide_right | ⚠️ Small rises in blood concentration trigger thirst via the hypothalamus | NIH / physiology textbooks |
| 4 | Day one: dry mouth, dark urine, headache. | DAY 1 | `character.lookdev` outfit=hoodie, expr=tired, shot=bust, bg=warm · drift_down | ⚠️ Dehydration signs include thirst, dark urine, headache, dry mouth | Mayo Clinic / NHS |
| 5 | Even 2% water loss blurs your focus. |  | `interior.brain` power=0.6 · push_in | ⚠️ 1-2% fluid loss can impair attention and mood | Armstrong et al. 2012 (J Nutrition); Ganio et al. 2011 (Br J Nutr) |
| 6 | Day two: blood volume drops. Your heart races. | DAY 2 | `interior.gauge` value=0.85, label=HEART RATE · crane_down | ⚠️ Dehydration lowers blood volume and can raise heart rate | Mayo Clinic / MedlinePlus |
| 7 | Standing up makes the room spin. |  | `interior.bedroom` time=dawn, max=awake_bed, warp=0.5, mood=normal, view=wide · orbit_right | ⚠️ Low blood volume can cause dizziness and low blood pressure on standing | Mayo Clinic |
| 8 | Your kidneys save every drop they can. |  | `interior.gauge` value=0.2, label=URINE OUTPUT · pull_out | ⚠️ Kidneys concentrate urine when water is scarce (ADH) | NIDDK / physiology textbooks |
| 9 | Day three: confusion, weakness, almost no urine. | DAY 3 | `character.lookdev` outfit=hoodie, expr=sleepy, shot=bust, bg=night · push_in | ⚠️ Severe dehydration: confusion, weakness, very little urine, sunken eyes | NHS / Mayo Clinic |
| 10 | Doctors call this a medical emergency. |  | `interior.clock` text=72:00:00, glitch=True · slide_left | ⚠️ Severe dehydration needs urgent medical care | NHS / Mayo Clinic |
| 11 | Survival without water usually runs out in days. |  | `interior.brain` battery=0.1 · pull_out | ⚠️ Survival without water is usually a few days and depends heavily on heat and activity | Wilderness Medical Society / Mayo Clinic |
| 12 | The fix is simple: small sips, steadily. |  | `interior.kitchen` power=True, glass=half · orbit_left | ⚠️ Mild-moderate dehydration is treated by drinking fluids/oral rehydration | NHS / Mayo Clinic |
| 13 | Your body had warned you all along. |  | `character.lookdev` outfit=hoodie, expr=calm, shot=bust, bg=warm · drift_up |  |
| 14 | So when did you last drink? |  | `interior.kitchen` power=True, glass=empty · push_in |  |

**YouTube title:** What If You Drank Nothing for 3 Days?  
**TikTok caption:** No water for 3 days: when does your body start to fail? 💧 (not medical advice)

## What If Gravity Turned Off for 5 Seconds?  (`wil-009-gravity-off`)

14 lines, 102 words, ~41 s at 150 wpm. Format: what_if_pov_timeline.

**Hook variants**

| Score | Band | Formula | Hook |
|---|---|---|---|
| 76.9 | STRONG | The Question | You lose all weight for 5 seconds. How far do you drift before it stops? ✅ |
| 72.1 | STRONG | The Question | You lose gravity for 5 seconds. Why don't you fly off into space? |
| 71.3 | WORKABLE | The Question | You lose all weight for 5 seconds. Why doesn't Earth throw you off? |
| 71.2 | WORKABLE | The Question | You never fly into space. Why is 5 seconds not enough? |
| 60.5 | WORKABLE | The Question | Gravity stops. You're moving 1,670 km/h. Why don't you go flying? |

| # | Line | On screen | Visual (scene + params) | Fact |
|---|---|---|---|---|
| 1 | You lose all weight for 5 seconds. |  | `earth.street` time=day, gravity=normal, view=street, max=stand · push_in |  |
| 2 | How far do you drift before it stops? | SECOND 1 | `earth.street` time=day, gravity=zero, view=street, max=float · drift_up |  |
| 3 | You have no weight. Every step floats. |  | `character.lookdev` outfit=hoodie, expr=awe, shot=full, bg=studio · orbit_left | ⚠️ Weight is the force of gravity on mass; without it you feel weightless | NASA Weight vs Mass |
| 4 | Loose things rise: cars, cups, whole oceans. |  | `earth.street` time=day, gravity=zero, view=street, focus=car · crane_down |  |
| 5 | The ground spins at 1,670 km/h. | 1,670 KM/H | `space_earth.earth` view=wide, axis=True, tilt=23.4, climate=normal · pull_out | ⚠️ Earth's surface moves ~1,670 km/h at the equator | NASA / USGS Earth rotation |
| 6 | Gravity is what keeps you spinning with it. |  | `space_earth.earth` view=close, axis=True, tilt=23.4, wobble=True, climate=normal · slide_left | ⚠️ Gravity supplies the centripetal force that keeps things moving with the rotating Earth | any physics textbook |
| 7 | Second three: you really would start drifting away. | SECOND 3 | `earth.street` time=day, gravity=zero, view=street, max=float, focus=none · orbit_right |  |
| 8 | But five seconds is short: 40 centimeters. | 40 CM | `space_earth.earth` view=close, axis=False, tilt=23.4, climate=normal · push_in | ⚠️ Straight-line drift vs curving surface after 5 s ~ r*theta^2/2 ~ 0.4 m at the equator (derived; check) | derived from Earth rotation rate 7.29e-5 rad/s, radius 6,378 km |
| 9 | The air stays too. Five seconds is nothing. |  | `earth.street` time=day, gravity=zero, view=street, max=float · slide_right | ⚠️ Atmosphere would not escape in 5 s; escape takes far longer | NASA atmospheric escape / Jeans escape |
| 10 | Your inner ear says you're falling. You aren't. |  | `character.lookdev` outfit=hoodie, expr=scared, shot=bust, bg=studio · pull_out | ⚠️ The vestibular system senses gravity; weightlessness causes space-motion sickness | NASA space adaptation |
| 11 | Second five: gravity returns. Everything drops. | SECOND 5 | `earth.street` time=day, gravity=normal, view=street, max=stand · drift_down |  |
| 12 | Floating cars, cups and you, back down. |  | `earth.street` time=day, gravity=normal, view=street, focus=car · slide_left |  |
| 13 | Most damage is cars landing on cars. |  | `earth.street` time=day, gravity=normal, view=street, max=slip · orbit_left |  |
| 14 | So would you notice, or just float? |  | `earth.street` time=day, gravity=zero, view=street, max=float · push_in |  |

**YouTube title:** What If Gravity Turned Off for 5 Seconds?  
**TikTok caption:** Gravity off for 5 seconds: would you notice, or just float? 🪂

## What If the Sun Disappeared for 5 Seconds?  (`wil-010-sun-gone-5s`)

15 lines, 110 words, ~44 s at 150 wpm. Format: what_if_pov_timeline.

**Hook variants**

| Score | Band | Formula | Hook |
|---|---|---|---|
| 73.9 | STRONG | The Question | You have 8 minutes before you notice. Why does the Sun's vanishing take so long? ✅ |
| 67.4 | WORKABLE | The Mistake | You stop seeing the Sun for 5 seconds. How could noon turn to night? |
| 61.8 | WORKABLE | The Question | You never see the Sun disappear first. Why do you keep feeling warm? |
| 58.8 | WORKABLE | The Question | The Sun vanishes. You don't notice. Why does nothing happen for 8 minutes? |
| 54.5 | WEAK | The Question | The Sun disappears for 5 seconds. Why do you keep getting sunlight? |

| # | Line | On screen | Visual (scene + params) | Fact |
|---|---|---|---|---|
| 1 | You have 8 minutes before you notice. |  | `space_earth.sun_earth` sun=fading, view=wide, wave=True · push_in |  |
| 2 | Why does the Sun's vanishing take so long? |  | `character.lookdev` outfit=hoodie, expr=neutral, shot=bust, bg=warm · slide_right |  |
| 3 | Sunlight takes 8 minutes to reach you. | 8 MIN 20 SEC | `space_earth.sun_earth` sun=True, view=wide, wave=True · orbit_left | ⚠️ Light from Sun to Earth takes ~8 min 20 s | NASA Sun facts |
| 4 | The light already in flight keeps coming. |  | `space_earth.sun_earth` sun=False, view=close, wave=True · drift_up |  |
| 5 | Gravity travels at the speed of light too. |  | `space_earth.sun_earth` sun=False, view=wide, wave=True, orbit_ring=True · pull_out | ⚠️ Gravity changes propagate at the speed of light | LIGO/Virgo GW170817 (2017); Einstein's general relativity |
| 6 | So Earth keeps orbiting for 8 more minutes. |  | `space_earth.earth` view=wide, axis=False, tilt=23.4, climate=normal · slide_left |  |
| 7 | Minute eight: the sky goes instantly dark. | MINUTE 8:20 | `earth.night_sky` milky_way=True · crane_down |  |
| 8 | Noon turns to night. Stars appear overhead. |  | `earth.night_coast` moon=False, max=look_up, tide=high, stars=1.4 · push_in |  |
| 9 | The Moon goes dark too. It only reflects. |  | `space_earth.earth_moon` orbit_ring=True · drift_down | ⚠️ The Moon shines by reflected sunlight | NASA Moon facts |
| 10 | Earth shoots off in a straight line. |  | `space_earth.sun_earth` sun=False, view=wide, orbit_ring=True · orbit_right | ⚠️ Without the Sun's gravity Earth would move in a straight line at its orbital speed | Newton's first law |
| 11 | But only 150 kilometers in five seconds. | 150 KM | `space_earth.sun_earth` sun=False, view=close, orbit_ring=True · push_in | ⚠️ Earth's orbital speed ~29.8 km/s, so ~150 km in 5 s | NASA Earth fact sheet |
| 12 | Barely off course. Temperatures barely move. |  | `space_earth.earth` view=wide, axis=False, tilt=23.4, climate=normal · pull_out | ⚠️ Atmosphere and oceans hold heat for far longer than 5 s | NOAA / NASA Earth energy budget |
| 13 | Second five: the Sun's light returns. Day again. | SECOND 5 | `space_earth.sun_earth` sun=True, view=wide, wave=True · slide_right |  |
| 14 | Eight minutes of normal. Five seconds of night. |  | `character.lookdev` outfit=hoodie, expr=awe, shot=bust, bg=warm · drift_up |  |
| 15 | So did the Sun just come back? |  | `space_earth.sun_earth` sun=fading, view=wide, wave=True · orbit_left |  |

**YouTube title:** What If the Sun Disappeared for 5 Seconds?  
**TikTok caption:** The Sun vanishes for 5 seconds. When would you notice? ☀️
