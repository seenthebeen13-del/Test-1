"""Script stage: load + validate script.yaml, pick the hook with the deterministic scorer, list fact WARNs.

    python -m factory.script content/what-if-lab/<id>/script.yaml       # validate + print a compact report

script.yaml (one video):
  id, channel, idea, format, title
  hooks: [[line, line], ...]        # 3-5 variants; each replaces the first `hook_lines` lines' text
  hook_lines: 2
  lines:                            # 12-15 lines, <= 8 words each, ~150 wpm => 20-45 s
    - text: "..."
      label: "HOUR 17"              # optional on-screen text (2D, crisp)
      warn: "claim | source"        # fact claim: stays a WARN until `checked: true`
      checked: false
      shot: {scene: "space.black_hole", params: {...}, move: auto|push_in|..., motion: native|still}
  youtube: {title, description}
  tiktok: {caption}
"""
import json, re, sys

import yaml

from factory import hookscore

WORD = re.compile(r"[A-Za-z0-9][A-Za-z0-9'’%./-]*")


def words(t):
    return WORD.findall(t)


def load(path):
    s = yaml.safe_load(open(path))
    s["_path"] = path
    return s


def validate(s, cfg):
    """Returns (errors, warnings). Errors block a render; warnings are reported."""
    sc = dict(cfg["script"])
    if s.get("length") == "bundle":        # 60-90 s bundles of finished videos (factory.bundle)
        sc.update(lines_min=18, lines_max=36, duration_min_s=55, duration_max_s=95)
    err, warn = [], []
    lines = s.get("lines", [])
    if not (sc["lines_min"] <= len(lines) <= sc["lines_max"]):
        err.append(f"{len(lines)} lines (need {sc['lines_min']}-{sc['lines_max']})")
    hv = s.get("hooks", [])
    if not (sc["hook_variants_min"] <= len(hv) <= sc["hook_variants_max"]):
        err.append(f"{len(hv)} hook variants (need {sc['hook_variants_min']}-{sc['hook_variants_max']})")
    n_hook = int(s.get("hook_lines", 2))
    for i, v in enumerate(hv):
        if len(v) != n_hook:
            err.append(f"hook variant {i} has {len(v)} lines (hook_lines={n_hook})")
        for l in v:
            if len(words(l)) > sc["max_words_per_line"]:
                err.append(f"hook variant {i}: '{l}' has {len(words(l))} words (max {sc['max_words_per_line']})")
    total_words = 0
    for i, l in enumerate(lines):
        n = len(words(l.get("text", "")))
        total_words += n
        if n == 0:
            err.append(f"line {i + 1} is empty")
        if n > sc["max_words_per_line"]:
            err.append(f"line {i + 1} '{l['text']}' has {n} words (max {sc['max_words_per_line']})")
        if not (l.get("shot", {}).get("scene") or l.get("shot", {}).get("from")):
            err.append(f"line {i + 1} has no shot.scene")
        if l.get("warn") and not l.get("checked"):
            warn.append(f"WARN line {i + 1}: {l['warn']}")
    est = total_words / sc["target_wpm"] * 60
    if not (sc["duration_min_s"] <= est <= sc["duration_max_s"]):
        warn.append(f"estimated {est:.1f}s at {sc['target_wpm']} wpm (target {sc['duration_min_s']}-{sc['duration_max_s']})")
    if lines and not s.get("loop_line_checked"):
        last, first = lines[-1]["text"], (hv[0][0] if hv else lines[0]["text"])
        if not (set(w.lower() for w in words(last)) & set(w.lower() for w in words(first)) or last.strip().endswith("?")):
            warn.append("last line may not loop into the first (share a word with line 1 or end on a question)")
    return err, warn


def pick_hook(s):
    best, scored = hookscore.pick(s["hooks"])
    return best, scored


def apply_hook(s, idx):
    """Return a copy of lines with the hook variant's text in the first hook_lines lines."""
    n = int(s.get("hook_lines", 2))
    lines = [dict(l) for l in s["lines"]]
    for k in range(n):
        lines[k]["text"] = s["hooks"][idx][k]
        lines[k]["hook"] = True
    for l in lines[n:]:
        l["hook"] = False
    return lines


def report(s, cfg):
    err, warn = validate(s, cfg)
    best, scored = pick_hook(s) if s.get("hooks") else ({}, [])
    lines = apply_hook(s, best["index"]) if best else s["lines"]
    n_words = sum(len(words(l["text"])) for l in lines)
    out = [f"{s['id']}  ({len(lines)} lines, {n_words} words, ~{n_words / cfg['script']['target_wpm'] * 60:.0f}s)"]
    for r in sorted(scored, key=lambda r: -r["total"]):
        out.append(f"  hook {r['index']}: {r['total']:5.1f} {r['band']:<8} {r['formula'][:28]:<28} {r['hook'][:70]}")
    out += [f"  ERROR {e}" for e in err] + [f"  {w}" for w in warn]
    return "\n".join(out), err, warn, best


def to_markdown(paths, cfg_loader):
    """Human-readable review doc of several scripts (what-if/what_if_scripts_v2.md)."""
    out = ["# What If Lab: scripts v2 (generated from content/what-if-lab/*/script.yaml; edit the YAML, then regenerate)",
           "", "Hooks are scored by `factory/hookscore.py` (deterministic); the top one is used. "
           "Lines marked WARN are fact claims that stay flagged until checked.", ""]
    for p in paths:
        s = load(p)
        cfg = cfg_loader(s["channel"])
        best, scored = pick_hook(s)
        lines = apply_hook(s, best["index"])
        n = sum(len(words(l["text"])) for l in lines)
        out += [f"## {s['title']}  (`{s['id']}`)", "",
                f"{len(lines)} lines, {n} words, ~{n / cfg['script']['target_wpm'] * 60:.0f} s at "
                f"{cfg['script']['target_wpm']} wpm. Format: {s.get('format', '')}.", "", "**Hook variants**", "",
                "| Score | Band | Formula | Hook |", "|---|---|---|---|"]
        for r in sorted(scored, key=lambda r: -r["total"]):
            mark = " ✅" if r["index"] == best["index"] else ""
            out.append(f"| {r['total']} | {r['band']} | {r['formula']} | {r['hook']}{mark} |")
        out += ["", "| # | Line | On screen | Visual (scene + params) | Fact |", "|---|---|---|---|---|"]
        for i, l in enumerate(lines, 1):
            sh = l["shot"]
            prm = ", ".join(f"{k}={v}" for k, v in sh.get("params", {}).items())
            fact = f"⚠️ {l['warn']}" if l.get("warn") and not l.get("checked") else ""
            out.append(f"| {i} | {l['text']} | {l.get('label') or ''} | `{sh.get('scene') or 'from ' + str(sh.get('from'))}` {prm} · {sh.get('move', 'auto')} | {fact} |")
        out += ["", f"**YouTube title:** {s.get('youtube', {}).get('title', s['title'])}  ",
                f"**TikTok caption:** {s.get('tiktok', {}).get('caption', '')}", ""]
    return "\n".join(out)


if __name__ == "__main__" and "--md" in sys.argv:
    from factory import config as C
    a = [x for x in sys.argv[1:] if x != "--md"]
    open(a[0], "w").write(to_markdown(a[1:], C.load))
    print("wrote", a[0])
elif __name__ == "__main__":
    from factory import config as C
    for p in sys.argv[1:]:
        s = load(p)
        txt, err, warn, best = report(s, C.load(s["channel"]))
        print(txt)
