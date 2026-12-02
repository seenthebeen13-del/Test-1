"""Config loading (channels/_defaults.yaml deep-merged with channels/<name>/config.yaml), seeds and paths.

Everything that varies per channel lives in YAML; code reads it through load()."""
import colorsys, copy, hashlib, json, os, random
import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODELS = os.environ.get("FACTORY_MODELS", "/opt/models")
CACHE = os.environ.get("FACTORY_CACHE", os.path.join(ROOT, "cache"))


def deep_merge(a, b):
    out = copy.deepcopy(a)
    for k, v in (b or {}).items():
        out[k] = deep_merge(out[k], v) if isinstance(v, dict) and isinstance(out.get(k), dict) else copy.deepcopy(v)
    return out


def load(channel):
    base = yaml.safe_load(open(os.path.join(ROOT, "channels", "_defaults.yaml")))
    ch = yaml.safe_load(open(os.path.join(ROOT, "channels", channel, "config.yaml")))
    return deep_merge(base, ch)


def path(*p):
    """Repo-relative path -> absolute."""
    return os.path.join(ROOT, *p)


def model_path(name):
    """Model files live outside git (FACTORY_MODELS, default /opt/models)."""
    return os.path.join(MODELS, os.path.basename(name))


def h(*parts, n=16):
    """Stable content hash of JSON-able parts (cache keys, seeds)."""
    s = json.dumps(parts, sort_keys=True, default=str)
    return hashlib.sha1(s.encode()).hexdigest()[:n]


def seed_for(*parts):
    return int(h(*parts, n=12), 16)


def rng_for(*parts):
    return random.Random(seed_for(*parts))


def jitter_hex(hexstr, rng, hue_deg=8.0, sat=0.06, val=0.04):
    """Per-video palette jitter (originality): small hue/sat/value shifts."""
    hexstr = hexstr.lstrip('#')
    r, g, b = (int(hexstr[i:i + 2], 16) / 255 for i in (0, 2, 4))
    hh, ss, vv = colorsys.rgb_to_hsv(r, g, b)
    hh = (hh + rng.uniform(-hue_deg, hue_deg) / 360.0) % 1.0
    ss = min(1, max(0, ss + rng.uniform(-sat, sat)))
    vv = min(1, max(0, vv + rng.uniform(-val, val)))
    r, g, b = colorsys.hsv_to_rgb(hh, ss, vv)
    return "#%02X%02X%02X" % (round(r * 255), round(g * 255), round(b * 255))


def video_style(cfg, video_id):
    """Channel style + per-video seeded jitter. Same (channel seed, video id) -> same look, always."""
    st = copy.deepcopy(cfg["style"])
    rng = rng_for(st["seed"], video_id, "palette")
    st["palette"] = {k: jitter_hex(v, rng, st.get("hue_jitter_deg", 8)) for k, v in st["palette"].items()}
    lt = st.get("lighting", {})
    for k in ("key", "rim", "fill"):
        if k in lt:
            lt[k] = jitter_hex(lt[k], rng, 5)
    st["video_seed"] = seed_for(st["seed"], video_id)
    return st
