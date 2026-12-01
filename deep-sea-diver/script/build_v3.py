import csv, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.dirname(os.path.abspath(__file__))
MAX_SHOT = 3.5   # hard cap on screen time per frame
MAX_WORDS = 8    # keeps narration inside the cap at ~2.6 words/sec

# (section, visual, narration, characters)
from script_v3 import S

def dur(narr):
    if not narr: return 2.5
    w = len(narr.split())
    assert w <= MAX_WORDS, f"too many words ({w}): {narr}"
    return max(2.0, min(MAX_SHOT, round(w / 2.6 + 0.3, 1)))

def tc(t):
    m, s = divmod(int(round(t)), 60); return f"{m}:{s:02d}"
def srt_t(t):
    h, r = divmod(t, 3600); m, s = divmod(r, 60)
    return f"{int(h):02d}:{int(m):02d}:{s:06.3f}".replace(".", ",")

rows, srt, cur, idx = [], [], 0.0, 1
for n, (sec, vis, narr, ch) in enumerate(S, 1):
    d = dur(narr); assert d <= MAX_SHOT
    rows.append([n, tc(cur), tc(cur + d), d, sec, vis, narr, ch])
    if narr:
        srt.append(f"{idx}\n{srt_t(cur)} --> {srt_t(cur + d)}\n{narr}\n"); idx += 1
    cur += d

with open(os.path.join(OUT, "shot_list_v3.csv"), "w", newline="") as f:
    w = csv.writer(f); w.writerow(["shot","start","end","seconds","section","visual","narration","characters"]); w.writerows(rows)
with open(os.path.join(OUT, "captions_v3.srt"), "w") as f: f.write("\n".join(srt))
print(f"shots={len(rows)} runtime={tc(cur)} ({cur:.0f}s) longest_shot={max(r[3] for r in rows)}s captions={idx-1}")
