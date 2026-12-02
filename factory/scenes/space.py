"""Space scenes for 'What If Lab' #001 (black hole). Runs inside bpy via factory.blender_job.

Scenes: black_hole, astronaut_fall, noodle_spiral, horizon_cross, ship_watch, two_holes.

Black hole look (all fake-lensed with emission geometry, no volumes):
  * shadow      = sphere with a zero-emission material (perfect black, occludes the stars)
  * disk        = flat annulus-shaped emissive plane, polar-coordinate streaks, Doppler beaming, temperature ramp
  * lens ring   = camera-facing plane (Track To camera) showing the far side of the disk lifted over / under the
                  shadow (thick on top, thin below) + razor thin photon ring on the shadow edge
  * glare       = compositor bloom
Local units: shadow radius = 1, everything scaled by S.
"""
import math

import bpy
from mathutils import Vector

from factory.scenes import base as B

R = math.radians


# ============================================================== node helpers
def _is_sock(v):
    return isinstance(v, bpy.types.NodeSocket)


def _put(sock, v):
    if v is None:
        return
    if _is_sock(v):
        sock.id_data.links.new(v, sock)
    else:
        sock.default_value = v


def _m(nt, op, a, b=None, c=None, clamp=False):
    n = nt.nodes.new("ShaderNodeMath")
    n.operation = op
    n.use_clamp = clamp
    for i, v in enumerate((a, b, c)):
        _put(n.inputs[i], v)
    return n.outputs[0]


def _ss(nt, x, lo, hi, to_lo=0.0, to_hi=1.0, smooth=True):
    n = nt.nodes.new("ShaderNodeMapRange")
    n.interpolation_type = 'SMOOTHSTEP' if smooth else 'LINEAR'
    n.clamp = True
    _put(n.inputs["Value"], x)
    _put(n.inputs["From Min"], lo)
    _put(n.inputs["From Max"], hi)
    _put(n.inputs["To Min"], to_lo)
    _put(n.inputs["To Max"], to_hi)
    return n.outputs[0]


def _comb(nt, x, y, z):
    n = nt.nodes.new("ShaderNodeCombineXYZ")
    _put(n.inputs[0], x); _put(n.inputs[1], y); _put(n.inputs[2], z)
    return n.outputs[0]


def _ramp(nt, fac, stops):
    n = nt.nodes.new("ShaderNodeValToRGB")
    els = n.color_ramp.elements
    els[0].position = stops[0][0]; els[0].color = (*B.hexc(stops[0][1]), 1)
    els[1].position = stops[-1][0]; els[1].color = (*B.hexc(stops[-1][1]), 1)
    for pos, col in stops[1:-1]:
        e = els.new(pos)
        e.color = (*B.hexc(col), 1)
    _put(n.inputs["Fac"], fac)
    return n.outputs["Color"]


def _mixc(nt, fac, a, b):
    n = nt.nodes.new("ShaderNodeMix")
    n.data_type = 'RGBA'
    _put(n.inputs["Factor"], fac)
    _put(n.inputs[6], a)
    _put(n.inputs[7], b)
    return n.outputs[2]


def _time_driver(nt, speed):
    """Value node driven by the scene frame (seconds * speed); 0 at frame 1 (stills are unaffected)."""
    v = nt.nodes.new("ShaderNodeValue")
    fc = v.outputs[0].driver_add("default_value")
    fc.driver.type = 'SCRIPTED'
    fc.driver.expression = f"(frame-1)/60*{speed}"
    return v.outputs[0]


# ============================================================== black hole parameter sets
GIANT = dict(
    rin=1.5, rout=6.0, heat_pow=1.15, fall_pow=1.55, base=5.2, beta=0.62, fr=15.0, fa=2.6, omega=0.75,
    contrast=1.0, beam_pow=2.7, tilt=7.5, ring_k=2.6, ring_w=1.0, ring_gain=0.9, photon=13.0,
    stops=[(0.0, "#000000"), (0.09, "#4A0A00"), (0.28, "#B02A06"), (0.5, "#F2650F"), (0.7, "#FFA531"),
           (0.86, "#FFD98A"), (1.0, "#FFF6E0")],
    cool="#FFF2D8", photon_col="#FFEBC8", glow="#FFB060")
SMALL = dict(
    rin=1.4, rout=4.6, heat_pow=0.95, fall_pow=1.35, base=7.0, beta=0.75, fr=26.0, fa=4.2, omega=2.4,
    contrast=1.5, beam_pow=3.0, tilt=9.0, ring_k=2.2, ring_w=0.85, ring_gain=1.0, photon=18.0,
    stops=[(0.0, "#000000"), (0.1, "#0A1560"), (0.3, "#1F4FE0"), (0.55, "#4FA8FF"), (0.78, "#B5E4FF"),
           (0.92, "#EAF8FF"), (1.0, "#FFFFFF")],
    cool="#DDF1FF", photon_col="#E4F4FF", glow="#7CB8FF")


def _disk_emit(nt, P, r, phi, dleft, T, inner_edge=True):
    """Shared disk look: returns (color, strength, alpha) sockets. r in disk units (shadow = 1)."""
    rin, rout = P["rin"], P["rout"]
    inner = _ss(nt, r, rin, rin * 1.06) if inner_edge else 1.0
    outer = _ss(nt, r, rout * 0.42, rout, 1.0, 0.0)
    t = _ss(nt, r, rin, rout * 0.92, 1.0, 0.0, smooth=False)
    heat = _m(nt, 'POWER', t, P["heat_pow"])
    ratio = _m(nt, 'DIVIDE', rin, r)
    fall = _m(nt, 'POWER', ratio, P["fall_pow"])
    # differential rotation (inner faster)
    omega_r = _m(nt, 'MULTIPLY', _m(nt, 'POWER', ratio, 1.5), P["omega"])
    rot = _m(nt, 'MULTIPLY', T, omega_r)
    ph = _m(nt, 'SUBTRACT', phi, rot)
    cx = _m(nt, 'COSINE', ph)
    sy = _m(nt, 'SINE', ph)
    fr, fa = P["fr"], P["fa"]
    v1 = _comb(nt, _m(nt, 'MULTIPLY', r, fr), _m(nt, 'MULTIPLY', cx, fa), _m(nt, 'MULTIPLY', sy, fa))
    n1 = nt.nodes.new("ShaderNodeTexNoise")
    n1.noise_dimensions = '4D'
    n1.inputs["Scale"].default_value = 1.0
    n1.inputs["Detail"].default_value = 6.0
    n1.inputs["Roughness"].default_value = 0.62
    n1.inputs["Distortion"].default_value = 0.35
    nt.links.new(v1, n1.inputs["Vector"])
    _put(n1.inputs["W"], _m(nt, 'MULTIPLY', T, 0.35))
    c = P["contrast"]
    turb = _ss(nt, n1.outputs["Fac"], 0.5 - 0.2 / c, 0.5 + 0.22 / c, 0.22, 1.9, smooth=False)
    v2 = _comb(nt, _m(nt, 'MULTIPLY', r, fr * 3.1), _m(nt, 'MULTIPLY', cx, fa * 2.2), _m(nt, 'MULTIPLY', sy, fa * 2.2))
    n2 = nt.nodes.new("ShaderNodeTexNoise")
    n2.noise_dimensions = '4D'
    n2.inputs["Scale"].default_value = 1.0
    n2.inputs["Detail"].default_value = 3.0
    nt.links.new(v2, n2.inputs["Vector"])
    _put(n2.inputs["W"], _m(nt, 'MULTIPLY', T, 0.5))
    fine = _ss(nt, n2.outputs["Fac"], 0.3, 0.7, 0.6, 1.3, smooth=False)
    # Doppler: approaching side (left) brighter + hotter, receding side dimmer + redder
    beta = P["beta"]
    base_d = _m(nt, 'ADD', 1.0, _m(nt, 'MULTIPLY', dleft, beta), clamp=False)
    beam = _m(nt, 'MULTIPLY', _m(nt, 'POWER', _m(nt, 'MAXIMUM', base_d, 0.05), P["beam_pow"]), 0.8)
    dn = _m(nt, 'ADD', _m(nt, 'MULTIPLY', dleft, 0.5), 0.5)
    shift = _m(nt, 'ADD', 0.72, _m(nt, 'MULTIPLY', dn, 0.5))
    heat_eff = _m(nt, 'MULTIPLY', heat, shift)
    col = _ramp(nt, heat_eff, P["stops"])
    hot = _m(nt, 'MULTIPLY', _m(nt, 'POWER', dn, 4.0), 0.30)
    col = _mixc(nt, hot, col, B.hexc(P["cool"]) + (1.0,))
    s = _m(nt, 'MULTIPLY', fall, beam)
    s = _m(nt, 'MULTIPLY', s, turb)
    s = _m(nt, 'MULTIPLY', s, fine)
    s = _m(nt, 'MULTIPLY', s, P["base"])
    s = _m(nt, 'MULTIPLY', s, inner)
    alpha = _m(nt, 'MULTIPLY', inner, outer)
    alpha = _m(nt, 'MULTIPLY', alpha, _ss(nt, turb, 0.0, 0.9, 0.55, 1.0))
    return col, s, alpha


def _emit_mat(name, nt, o, col, strength, alpha):
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(col, em.inputs["Color"])
    nt.links.new(strength, em.inputs["Strength"])
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mx = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(alpha, mx.inputs[0])
    nt.links.new(tr.outputs[0], mx.inputs[1])
    nt.links.new(em.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], o.inputs["Surface"])


def disk_material(P, speed=1.0, name="bh_disk"):
    m, nt, o = B._new_mat(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs[0])
    x, y = sep.outputs["X"], sep.outputs["Y"]
    r = _m(nt, 'MAXIMUM', _m(nt, 'SQRT', _m(nt, 'ADD', _m(nt, 'MULTIPLY', x, x), _m(nt, 'MULTIPLY', y, y))), 0.001)
    phi = _m(nt, 'ARCTAN2', y, x)
    dleft = _m(nt, 'MULTIPLY', _m(nt, 'DIVIDE', x, r), -1.0)
    T = _time_driver(nt, speed)
    col, s, a = _disk_emit(nt, P, r, phi, dleft, T)
    _emit_mat(name, nt, o, col, s, a)
    return m


def ring_material(P, roll_deg, speed=1.0, name="bh_ring"):
    """Lensed far side: camera-facing plane, local x right, y up, centred on the hole (shadow radius = 1)."""
    m, nt, o = B._new_mat(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Rotation"].default_value = (0, 0, R(roll_deg))
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(mp.outputs[0], sep.inputs[0])
    x, y = sep.outputs["X"], sep.outputs["Y"]
    rho = _m(nt, 'MAXIMUM', _m(nt, 'SQRT', _m(nt, 'ADD', _m(nt, 'MULTIPLY', x, x), _m(nt, 'MULTIPLY', y, y))), 0.001)
    phi = _m(nt, 'ARCTAN2', y, x)
    dleft = _m(nt, 'MULTIPLY', _m(nt, 'DIVIDE', x, rho), -1.0)
    sin_t = _m(nt, 'DIVIDE', y, rho)
    k = P["ring_k"]
    # disk radius sampled by the lensed image: thin near the shadow edge, mapped outward
    rr = _m(nt, 'ADD', P["rin"], _m(nt, 'MULTIPLY', _m(nt, 'SUBTRACT', rho, 1.0), k))
    T = _time_driver(nt, speed)
    col, s, a = _disk_emit(nt, P, rr, phi, dleft, T, inner_edge=False)
    # thickness: top arch thick, bottom arc thin
    W = _m(nt, 'ADD', 0.10 * P["ring_w"], _m(nt, 'MULTIPLY', _ss(nt, sin_t, -0.45, 0.95), 1.25 * P["ring_w"]))
    xx = _m(nt, 'DIVIDE', _m(nt, 'SUBTRACT', rho, 1.0), W)
    prof = _ss(nt, xx, 0.0, 1.0, 1.0, 0.0)
    prof = _m(nt, 'POWER', prof, 1.6)
    edge = _ss(nt, rho, 0.996, 1.004)
    a2 = _m(nt, 'MULTIPLY', _m(nt, 'MULTIPLY', a, prof), edge)
    s2 = _m(nt, 'MULTIPLY', s, P["ring_gain"])
    # photon ring: razor thin, very hot
    pr = _m(nt, 'MULTIPLY', _ss(nt, rho, 0.998, 1.004), _ss(nt, rho, 1.010, 1.040, 1.0, 0.0))
    beamn = _m(nt, 'ADD', 0.55, _m(nt, 'MULTIPLY', dleft, 0.35))
    pstr = _m(nt, 'MULTIPLY', _m(nt, 'MULTIPLY', pr, P["photon"]), beamn)
    em1 = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(col, em1.inputs["Color"]); nt.links.new(s2, em1.inputs["Strength"])
    em2 = nt.nodes.new("ShaderNodeEmission")
    em2.inputs["Color"].default_value = (*B.hexc(P["photon_col"]), 1)
    nt.links.new(pstr, em2.inputs["Strength"])
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mx = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(a2, mx.inputs[0]); nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(em1.outputs[0], mx.inputs[2])
    ad = nt.nodes.new("ShaderNodeAddShader")
    nt.links.new(mx.outputs[0], ad.inputs[0])
    # photon ring is additive on top (never masked by the disk alpha)
    mx2 = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(_m(nt, 'MINIMUM', pr, 1.0), mx2.inputs[0])
    nt.links.new(tr.outputs[0], mx2.inputs[1]); nt.links.new(em2.outputs[0], mx2.inputs[2])
    nt.links.new(mx2.outputs[0], ad.inputs[1])
    nt.links.new(ad.outputs[0], o.inputs["Surface"])
    return m


def make_bh(ctx, loc, S, kind="giant", tilt=None, roll=-8.0, cam=None, tag="bh", speed=None):
    """Build shadow + disk + lens ring. Returns dict(P, shadow, disk, ring, loc, S)."""
    P = dict(GIANT if kind == "giant" else SMALL)
    tilt = P["tilt"] if tilt is None else tilt
    if speed is None:
        speed = 1.0 if ctx.native else 0.0
    shadow = B.sphere(tag + "_shadow", loc, S, B.holdout_black(tag + "_void"), segs=96, rings=48)
    # disk plane (local radius = rout)
    disk = B.plane(tag + "_disk", loc, 2 * P["rout"] * S, disk_material(P, speed, tag + "_dmat"))
    disk.rotation_euler = (R(tilt), R(roll), 0)
    # lens ring plane, always facing the camera
    Rr = 1.0 + 1.5 * P["ring_w"] + 0.5
    ring = B.plane(tag + "_ring", loc, 2 * Rr * S, ring_material(P, roll, speed, tag + "_rmat"))
    if cam is not None:
        c = ring.constraints.new('TRACK_TO')
        c.target = cam
        c.track_axis = 'TRACK_Z'
        c.up_axis = 'UP_Y'
        view = (Vector(loc) - cam.location).normalized()
        ring.location = Vector(loc) + view * 0.04 * S
    for o in (disk, ring, shadow):
        o.visible_shadow = False
    return dict(P=P, shadow=shadow, disk=disk, ring=ring, loc=Vector(loc), S=S, kind=kind)


def bh_light(ctx, bh, target, energy, size=None, shape='DISK', name="bhglow", off=None):
    """Area light placed beside the disk, aimed at target (disk glow lighting Max)."""
    S = bh["S"]
    col = bh["P"]["glow"]
    pos = bh["loc"] + (off if off is not None else Vector((0, -2.2 * S, 0.6 * S)))
    return B.area(name, tuple(pos), target, energy, col, size or 2.0 * S, shape)


# ============================================================== scenes
def _bh_world(ctx, kind, seed=0.0):
    pal = ctx.palette
    if kind == "giant":
        B.world_space(nebula="#2A2A7A", nebula2="#0B5C7A", nebula_strength=0.16, stars=1.0, seed=seed, base="#02030A")
    else:
        B.world_space(nebula="#4A1E7A", nebula2="#0B3C8C", nebula_strength=0.16, stars=1.0, seed=seed + 3.0, base="#02030A")


def black_hole(ctx, size="giant", view="wide", astronaut="none", ship=False):
    giant = size == "giant"
    kind = "giant" if giant else "small"
    _bh_world(ctx, kind, 1.0 if giant else 2.0)
    if view == "wide":
        D, elev, lens = (11.5, 3.0, 50) if giant else (10.0, 5.0, 50)
    else:
        D, elev, lens = (5.6, 8.0, 40) if not giant else (6.4, 5.0, 40)
    cam, tgt = B.camera((0, -D, D * math.sin(R(elev))), (0, 0, 0.0), lens, fstop=None)
    bh = make_bh(ctx, (0, 0, 0), 1.0, kind, roll=-9.0 if giant else 10.0, cam=cam)
    return {"camera": cam, "target": tgt, "subject": (0, 0, 0), "move_scale": 5.0,
            "glare": {"kind": "Bloom", "strength": 0.5, "threshold": 1.0, "size": 0.7}, "jitter_scale": 0.4,
            "light_jitter_scale": 0.3}
