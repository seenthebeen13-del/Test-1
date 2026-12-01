"""Render one shot of a Short spec to PNG.

  xvfb-run -a -s "-screen 0 1920x1080x24" blender -b --factory-startup -P render_still.py -- <spec.json> <shot_index> <out.png>
"""
import bpy, sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
bpy.ops.wm.read_factory_settings(use_empty=True)
import scenes_lib, cinematic  # noqa: E402

spec_path, idx, out = sys.argv[sys.argv.index("--")+1:][:3]
spec = json.load(open(spec_path))
shot = spec["shots"][int(idx) - 1]
sc = bpy.context.scene
w = bpy.data.worlds.new("w"); sc.world = w
k = spec.get("scale", 2)                      # 2 = render at 2160x3840 for crisp, jitter-free camera moves
sc.render.resolution_x, sc.render.resolution_y = shot.get("resolution", spec.get("resolution", [1080 * k, 1920 * k]))
scenes_lib.build_shot(shot["scene"])
cinematic.look(sc)

# ---- engine: EEVEE (default) or Cycles path tracing (ENGINE=cycles or "engine": "cycles" in the spec)
ENGINE = os.environ.get("ENGINE", spec.get("engine", "eevee")).lower()
if ENGINE == "cycles":
    sc.render.engine = "CYCLES"
    device = "CPU"
    try:                                   # GPU: OptiX (RTX) -> CUDA (GTX 970) -> HIP / Metal / oneAPI
        prefs = bpy.context.preferences.addons["cycles"].preferences
        for kind in ("OPTIX", "CUDA", "HIP", "METAL", "ONEAPI"):
            try:
                prefs.compute_device_type = kind; prefs.get_devices()
                devs = [d for d in prefs.devices if d.type == kind]
                if devs:
                    for d in prefs.devices: d.use = d.type == kind
                    device = "GPU"; print("CYCLES_DEVICE", kind, [d.name for d in devs]); break
            except TypeError:
                continue
    except Exception as e:
        print("CYCLES_DEVICE CPU (", e, ")")
    c = sc.cycles
    c.device = device
    c.samples = int(os.environ.get("CYCLES_SAMPLES", spec.get("cycles_samples", 256)))
    c.use_adaptive_sampling = True; c.adaptive_threshold = 0.01
    c.max_bounces = 8; c.diffuse_bounces = 4; c.glossy_bounces = 4; c.transmission_bounces = 8
    c.volume_bounces = 1; c.volume_step_rate = 4.0          # underwater haze without huge render times
    c.use_denoising = True
    for k, v in (("denoiser", "OPENIMAGEDENOISE"), ("denoising_use_gpu", True)):
        try: setattr(c, k, v)
        except Exception: pass
    sc.render.film_transparent = False
cinematic._try(sc.eevee, "use_motion_blur", False); cinematic._try(sc.render, "use_motion_blur", False)
sc.eevee.taa_render_samples = spec.get("samples", 24)
sc.render.filepath = out
try:
    bpy.ops.render.render(write_still=True)
except RuntimeError as e:                 # Blender builds without the denoiser: render without it
    if ENGINE == "cycles" and "Denoiser" in str(e):
        sc.cycles.use_denoising = False; bpy.ops.render.render(write_still=True)
    else:
        raise
print("RENDER_OK", idx)
