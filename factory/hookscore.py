"""Deterministic hook scorer (no LLM). Wraps the /yt-script scorer (.claude/skills/yt-script/hookscore.py)
and applies tunable weights from data/hook_weights.json (the feedback loop nudges them).

    python -m factory.hookscore "line one" "line two"      # score one hook (lines joined)
"""
import importlib.util, json, os, sys

from factory.config import ROOT

_spec = importlib.util.spec_from_file_location("yt_hookscore", os.path.join(ROOT, ".claude", "skills", "yt-script", "hookscore.py"))
_hs = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_hs)
WEIGHTS_PATH = os.path.join(ROOT, "data", "hook_weights.json")


def weights():
    return json.load(open(WEIGHTS_PATH))


def score(lines, w=None):
    """lines: list[str] (the hook's spoken lines). Returns dict with total, parts, formula, band."""
    w = w or weights()
    text = " ".join(l.strip() for l in lines)
    parts, verdict, formula, hits = _hs.score(text)
    pw = w.get("properties", {})
    vals = {k: v * pw.get(k, 1.0) for k, v in parts.items()}
    mean = sum(vals.values()) / len(vals)
    total = 0.6 * mean + 0.4 * min(vals.values())
    total += w.get("formula_bonus", {}).get(formula, 0)
    # pattern interrupt: the first spoken line must land inside ~1.5 s (short first line)
    first_words = len(lines[0].split()) if lines else 0
    lim = w.get("first_line_max_words", 8)
    total += max(0, lim - first_words) * w.get("first_line_bonus_per_word_under", 1.5) if first_words <= lim else -10
    total = round(max(0, min(100, total)), 1)
    return {"hook": text, "total": total, "base_verdict": verdict, "band": _hs.band(total), "formula": formula,
            "parts": parts, "first_line_words": first_words}


def pick(variants, w=None):
    """Highest total wins; ties -> earliest variant (deterministic)."""
    scored = [dict(score(v, w), index=i) for i, v in enumerate(variants)]
    best = max(scored, key=lambda r: (r["total"], -r["index"]))
    return best, scored


if __name__ == "__main__":
    r = score(sys.argv[1:])
    print(json.dumps(r, indent=1))
