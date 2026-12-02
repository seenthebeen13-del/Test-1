# What If Lab: outlier research, Dec 2 2026 (/yt-viral)

Data: public YouTube Shorts listings (yt-dlp flat listings, read-only), 18 niche searches, 45 channels, 1,232
Shorts; ranked with `.claude/skills/yt-viral/swipe.py` by **multiple of each channel's own median**.
Raw data: data/research/collected.json; collector: `python -m factory.research.collect`.
The formula column is swipe.py's judgement about the TITLE only, not a claim about why a video worked.

## Top outliers that fit What If Lab
| Multiple | Views | Channel (median) | Title | Formula |
|---|---|---|---|---|
| 810.8x | 30.0M | AumSum's Lab (37K) | What if we were Made of Water? | The Question |
| 220.8x | 17.0M | AumSum's What-If (77K) | The Disappearing Moon! | Unclassified |
| 171.1x | 13.0M | It's AumSum Time (76K) | The Day Earth Disappeared! | Unclassified |
| 137.9x | 8.0M | AumSum's World (58K) | What if Earth Split into Half? | The Question |
| 27.6x | 939K | What If (34K) | What Happens If You Jump Into Saturn? | Unclassified |
| 24.7x | 841K | What If (34K) | What If We Nuked a Hurricane? | Unclassified |
| 2.4x | 3.1M | Kurzgesagt (1.3M) | What If You Never Slept? | The Question |
| 78.8x | 1.3K | Picture If (16) | What If Humans Never Needed Sleep? | The Question |

**The one structural thing they share:** one familiar, huge thing (the Moon, Earth, your body, a planet) gets
ONE impossible change (it disappears, splits, or you go inside it), stated in six words or fewer, and the
consequence is something you can SEE.

Caveat: the AumSum channels are tagged #kids, so their audience is young (low RPM, "made for kids" limits).
We take the premises, not the audience: What If Lab stays general-audience (13+) with sourced science.

## Decisions taken from this
1. Batch 1 = the Moon disappearing (the niche's biggest premise), falling into a black hole (the "you jump into X"
   POV), and staying awake 72 h (body what-if, validated by Kurzgesagt).
2. **The twist vs crowded "what if" channels:** a recurring test subject (Max, the lab's subject) plus a running
   clock or number label on screen ("HOUR 24", "4,000,000 SUNS"). That makes it a serialised experiment format:
   episodes connect, comments vote on the next experiment.
3. Hooks: 5 variants per video, scored deterministically (factory/hookscore.py). Winners: sleep 78.9 (STRONG),
   Moon 67.9, black hole 62.8. (Update after the fact-check: the Moon hook became "Tonight, you lose the Moon.
   Why do your oceans feel it first?", 64.8.)
4. Packaging (/yt-package, title.py 98-100): titles in the "What If ___?" form, thumbnail text <= 3 words that
   never repeats the title (FEET FIRST, SEASONS GO WILD, DAY 3).
   (Update after the fact-check: the Moon cover is TIDES HALVED.)
5. SEO (/yt-seo): every video's first two description lines contain the words of its 3 target queries.
