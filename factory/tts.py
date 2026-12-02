"""Text-to-speech (Kokoro ONNX, local, free) with a content-addressed wav cache.

API:
    speak_text(text) -> str                      TTS-only text normalisation (captions keep the original)
    synth_line(text, voice, speed) -> dict       {"wav": abs path, "dur": s, "text": text}
    synth_lines(texts, voice, speed) -> list

Voice may be a single name ("af_heart") or a blend "af_heart:0.7,af_bella:0.3" (weights are normalised).
Cache key = factory.config.h(text, voice, speed, "kokoro-v1.0", "tts-v1"); a cache hit never loads the model.
Output: 48 kHz mono float32 wav, silence trimmed (-45 dBFS, 25 ms kept), 5 ms fades.
"""
import os
import re

import numpy as np
import soundfile as sf
from scipy.signal import resample_poly

from factory import config

SR = 48000
_KOKORO = None

_ONES = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine"]
_FRAC = {(1, 2): "a half", (1, 3): "a third", (2, 3): "two thirds", (1, 4): "a quarter",
         (3, 4): "three quarters", (1, 5): "a fifth", (1, 10): "a tenth"}
_UNITS = [("km/h", "kilometers per hour"), ("mph", "miles per hour"), ("km", "kilometers"),
          ("cm", "centimeters"), ("mm", "millimeters"), ("kg", "kilograms"), ("°C", "degrees Celsius"),
          ("°F", "degrees Fahrenheit"), ("°", "degrees"), ("m", "meters"), ("g", "grams"),
          ("s", "seconds"), ("h", "hours"), ("hrs", "hours"), ("min", "minutes")]
_UNIT_PAT = "|".join(re.escape(u) for u, _ in _UNITS)
_UNIT_MAP = dict(_UNITS)


def _digits(num):
    """'3.8' -> 'three point eight' (decimals only; integers are left for Kokoro)."""
    ip, fp = num.split(".")
    ip = _ONES[int(ip)] if len(ip) == 1 else ip
    return f"{ip} point " + " ".join(_ONES[int(c)] for c in fp)


def speak_text(text):
    """Deterministic TTS-only normalisation."""
    t = text
    t = re.sub(r"\.{2,}|…", ", ", t)
    t = re.sub(r"\b(\d+)/(\d+)\b", lambda m: _FRAC.get((int(m[1]), int(m[2])), f"{m[1]} over {m[2]}"), t)
    t = re.sub(r"\b(\d+\.\d+)\s?(" + _UNIT_PAT + r")(?![A-Za-z])",
               lambda m: _digits(m[1]) + " " + _UNIT_MAP[m[2]], t)
    t = re.sub(r"\b(\d+)\s?(" + _UNIT_PAT + r")(?![A-Za-z])",
               lambda m: m[1] + " " + _UNIT_MAP[m[2]], t)
    t = re.sub(r"\b(\d+\.\d+)\b", lambda m: _digits(m[1]), t)
    t = re.sub(r"(\d)\s?%", r"\1 percent", t)
    t = t.replace("%", " percent")
    t = re.sub(r"\bvs\.?(?=\s)", "versus", t)
    t = t.replace("&", " and ").replace("+", " plus ")
    t = re.sub(r"\s+,", ",", t)
    t = re.sub(r",\s*,+", ",", t)
    return re.sub(r"\s{2,}", " ", t).strip()


def _model():
    global _KOKORO
    if _KOKORO is None:
        from kokoro_onnx import Kokoro
        _KOKORO = Kokoro(config.model_path("kokoro-v1.0.onnx"), config.model_path("voices-v1.0.bin"))
    return _KOKORO


def _voice_style(voice):
    """Name or 'a:0.7,b:0.3' blend -> name or style vector."""
    if ":" not in voice and "," not in voice:
        return voice
    k = _model()
    parts = []
    for p in voice.split(","):
        n, _, w = p.strip().partition(":")
        parts.append((n, float(w) if w else 1.0))
    tot = sum(w for _, w in parts)
    return sum(k.get_voice_style(n) * (w / tot) for n, w in parts).astype(np.float32)


def _trim(y, sr, thresh_db=-45.0, keep=0.025, fade=0.005):
    amp = 10 ** (thresh_db / 20)
    idx = np.flatnonzero(np.abs(y) > amp)
    if idx.size:
        k = int(keep * sr)
        y = y[max(0, idx[0] - k): idx[-1] + k + 1]
    f = int(fade * sr)
    if len(y) > 2 * f:
        r = np.linspace(0, 1, f, dtype=np.float32)
        y = y.copy()
        y[:f] *= r
        y[-f:] *= r[::-1]
    return y


def synth_line(text, voice, speed):
    key = config.h(text, voice, speed, "kokoro-v1.0", "tts-v1")
    d = os.path.join(config.CACHE, "tts")
    os.makedirs(d, exist_ok=True)
    wav = os.path.join(d, key + ".wav")
    if not os.path.exists(wav):
        k = _model()
        y, sr = k.create(speak_text(text), voice=_voice_style(voice), speed=float(speed), lang="en-us")
        y = resample_poly(np.asarray(y, np.float64), SR // np.gcd(SR, sr), sr // np.gcd(SR, sr))
        y = _trim(y.astype(np.float32), SR)
        tmp = wav + f".{os.getpid()}.tmp.wav"
        sf.write(tmp, y, SR, subtype="FLOAT")
        os.replace(tmp, wav)
    info = sf.info(wav)
    return {"wav": os.path.abspath(wav), "dur": info.frames / info.samplerate, "text": text}


def synth_lines(texts, voice, speed):
    return [synth_line(t, voice, speed) for t in texts]
