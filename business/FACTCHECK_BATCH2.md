# Fact-check batch 2 (What If Lab)

Checked 2026-12-02. Scripts: wil-004, 005, 006, 007, 008, 009, 010. No script.yaml was edited.

## Summary (5 lines)
1. Lines checked: 99 (wil-008: 14, wil-010: 15, wil-004/005/006/007/009: 14 each). Verdicts: 86 OK (5 of them with an optional polish), 13 REWORD, 0 WRONG.
2. Must change before publishing: wil-008 #7, #12; wil-010 #10; wil-005 #5, #12; wil-006 #7; wil-007 #5, #11; wil-009 #4, #5, #8, #9, #13 (replacement lines in the tables and in the final list at the bottom).
3. wil-004 is clean (physics-level claims, nothing misleading). wil-008 and wil-010 (the ones rendering now) need only 2 and 1 line changes; numbers there (8 min 20 s, 29.78 km/s -> 149 km, ~60% water, 1.4-1.6% body-mass loss) all check out.
4. wil-009 has a premise-level risk beyond the line edits: its "much less happens, 40 cm" result ignores that Earth's air and rock are held in balance by gravity, so they would not simply stay put (details in its notes). Hold or reframe it before it is rendered.
5. Sourcing caveats: Mayo Clinic, USGS pubs, HowStuffWorks and NCBI Bookshelf blocked my fetcher (403/captcha), so NHS, MedlinePlus, OpenStax, NASA and PMC were used instead; sources marked "(search summary)" were seen in search results but not fetched in full; own arithmetic was done in node.

Verdict key: OK = say it as written. REWORD = true in spirit, but the wording misleads or is imprecise; use the replacement. WRONG = factually incorrect; must change.

---

## wil-008-no-water-3-days

| # | Text | Verdict | Sources read | Replacement (max 8 words) |
|---|------|---------|--------------|---------------------------|
| 1 | You stop drinking water for three days. | OK | (premise, no claim) | |
| 2 | More than half of you is water. (label ~60% WATER) | OK | USGS Water Science School, https://www.usgs.gov/water-science-school/science/water-you-water-and-human-body (adult body up to 60%; men ~60%, women ~55%; babies ~78% at birth) | |
| 3 | Thirst starts when your blood gets saltier. | OK | Leib, Zimmerman, Knight, "Thirst", Current Biology 2016, https://pmc.ncbi.nlm.nih.gov/articles/PMC5957508 (blood osmolality up as little as 1% triggers thirst; sensed by SFO/OVLT in forebrain); OpenStax A&P 26.2, https://openstax.org/books/anatomy-and-physiology/pages/26-2-water-balance (hypothalamic osmoreceptors -> thirst) | |
| 4 | Day one: dry mouth, dark urine, headache. | OK | NHS, https://www.nhs.uk/conditions/dehydration/ (thirst, headache, dark yellow strong-smelling pee, dry mouth); MedlinePlus, https://medlineplus.gov/ency/article/000982.htm (mild-moderate: parched mouth, deeper-yellow urine, headache) | |
| 5 | Even 2% water loss blurs your focus. | OK (optional polish) | Ganio et al. 2011 Br J Nutr (via Europe PMC record, DOI 10.1017/S0007114511002200): 1.59% body-mass loss in 26 young men -> more vigilance errors, slower working-memory responses, more fatigue/tension. Armstrong et al. 2012 J Nutr (DOI 10.3945/jn.111.158147; read via Europe PMC search record): 1.36% loss in women -> worse mood, concentration, task difficulty, headache; "most aspects of cognitive performance were not affected". | Optional: "Losing just 2% of body weight clouds focus." |
| 6 | Day two: blood volume drops. Your heart races. | OK | MedlinePlus (low BP, rapid heart rate, fast heartbeat under dehydration signs), https://medlineplus.gov/ency/article/000982.htm; NHS (fast heart rate = serious sign), https://www.nhs.uk/conditions/dehydration/; Leib 2016 (hypovolemia = lower blood volume) https://pmc.ncbi.nlm.nih.gov/articles/PMC5957508 | |
| 7 | Standing up makes the room spin. | REWORD | NHS low blood pressure, https://www.nhs.uk/conditions/low-blood-pressure-hypotension/ (lightheadedness/dizziness, blurred vision, fainting on standing; no mention of vertigo/spinning); MedlinePlus (BP drops on standing), https://medlineplus.gov/ency/article/000982.htm | Standing up makes you dizzy and lightheaded. |
| 8 | Your kidneys save every drop they can. | OK | OpenStax A&P 26.2, https://openstax.org/books/anatomy-and-physiology/pages/26-2-water-balance (ADH makes kidneys reabsorb water; minimum urine ~0.47 L/day needed to clear wastes) | |
| 9 | Day three: confusion, weakness, almost no urine. | OK (optional polish) | MedlinePlus severe dehydration: little or no urine, irritability or confusion, listlessness, fast heartbeat, https://medlineplus.gov/ency/article/000982.htm; NHS (confusion, much less urine), https://www.nhs.uk/conditions/dehydration/ | Optional: "Day three: confusion, weakness, very little urine." |
| 10 | Doctors call this a medical emergency. | OK | NHS: confusion, fast heart rate, dizziness that does not pass -> urgent care / 999, https://www.nhs.uk/conditions/dehydration/; MedlinePlus severe list incl. shock, delirium, https://medlineplus.gov/ency/article/000982.htm | |
| 11 | Survival without water usually runs out in days. | OK | Scientific American, https://www.scientificamerican.com/article/how-long-can-the-average/ (comfortable conditions: a week or more; heat + exertion: hours); Healthline medically-reviewed, https://www.healthline.com/health/food-nutrition/how-long-can-you-live-without-water ("a few days", rule of thumb ~3) | |
| 12 | The fix is simple: small sips, steadily. | REWORD | NHS, https://www.nhs.uk/conditions/dehydration/ (small sips / oral rehydration for milder cases; confusion, fast heart rate, drowsiness = urgent care or 999/A&E); MedlinePlus, https://medlineplus.gov/ency/article/000982.htm (severe list incl. shock, delirium) | Caught early, small steady sips fix it. |
| 13 | Your body had warned you all along. | OK | (no claim) | |
| 14 | So when did you last drink? | OK | (question) | |

Notes
- Line 12 is the one that matters. Lines 9-10 have just said "severe" and "medical emergency"; telling viewers the fix is "simple sips" right after contradicts NHS advice (confusion + fast heart rate = urgent/emergency care, often IV fluids). The warn note even says "mild-moderate", the line does not. The replacement restricts the sips advice to early/mild cases and keeps the "not medical advice" framing consistent.
- Line 7: orthostatic hypotension gives lightheadedness/near-fainting/greying vision, not true vertigo (room spinning). Viewers will not mind, but a doctor-minded audience (the older, higher-RPM target) will.
- Line 5: the "2%" threshold in the literature is % of BODY MASS lost as fluid (studies show effects at ~1.4-1.6%), not 2% of body water (2% of body water is ~1.2% of body mass). "Blurs your focus" is supported for vigilance/working memory (Ganio) and self-reported concentration (Armstrong), but Armstrong's women showed no objective cognitive deficit. Fine as a general statement, hence OK; the optional line is just more exact.
- Timeline caveat: the day-by-day split (day 1 / 2 / 3) is illustrative. No clinical source gives a fixed schedule; real course depends on heat, activity, illness. Lines 9 and 11 are already hedged enough; do not add numbers like "dead by day 3". The "about 3 days" figure in popular sources is a rule of thumb, with cool, resting people lasting a week or more.
- Hooks (not in `lines:`, checked as a courtesy): hook 3 "Your focus drops before you feel thirsty" is not supported: thirst fires at ~1% osmolality rise, at or before the 1.4-1.6% body-mass loss where focus effects were measured (Leib 2016; Ganio 2011). Drop hook 3, or say "...as thirst kicks in". Hook 1 "Why does your brain suffer first?" is also unsupported (thirst, dry mouth and headache show up at the same stage); prefer hook 2 or 5.
- Premise nit: line 1 says "water"; the title and hooks say "nothing". Food supplies ~20% of daily water (Healthline citing Academy of Nutrition and Dietetics), so a person who only stops drinking WATER but keeps eating and drinking other fluids would not reach these stages. Fine for a hypothetical; keep the on-screen/description wording as "no fluids".

---

## wil-010-sun-gone-5s

| # | Text | Verdict | Sources read | Replacement (max 8 words) |
|---|------|---------|--------------|---------------------------|
| 1 | The Sun vanishes. You're outside at noon. | OK | (premise) | |
| 2 | Nothing changes. Not even a flicker. | OK | Astronomy magazine Ask Astro (NASA Goddard's Marc Kuchner), https://www.astronomy.com/science/if-the-sun-suddenly-disappeared-it-would-take-about-eight-minutes-for-earth-to-become-dark-due-to-the-speed-of-light-how-long-would-it-take-to-feel-the-absence-of-the-suns-gravity/ | |
| 3 | Sunlight takes 8 minutes to reach you. (label 8 MIN 20 SEC) | OK | Smithsonian NASM, https://howthingsfly.si.edu/ask-an-explainer/how-long-does-it-take-light-sun-get-earth ("about 8 minutes and 20 seconds", average distance 150 million km); NASA Earth fact sheet, https://nssdc.gsfc.nasa.gov/planetary/factsheet/earthfact.html (semimajor axis 149.598 million km /c = 499 s = 8 m 19 s) | |
| 4 | The light already in flight keeps coming. | OK | (same Astronomy.com page) | |
| 5 | Gravity travels at the speed of light too. | OK | Abbott et al. 2017 (LIGO/Virgo/Fermi/INTEGRAL), GW170817 + GRB 170817A, https://arxiv.org/abs/1710.05834 (speed of gravity differs from c by between -3e-15 and +7e-16 of c); LIGO Caltech, https://www.ligo.caltech.edu/page/press-release-gw170817 (GR predicts GWs travel at c; this confirms it) | |
| 6 | So Earth keeps orbiting for 8 more minutes. | OK | Astronomy.com Ask Astro (about eight minutes before Earth feels the loss of gravity), URL as line 2; Earth fact sheet (8 m 19 s average) | |
| 7 | Minute eight: the sky goes instantly dark. (label MINUTE 8:20) | OK (optional polish) | Astronomy.com (sunlight stops arriving at the same moment gravity does); Smithsonian for 8 m 20 s | Optional: "At 8:20, the sky goes instantly dark." |
| 8 | Noon turns to night. Stars appear overhead. | OK | NASA eclipse pages, https://science.nasa.gov/eclipses/future-eclipses/eclipse-2024/what-to-expect/ (totality darkens sky enough that bright stars and planets show); sky here would be darker than totality | |
| 9 | The Moon goes dark too. It only reflects. | OK | NASA Science "Moonlight", https://science.nasa.gov/moon/moonlight/ ("The Moon does not make its own light"; moonlight is reflected sunlight) | |
| 10 | Earth shoots off in a straight line. | REWORD | NASA Glenn Newton's first law, https://www1.grc.nasa.gov/beginners-guide-to-aeronautics/newtons-laws-of-motion/ (no net force -> constant velocity, straight line); own arithmetic below | Without gravity, Earth coasts in a straight line. |
| 11 | But only 150 kilometers in five seconds. (label 150 KM) | OK | NASA Earth fact sheet, https://nssdc.gsfc.nasa.gov/planetary/factsheet/earthfact.html (mean orbital velocity 29.78 km/s; range 29.29-30.29) -> 29.78 x 5 = 148.9 km (146-151 km over the year) | |
| 12 | Barely off course. Temperatures barely move. | OK | NASA Earth Observatory energy budget, https://science.nasa.gov/earth/earth-observatory/climate-and-earths-energy-budget (sunlight ~1,360 W/m2 at top of atmosphere; oceans give Earth huge thermal inertia); own arithmetic below | |
| 13 | Second five: the Sun's light returns. Day again. (label SECOND 5) | OK | Same light-delay logic: the lights-out and lights-on both arrive 8 m 20 s late, so darkness lasts exactly 5 s (Smithsonian / Astronomy.com above) | |
| 14 | Eight minutes of normal. Five seconds of night. | OK | as above | |
| 15 | So did the Sun just come back? | OK | (question) | |

Own arithmetic (checked in node): orbital speed 29.78 km/s x 5 s = 148.9 km. Centripetal acceleration v^2/r = 0.0059 m/s^2, so in 5 s of straight-line coasting Earth ends up 0.5 x 0.0059 x 25 = 7.4 cm off the orbit it would have followed, and its velocity differs by 3 cm/s. Sunlight blocked for 5 s = ~6.8 kJ/m2, which would cool a whole atmospheric column by under 0.001 K.

Notes
- Line 10 is the only change. "Shoots off" implies a dramatic escape, contradicts line 12 ("barely off course"), and is misleading because gravity returns after only 5 s. Earth does not shoot anywhere: it carries on at the same 29.78 km/s and merely stops curving for 5 s (7 cm off the orbit). The replacement states the physics and keeps "But only 150 kilometers in five seconds" working as the follow-up.
- Line 3 / sourcing: the NASA Sun Facts page (science.nasa.gov/sun/facts) gives only the 150 million km distance, not the light-travel time; the warn source should be changed to Smithsonian NASM (or NASA SVS "eight minutes"). The number itself is correct. 8 m 20 s is the AVERAGE; it varies from ~8 m 11 s (perihelion) to ~8 m 27 s (aphelion).
- Line 5: this is a measured bound on gravitational waves (GW170817), and general relativity says changes in the field propagate at c. Old popular pages quote "80-120% of c"; the 2017 result is far tighter and is the one to cite. The Sun "vanishing" itself would violate mass-energy conservation, so keep the framing as a hypothetical (the description already does).
- Line 7 visuals: "Minute eight" is loose: 8:20 sits inside the ninth minute, but the on-screen label says 8:20 so it reads fine. Line 8 visuals: the Milky Way in the night-sky shot would not be visible to eyes adapted to noon light within 5 s; bright stars would be. Art note only. The Moon would also go dark up to ~2.6 s later than the sky (extra light travel Sun-Moon-Earth when full), too small to matter.

---

## wil-004-friction-gone

| # | Text | Verdict | Sources read | Replacement (max 8 words) |
|---|------|---------|--------------|---------------------------|
| 1 | Friction vanishes. You're standing in a street. | OK | (premise) | |
| 2 | Second one: your feet slide away. (SECOND 1) | OK | OpenStax University Physics Vol 1 s6.2, https://openstax.org/books/university-physics-volume-1/pages/6-2-friction (search summary: friction "allows us to move", walking on ice; shoes on ice mu_s ~0.1) | |
| 3 | You can't walk. Every push just slides. | OK | same OpenStax page | |
| 4 | Cars keep rolling. They can't brake or steer. | OK | NASA Glenn Newton's first law (read), https://www1.grc.nasa.gov/beginners-guide-to-aeronautics/newtons-laws-of-motion/ (no net force -> constant velocity); braking and steering need tyre-road friction (standard physics; no separate source fetched) | |
| 5 | Second two: screws and nails lose their grip. (SECOND 2) | OK | Cambridge Univ. Eng. Dept. screw-thread mechanics, https://www-mdp.eng.cam.ac.uk/web/library/enginfo/textbooks_dvd_only/DAN/threads/mechanics/mechanics.html (search summary: a screw is self-locking only if friction angle exceeds helix angle, otherwise it overhauls/backs out under load) | |
| 6 | Your shoelaces slip open. Knots hold by friction. | OK | Bayman, "Theory of hitches", Am. J. Phys. 45, 185 (1977), DOI 10.1119/1.10652; Crowell, "The physics of knots", https://lightandmatter.com/article/knots.html (search summary: physical knots are held by friction) | |
| 7 | Thread and fabric are friction too. | OK | Tribology Letters 2023 yarn/yarn friction paper, https://link.springer.com/content/pdf/10.1007/s11249-023-01755-y.pdf and Techniques de l'Ingenieur TRI4400 (both search summaries: friction is a fundamental mechanism holding yarns and fabrics together) | |
| 8 | Anything on a slope starts sliding downhill. | OK | OpenStax College Physics 5.4 Inclined Planes (search summary), https://openstax.org/books/physics/pages/5-4-inclined-planes | |
| 9 | Second four: nothing you push ever slows. (SECOND 4) | OK | NASA Glenn Newton's first law (read), URL as line 4 | |
| 10 | Your atoms stay together. That's not friction. | OK | (standard chemistry: bonds are electromagnetic; no source fetched) | |
| 11 | Second five: friction snaps back. Everything jams. (SECOND 5) | OK | (narrative) | |
| 12 | Loose bolts, sliding cars, you flat on pavement. | OK | (narrative) | |
| 13 | You never noticed what friction was holding. | OK | (no claim) | |
| 14 | So what else is holding you up? | OK | (question) | |

Notes
- Fix the sourcing in the yaml, not the lines: the warn for line 6 names "Warner/Ashley". Ashley's book is a knot catalogue, not physics; cite Bayman 1977 / Maddocks and Keller 1987.
- Line 4: with zero friction wheels could not grip or roll, so the car would slide on at constant speed. "Keep rolling" is fine in plain speech. Line 5: nails lose grip first; screws and bolts unwind under load or vibration rather than "pop out" instantly. The second-by-second order (second 1, 2, 4) is narrative, not a measured sequence.
- Line 9 is consistent with the video's own definition of friction as contact friction; air drag is also a kind of friction, so if a commenter asks, say "all friction" includes drag.

---

## wil-005-earth-cracked

| # | Text | Verdict | Sources read | Replacement (max 8 words) |
|---|------|---------|--------------|---------------------------|
| 1 | Earth cracks in half. You're on the edge. | OK | (premise) | |
| 2 | First, the crust: 5 to 70 kilometers. (CRUST) | OK | Glendale College Earth interior page (search summary: crust 0-70 km, ~30 km under continents), https://gcc.glendale.edu/ppal/earth_interior.htm. USGS page https://pubs.usgs.gov/gip/dynamic/inside.html blocked my fetcher. The usual textbook range is ~5-10 km oceanic to ~70 km under big mountain belts; the 5 km lower bound is not confirmed by any page I read, so re-verify at USGS This Dynamic Earth. | |
| 3 | Under it, 2,900 kilometers of hot rock. (MANTLE) | OK | USGS "Inside the Earth", https://pubs.usgs.gov/gip/dynamic/inside.html (search summary: mantle ~2,900 km thick, dense hot semi-solid rock) | |
| 4 | The oceans pour straight into the gap. | OK | (premise consequence) | |
| 5 | Water meets magma and flashes to steam. | REWORD | USGS (same page): mantle is semi-solid rock, not magma. Magma is only local partial melt, so "meets magma" is wrong for a cut through the mantle. | Water meets scorching rock and flashes to steam. |
| 6 | Next: the outer core, liquid metal. (OUTER CORE) | OK | USGS (search summary: outer core ~2,200 km thick, liquid) | |
| 7 | At the center, a solid ball of iron. (INNER CORE) | OK | USGS (search summary: solid inner core, ~1,250 km thick / ~1,220 km radius, iron-nickel) | |
| 8 | It's about as hot as the Sun's surface. | OK | Live Science, https://www.livescience.com/planet-earth/geology/how-hot-is-earths-core (search summary: ~5,000 to 5,500+ C at the core boundary); UMD astronomy page (5,000-7,000 C range). Sun photosphere ~5,500 C. | |
| 9 | But now the two halves start to fall. | OK | (premise: needs a gap; touching halves are already pressed together by gravity) | |
| 10 | Gravity pulls every piece toward the center. | OK | (textbook gravity) | |
| 11 | Anything this big pulls itself back round. | OK | (IAU hydrostatic-equilibrium criterion; no page fetched; bodies beyond a few hundred km round themselves) | |
| 12 | The gap closes. You never reach the middle. | REWORD | Own arithmetic (node): free-fall collapse time for Earth's mean density = 14.9 min; fall to the center through an intact uniform Earth = 21.1 min. The two timescales are the same order, so "you never reach the middle" is a guess presented as fact. | The gap slams shut within minutes. |
| 13 | Earth would reform. Just lumpy and scorched. | OK | (speculation, hedged by "would") | |
| 14 | So how far would you fall? | OK | (question) | |

Notes
- Line 12: the replacement drops the unprovable "never reach the middle". Hooks 1, 3 and 5 repeat that claim ("Why do you never reach the middle?", "never reaches"); change them too or keep them as a question the video answers honestly. If the lead keeps the claim, add "probably".
- Line 13: if the halves were far apart before closing, the impact energy is a large fraction of Earth's ~2e32 J binding energy, far more than "scorched"; if the gap is hairline, little happens. "Lumpy" also fights line 11 ("round"). Fine as vague speculation, but do not add numbers.
- Hook 3 "6,371 kilometers" is Earth's mean radius (standard value; not fetched).

---

## wil-006-into-jupiter

| # | Text | Verdict | Sources read | Replacement (max 8 words) |
|---|------|---------|--------------|---------------------------|
| 1 | You fall toward Jupiter, feet first. | OK | (premise) | |
| 2 | Why is there no ground to hit? | OK | NASA Jupiter facts, https://science.nasa.gov/jupiter/facts/ ("As a gas giant, Jupiter doesn't have a true surface") | |
| 3 | It's mostly hydrogen and helium. | OK | same NASA page ("mostly hydrogen and helium") | |
| 4 | More than twice every other planet combined. (2.5x ALL PLANETS) | OK | NASA planetary fact sheet ratios, https://nssdc.gsfc.nasa.gov/planetary/factsheet/planet_table_ratio.html: Jupiter 317.8 Earth masses; other planets sum to 128.8, ratio 2.47 = 2.5x | |
| 5 | Its gravity pulls you 2.5 times harder. (2.5x GRAVITY) | OK | NASA Jupiter fact sheet, https://nssdc.gsfc.nasa.gov/planetary/factsheet/jupiterfact.html: 25.92 m/s2 mean at 1 bar = 2.64x Earth; equatorial ~24.8 m/s2 = 2.5x | |
| 6 | You hit the clouds. Winds tear past. | OK | NASA Jupiter facts: prevailing winds up to 335 mph (539 km/h) at the equator; NASA Galileo probe page, https://science.nasa.gov/mission/galileo-jupiter-atmospheric-probe/ (winds measured; my fetch rendered the unit oddly, so do not put a number from it on screen) | |
| 7 | Lightning flashes far brighter than Earth's. | REWORD | UC Berkeley news, https://news.berkeley.edu/2026/03/23/lightning-bolts-on-jupiter-pack-more-than-100-times-the-power-of-earths-flashes/ : Juno microwave data show bolts from Earth-like up to >100x Earth's radio power (wavelength mismatch, "some uncertainty"); the same article says Juno's star camera found many weaker, Earth-like flashes and that older missions only saw the strongest. So "far brighter" is not established; "can be 100x more powerful" is. | Its lightning can be 100 times stronger. |
| 8 | The sky above you slowly fades to dark. | OK | (qualitative: sunlight is absorbed by deepening cloud and haze; no number claimed) | |
| 9 | A probe fell in. It lasted an hour. (GALILEO, 1995) | OK | NASA Galileo probe page (read): entry 7 Dec 1995, "returned valuable data for 58 minutes", transmitter failed 61.4 min after entry at 22.7 atm | |
| 10 | Pressure builds. Your suit begins to crush. | OK | Same NASA page (22.7 atm reached by the probe). Any soft spacesuit (~0.3 atm inside) is overpressured from outside almost at once. | |
| 11 | Deeper still, the hydrogen acts like liquid metal. | OK | NASA Jupiter facts (read): core has "no clear boundary to the metallic hydrogen around it" | |
| 12 | Scientists think there may be a fuzzy core. | OK | NASA Jupiter facts (read): Juno found the core "much larger than expected, and not solid", dilute or "fuzzy" | |
| 13 | You never land. You just keep sinking. | OK | (no surface per NASA; in reality you would stop sinking where the gas density matches yours, long after being destroyed; not worth a line) | |
| 14 | So where would you stop falling? | OK | (question) | |

Notes
- Line 7: the yaml warn ("Juno found it is stronger on average than Earth's | Brown 2018") is not what Brown et al. 2018 found: that paper reported flash rate and radio character similar to Earth's. Fix the warn source as well.
- Lines 4 and 5 are back to back with the same "2.5" on screen. Both are true, but viewers may merge them. Consider 2.6x/"2.5x" wording or spacing the lines apart.
- Line 6 for a viewer: NASA's quoted wind speed is ~540 km/h prevailing at the equator, so any on-screen number should say "up to ~540 km/h", not the Galileo-probe figure from the warn note unless re-verified.

---

## wil-007-power-off

| # | Text | Verdict | Sources read | Replacement (max 8 words) |
|---|------|---------|--------------|---------------------------|
| 1 | Every power line goes dead for 5 seconds. | OK | (premise) | |
| 2 | Second one: every light in town goes out. (SECOND 1) | OK | (premise consequence; battery torches excluded by the grid scope) | |
| 3 | Traffic lights die. Every junction is a gamble. | OK | Washington RCW 46.61.183 (search summary: unpowered signal = all-way stop), https://lawfilesext.leg.wa.gov/law/RCW/RCW%20%2046%20%20TITLE/RCW%20%2046%20.%2061%20%20CHAPTER/RCW%20%2046%20.%2061%20.183.htm ; FHWA interpretation 2-545 (search summary: it is state law, not federal), https://mutcd.fhwa.dot.gov/resources/interpretations/2_545.htm ; UK Highway Code rule 176 (read), https://www.gov.uk/guidance/the-highway-code/using-the-road-159-to-203 ("treat the situation as you would an unmarked junction") | |
| 4 | Second two: your fridge and Wi-Fi stop. (SECOND 2) | OK | (no claim beyond "stop") | |
| 5 | Computers without backup battery reboot instantly. | REWORD | They shut OFF instantly and lose unsaved work; they restart only after power returns, and only if the BIOS is set to power on after AC loss. Laptops keep running on their batteries. (Reasoning; no source fetched; ATX PSU hold-up time is only ~16 ms.) | Desktops without backup power shut off instantly. |
| 6 | Hospitals and planes carry on. They have backups. | OK | ACHR News on NFPA 110 Type 10, https://www.achrnews.com/articles/158160-standby-power-behind-the-10-second-start (search summary: emergency generator must pick up essential loads within 10 s; vendor articles, not the standard text) | |
| 7 | Lifts and trains stop where they are. | OK (optional polish) | (engineering reasoning; no source fetched) lift brakes drop on power loss; an electric train coasts (100 km/h x 5 s = ~140 m); diesel trains are unaffected | Optional: "Lifts stall. Electric trains coast to a halt." |
| 8 | Second five: power comes back. It's not over. (SECOND 5) | OK | (narrative) | |
| 9 | The grid must match supply and demand constantly. | OK | EIA (read), https://www.eia.gov/energyexplained/electricity/delivery-to-consumers.php ("the amount of electricity supplied must match electricity demand") | |
| 10 | Flip everything back at once, and it trips. | OK (optional polish) | (cold-load pickup / inrush is standard grid operation; no page fetched). Wording "flip everything back" is vague. | Optional: "Everything switching on at once trips it again." |
| 11 | In 2003, one fault darkened 50 million people. (50,000,000 PEOPLE) | REWORD | U.S.-Canada Power System Outage Task Force final report, https://www.nerc.com/globalassets/our-work/reports/event-reports/august_2003_blackout_final_report.pdf and https://www.energy.gov/oe/august-2003-blackout (both via search summary; PDF not parsed): ~50 million people, 8 US states + Ontario, 61,800 MW; started with three 345-kV lines hitting overgrown trees, plus alarm and monitoring failures; the report names FOUR group causes and says it was preventable. "One fault" contradicts that. | A cascade in 2003 darkened 50 million people. |
| 12 | Restarting a dead grid takes hours or days. | OK | Same task force summary (power not restored for 4 days in parts); DOE black-start documentation, https://www.energy.gov/sites/prod/files/2019/05/f62/Hydro-Black-Start_May2019.pdf (search summary: island-by-island restart) | |
| 13 | Five seconds. A whole night in the dark. | OK | Consistent with line 12; "night" is illustrative, a real continental collapse could take days | |
| 14 | So what would you do in the dark? | OK | (question) | |

Notes
- Line 6: NFPA 110 gives hospital generators up to 10 s to carry load, so during a 5 s outage critical equipment runs on UPS/battery, not yet on the generator. "Carry on" is still right.
- Line 3: the "all-way stop" rule is a US state-law thing (the yaml warn credits FHWA, which is not the source). UK says unmarked junction. Narration is safe because it says only "a gamble".
- Line 11: "50 million" is described as people in most summaries and as customers/"as many as" in others; keep "people" with the label.

---

## wil-009-gravity-off

| # | Text | Verdict | Sources read | Replacement (max 8 words) |
|---|------|---------|--------------|---------------------------|
| 1 | Earth's gravity switches off. You're standing outside. | OK | (premise) | |
| 2 | Second one: your feet just leave the ground. (SECOND 1) | OK | Own arithmetic (node): separation after 1 s is only ~1.7 cm at the equator (0.5 x omega^2 R x t^2) | |
| 3 | You have no weight. Every step floats. | OK | (weight = force of gravity on mass; standard) | |
| 4 | Loose things rise: cars, cups, whole oceans. | REWORD | Nothing "rises" on its own: loose objects keep moving in a straight line while the surface curves away, a few cm to <0.5 m in 5 s (own arithmetic). Oceans are in contact with the moving seabed, so "whole oceans" is unsupported. | Loose things start drifting up: cars, cups, you. |
| 5 | The ground spins at 1,670 km/h. (1,670 KM/H) | REWORD | NASA GPM, https://gpm.nasa.gov/education/articles/orbits-r-us (1,675 km/h at the equator) and NASA StarChild, https://starchild.gsfc.nasa.gov/docs/StarChild/questions/question14.html (southern Canada ~1,000 km/h) (both search summaries). Own calc: 1,674 km/h at 0 deg, 1,450 at 30, 1,184 at 45, 837 at 60. The line is only true at the equator. | At the equator, the ground moves 1,670 km/h. |
| 6 | Gravity is what keeps you spinning with it. | OK | (gravity supplies the inward force for circular motion; standard) | |
| 7 | Second three: you really would start drifting away. (SECOND 3) | OK | Own arithmetic: ~15 cm after 3 s at the equator | |
| 8 | But five seconds is short: 40 centimeters. (40 CM) | REWORD | Own arithmetic: vertical separation after 5 s = 0.5 x omega^2 R cos^2(lat) x t^2 = 42 cm at the equator, 32 cm at 30 deg, 21 cm at 45 deg, 11 cm at 60 deg (omega = 7.292e-5 rad/s, R = 6,378 km). 40 cm is the equator maximum. | Five seconds is short: under half a meter. (label "UP TO 40 CM") |
| 9 | The air stays too. Five seconds is nothing. | REWORD | Derived from hydrostatic balance (no source found; SciAm quotes physicist Overduin that Earth's contents "would drift apart or even fly apart", https://www.scientificamerican.com/article/what-if-there-were-no-gravity/, read): the atmosphere's pressure gradient is held in balance by gravity. With gravity off, that gradient is unopposed, so the air starts accelerating upward at about 10 m/s2 and begins expanding at once. None escapes to space in 5 s, but it does not "stay". | Air starts expanding, but none escapes yet. |
| 10 | Your inner ear says you're falling. You aren't. | OK | NASA NTRS, https://ntrs.nasa.gov/citations/19840047546 (search summary: weightlessness alters otolith/vestibular signals and drives space motion sickness) | |
| 11 | Second five: gravity returns. Everything drops. (SECOND 5) | OK | (consequence of premise) | |
| 12 | Floating cars, cups and you, back down. | OK | (narrative) | |
| 13 | Most damage is cars landing on cars. | REWORD | Contradicts the video's own numbers: everything lifts by the same few centimeters, so stacked or parked things stay in place and fall under half a meter; nothing makes cars land on cars. Unsupported claim. | Everything settles back down. Barely a bump. |
| 14 | So would you notice, or just float? | OK | (question) | |

Notes
- Premise-level risk (most important): the video's thesis, "much less happens than people expect", treats gravity only as the force holding you against a spinning ground. But Earth's air, oceans and rock are all compressed by gravity and held in balance by it. Switch gravity off and the pressure gradients are suddenly unbalanced: air accelerates upward at ~g, and compressed rock rebounds (the unloading wave moves at several km/s, so in 5 s the top few tens of km are affected). Plausibly the ground itself would heave upward at meters per second, not 40 cm of gentle drifting. I found no source that settles this for 5 s (SciAm's Overduin says contents "would drift apart or even fly apart"), so treat the 40 cm result as the answer to a narrower question ("you versus the spinning ground, ignoring pressure"). Either say that in the video ("ignoring pressure") or choose a different title/premise.
- Hook 4 ("You're moving 1,670 km/h") has the same equator-only problem as line 5.
- If lines 4, 8, 9 and 13 are reworded as above, line 12 still reads fine.
- Follow-up, 2026-12-02 evening (derived, no source; needs one before any version ships): the pressure argument above
  reaches the ground under your feet too. Air, sea and near-surface rock are all squeezed by their own weight, so with
  gravity off each layer is pushed outward by that squeeze at about 1 g, and neighbouring layers move together (the
  "unsqueeze" signal from deep inside, where the push differs, needs minutes to reach the surface). If that holds, for
  the whole 5 s the ground keeps pressing on you with your normal weight: you would not float, cars would not rise, and
  the surface itself would heave outward (~120 m, ~49 m/s by second 5) and keep coasting after gravity returns. So the
  current shots (Max floating, cars lifting) may show the wrong answer, not just an over-simple one.
  Two honest reframes for the owner to pick from:
  (a) "What if gravity stopped pulling on YOU for 5 seconds?" Only you lose weight: lines 2, 3, 7, 8 (under half a
  metre), 10 and the floating shots become right; drop the cars/oceans lines (4, 12, 13).
  (b) Make the twist the point: "You wouldn't even notice. Earth's own squeeze lifts you at exactly 1 g."
  wil-009 is on hold and was not rendered.

---

## Lines that must change (video id, line #, replacement)

| Video | Line # | Replacement text |
|-------|--------|------------------|
| wil-008-no-water-3-days | 7 | Standing up makes you dizzy and lightheaded. |
| wil-008-no-water-3-days | 12 | Caught early, small steady sips fix it. |
| wil-010-sun-gone-5s | 10 | Without gravity, Earth coasts in a straight line. |
| wil-005-earth-cracked | 5 | Water meets scorching rock and flashes to steam. |
| wil-005-earth-cracked | 12 | The gap slams shut within minutes. |
| wil-006-into-jupiter | 7 | Its lightning can be 100 times stronger. |
| wil-007-power-off | 5 | Desktops without backup power shut off instantly. |
| wil-007-power-off | 11 | A cascade in 2003 darkened 50 million people. |
| wil-009-gravity-off | 4 | Loose things start drifting up: cars, cups, you. |
| wil-009-gravity-off | 5 | At the equator, the ground moves 1,670 km/h. |
| wil-009-gravity-off | 8 | Five seconds is short: under half a meter. (label: UP TO 40 CM) |
| wil-009-gravity-off | 9 | Air starts expanding, but none escapes yet. |
| wil-009-gravity-off | 13 | Everything settles back down. Barely a bump. |

Optional polish (not required): wil-008 #5 "Losing just 2% of body weight clouds focus."; wil-008 #9 "Day three: confusion, weakness, very little urine."; wil-010 #7 "At 8:20, the sky goes instantly dark."; wil-007 #7 "Lifts stall. Electric trains coast to a halt."; wil-007 #10 "Everything switching on at once trips it again."
Hooks to fix if used: wil-008 hook 3 ("focus drops before you feel thirsty") and hook 1 ("brain suffers first"); wil-005 hooks 1, 3, 5 ("never reach the middle"); wil-009 hook 4 (equator).
