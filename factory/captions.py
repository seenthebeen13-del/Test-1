"""Kinetic captions + label badges (2D overlay), with recorded boxes for the QA safe-zone check.

word_times(text, t0, t1)  -> per-word timing (syllable weighted)
chunks(words, font, max_w) -> on-screen groups (2-4 words, prefer 3)
CaptionRenderer(cfg, palette, W, H).draw(img, t, line_idx)  -> composites captions in place
"""
import re
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from . import config

NUM_WORDS = {
    "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve",
    "thirteen", "fourteen", "fifteen", "sixteen", "seventeen", "eighteen", "nineteen", "twenty",
    "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety", "hundred", "thousand",
    "million", "billion", "trillion", "half", "third", "quarter", "double", "triple", "zero",
}
END_PUNCT = ",.;:!?—…"


# ----------------------------------------------------------------------------------------- timing
def _is_num(tok):
    core = re.sub(r"[^A-Za-z0-9]", "", tok).lower()
    if any(c.isdigit() for c in tok):
        return True
    return core in NUM_WORDS or core.rstrip("s") in NUM_WORDS and len(core) > 3


def _syllables(tok):
    digits = sum(c.isdigit() for c in tok)
    if digits:
        return max(1.0, 1.5 * digits)
    s = re.sub(r"[^a-z]", "", tok.lower())
    if not s:
        return 0.5
    n = len(re.findall(r"[aeiouy]+", s))
    if s.endswith("e") and not s.endswith(("le", "ee")) and n > 1:
        n -= 1
    return float(max(1, n))


def word_times(text, t0, t1):
    toks = [t for t in text.split() if re.search(r"[A-Za-z0-9]", t)]
    if not toks:
        return []
    wts = [_syllables(t) + 0.35 for t in toks]
    pauses = []
    for i, t in enumerate(toks):
        last = i == len(toks) - 1
        p = 0.0
        if not last:
            if t[-1] in ".!?":
                p = 0.9
            elif t[-1] in ",;:—":
                p = 0.5
        pauses.append(p)
    total = sum(wts) + sum(pauses)
    unit = (t1 - t0) / total
    out, cur = [], t0
    for tok, w, p in zip(toks, wts, pauses):
        a, b = cur, cur + w * unit
        out.append({"w": tok, "t0": round(a, 4), "t1": round(b, 4), "num": bool(_is_num(tok))})
        cur = b + p * unit
    out[-1]["t1"] = round(t1, 4)
    return out


# ----------------------------------------------------------------------------------------- layout
def _fit_scale(widths, space, max_w):
    """Largest scale <= 1 at which the words fit in 1 or 2 rows of max_w."""
    best = sum(widths) + space * (len(widths) - 1)
    for k in range(1, len(widths)):
        a = sum(widths[:k]) + space * (k - 1)
        b = sum(widths[k:]) + space * (len(widths) - k - 1)
        best = min(best, max(a, b))
    return min(1.0, max_w / best) if best > 0 else 1.0


def _rows_fit(widths, space, max_w):
    """True if the words fit in 1 or 2 rows of max_w."""
    tot = sum(widths) + space * (len(widths) - 1)
    if tot <= max_w:
        return True
    for k in range(1, len(widths)):
        a = sum(widths[:k]) + space * (k - 1)
        b = sum(widths[k:]) + space * (len(widths) - k - 1)
        if max(a, b) <= max_w:
            return True
    return False


# words that lead into the next one: never end a caption group on them ("YOUR | FEET", "BLACK | HOLE")
NO_BREAK_AFTER = {
    "a", "an", "the", "your", "my", "his", "her", "their", "our", "its", "this", "that", "these", "those",
    "which", "what", "whose", "of", "to", "in", "into", "onto", "on", "at", "for", "with", "by", "from", "as",
    "and", "or", "but", "so", "than", "then", "if", "when", "why", "how", "do", "does", "did", "is", "are",
    "was", "were", "be", "will", "would", "could", "can", "should", "you", "you're", "you'd", "you'll", "it",
    "not", "no", "every", "each", "very", "more", "most", "too", "just", "black", "small", "giant", "tiny",
    "big", "only", "real", "long", "even", "single", "about",
}
SIZE_COST = {1: 6.0, 2: 0.7, 3: 0.0, 4: 0.5}


def chunks(words, font, max_w, min_n=2, pref=3, max_n=4):
    """Split a line into on-screen groups of 2-4 words (prefer 3) with the lowest total cost:
    breaks at punctuation are rewarded, breaks after lead-in words (NO_BREAK_AFTER, numbers) are penalised,
    punctuation inside a group is penalised, and every group must fit in <= 2 rows of max_w."""
    if not words:
        return []
    space = font.getlength(" ") * 1.3
    wd = [font.getlength(w["w"].upper()) for w in words]
    n = len(words)

    def core(i):
        return re.sub(r"[^a-z0-9']", "", words[i]["w"].lower())

    def break_cost(i):          # cost of ending a group after word i (i < n - 1)
        w = words[i]["w"]
        if w[-1] in END_PUNCT:
            return -1.5
        c = 0.0
        if core(i) in NO_BREAK_AFTER or _is_num(w):
            c += 3.0
        return c

    INF = float("inf")
    best = [INF] * (n + 1)
    back = [0] * (n + 1)
    best[0] = 0.0
    for i in range(1, n + 1):
        for size in range(1, min(max_n, i) + 1):
            j = i - size
            if best[j] == INF:
                continue
            # a group may shrink only as much as its widest word alone forces it to ("SPAGHETTIFICATION." gets a
            # small group of its own instead of shrinking the whole line); everything else must fit at full size
            fs, need = _fit_scale(wd[j:i], space, max_w), min(1.0, max_w / max(wd[j:i]))
            if fs < need - 1e-6:
                continue
            c = best[j] + SIZE_COST.get(size, 9.0) + 4.0 * (1.0 - fs) * size
            c += sum(1.0 for k in range(j, i - 1) if words[k]["w"][-1] in END_PUNCT)
            if i < n:
                c += break_cost(i - 1)
            if c < best[i]:
                best[i], back[i] = c, j
    groups, i = [], n
    while i > 0:
        j = back[i]
        groups.append(words[j:i])
        i = j
    return groups[::-1]


# ----------------------------------------------------------------------------------------- helpers
def _hex(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def _eo3(x):
    x = min(1.0, max(0.0, x))
    return 1 - (1 - x) ** 3


def _back(x, s):
    x = min(1.0, max(0.0, x)) - 1
    return 1 + (s + 1) * x ** 3 + s * x ** 2


def _solve_back(peak_frac):
    """overshoot parameter s so that max(back) = 1 + peak_frac."""
    lo, hi = 0.1, 40.0
    for _ in range(40):
        mid = (lo + hi) / 2
        pk = max(_back(i / 200, mid) for i in range(201)) - 1
        lo, hi = (mid, hi) if pk < peak_frac else (lo, mid)
    return (lo + hi) / 2


class CaptionRenderer:
    POP_T = 0.12
    START_SCALE = 0.65
    FIT = 0.78          # row width as a fraction of W (leaves room for the pop overshoot inside 0.08 W margins)
    SUSTAIN = 1.04      # scale the spoken word settles at after its pop (draw); gaps reserve this much

    def __init__(self, cfg, palette, W, H):
        cap, vid = cfg["captions"], cfg["video"]
        self.W, self.H = W, H
        self.font_path = config.path(cap["font"])
        self.label_font_path = config.path(cap.get("label_font", "assets/fonts/InterDisplay-ExtraBold.otf"))
        self.size = int(cap["size"])
        self.stroke = int(cap["stroke_px"])
        self.cy = cap["y"] * H
        self.label_cy = cap["label_y"] * H
        self.pop = float(cap.get("pop_scale", 1.18))
        self.white = _hex(cap.get("color", "#FFFFFF"))
        self.black = _hex(cap.get("stroke", "#000000"))
        self.primary = _hex(palette["primary"])
        self.accent = _hex(palette["accent"])
        self.dark = tuple(int(c * 0.12) for c in _hex(palette.get("bg", "#050A1A")))
        self.safe_top, self.safe_bot = vid["safe_top"] * H, (1 - vid["safe_bottom"]) * H
        self.margin_x = 0.08 * W
        self.max_w = self.FIT * W
        # overshoot of the scale curve = (pop_scale-1) above 1.0
        ov = max(0.01, (self.pop - 1.0) / (1.0 - self.START_SCALE))
        self._s_back = _solve_back(ov)
        self._fonts, self._groups, self._layers, self._lab = {}, {}, {}, {}
        self.boxes = {}

    # ---- fonts / layers
    def font(self, size, path=None):
        key = (path or self.font_path, int(size))
        if key not in self._fonts:
            self._fonts[key] = ImageFont.truetype(key[0], int(size))
        return self._fonts[key]

    def _word_layer(self, text, size, color):
        key = (text, size, color)
        hit = self._layers.get(key)
        if hit:
            return hit
        f = self.font(size)
        st = self.stroke
        l, t, r, b = f.getbbox(text, anchor="ls", stroke_width=st)
        pad = 34
        w, h = r - l + 2 * pad, b - t + 2 * pad
        ox, oy = pad - l, pad - t
        m_stroke = Image.new("L", (w, h), 0)
        ImageDraw.Draw(m_stroke).text((ox, oy), text, font=f, fill=255, anchor="ls", stroke_width=st)
        m_fill = Image.new("L", (w, h), 0)
        ImageDraw.Draw(m_fill).text((ox, oy), text, font=f, fill=255, anchor="ls")
        sh = Image.new("L", (w, h), 0)
        sh.paste(m_stroke, (0, 7))
        sh = sh.filter(ImageFilter.GaussianBlur(8)).point(lambda v: int(v * 0.6))
        lay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        lay.paste((0, 0, 0), (0, 0), sh)
        lay.paste(self.black, (0, 0), m_stroke)
        lay.paste(color, (0, 0), m_fill)
        res = (lay, (r - l, b - t), (l, t))
        self._layers[key] = res
        return res

    # ---- group layout
    def _group_layout(self, gwords):
        """Font size, word positions and rows for one 2-4 word group. Each gap reserves the settled pop of the
        wider neighbour (SUSTAIN), so the spoken word never runs into the next one ("ON BORROWED", not "ONBORROWED")."""
        n = len(gwords)
        st2 = 2 * self.stroke
        for sz in [int(self.size * k) for k in (1.0, .94, .88, .82, .76, .70, .64, .58, .52)]:
            f = self.font(sz)
            space = max(sz * 0.36, st2 + sz * 0.16)          # outlines never touch, even at small sizes
            widths = [f.getlength(w["w"].upper()) for w in gwords]
            gaps = [space + (self.SUSTAIN - 1) / 2 * (max(widths[k], widths[k + 1]) + st2) for k in range(n - 1)]

            def span(a, b):                                    # width of words a..b-1 on one row
                return sum(widths[a:b]) + sum(gaps[a:b - 1])
            best = None
            if span(0, n) + st2 <= self.max_w:
                best = [list(range(n))]
            else:
                bw, bk = 1e9, None
                for k in range(1, n):
                    m = max(span(0, k), span(k, n)) + st2
                    if m < bw:
                        bw, bk = m, k
                if bk is not None and bw <= self.max_w:
                    best = [list(range(bk)), list(range(bk, n))]
            if best:
                break
        rows = best or [list(range(n))]
        line_h = sz * 1.08
        capH = sz * 0.73
        items = []
        for ri, row in enumerate(rows):
            x = self.W / 2 - span(row[0], row[-1] + 1) / 2
            base = self.cy + (ri - (len(rows) - 1) / 2) * line_h + capH / 2
            for j in row:
                items.append((j, x, base, ri))
                x += widths[j] + (gaps[j] if j < n - 1 else 0)
        items.sort()
        return {"size": sz, "pos": [(x, b) for _, x, b, _ in items], "row": [r for *_, r in items],
                "gaps": gaps, "space": space}

    def prepare_line(self, i, line):
        if i in self._groups:
            return self._groups[i]
        words = line.get("words")
        if not words:
            words = word_times(line.get("text", ""), line.get("voice_start", line["start"]),
                               line.get("voice_end", line["end"]))
        words = [dict(w) for w in words]
        for w in words:
            if "num" not in w:
                w["num"] = _is_num(w["w"])
        groups = []
        for g in chunks(words, self.font(self.size), self.max_w):
            groups.append(dict(self._group_layout(g), words=g, t0=g[0]["t0"]))
        for gi, g in enumerate(groups):
            g["t_end"] = groups[gi + 1]["t0"] if gi + 1 < len(groups) else line.get("end", g["words"][-1]["t1"] + 1)
        self._groups[i] = groups
        return groups

    # ---- animation curve
    def _scale(self, age):
        if age >= self.POP_T:
            return 1.0
        return self.START_SCALE + (1 - self.START_SCALE) * _back(age / self.POP_T, self._s_back)

    def _record(self, key, kind, line, text, box):
        b = self.boxes.get(key)
        if b is None:
            self.boxes[key] = {"kind": kind, "line": line, "text": text,
                               "x0": box[0], "y0": box[1], "x1": box[2], "y1": box[3]}
        else:
            b["x0"], b["y0"] = min(b["x0"], box[0]), min(b["y0"], box[1])
            b["x1"], b["y1"] = max(b["x1"], box[2]), max(b["y1"], box[3])

    # ---- label badge
    def _label_layer(self, text):
        hit = self._lab.get(text)
        if hit:
            return hit
        text = text.upper()
        sz = int(self.size * 0.66)
        while True:
            f = self.font(sz, self.label_font_path)
            l, t, r, b = f.getbbox(text, anchor="ls")
            if (r - l) + 2 * sz * 0.55 <= 0.80 * self.W or sz < 30:
                break
            sz -= 2
        padx, pady = int(sz * 0.55), int(sz * 0.34)
        pw, ph = (r - l) + 2 * padx, int(sz * 0.73) + 2 * pady
        S, m = 3, 36
        W2, H2 = pw + 2 * m, ph + 2 * m
        pill = Image.new("L", (W2 * S, H2 * S), 0)
        ImageDraw.Draw(pill).rounded_rectangle((m * S, m * S, (m + pw) * S, (m + ph) * S), radius=ph * S // 2, fill=255)
        pill = pill.resize((W2, H2), Image.LANCZOS)
        shadow = Image.new("L", (W2, H2), 0)
        shadow.paste(pill, (0, 6))
        shadow = shadow.filter(ImageFilter.GaussianBlur(9)).point(lambda v: int(v * 0.55))
        lay = Image.new("RGBA", (W2, H2), (0, 0, 0, 0))
        lay.paste((0, 0, 0), (0, 0), shadow)
        lay.paste(self.primary, (0, 0), pill)
        tm = Image.new("L", (W2, H2), 0)
        ImageDraw.Draw(tm).text((m + padx - l, m + pady + int(sz * 0.73)), text, font=f, fill=255, anchor="ls")
        lay.paste(self.dark, (0, 0), tm)
        res = (lay, (pw, ph))
        self._lab[text] = res
        return res

    def _draw_label(self, img, t, i, line):
        text = line.get("label")
        if not text:
            return
        age = t - line["start"]
        if age < 0:
            return
        lay, (pw, ph) = self._label_layer(text)
        s = 0.7 + 0.3 * _back(age / 0.2, 2.2) if age < 0.2 else 1.0
        dy = (1 - _eo3(age / 0.2)) * -34 if age < 0.2 else 0
        cx, cy = self.W / 2, self.label_cy + dy
        w, h = max(1, round(lay.width * s)), max(1, round(lay.height * s))
        L = lay if (w, h) == lay.size else lay.resize((w, h), Image.BILINEAR)
        x, y = round(cx - w / 2), round(cy - h / 2)
        img.paste(L, (x, y), L)
        bw, bh = pw * s, ph * s
        self._record(("L", i), "label", i, text, (cx - bw / 2, cy - bh / 2, cx + bw / 2, cy + bh / 2))

    # ---- main entry
    def draw(self, img, t, i, line):
        """Composite captions (and label) of line i at time t onto the PIL RGB image `img`."""
        self._draw_label(img, t, i, line)
        groups = self.prepare_line(i, line)
        grp = None
        for gi, g in enumerate(groups):
            if g["t0"] <= t < g["t_end"]:
                grp = (gi, g)
        if grp is None:
            return
        gi, g = grp
        ws = g["words"]
        # The whole 2-4 word group is on screen (centred, stable layout); the group pops in as a unit and the
        # word being spoken pops + turns primary. Numbers are always accent. (Standard karaoke Shorts style.)
        gage = t - g["t0"]
        gs = (0.86 + 0.14 * _back(min(1.0, gage / 0.11), 1.6)) if gage < 0.11 else 1.0
        spoken = [k for k in range(len(ws)) if ws[k]["t0"] <= t]
        active = spoken[-1] if spoken else None
        for wi, w in enumerate(ws):
            nxt_t0 = ws[wi + 1]["t0"] if wi + 1 < len(ws) else w["t1"]
            is_active = wi == active and t < max(nxt_t0, w["t1"]) + 0.15
            if w["num"]:
                col = self.accent
            elif is_active:
                col = self.primary
            else:
                col = self.white
            text = w["w"].upper()
            lay, (iw, ih), (l, tt) = self._word_layer(text, g["size"], col)
            x, base = g["pos"][wi]
            cx, cy = x + l + iw / 2, base + tt + ih / 2
            s = 1.0
            if is_active:
                age = t - w["t0"]
                peak = 1.0 + (self.pop - 1.0) * 0.67           # ~1.12 at pop_scale 1.18
                if age < 0.07:
                    s = 1.0 + (peak - 1.0) * _eo3(age / 0.07)
                else:
                    s = self.SUSTAIN + (peak - self.SUSTAIN) * max(0.0, 1.0 - (age - 0.07) / 0.12)
                # cap the pop on a side with a same-row neighbour: the reserved gap + half the visible gap
                vis = g["space"] - 2 * self.stroke
                allow = [g["gaps"][k] - g["space"] + 0.5 * vis for k, nb in ((wi - 1, wi - 1), (wi, wi + 1))
                         if 0 <= nb < len(ws) and nb != wi and g["row"][nb] == g["row"][wi]]
                if allow:
                    s = min(s, 1.0 + 2.0 * min(allow) / iw)
            s *= gs
            cx = self.W / 2 + (cx - self.W / 2) * gs
            cy = self.cy + (cy - self.cy) * gs
            # never let a pop push a word outside the side margins (safe zone)
            room = min(cx - self.margin_x, self.W - self.margin_x - cx)
            if iw * s / 2 > room > 0:
                s = 2 * room / iw
            if s != 1.0:
                lay = lay.resize((max(1, round(lay.width * s)), max(1, round(lay.height * s))), Image.BILINEAR)
            img.paste(lay, (round(cx - lay.width / 2), round(cy - lay.height / 2)), lay)
            self._record((i, gi, wi), "word", i, text,
                         (cx - iw * s / 2, cy - ih * s / 2, cx + iw * s / 2, cy + ih * s / 2))

    def box_list(self):
        return [dict(v, x0=round(v["x0"], 1), y0=round(v["y0"], 1), x1=round(v["x1"], 1), y1=round(v["y1"], 1))
                for _, v in sorted(self.boxes.items(), key=lambda kv: str(kv[0]))]
