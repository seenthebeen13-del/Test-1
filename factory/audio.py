"""Audio stage: procedural music bed, SFX, voice chain, sidechain ducking, loudness + true-peak mastering.

Public API
    music_bed(duration, seed, mood, bpm, key, scale, hook_end, cuts) -> (N,2) float32 @ 48 kHz
    whoosh(dur=0.35, seed=0, pan=None) / pop(seed=0) / impact(seed=0) / riser(dur=1.0, seed=0) -> (N,2) float32
    music_params(cfg, seed) -> dict(mood,bpm,key,scale)  (channel style.music ranges resolved by seed)
    mix(timeline, cfg, out_wav) -> {"lufs", "true_peak_db", "duration"}

CLI
    python -m factory.audio --demo <out_dir>       TTS demo mix + AAC measurement
    python -m factory.audio --voices <out_dir>     voice audition pack
    python -m factory.audio --music <out_dir>      3 music-only renders (30 s)

Everything is deterministic from its (seed, params). Synthesis is numpy/scipy only; heavy sample loops are
avoided by processing envelopes at a 1 kHz "hop" rate and filters in 128-sample blocks.
"""
import argparse
import json
import math
import os
import re
import subprocess
import sys
import tempfile
import time

import numpy as np
import soundfile as sf
from scipy import signal
from scipy.ndimage import minimum_filter1d, uniform_filter1d

SR = 48000
HOP = 48  # 1 ms envelope hop


# ----------------------------------------------------------------------------------------------- helpers
def _lin(db):
    return 10.0 ** (db / 20.0)


def _db(x):
    return 20.0 * np.log10(np.maximum(x, 1e-12))


def _rng(seed, *salt):
    return np.random.default_rng([abs(int(seed)), *[int(s) for s in salt]])


def _rbj(kind, fc, q=0.707, gain_db=0.0, sr=SR):
    """RBJ biquad coefficients (b, a) normalised."""
    fc = float(np.clip(fc, 10.0, 0.45 * sr))
    w0 = 2 * math.pi * fc / sr
    c, s = math.cos(w0), math.sin(w0)
    al = s / (2 * q)
    if kind == "lp":
        b = [(1 - c) / 2, 1 - c, (1 - c) / 2]; a = [1 + al, -2 * c, 1 - al]
    elif kind == "hp":
        b = [(1 + c) / 2, -(1 + c), (1 + c) / 2]; a = [1 + al, -2 * c, 1 - al]
    elif kind == "bp":
        b = [al, 0.0, -al]; a = [1 + al, -2 * c, 1 - al]
    elif kind == "peak":
        A = 10 ** (gain_db / 40)
        b = [1 + al * A, -2 * c, 1 - al * A]; a = [1 + al / A, -2 * c, 1 - al / A]
    else:
        raise ValueError(kind)
    return np.array(b) / a[0], np.array(a) / a[0]


def _filt(x, kind, fc, q=0.707, gain_db=0.0):
    b, a = _rbj(kind, fc, q, gain_db)
    return signal.lfilter(b, a, x, axis=0).astype(np.float32)


def _sweep(x, kind, fcs, q=1.0, block=128):
    """Time-varying biquad: cutoff `fcs[k]` for block k (state carried across blocks)."""
    x = np.asarray(x, np.float32)
    y = np.empty_like(x)
    zi = np.zeros((2,) + x.shape[1:])
    for k, i in enumerate(range(0, len(x), block)):
        b, a = _rbj(kind, fcs[min(k, len(fcs) - 1)], q)
        y[i:i + block], zi = signal.lfilter(b, a, x[i:i + block], axis=0, zi=zi)
    return y


def _follow(env, att, rel, fs):
    """Asymmetric one-pole envelope follower over a (decimated) sequence."""
    ca, cr = math.exp(-1.0 / (att * fs)), math.exp(-1.0 / (rel * fs))
    out = np.empty(len(env))
    s = 0.0
    for i, v in enumerate(env):
        c = ca if v > s else cr
        s = c * s + (1 - c) * v
        out[i] = s
    return out


def _hop_max(x, hop=HOP):
    a = np.abs(x) if x.ndim == 1 else np.abs(x).max(axis=1)
    n = int(math.ceil(len(a) / hop))
    a = np.pad(a, (0, n * hop - len(a)))
    return a.reshape(n, hop).max(axis=1)


def _up(e, n, hop=HOP):
    return np.interp(np.arange(n), (np.arange(len(e)) + 0.5) * hop, e).astype(np.float32)


def _compress(x, thr_db, ratio, att, rel, hop=HOP):
    """Feed-forward peak compressor (stereo-linked), returns processed signal (no make-up)."""
    lvl = _follow(_hop_max(x, hop), att, rel, SR / hop)
    ldb = _db(lvl)
    red = np.where(ldb > thr_db, -(ldb - thr_db) * (1 - 1 / ratio), 0.0)
    g = _up(_lin(red), len(x), hop)
    return (x * (g if x.ndim == 1 else g[:, None])).astype(np.float32)


def _add(buf, w, start, gain=1.0):
    """Mix waveform `w` ((n,) or (n,2)) into buf (N,2) at sample `start` (clips at the edges)."""
    n = len(w)
    s0 = max(0, -start)
    e = min(n, len(buf) - start)
    if e <= s0 or start >= len(buf):
        return
    seg = w[s0:e]
    buf[start + s0:start + e] += (seg[:, None] if seg.ndim == 1 else seg) * gain


def _pan_gains(p):
    """Equal-power pan, p in [-1, 1] -> (gL, gR)."""
    a = (np.clip(p, -1, 1) + 1) * math.pi / 4
    return np.cos(a), np.sin(a)


def _fade(x, f_in=0.0, f_out=0.0):
    x = x.copy()
    ni, no = int(f_in * SR), int(f_out * SR)
    sh = (-1,) + (1,) * (x.ndim - 1)
    if ni > 1:
        x[:ni] *= (0.5 - 0.5 * np.cos(np.linspace(0, math.pi, ni))).astype(np.float32).reshape(sh)
    if no > 1:
        x[-no:] *= (0.5 + 0.5 * np.cos(np.linspace(0, math.pi, no))).astype(np.float32).reshape(sh)
    return x


def _saw(freq, n, phase0=0.0):
    """PolyBLEP band-limited sawtooth."""
    dt = freq / SR
    ph = (phase0 + dt * np.arange(n)) % 1.0
    y = 2 * ph - 1
    m = ph < dt
    t = ph[m] / dt
    y[m] -= 2 * t - t * t - 1
    m = ph > 1 - dt
    t = (ph[m] - 1) / dt
    y[m] -= t * t + 2 * t + 1
    return y


def _mtof(m):
    return 440.0 * 2 ** ((np.asarray(m, float) - 69) / 12)


def _make_ir(seed, t60=2.2, predelay=0.018, length=None):
    """Stereo decaying-noise impulse response with frequency-dependent decay (long lows, short highs)."""
    rng = _rng(seed, 9001)
    n = int((length or t60 * 1.15) * SR)
    t = np.arange(n) / SR
    ir = np.zeros((n, 2))
    for lo, hi, mult in ((None, 450, 1.35), (450, 3500, 1.0), (3500, None, 0.42)):
        noise = rng.standard_normal((n, 2))
        if lo is None:
            sos = signal.butter(2, hi, "lp", fs=SR, output="sos")
        elif hi is None:
            sos = signal.butter(2, lo, "hp", fs=SR, output="sos")
        else:
            sos = signal.butter(2, [lo, hi], "bp", fs=SR, output="sos")
        ir += signal.sosfilt(sos, noise, axis=0) * np.exp(-6.9078 * t / (t60 * mult))[:, None]
    ir *= (1 - np.exp(-t / 0.012))[:, None]  # soft onset (no hard first-sample click)
    ir = np.concatenate([np.zeros((int(predelay * SR), 2)), ir])
    ir /= np.sqrt((ir ** 2).sum(axis=0, keepdims=True))
    return ir.astype(np.float32)


def _reverb(x, ir):
    """Convolution reverb: x (N,2) -> wet (N,2) (tail truncated to N)."""
    return np.stack([signal.oaconvolve(x[:, c], ir[:, c])[:len(x)] for c in range(2)], axis=1).astype(np.float32)


# ------------------------------------------------------------------------------------- music bed
_SCALES = {"minor": [0, 2, 3, 5, 7, 8, 10], "dorian": [0, 2, 3, 5, 7, 9, 10],
           "harmonic_minor": [0, 2, 3, 5, 7, 8, 11], "phrygian": [0, 1, 3, 5, 7, 8, 10]}
_PCS = {"C": 0, "C#": 1, "DB": 1, "D": 2, "D#": 3, "EB": 3, "E": 4, "F": 5, "F#": 6, "GB": 6, "G": 7,
        "G#": 8, "AB": 8, "A": 9, "A#": 10, "BB": 10, "B": 11}
# minor progressions as scale degrees (0 = tonic); one chord per bar, loops every 4 bars
_PROGS = [[0, 5, 2, 6], [0, 3, 5, 6], [0, 5, 3, 6], [0, 2, 6, 3], [0, 6, 5, 6]]
# 8th-note arp motifs: index into chord tones [r, 3, 5, r+8ve, 3+8ve, 5+8ve]; -1 = rest
_MOTIFS = [[0, 2, 3, 2, 1, 2, 3, 5], [0, -1, 2, 3, 2, -1, 1, 2], [0, 1, 2, 3, 4, 3, 2, 1],
           [0, 2, 4, 2, 0, 2, 5, 2], [0, -1, 3, -1, 2, 3, -1, 4]]
_VEL = [1.0, 0.55, 0.75, 0.6, 0.9, 0.55, 0.75, 0.6]


def music_params(cfg, seed):
    """Resolve channel style.music ranges (bpm [lo,hi], keys [...], scale) deterministically from seed."""
    m = (cfg.get("style") or {}).get("music") or {}
    r = _rng(seed, 77)
    bpm = m.get("bpm", [84, 100])
    bpm = float(r.uniform(bpm[0], bpm[1])) if isinstance(bpm, (list, tuple)) else float(bpm)
    keys = m.get("keys", ["D"])
    key = keys[int(r.integers(len(keys)))] if isinstance(keys, (list, tuple)) else keys
    return {"mood": m.get("mood", "cinematic_mystery"), "bpm": round(bpm, 2), "key": key,
            "scale": m.get("scale", "minor")}


def _smoothstep(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def music_bed(duration, seed=0, mood="cinematic_mystery", bpm=92, key="D", scale="minor",
              hook_end=None, cuts=None):
    """Original procedural cinematic underscore -> (N,2) float32 @ 48 kHz, peak ~ -1 dBFS.

    Layers: detuned PolyBLEP supersaw pad (moving resonant low-pass), sub-bass pulse, additive pluck arp with
    ping-pong delay, soft kick, hats/shaker/clap, taiko boom at hook_end, convolution reverb, saturation and
    glue compression.  Full energy from sample 0; energy lifts at hook_end; the last bar resolves to the
    opening chord with a <=120 ms tail fade (loop friendly).  `mood` is accepted for forward compatibility
    (single palette today); `cuts` are reserved (kept out of the underscore so SFX whooshes stay clean).
    Tempo is nudged (<= 7 %) so the piece is a whole number of bars (the loop point lands on a downbeat).
    """
    n = int(round(duration * SR))
    rng = _rng(seed, 1)
    if isinstance(bpm, (list, tuple)):
        bpm = float(rng.uniform(bpm[0], bpm[1]))
    # --- tempo: whole number of bars
    bar0 = 240.0 / bpm
    nb = max(1, int(round(duration / bar0)))
    if abs(240.0 * nb / duration / bpm - 1) <= 0.07:
        bpm = 240.0 * nb / duration
    beat = 60.0 / bpm
    bar = 4 * beat
    step = beat / 2
    nbars = int(math.ceil(duration / bar))
    hook_end = float(hook_end) if hook_end else None

    pc = _PCS[str(key).upper().replace("♯", "#").replace("♭", "B")]
    sc = _SCALES.get(scale, _SCALES["minor"])

    def deg_note(d, base):
        return base + sc[d % 7] + 12 * (d // 7)

    pad_base = 48 + pc if pc <= 6 else 36 + pc
    sub_base = 24 + pc
    sub_base += 12 if sub_base < 33 else 0
    sub_base -= 12 if sub_base > 44 else 0

    prog = _PROGS[int(rng.integers(len(_PROGS)))]
    chords = [prog[b % len(prog)] for b in range(nbars)]
    chords[-1] = 0  # resolve to the opening chord
    if nbars >= 2 and chords[-2] == 0:
        chords[-2] = prog[-1]
    motif = list(_MOTIFS[int(rng.integers(len(_MOTIFS)))])
    ndelay_pan = 1 if rng.random() < 0.5 else -1

    # --- energy lift
    t_all = np.arange(n) / SR
    lift = _smoothstep((t_all - hook_end) / 0.25) if hook_end else np.full(n, 0.35)
    def lifted(t):
        return t >= hook_end if hook_end else t >= 4 * bar * 0 + 2 * bar

    pad = np.zeros((n, 2), np.float32)
    arp = np.zeros((n, 2), np.float32)
    drums = np.zeros((n, 2), np.float32)
    bass = np.zeros((n, 2), np.float32)
    kicks = []

    # --- pad: cached chord renders (supersaw), enveloped per bar, overlapping releases
    chord_cache = {}
    rel = 0.9
    clen = int((bar + rel + 0.05) * SR)

    def chord_wave(d):
        if d in chord_cache:
            return chord_cache[d]
        r = _rng(seed, 2, d)
        notes = [deg_note(d, pad_base), deg_note(d + 2, pad_base), deg_note(d + 4, pad_base),
                 deg_note(d + 7, pad_base)]
        w = np.zeros((clen, 2), np.float32)
        offs = np.array([-15, -8, -3, 3, 8, 15]) / 100.0  # semitone detunes
        for ni, m in enumerate(notes):
            pans = r.permutation(np.linspace(-0.85, 0.85, len(offs)))
            for o, p in zip(offs, pans):
                s = _saw(_mtof(m + o), clen, r.random()).astype(np.float32)
                gl, gr = _pan_gains(p)
                w[:, 0] += s * gl * 0.16
                w[:, 1] += s * gr * 0.16
        low = deg_note(d, pad_base - 12)  # warm low root, 2 voices
        for o, p in ((-0.06, -0.3), (0.06, 0.3)):
            s = _saw(_mtof(low + o), clen, r.random()).astype(np.float32)
            gl, gr = _pan_gains(p)
            w[:, 0] += s * gl * 0.2
            w[:, 1] += s * gr * 0.2
        chord_cache[d] = w
        return w

    for b in range(nbars):
        w = chord_wave(chords[b])
        att = 0.012 if b == 0 else 0.3
        t = np.arange(clen) / SR
        env = np.minimum(1, t / att)
        env = 0.5 - 0.5 * np.cos(math.pi * env)
        env = env * np.where(t > bar, 0.5 + 0.5 * np.cos(math.pi * np.clip((t - bar) / rel, 0, 1)), 1.0)
        _add(pad, w * env[:, None].astype(np.float32), int(round(b * bar * SR)), 1.0)

    # filter movement: slow LFO + lift, resonant low-pass
    nblk = int(math.ceil(n / 128))
    tb = (np.arange(nblk) * 128 + 64) / SR
    cutoff = 1500 + 800 * np.sin(2 * math.pi * tb / (8 * bar) + rng.uniform(0, 6.28)) \
        + 2200 * _smoothstep((tb - (hook_end or 2 * bar)) / 0.4)
    pad = _sweep(pad, "lp", cutoff, q=1.9)
    pad = _filt(pad, "hp", 110, 0.7)

    # --- sub bass pulse (sine + soft harmonics) on every beat
    sub_cache = {}

    def sub_note(m, ln):
        k = (m, round(ln, 3))
        if k not in sub_cache:
            nn = int(ln * SR)
            t = np.arange(nn) / SR
            f = _mtof(m)
            s = np.sin(2 * math.pi * f * t) + 0.3 * np.sin(4 * math.pi * f * t)
            s = np.tanh(1.6 * s) * 0.7
            e = (1 - np.exp(-t / 0.006)) * np.exp(-t / (ln * 0.45))
            sub_cache[k] = (s * e * _fade(np.ones(nn), 0, 0.01)).astype(np.float32)
        return sub_cache[k]

    nbeats = int(math.ceil(duration / beat))
    for k in range(nbeats):
        d = chords[min(k // 4, nbars - 1)]
        m = deg_note(d, sub_base)
        m -= 12 if m > 46 else 0
        accent = 1.0 if k % 4 == 0 else 0.62
        _add(bass, sub_note(m, beat * (1.5 if k % 4 == 0 else 0.8)), int(round(k * beat * SR)), 0.38 * accent)

    # --- arp pluck (additive, cached per pitch), ping-pong delayed
    pluck_cache = {}

    def pluck(m):
        if m in pluck_cache:
            return pluck_cache[m]
        r = _rng(seed, 3, m)
        f0 = _mtof(m)
        nn = int(1.1 * SR)
        t = np.arange(nn) / SR
        out = []
        for det in (-0.04, 0.04):
            y = np.zeros(nn)
            h = 1
            while f0 * h < 9500 and h <= 28:
                tau = 0.42 / (1 + 0.55 * (h - 1))
                y += (1.0 / h ** 1.05) * np.sin(2 * math.pi * f0 * 2 ** (det / 12) * h * t + r.uniform(0, 6.28)) \
                    * np.exp(-t / tau)
                h += 1
            y *= (1 - np.exp(-t / 0.0025))
            out.append(y)
        w = np.stack(out, axis=1).astype(np.float32)
        w = _fade(w, 0, 0.05)
        pluck_cache[m] = w * 0.45
        return pluck_cache[m]

    nsteps = int(math.ceil(duration / step))
    for k in range(nsteps):
        bi = k // 8
        pos = k % 8
        mt = motif
        if bi % 4 == 3:  # turnaround variation: last steps climb
            mt = motif[:6] + [min(5, motif[6] + 1) if motif[6] >= 0 else 4, 5]
        idx = mt[pos]
        if idx < 0:
            continue
        d = chords[min(bi, nbars - 1)]
        tones = [deg_note(d, pad_base + 12), deg_note(d + 2, pad_base + 12), deg_note(d + 4, pad_base + 12)]
        tones += [t_ + 12 for t_ in tones]
        m = tones[idx]
        while m > 84:
            m -= 12
        r = _rng(seed, 4, k)
        t0 = k * step + r.uniform(-0.002, 0.002)
        start = int(round(max(0, t0) * SR))
        vel = _VEL[pos] * r.uniform(0.9, 1.0)
        pan = (0.35 * math.sin(k * 1.3))
        w = pluck(m)
        gl, gr = _pan_gains(pan)
        _add(arp, w * np.array([gl, gr], np.float32) * math.sqrt(2), start, 0.55 * vel)
        if hook_end and t0 >= hook_end:  # lifted: octave-up sparkle echo one 16th later
            w2 = pluck(min(m + 12, 96))
            _add(arp, w2, start + int(step / 2 * SR), 0.2 * vel)
    arp = _filt(arp, "hp", 180, 0.7)
    # ping-pong delay (dotted 8th)
    d = int(0.75 * beat * SR)
    wet = np.zeros_like(arp)
    for k in range(1, 5):
        if k % 2:
            src = arp[:, ::-1]  # odd repeats swap channels (ping-pong)
        else:
            src = arp
        if d * k < len(arp):
            wet[d * k:] += src[:len(arp) - d * k] * (0.42 ** k)
    arp_dry = arp
    arp_wet = _filt(wet, "lp", 5500, 0.7)

    # --- percussion
    def kick():
        t = np.arange(int(0.5 * SR)) / SR
        f = 44 + 95 * np.exp(-t / 0.028)
        ph = 2 * math.pi * np.cumsum(f) / SR
        y = np.sin(ph) * np.exp(-t / 0.14) * (1 - np.exp(-t / 0.0006))
        r = _rng(seed, 5)
        click = signal.lfilter(*_rbj("lp", 3500), r.standard_normal(len(t))) * np.exp(-t / 0.003) * 0.25
        return _fade((np.tanh(1.5 * y) * 0.9 + click).astype(np.float32), 0, 0.02)

    kw = kick()
    r = _rng(seed, 6)
    hat_c = []
    for v in range(3):
        nz = r.standard_normal(int(0.2 * SR))
        t = np.arange(len(nz)) / SR
        nz = signal.lfilter(*_rbj("hp", 7000, 0.8), signal.lfilter(*_rbj("lp", 14000, 0.7), nz))
        hat_c.append((nz * np.exp(-t / (0.028 + 0.012 * v)) * (1 - np.exp(-t / 0.001))).astype(np.float32))
    shaker = []
    for v in range(2):
        nz = r.standard_normal(int(0.12 * SR))
        t = np.arange(len(nz)) / SR
        nz = signal.lfilter(*_rbj("bp", 6500, 0.9), nz)
        shaker.append((nz * (1 - np.exp(-t / 0.006)) * np.exp(-t / 0.03)).astype(np.float32))
    tc = np.arange(int(0.3 * SR)) / SR
    clap = signal.lfilter(*_rbj("bp", 2000, 0.8), r.standard_normal(len(tc)))
    clap = (clap * (np.exp(-tc / 0.07) + 0.7 * np.exp(-np.clip(tc - 0.012, 0, None) / 0.05) * (tc > 0.012))
            * (1 - np.exp(-tc / 0.001))).astype(np.float32)
    clap = _fade(clap, 0, 0.05)

    for k in range(nbeats):
        t0 = k * beat
        lf = bool(hook_end) and t0 >= hook_end - 1e-6
        if k % 4 in (0, 2) or lf:
            _add(drums, kw, int(round(t0 * SR)), 0.5 if k % 4 == 0 else 0.4)
            kicks.append(t0)
        if lf and k % 4 in (1, 3):
            _add(drums, clap, int(round(t0 * SR)), 0.16)
    hat_pan = 0.3
    for k in range(nsteps):
        t0 = k * step
        rr = _rng(seed, 7, k)
        lf = bool(hook_end) and t0 >= hook_end - 1e-6
        v = (0.5 if k % 2 == 0 else 1.0) * (0.85 + 0.15 * rr.random())
        _add(drums, hat_c[int(rr.integers(3))], int(round(t0 * SR)), (0.16 + 0.05 * lf) * v)
        if lf:
            for sub in (0.5,):  # 16th shaker between the 8ths
                _add(drums, shaker[int(rr.integers(2))], int(round((t0 + sub * step) * SR)), 0.11 * (0.6 + 0.4 * rr.random()))
    drums = np.asarray(drums, np.float32)

    # taiko / boom at hook_end
    if hook_end and hook_end < duration:
        tb_ = np.arange(int(1.6 * SR)) / SR
        f = 36 + 50 * np.exp(-tb_ / 0.09)
        y = np.sin(2 * math.pi * np.cumsum(f) / SR) * np.exp(-tb_ / 0.5) * (1 - np.exp(-tb_ / 0.002))
        th = signal.lfilter(*_rbj("lp", 500, 0.8), r.standard_normal(len(tb_))) * np.exp(-tb_ / 0.05) * 0.35
        boom = _fade((np.tanh(1.3 * y) * 0.95 + th).astype(np.float32), 0, 0.3)
        _add(drums, boom, int(round(hook_end * SR)), 0.9)

    # --- sidechain-style pump on pad/arp from the kick
    pump = np.ones(n, np.float32)
    kt = np.arange(int(0.45 * SR)) / SR
    pk = 1 - 0.28 * np.exp(-kt / 0.11)
    for t0 in kicks:
        s0 = int(round(t0 * SR))
        seg = pump[s0:s0 + len(pk)]
        seg *= pk[:len(seg)]
    pad *= pump[:, None]
    arp_dry = arp_dry * pump[:, None]

    # --- reverb sends + sum
    ir = _make_ir(seed, t60=2.4)
    send = pad * 0.30 + arp_dry * 0.35 + arp_wet * 0.25 + drums * np.array([0.0, 0.0], np.float32) \
        + (_filt(drums, "hp", 300, 0.7)) * 0.22
    wetv = _reverb(send, ir)
    lf_gain = (1 + 0.45 * lift)[:, None].astype(np.float32)
    mixb = pad * 0.55 * lf_gain + bass * 1.0 + arp_dry * 0.75 + arp_wet * 0.75 + drums * 0.95 + wetv * 0.9
    # stereo widen the mids a touch (mid/side)
    mid, side = (mixb[:, 0] + mixb[:, 1]) / 2, (mixb[:, 0] - mixb[:, 1]) / 2
    side = _filt(side, "hp", 250, 0.7) * 1.15 + (mid - mid) * 0
    mixb = np.stack([mid + side, mid - side], axis=1)
    # saturation + glue compression + band limit
    mixb = np.tanh(mixb * 1.5) / 1.5
    mixb = _compress(mixb, -18.0, 2.2, 0.012, 0.16)
    mixb = _filt(mixb, "hp", 28, 0.7)
    mixb = _filt(mixb, "lp", 16000, 0.7)
    mixb = mixb[:n] if len(mixb) >= n else np.pad(mixb, ((0, n - len(mixb)), (0, 0)))
    pkv = np.abs(mixb).max()
    mixb = mixb * (0.89 / max(pkv, 1e-9))
    return _fade(mixb.astype(np.float32), 0.0, min(0.12, duration / 4))


# --------------------------------------------------------------------------------------------- SFX
def _norm(x, peak=0.9):
    return (x * (peak / max(np.abs(x).max(), 1e-9))).astype(np.float32)


def whoosh(dur=0.35, seed=0, pan=None):
    """Filtered-noise sweep that peaks just before its end (put the end on the cut). (N,2)."""
    r = _rng(seed, 11)
    n = int(dur * SR)
    u = np.linspace(0, 1, n)
    nz = r.standard_normal((n, 2))
    nblk = int(math.ceil(n / 64))
    ub = (np.arange(nblk) * 64) / n
    f0, f1 = r.uniform(250, 450), r.uniform(4200, 6500)
    fc = f0 * (f1 / f0) ** (ub ** 0.8)
    y = _sweep(nz, "bp", fc, q=0.9, block=64)
    env = np.where(u < 0.82, np.sin(0.5 * math.pi * u / 0.82) ** 2, np.cos(0.5 * math.pi * (u - 0.82) / 0.18) ** 2)
    y = y * env[:, None]
    p0 = pan if pan is not None else (-0.6 if r.random() < 0.5 else 0.6)
    pp = np.linspace(p0, -p0, n)
    gl, gr = _pan_gains(pp)
    y = np.stack([y[:, 0] * gl, y[:, 1] * gr], axis=1) * math.sqrt(2)
    return _fade(_norm(y), 0.004, 0.003)


def pop(seed=0):
    """Short bright bubble/click for text appearing. (N,2)."""
    r = _rng(seed, 12)
    n = int(0.14 * SR)
    t = np.arange(n) / SR
    f = r.uniform(620, 820) * (1 + 1.9 * (1 - np.exp(-t / 0.018)))
    ph = 2 * math.pi * np.cumsum(f) / SR
    y = (np.sin(ph) + 0.25 * np.sin(2.76 * ph)) * np.exp(-t / 0.032) * (1 - np.exp(-t / 0.0008))
    cl = signal.lfilter(*_rbj("hp", 3000), r.standard_normal(n)) * np.exp(-t / 0.002) * 0.25
    y = _norm(y + cl)
    return _fade(np.stack([y, np.roll(y, int(0.0004 * SR))], axis=1), 0, 0.01)


def impact(seed=0, dur=1.8):
    """Low boom + noise transient (hook end). (N,2)."""
    r = _rng(seed, 13)
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = 32 + r.uniform(36, 52) * np.exp(-t / 0.11)
    body = np.sin(2 * math.pi * np.cumsum(f) / SR) * np.exp(-t / 0.55) * (1 - np.exp(-t / 0.0015))
    body = np.tanh(1.6 * body)
    tr = signal.lfilter(*_rbj("lp", 2200, 0.8), r.standard_normal(n)) * np.exp(-t / 0.06)
    tr += 0.5 * signal.lfilter(*_rbj("hp", 4000), r.standard_normal(n)) * np.exp(-t / 0.02)
    dry = np.stack([body + 0.45 * tr, body + 0.45 * np.roll(tr, 7)], axis=1).astype(np.float32)
    wet = _reverb(dry, _make_ir(seed, t60=1.1, length=1.3)) * 0.5
    y = dry + wet
    return _fade(_norm(y), 0, 0.25)


def riser(dur=1.0, seed=0):
    """Rising noise + tone swell that ends abruptly (lead into an impact). (N,2)."""
    r = _rng(seed, 14)
    n = int(dur * SR)
    u = np.linspace(0, 1, n)
    nblk = int(math.ceil(n / 64))
    ub = (np.arange(nblk) * 64) / n
    fc = 250 * (9000 / 250) ** (ub ** 1.3)
    nz = _sweep(r.standard_normal((n, 2)), "bp", fc, q=1.8, block=64)
    f = 110 * 4 ** (u ** 1.5)
    ph = 2 * math.pi * np.cumsum(f) / SR
    tone = (np.sin(ph) + 0.5 * np.sin(2.005 * ph)) * 0.35
    y = (nz * 1.2 + tone[:, None]) * (u ** 2.4)[:, None]
    return _fade(_norm(y), 0.01, 0.004)


# --------------------------------------------------------------------------------------- voice chain
def _voice_track(tl, n):
    v = np.zeros(n, np.float32)
    for ln in tl.get("lines", []):
        if not ln.get("wav") or not os.path.exists(ln["wav"]):
            continue
        y, sr = sf.read(ln["wav"], dtype="float32")
        if y.ndim > 1:
            y = y.mean(axis=1)
        if sr != SR:
            g = math.gcd(sr, SR)
            y = signal.resample_poly(y, SR // g, sr // g).astype(np.float32)
        y = _fade(y, 0.003, 0.003)  # de-click
        s = int(round(ln["voice_start"] * SR))
        e = min(n, s + len(y))
        if e > max(s, 0):
            v[max(s, 0):e] += y[max(0, -s):e - s]
    return v


def _voice_chain(v):
    sos = signal.butter(2, 80, "hp", fs=SR, output="sos")
    y = signal.sosfilt(sos, v).astype(np.float32)
    y = _compress(y, -22.0, 2.6, 0.005, 0.09)
    y = _filt(y, "peak", 3000, 0.8, 2.5)  # presence lift
    return y


# -------------------------------------------------------------------------------------------- master
def _lufs(x):
    import pyloudnorm as pyln
    try:
        return float(pyln.Meter(SR).integrated_loudness(x.astype(np.float64)))
    except Exception:
        return -70.0


def _tp_env(x):
    """Per-sample true-peak magnitude (max over channels, 4x oversampled)."""
    up = signal.resample_poly(x.astype(np.float32), 4, 1, axis=0)
    a = np.abs(up).max(axis=1)
    return a.reshape(-1, 4).max(axis=1)[:len(x)]


def _true_peak_db(x):
    return float(_db(_tp_env(x).max()))


def _limit(x, ceil_db, look_ms=5.0, rel_ms=90.0, hop=16):
    """Lookahead true-peak limiter (4x oversampled detection, min-filter + smoothing + release)."""
    ceil = _lin(ceil_db - 0.03)
    y = x.astype(np.float32)
    n = len(y)
    for _ in range(4):
        pk = _tp_env(y)
        g = np.minimum(1.0, ceil / np.maximum(pk, 1e-9))
        if g.min() >= 1 - 1e-7:
            break
        nb = int(math.ceil(n / hop))
        gb = np.pad(g, (0, nb * hop - n), constant_values=1.0).reshape(nb, hop).min(axis=1)
        L = max(1, int(look_ms * 1e-3 * SR / hop))
        gm = minimum_filter1d(gb, 2 * L + 1, mode="nearest")
        ga = uniform_filter1d(gm, L + 1, mode="nearest")
        cr = math.exp(-1.0 / (rel_ms * 1e-3 * SR / hop))
        s = np.empty(nb)
        cur = 1.0
        for i in range(nb):
            cur = min(ga[i], 1 - (1 - cur) * cr)
            s[i] = cur
        gu = np.interp(np.arange(n), (np.arange(nb) + 0.5) * hop, s).astype(np.float32)
        y = y * gu[:, None]
    return y


def _aac_roundtrip(y):
    """Encode to AAC 320k (as compose does) and decode again; returns decoded (N,2) float32 or None."""
    try:
        with tempfile.TemporaryDirectory() as d:
            sf.write(os.path.join(d, "a.wav"), y, SR, subtype="PCM_24")
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", os.path.join(d, "a.wav"), "-c:a", "aac",
                            "-b:a", "320k", "-ar", "48000", os.path.join(d, "b.m4a")], check=True)
            raw = subprocess.run(["ffmpeg", "-v", "error", "-i", os.path.join(d, "b.m4a"), "-f", "f32le",
                                  "-ac", "2", "-ar", "48000", "-"], check=True, capture_output=True).stdout
        return np.frombuffer(raw, np.float32).reshape(-1, 2)
    except Exception:
        return None


def mix(timeline, cfg, out_wav):
    """Voice + music + SFX -> mastered 48 kHz stereo PCM_24 wav of exactly frames/fps seconds."""
    a = cfg["audio"]
    n = int(round(timeline["frames"] / timeline["fps"] * SR))
    dur = n / SR
    seed = timeline.get("seed", 0)
    hook_end = timeline.get("hook_end")

    # voice
    voice = _voice_chain(_voice_track(timeline, n))
    vlufs = _lufs(voice) if np.abs(voice).max() > 1e-4 else -23.0
    vlufs = vlufs if vlufs > -60 else -23.0

    # music
    mp = music_params(cfg, seed)
    music = music_bed(dur, seed, mp["mood"], mp["bpm"], mp["key"], mp["scale"], hook_end, timeline.get("cuts"))
    music *= _lin(vlufs + a["music_db"] - _lufs(music))
    # sidechain ducking: speech activity -> 15 ms attack / 250 ms release
    act = (_db(_hop_max(voice)) > -42.0).astype(float)
    duck = _follow(act, 0.015, 0.25, SR / HOP)
    dg = _up(_lin(a["duck_db"] * duck), n)
    music *= dg[:, None]

    # sfx
    vref = float(np.percentile(np.abs(voice[np.abs(voice) > 1e-4]), 99)) if np.abs(voice).max() > 1e-4 else 0.5
    sfx_peak = vref * _lin(a["sfx_db"])
    sfx = np.zeros((n, 2), np.float32)
    r = _rng(seed, 21)
    for i, c in enumerate(timeline.get("cuts") or []):
        if c <= 0.08 or c >= dur - 0.02:
            continue
        d = float(r.uniform(0.3, 0.4))
        w = whoosh(d, seed + i)
        _add(sfx, w, int(round((c - d) * SR)), sfx_peak * _lin(float(r.uniform(-2, 1))))
    for i, t in enumerate(timeline.get("label_times") or []):
        if 0 <= t < dur:
            gl, gr = _pan_gains(float(r.uniform(-0.3, 0.3)))
            _add(sfx, pop(seed + i) * np.array([gl, gr], np.float32) * math.sqrt(2), int(round(t * SR)),
                 sfx_peak * 0.8)
    if hook_end and 0 < hook_end < dur:
        _add(sfx, impact(seed), int(round(hook_end * SR)), sfx_peak * _lin(-1.5))
        rd = min(1.0, hook_end - 0.2)
        if rd > 0.4:
            _add(sfx, riser(rd, seed), int(round((hook_end - rd) * SR)), sfx_peak * 0.35)

    x = voice[:, None].repeat(2, axis=1) + music + sfx
    x = x.astype(np.float32)

    # master: loudness then true-peak limit (verified through an AAC round trip, tightening if needed)
    tgt, tp_lim = float(a["lufs"]), float(a["true_peak_db"])
    ceil = tp_lim - 0.5
    gain = tgt - _lufs(x)
    y = x
    for attempt in range(4):
        for _ in range(5):
            y = _limit(x * _lin(gain), ceil)
            L = _lufs(y)
            if abs(L - tgt) < 0.05:
                break
            gain += tgt - L
        dec = _aac_roundtrip(y)
        if dec is None:
            break
        over = _true_peak_db(dec) - (tp_lim - 0.1)
        if over <= 0:
            break
        ceil -= over + 0.05
    os.makedirs(os.path.dirname(os.path.abspath(out_wav)), exist_ok=True)
    sf.write(out_wav, np.clip(y, -1, 1), SR, subtype="PCM_24")
    return {"lufs": round(_lufs(y), 2), "true_peak_db": round(_true_peak_db(y), 2), "duration": n / SR}


# ---------------------------------------------------------------------------------------------- CLI
def _measure_aac(path):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-af", "ebur128=peak=true", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    summ = r[r.rindex("Summary"):]
    i = float(re.search(r"I:\s+(-?[\d.]+) LUFS", summ).group(1))
    p = float(re.search(r"Peak:\s+(-?[\d.]+) dBFS", summ).group(1))
    return i, p


DEMO_LINES = [
    "You fall into a black hole feet first.",
    "Nothing happens at first. Not a thing.",
    "Then gravity starts pulling your feet harder than your head.",
    "By the time you notice, it is already too late.",
    "Your body stretches to three point eight times its length.",
    "Seventy two hours of this, and you would be a thin line of atoms.",
    "Time slows down for everyone watching you fall.",
    "And you never actually reach the bottom.",
]


def demo(out_dir):
    from factory import config, tts
    os.makedirs(out_dir, exist_ok=True)
    cfg = config.load("what-if-lab")
    v = cfg["voice"]
    lines = tts.synth_lines(DEMO_LINES, v["voice"], v["speed"])
    t = 0.0
    tl_lines = []
    for i, ln in enumerate(lines):
        tl_lines.append({"i": i, "text": ln["text"], "start": t, "end": t + ln["dur"] + 0.12,
                         "voice_start": t, "voice_end": t + ln["dur"], "wav": ln["wav"]})
        t += ln["dur"] + 0.12
    total = t + 0.4
    fps = 60
    tl = {"fps": fps, "frames": int(round(total * fps)), "lines": tl_lines, "seed": 424242,
          "cuts": [l["end"] for l in tl_lines[:-1]], "label_times": [tl_lines[2]["start"] + 0.2, tl_lines[5]["start"] + 0.2],
          "hook_end": tl_lines[1]["end"]}
    json.dump(tl, open(os.path.join(out_dir, "timeline.json"), "w"), indent=1)
    t0 = time.time()
    res = mix(tl, cfg, os.path.join(out_dir, "demo_mix.wav"))
    print("mix:", res, "in %.1fs" % (time.time() - t0))
    aac = os.path.join(out_dir, "demo_mix.m4a")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", os.path.join(out_dir, "demo_mix.wav"), "-c:a", "aac",
                    "-b:a", "320k", "-ar", "48000", aac], check=True)
    i, p = _measure_aac(aac)
    ok = abs(i + 14) <= 0.5 and p <= -1.0
    print("AAC: integrated %.2f LUFS, true peak %.2f dBTP -> %s" % (i, p, "PASS" if ok else "FAIL"))
    return 0 if ok else 1


def voices(out_dir):
    from factory import tts
    os.makedirs(out_dir, exist_ok=True)
    text = "Tonight, the Moon just vanishes. Nobody is ready for what happens next."
    for v in ("af_heart", "af_bella", "am_michael", "am_fenrir", "am_puck", "bm_george"):
        w = tts.synth_line(text, v, 1.05)
        y, _ = sf.read(w["wav"], dtype="float32")
        sf.write(os.path.join(out_dir, v + ".wav"), y * (0.25 / max(np.abs(y).max(), 1e-6)) * 3, SR, subtype="PCM_24")
        print(v, "%.2fs" % w["dur"])


def music_samples(out_dir):
    os.makedirs(out_dir, exist_ok=True)
    from factory import config
    cfg = config.load("what-if-lab")
    for seed in (101, 2024, 777777):
        mp = music_params(cfg, seed)
        t0 = time.time()
        m = music_bed(30.0, seed, mp["mood"], mp["bpm"], mp["key"], mp["scale"], 4.0, None)
        sf.write(os.path.join(out_dir, "music_seed%d.wav" % seed), m, SR, subtype="PCM_24")
        print(seed, mp, "%.1fs" % (time.time() - t0))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--demo")
    ap.add_argument("--voices")
    ap.add_argument("--music")
    a = ap.parse_args()
    rc = 0
    if a.voices:
        voices(a.voices)
    if a.music:
        music_samples(a.music)
    if a.demo:
        rc = demo(a.demo)
    sys.exit(rc)
