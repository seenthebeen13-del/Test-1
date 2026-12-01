"""GPU quality + speed test for Every Level Stories renders.

Renders the same Every Level scene (Denise close-up in the dawn kitchen) at several
quality levels, times each one, and writes a side-by-side comparison so you can see
what your GPU can do.

Run on your PC (from the repo folder), with Blender 4.x or 5.x installed:

  Windows:  "C:\\Program Files\\Blender Foundation\\Blender 4.2\\blender.exe" -b --factory-startup -P pipeline\\gpu_test\\gpu_quality_test.py
  Mac/Linux: blender -b --factory-startup -P pipeline/gpu_test/gpu_quality_test.py

Results land in pipeline/gpu_test/results/: one PNG per level + results.txt with timings.
"""
import bpy, sys, os, time, json, platform
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(REPO, "pipeline", "blender"))
OUT = os.path.join(HERE, "results"); os.makedirs(OUT, exist_ok=True)

SHOT = {"set": "kitchen_dawn", "cast": [{"name": "Denise", "pos": [0, 0.9, 0], "look": {"shirt": "#3F8F8A"}, "expr": "tear"}],
        "camera": {"pos": [0.05, -1.2, 1.86], "target": [0, 0.9, 1.78], "lens": 55, "fstop": 1.8}}

LEVELS = [  # name, engine, samples, resolution scale (1 = 1080x1920)
    ("1_fast_eevee",      "BLENDER_EEVEE", 16,  1),
    ("2_current_eevee",   "BLENDER_EEVEE", 24,  2),   # what the cloud pipeline uses now
    ("3_high_eevee",      "BLENDER_EEVEE", 64,  2),
    ("4_cycles_preview",  "CYCLES",        64,  1),
    ("5_cycles_quality",  "CYCLES",        256, 1),
]

def enable_gpu():
    """Turn on CUDA/OptiX/HIP/Metal for Cycles if available; returns the device type used."""
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        for kind in ("OPTIX", "CUDA", "HIP", "METAL", "ONEAPI"):
            try:
                prefs.compute_device_type = kind
                prefs.get_devices()
                devs = [d for d in prefs.devices if d.type == kind]
                if devs:
                    for d in prefs.devices: d.use = d.type == kind
                    return kind + ": " + ", ".join(d.name for d in devs)
            except TypeError:
                continue
    except Exception as e:
        return f"none ({e})"
    return "none (CPU only)"

def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    import importlib, scenes_lib, cinematic
    importlib.reload(scenes_lib)
    sc = bpy.context.scene
    sc.world = bpy.data.worlds.new("w")
    scenes_lib.build_shot(SHOT)
    cinematic.look(sc)
    cinematic._try(sc.eevee, "use_motion_blur", False); cinematic._try(sc.render, "use_motion_blur", False)
    return sc

# Reference (cloud CPU, 4 cores, no GPU): 1_fast 22.9 s, 2_current 116.9 s, 3_high 302.6 s per still
lines = [f"Machine: {platform.node()} | {platform.system()} {platform.release()} | Blender {bpy.app.version_string}"]
gpu = None
for name, engine, samples, k in LEVELS:
    sc = build()
    if gpu is None: gpu = enable_gpu(); lines.append(f"GPU for Cycles: {gpu}")
    import cinematic
    if engine == "CYCLES":
        sc.render.engine = "CYCLES"
    else:
        engine = cinematic.set_eevee(sc)
    sc.render.resolution_x, sc.render.resolution_y = 1080 * k, 1920 * k
    if engine == "CYCLES":
        sc.cycles.device = "GPU" if not gpu.startswith("none") else "CPU"
        sc.cycles.samples = samples; sc.cycles.use_denoising = True
    else:
        sc.eevee.taa_render_samples = samples
    sc.render.filepath = os.path.join(OUT, name + ".png")
    t = time.time()
    try:
        bpy.ops.render.render(write_still=True)
    except RuntimeError as e:                  # e.g. a Blender build without the denoiser: retry without it
        if engine == "CYCLES" and "Denoiser" in str(e):
            sc.cycles.use_denoising = False; t = time.time(); bpy.ops.render.render(write_still=True)
        else:
            lines.append(f"{name:18s} FAILED: {e}"); print(lines[-1], flush=True); continue
    dt = time.time() - t
    per_short = dt * 14 / 60
    lines.append(f"{name:18s} {engine:14s} samples={samples:<4d} {1080*k}x{1920*k}  {dt:7.1f} s/still  (~{per_short:.0f} min per 14-shot Short)")
    print(lines[-1], flush=True)

open(os.path.join(OUT, "results.txt"), "w").write("\n".join(lines) + "\n")
print("\n".join(lines))
print("GPU_TEST_DONE ->", OUT)
