"""Convert the SRT captions (up to a cutoff time) into a styled ASS file for burn-in.
Adds the persistent top banner used by the series, except during the title card."""
import re, sys
src, cutoff, out = sys.argv[1], float(sys.argv[2]), sys.argv[3]
TITLE_CARD = (8.6, 11.1)  # shot 4; no banner or captions there

def secs(t):
    h, m, s = t.replace(",", ".").split(":"); return int(h)*3600 + int(m)*60 + float(s)
def ass_t(x):
    h = int(x // 3600); m = int(x % 3600 // 60); s = x % 60
    return f"{h}:{m:02d}:{s:05.2f}"

blocks = [b for b in open(src).read().strip().split("\n\n") if b.strip()]
events = []
for b in blocks:
    lines = b.strip().splitlines()
    a, z = [secs(x.strip()) for x in lines[1].split("-->")]
    if a >= cutoff: break
    events.append(f"Dialogue: 0,{ass_t(a)},{ass_t(min(z, cutoff))},Caption,,0,0,0,,{' '.join(lines[2:])}")
events.append(f"Dialogue: 0,{ass_t(0)},{ass_t(TITLE_CARD[0])},Banner,,0,0,0,,Your Life at Every Level\\Nof Deep Sea Diver")

head = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Caption,Inter Display,78,&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,-1,0,0,0,100,100,0,0,1,6,2,2,80,80,520,1
Style: Banner,Inter Display,58,&H00FFFFFF,&H00FFFFFF,&H00000000,&HB4000000,-1,0,0,0,100,100,0,0,3,14,0,8,60,60,110,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
open(out, "w").write(head + "\n".join(events) + "\n")
print(f"{len(events)-1} captions written")
