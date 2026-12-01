"""Three POV Shorts spun off the Deep Sea Diver episode, for Every Level Stories.

Each short is a list of shots: (visual, narration, characters).
Rules: max 8 words per line, max 3.5 s on screen per shot (same as the episode).
Hooks were scored with .claude/skills/yt-script/hookscore.py:
  eli    75 STRONG  "Your first $1,612 paycheck hits at 4 a.m., but you can't spend it before rent is due. Here's why."
  trent  72 STRONG  "You lost the job to Trent's money. 6 months later, you found what his rush almost cost."
  denise 72 STRONG  "Before you borrow $9,000 you don't have, your mom asks why. You never forget your answer."
Run: python3 pov_shorts.py   -> writes <name>_shots.csv and <name>_captions.srt next to this file.
"""
import csv, os

END_CARD = ("End card: Every Level Stories logo, 'Full story: Every Level of Deep Sea Diver'", "Full story on the channel.", "None")

SHORTS = {
    "eli_first_paycheck": {
        "title": "POV: Your First $1,612 Paycheck Isn't For You #shorts",
        "shots": [
            ("Phone buzzing on a nightstand, clock 4:02 AM, bank alert $1,612.40", "Your first $1,612 paycheck hits at 4 a.m.,", "Eli"),
            ("Eli's face lit blue by the phone, wide awake", "but you can't spend it", "Eli"),
            ("Phone screen: calendar, RENT DUE tomorrow circled red", "before rent is due. Here's why.", "None"),
            ("Flashback: Eli in dark harbor water, headlamp beam", "Eighty hours in black harbor water.", "Eli"),
            ("Camera sinking into silt, Eli's hand grabbing too late", "One lost camera. One docked day.", "Eli"),
            ("Phone calculator: 1,612 - 1,100", "Rent is eleven hundred.", "None"),
            ("Calculator result: 512", "That leaves five hundred twelve.", "None"),
            ("Denise coming home at dawn in her laundromat uniform", "Mom's worked nights since Dad left.", "Denise"),
            ("Eli sets a cereal box on the kitchen table", "He buys a box of cereal.", "Eli"),
            ("An envelope marked RENT slides across the table", "And puts the rest in an envelope.", "Eli, Denise"),
            ("Denise holding the envelope, silent", "She goes quiet for a long time.", "Denise"),
            ("Denise close-up, eyes wet, small smile", "That's enough for the rent.", "Denise"),
            ("Eli smiling, morning light through the window", "First time in years: enough.", "Eli"),
            END_CARD,
        ],
    },
    "trent_got_the_job": {
        "title": "He Got My Job With Money. 6 Months Later… #shorts",
        "shots": [
            ("Helicopter landing on an offshore platform, rough sea", "You lost the job to Trent's money.", "None"),
            ("Trent stepping out with a huge duffel and sunglasses", "6 months later, you found", "Trent"),
            ("Eli on the supply boat below, looking up", "what his rush almost cost.", "Eli"),
            ("Crew laughing at Eli holding a laminated checklist", "The crew calls Eli Clipboard.", "Eli"),
            ("Trent underwater racing along a pipeline", "Trent inspects his pipe in record time.", "Trent"),
            ("Trent signing a form stamped ALL CLEAR", "Signs it all clear.", "Trent"),
            ("Eli underwater, slow, light sweeping a weld", "Eli checks the next section. Slowly.", "Eli"),
            ("A thin stream of tiny bubbles", "Then he sees bubbles.", "None"),
            ("Hairline crack in a pipe weld, close-up", "A crack in the weld.", "None"),
            ("Eli's light tracing the crack back along the pipe", "It runs straight into Trent's section.", "Eli"),
            ("Repair crew clamping the pipe", "They clamp it before it leaks.", "None"),
            ("Trent on deck, silent, staring at the sea", "Trent doesn't say a word.", "Trent"),
            ("Eli taping the checklist inside his gear bag", "Money gets you on the boat.", "Eli"),
            ("Eli close-up, calm", "The checklist keeps you alive.", "Eli"),
            END_CARD,
        ],
    },
    "denise_is_this_going_to_pay": {
        "title": "Mom Asked If $9,000 Would Pay Off. It Did. #shorts",
        "shots": [
            ("Kitchen table at night, bills stacked under a lamp", "Before you borrow $9,000 you don't have,", "None"),
            ("Denise looking up from the bills", "your mom asks why.", "Denise"),
            ("Dive school flyer sliding across the table", "You never forget your answer.", "Eli"),
            ("Denise, tired, arms crossed", "Is this going to pay?", "Denise"),
            ("Eli, nineteen, unsure but steady", "I'll find out.", "Eli"),
            ("Pool: Eli failing the breath-hold test", "Eight months of failing tests.", "Eli"),
            ("Eli studying under a dim lamp after a shift", "Night shifts. Night study.", "Eli"),
            ("Loan form with a signature line", "Nine thousand dollars of debt.", "Eli"),
            ("Phone: first paycheck alert", "Then the first paycheck.", "None"),
            ("Offshore platform at sunrise", "Then offshore.", "None"),
            ("Bank app balance climbing", "Then the money got real.", "None"),
            ("Small house with a porch at sunset", "Years later, he buys her a porch.", "Eli, Denise"),
            ("Denise in a rocking chair, older", "She never asks again.", "Denise"),
            ("Denise close-up, smiling", "It paid.", "Denise"),
            END_CARD,
        ],
    },
}

MAX_SHOT, MAX_WORDS = 3.5, 8

def dur(narr):
    w = len(narr.split())
    assert w <= MAX_WORDS, f"too many words ({w}): {narr}"
    return max(2.0, min(MAX_SHOT, round(w / 2.6 + 0.3, 1)))

def srt_t(t):
    h, r = divmod(t, 3600); m, s = divmod(r, 60)
    return f"{int(h):02d}:{int(m):02d}:{s:06.3f}".replace(".", ",")

if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    for name, sh in SHORTS.items():
        rows, srt, t = [], [], 0.0
        for i, (vis, narr, ch) in enumerate(sh["shots"], 1):
            d = dur(narr)
            rows.append([i, round(t, 1), round(t + d, 1), d, vis, narr, ch])
            srt.append(f"{i}\n{srt_t(t)} --> {srt_t(t + d)}\n{narr}\n")
            t += d
        with open(os.path.join(here, f"{name}_shots.csv"), "w", newline="") as f:
            w = csv.writer(f); w.writerow(["shot", "start_s", "end_s", "seconds", "visual", "narration", "characters"]); w.writerows(rows)
        with open(os.path.join(here, f"{name}_captions.srt"), "w") as f:
            f.write("\n".join(srt))
        print(f"{name}: {len(rows)} shots, {t:.1f}s, longest {max(r[3] for r in rows)}s | {sh['title']}")
