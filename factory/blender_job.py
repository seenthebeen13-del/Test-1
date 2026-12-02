"""Render ONE shot with Blender Cycles (bpy module). Every 3D frame in the factory comes from here.

    /opt/sv/bin/python -m factory.blender_job job.json

job.json (see factory/CONTRACTS.md):
  scene     "module.function" in factory/scenes (e.g. "space.black_hole")
  params    kwargs for the scene function
  style     per-video style (palette, lighting, camera prefs) from factory.config.video_style
  seed      per-shot seed (jitter, scene randomness)
  profile   render profile dict (channels/_defaults.yaml render.profiles.<name>)
  width/height/fps/frames, move {type, amount}, out, threads

Writes out/still.png (frames == 1) or out/frames/0001.png..., and out/render.json.
"""
import importlib, json, math, os, random, sys, time

import bpy
from mathutils import Vector, Matrix

from factory.scenes import base as B


class Ctx:
    def __init__(self, job):
        self.style = job.get("style", {})
        self.palette = self.style.get("palette", {})
        self.lighting = self.style.get("lighting", {})
        self.seed = int(job.get("seed", 0))
        self.rng = random.Random(self.seed)
        self.frames = int(job.get("frames", 1))
        self.fps = int(job.get("fps", 60))
        self.native = self.frames > 1
        self.quality = job.get("quality", "draft")
        self.profile = job.get("profile", {})
        j = self.style.get("camera", {}).get("angle_jitter_deg", 10)
        lj = self.lighting.get("light_angle_jitter_deg", 20)
        jr = random.Random(self.seed * 7 + 3)
        self.jitter = {"cam_az_deg": jr.uniform(-j, j), "light_az_deg": jr.uniform(-lj, lj)}

    def col(self, key, default="#FFFFFF"):
        return self.palette.get(key) or self.lighting.get(key) or default


# ------------------------------------------------------------------ render setup
def enable_gpu(prefer="OPTIX"):
    """Enable every GPU of the best available backend. Returns (backend, [device names]) or (None, [])."""
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
    except KeyError:
        return None, []
    for backend in ([prefer] if prefer else []) + ["OPTIX", "CUDA", "HIP", "ONEAPI", "METAL"]:
        try:
            prefs.compute_device_type = backend
        except TypeError:
            continue
        try:
            prefs.refresh_devices()
        except Exception:
            prefs.get_devices()
        devs = [d for d in prefs.devices if d.type == backend]
        if devs:
            for d in prefs.devices:
                d.use = d.type == backend
            return backend, [d.name for d in devs]
    return None, []


def setup_render(job, ctx):
    sc = bpy.context.scene
    prof = job["profile"]
    sc.render.engine = 'CYCLES'
    cy = sc.cycles
    info = {"device": "CPU", "backend": None, "gpus": []}
    if prof.get("device") == "GPU":
        backend, gpus = enable_gpu(prof.get("gpu_backend", "OPTIX"))
        if backend:
            cy.device = 'GPU'
            info.update(device="GPU", backend=backend, gpus=gpus)
        else:
            cy.device = 'CPU'
            print("WARNING: no GPU found, rendering on CPU", flush=True)
    else:
        cy.device = 'CPU'
    cy.samples = int(prof.get("samples", 64))
    cy.use_adaptive_sampling = True
    cy.adaptive_threshold = float(prof.get("adaptive_threshold", 0.01))
    cy.adaptive_min_samples = 0
    cy.use_denoising = True
    den = prof.get("denoiser", "OPENIMAGEDENOISE")
    if den == "OPTIX" and info["backend"] != "OPTIX":
        den = "OPENIMAGEDENOISE"
    try:
        cy.denoiser = den
    except TypeError:
        cy.denoiser = "OPENIMAGEDENOISE"
    try:
        cy.denoising_input_passes = 'RGB_ALBEDO_NORMAL'
        cy.denoising_prefilter = 'ACCURATE'
        cy.denoising_quality = 'HIGH'
    except (AttributeError, TypeError):
        pass
    if info["device"] == "GPU":
        try:
            cy.denoising_use_gpu = True
        except AttributeError:
            pass
    mb = int(prof.get("max_bounces", 12))
    cy.max_bounces = mb
    cy.diffuse_bounces = min(mb, 6)
    cy.glossy_bounces = min(mb, 8)
    cy.transmission_bounces = mb
    cy.volume_bounces = 2 if prof.get("volumetrics", True) else 0
    cy.transparent_max_bounces = 32
    cy.use_light_tree = bool(prof.get("light_tree", True))
    cy.caustics_reflective = False
    cy.caustics_refractive = False
    cy.blur_glossy = 0.5
    cy.sample_clamp_indirect = 12.0
    cy.use_animated_seed = True
    cy.seed = ctx.seed % 100000
    over = float(prof.get("oversize", 1.0))
    sc.render.resolution_x = int(round(job["width"] * over / 2) * 2)
    sc.render.resolution_y = int(round(job["height"] * over / 2) * 2)
    sc.render.resolution_percentage = 100
    sc.render.pixel_aspect_x = sc.render.pixel_aspect_y = 1
    sc.render.fps = int(job.get("fps", 60))
    sc.render.fps_base = 1.0
    sc.frame_start = 1
    sc.frame_end = max(1, int(job.get("frames", 1)))
    sc.render.use_motion_blur = bool(prof.get("motion_blur", False)) and ctx.native
    sc.render.motion_blur_shutter = float(prof.get("shutter", 0.5))
    sc.render.use_persistent_data = True
    if hasattr(sc.render, "compositor_device"):
        sc.render.compositor_device = 'CPU'     # GPU compositing needs an EGL/Vulkan context (aborts headless)
    sc.render.film_transparent = False
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_mode = 'RGB'
    sc.render.image_settings.color_depth = '8'
    sc.render.image_settings.compression = 15
    sc.render.dither_intensity = 1.0
    if job.get("threads"):
        sc.render.threads_mode = 'FIXED'
        sc.render.threads = int(job["threads"])
    vs = sc.view_settings
    try:
        vs.view_transform = prof.get("view_transform", "AgX")
    except TypeError:
        vs.view_transform = "Standard"
    look = prof.get("look")
    if look:
        for cand in (look, look.replace("AgX - ", ""), "None"):
            try:
                vs.look = cand
                break
            except TypeError:
                continue
    vs.exposure = float(job.get("exposure", 0.0))
    vs.gamma = 1.0
    info.update(samples=cy.samples, threshold=cy.adaptive_threshold, res=[sc.render.resolution_x, sc.render.resolution_y],
                denoiser=cy.denoiser, look=vs.look, view=vs.view_transform)
    return info


# ------------------------------------------------------------------ jitter + camera moves
def _rot_z_about(p, c, deg):
    a = math.radians(deg)
    v = Vector(p) - Vector(c)
    m = Matrix.Rotation(a, 3, 'Z')
    return Vector(c) + m @ v


def apply_jitter(res, ctx):
    js = float(res.get("jitter_scale", 1.0))
    cam, tgt = res["camera"], res["target"]
    subj = Vector(res.get("subject", tuple(tgt.location)))
    if js > 0:
        cam.location = _rot_z_about(cam.location, subj, ctx.jitter["cam_az_deg"] * js)
        la = ctx.jitter["light_az_deg"] * res.get("light_jitter_scale", 1.0)
        for o in bpy.data.objects:
            if o.type == 'LIGHT' and o.data.type != 'SUN' and not o.get("no_jitter"):
                o.location = _rot_z_about(o.location, subj, la)
                d = subj - o.location
                o.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()


def camera_move(res, move, frames):
    """Keyframe a real camera move over frames 1..N (native 60 fps). Eased by Bezier auto handles."""
    if not move or frames <= 1 or res.get("camera_animated"):
        return
    cam, tgt = res["camera"], res["target"]
    subj = Vector(res.get("subject", tuple(tgt.location)))
    m = float(res.get("move_scale", 1.0)) * float(move.get("amount", 1.0))
    p0, t0 = cam.location.copy(), tgt.location.copy()
    fwd = (t0 - p0).normalized()
    right = fwd.cross(Vector((0, 0, 1))).normalized()
    up = right.cross(fwd).normalized()
    kind = move.get("type", "push_in")
    dist = (subj - p0).length
    if kind == "push_in":
        a, b = (p0, t0), (p0 + fwd * min(0.22 * dist, 0.35 * m), t0)
    elif kind == "pull_out":
        a, b = (p0 + fwd * min(0.22 * dist, 0.35 * m), t0), (p0, t0)
    elif kind in ("orbit_left", "orbit_right"):
        s = 1 if kind == "orbit_left" else -1
        deg = 14.0 * float(move.get("amount", 1.0))
        a = (_rot_z_about(p0, subj, -s * deg / 2), t0)
        b = (_rot_z_about(p0, subj, s * deg / 2), t0)
    elif kind in ("drift_up", "crane_down"):
        s = 1 if kind == "drift_up" else -1
        d = 0.18 * m
        a = (p0 - up * d * s, t0 - up * d * 0.4 * s)
        b = (p0 + up * d * s, t0 + up * d * 0.4 * s)
    elif kind in ("slide_left", "slide_right"):
        s = -1 if kind == "slide_left" else 1
        d = 0.22 * m
        a = (p0 - right * d * s, t0 - right * d * 0.25 * s)
        b = (p0 + right * d * s, t0 + right * d * 0.25 * s)
    else:
        return
    for obj, (va, vb) in ((cam, (a[0], b[0])), (tgt, (a[1], b[1]))):
        obj.location = va
        obj.keyframe_insert("location", frame=1)
        obj.location = vb
        obj.keyframe_insert("location", frame=frames)
    # gentle ease: Bezier with auto-clamped handles (default) eases in/out


# ------------------------------------------------------------------ run
def build_scene(job, ctx):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    mod_name, fn_name = job["scene"].rsplit(".", 1)
    mod = importlib.import_module(f"factory.scenes.{mod_name}")
    fn = getattr(mod, fn_name)
    res = fn(ctx, **job.get("params", {}))
    if not isinstance(res, dict) or "camera" not in res:
        raise RuntimeError(f"scene {job['scene']} must return a dict with 'camera' and 'target'")
    return res


def run(job):
    t_start = time.time()
    ctx = Ctx(job)
    res = build_scene(job, ctx)
    t_build = time.time() - t_start
    apply_jitter(res, ctx)
    frames = int(job.get("frames", 1))
    camera_move(res, job.get("move"), frames)
    info = setup_render(job, ctx)
    if res.get("glare"):
        B.glare(**res["glare"])
    if res.get("exposure") is not None:
        bpy.context.scene.view_settings.exposure = float(res["exposure"])
    out = job["out"]
    os.makedirs(out, exist_ok=True)
    sc = bpy.context.scene
    frame_times = []
    state = {"t": None}

    def pre(_s, *_a):
        state["t"] = time.time()

    def post(_s, *_a):
        if state["t"]:
            frame_times.append(time.time() - state["t"])

    bpy.app.handlers.render_pre.append(pre)
    bpy.app.handlers.render_post.append(post)
    t0 = time.time()
    if frames <= 1:
        sc.frame_set(1)
        sc.render.filepath = os.path.join(out, "still.png")
        bpy.ops.render.render(write_still=True)
    else:
        os.makedirs(os.path.join(out, "frames"), exist_ok=True)
        sc.render.filepath = os.path.join(out, "frames", "")
        sc.render.use_file_extension = True
        bpy.ops.render.render(animation=True)
    total = time.time() - t0
    rep = {"scene": job["scene"], "frames": frames, "seconds_total": round(total, 2),
           "seconds_build": round(t_build, 2),
           "seconds_per_frame": round(total / max(1, frames), 3),
           "frame_times": [round(x, 3) for x in frame_times[:5]], **info,
           "blender": bpy.app.version_string}
    json.dump(rep, open(os.path.join(out, "render.json"), "w"), indent=1)
    if job.get("save_blend"):
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out, "scene.blend"))
    return rep


def main():
    job = json.load(open(sys.argv[1]))
    rep = run(job)
    print("RENDER_OK", json.dumps({k: rep[k] for k in ("seconds_total", "seconds_per_frame", "device", "res")}), flush=True)


if __name__ == "__main__":
    main()
