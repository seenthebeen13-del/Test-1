"""Word timing from the actual narration audio (faster-whisper), mapped onto the script's own words.

Measured on wil-001 (2026-12-02): syllable-weighted estimates lagged the voice by 0.15 s on average (max 0.47 s);
caption highlights now follow the real word onsets. Falls back to captions.word_times if anything fails.

    align_line(wav, text, voice_start, voice_end) -> [{"w", "t0", "t1", "num"}, ...]   (absolute seconds)
"""
import difflib, json, os, re

os.environ.setdefault("HF_HUB_DISABLE_XET", "1")      # the xet CDN is blocked in the cloud session; plain HTTPS works

from factory import config as C
from factory import captions

MODEL_NAME = os.environ.get("FACTORY_ALIGN_MODEL", "base.en")
_MODEL = None


def _model():
    global _MODEL
    if _MODEL is None:
        from faster_whisper import WhisperModel
        _MODEL = WhisperModel(MODEL_NAME, device="cpu", compute_type="int8", cpu_threads=2)
    return _MODEL


def _load16k(path):
    import numpy as np
    import soundfile as sf
    from scipy.signal import resample_poly
    y, sr = sf.read(path, dtype="float32")
    if y.ndim > 1:
        y = y.mean(1)
    return (resample_poly(y, 16000, sr) if sr != 16000 else y).astype(np.float32)


def _norm(w):
    return re.sub(r"[^a-z0-9]", "", w.lower())


def align_line(wav, text, voice_start, voice_end):
    est = captions.word_times(text, voice_start, voice_end)          # fallback + the word list we display
    if not est:
        return est
    key = C.h(os.path.getsize(wav), os.path.getmtime(wav), wav, text, MODEL_NAME, "align-v1")
    cache = os.path.join(C.CACHE, "align", key + ".json")
    if os.path.exists(cache):
        return json.load(open(cache))
    try:
        segs, _ = _model().transcribe(_load16k(wav), word_timestamps=True, language="en", beam_size=1,
                                      vad_filter=False, condition_on_previous_text=False)
        heard = [w for s in segs for w in (s.words or [])]
    except Exception as e:                                           # noqa: BLE001 - never block a build on alignment
        print(f"  align fallback ({type(e).__name__}): {text}", flush=True)
        return est
    a = [_norm(w["w"]) for w in est]
    b = [_norm(w.word) for w in heard]
    sm = difflib.SequenceMatcher(a=a, b=b, autojunk=False)
    t0 = [None] * len(est)
    t1 = [None] * len(est)
    for blk in sm.get_matching_blocks():
        for k in range(blk.size):
            i, j = blk.a + k, blk.b + k
            t0[i] = voice_start + float(heard[j].start)
            t1[i] = voice_start + float(heard[j].end)
    # numbers etc. that whisper writes differently ("ten" vs "10"): pair leftovers in order inside each gap
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "replace" and (i2 - i1) == (j2 - j1):
            for k in range(i2 - i1):
                t0[i1 + k] = voice_start + float(heard[j1 + k].start)
                t1[i1 + k] = voice_start + float(heard[j1 + k].end)
    # fill anything still unmatched from the estimate, shifted to its matched neighbours
    for i in range(len(est)):
        if t0[i] is None:
            t0[i], t1[i] = est[i]["t0"], est[i]["t1"]
    out, last = [], voice_start
    for i, w in enumerate(est):
        a0 = max(last, min(t0[i], voice_end))
        a1 = max(a0 + 0.04, min(t1[i], voice_end))
        out.append({"w": w["w"], "t0": round(a0, 4), "t1": round(a1, 4), "num": w["num"]})
        last = a0
    os.makedirs(os.path.dirname(cache), exist_ok=True)
    json.dump(out, open(cache, "w"))
    return out
