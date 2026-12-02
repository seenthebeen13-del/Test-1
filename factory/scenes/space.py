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
    rin=1.5, rout=6.0, heat_pow=1.15, fall_pow=1.55, base=4.4, beta=0.62, fr=15.0, fa=2.6, omega=0.75,
    contrast=1.0, beam_pow=2.7, tilt=7.5, ring_k=2.6, ring_w=1.0, ring_gain=0.9, photon=13.0,
    stops=[(0.0, "#000000"), (0.09, "#4A0A00"), (0.28, "#B02A06"), (0.5, "#F2650F"), (0.7, "#FFA531"),
           (0.86, "#FFD98A"), (1.0, "#FFF6E0")],
    cool="#FFF2D8", photon_col="#FFEBC8", glow="#FFB060")
SMALL = dict(
    rin=1.4, rout=4.2, heat_pow=1.25, fall_pow=1.4, base=4.6, beta=0.75, fr=26.0, fa=4.2, omega=2.4,
    contrast=1.7, beam_pow=3.0, tilt=9.0, ring_k=2.2, ring_w=0.85, ring_gain=1.0, photon=18.0,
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
    pstr = _m(nt, 'MULTIPLY', pstr, _ss(nt, sin_t, -0.8, 0.3, 0.12, 1.0))      # lower photon arc dimmer
    em1 = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(col, em1.inputs["Color"])
    nt.links.new(_m(nt, 'MULTIPLY', s2, a2), em1.inputs["Strength"])
    em2 = nt.nodes.new("ShaderNodeEmission")
    em2.inputs["Color"].default_value = (*B.hexc(P["photon_col"]), 1)
    nt.links.new(pstr, em2.inputs["Strength"])
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    ad = nt.nodes.new("ShaderNodeAddShader")
    ad2 = nt.nodes.new("ShaderNodeAddShader")
    nt.links.new(em1.outputs[0], ad.inputs[0]); nt.links.new(em2.outputs[0], ad.inputs[1])
    nt.links.new(ad.outputs[0], ad2.inputs[0]); nt.links.new(tr.outputs[0], ad2.inputs[1])
    nt.links.new(ad2.outputs[0], o.inputs["Surface"])
    return m


def halo_material(P, roll_deg, name="bh_halo"):
    """Soft additive glow around the shadow (resolution independent, replaces a huge bloom)."""
    m, nt, o = B._new_mat(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs[0])
    x, y = sep.outputs["X"], sep.outputs["Y"]
    rho = _m(nt, 'MAXIMUM', _m(nt, 'SQRT', _m(nt, 'ADD', _m(nt, 'MULTIPLY', x, x), _m(nt, 'MULTIPLY', y, y))), 0.001)
    fall = _m(nt, 'POWER', 2.718, _m(nt, 'MULTIPLY', _m(nt, 'SUBTRACT', rho, 1.0), -1.5))
    fall = _m(nt, 'MULTIPLY', fall, _ss(nt, rho, 1.5, 6.5, 1.0, 0.0))
    fall = _m(nt, 'MULTIPLY', fall, _ss(nt, rho, 0.99, 1.02))
    sy = _m(nt, 'DIVIDE', y, rho)
    fall = _m(nt, 'MULTIPLY', fall, _m(nt, 'ADD', 0.75, _m(nt, 'MULTIPLY', _ss(nt, sy, -1.0, 1.0), 0.5)))
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*B.hexc(P["glow"]), 1)
    nt.links.new(_m(nt, 'MULTIPLY', fall, P.get("halo", 0.16)), em.inputs["Strength"])
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    ad = nt.nodes.new("ShaderNodeAddShader")
    nt.links.new(tr.outputs[0], ad.inputs[0]); nt.links.new(em.outputs[0], ad.inputs[1])
    nt.links.new(ad.outputs[0], o.inputs["Surface"])
    return m


def _tilt_for(cam_pos, loc, open_deg):
    """Disk tilt (deg about X) so the camera sees the disk plane at an apparent opening angle `open_deg`."""
    u = (Vector(cam_pos) - Vector(loc)).normalized()
    best, bt = 1e9, 0.0
    for i in range(-900, 901):
        t = i / 15.0
        n = Vector((0, -math.sin(R(t)), math.cos(R(t))))
        e = abs(n.dot(u) - math.sin(R(open_deg)))
        if e < best:
            best, bt = e, t
    return bt


def make_bh(ctx, loc, S, kind="giant", tilt=None, roll=-8.0, cam=None, tag="bh", speed=None, open_deg=None, rout=None,
            **over):
    """Build shadow + disk + lens ring. Returns dict(P, shadow, disk, ring, loc, S)."""
    P = dict(GIANT if kind == "giant" else SMALL)
    if rout is not None:
        P["rout"] = rout
    P.update(over)
    if open_deg is not None and cam is not None:
        tilt = _tilt_for(cam.location, loc, open_deg)
    tilt = P["tilt"] if tilt is None else tilt
    if speed is None:
        speed = 1.0 if ctx.native else 0.0
    shadow = B.sphere(tag + "_shadow", loc, S, B.holdout_black(tag + "_void"), segs=96, rings=48)
    # disk plane (local radius = rout)
    disk = B.plane(tag + "_disk", loc, 2 * P["rout"], disk_material(P, speed, tag + "_dmat"))
    disk.rotation_euler = (R(tilt), R(roll), 0)
    disk.scale = (S, S, S)
    # lens ring plane, always facing the camera
    Rr = 1.0 + 1.5 * P["ring_w"] + 0.5
    ring = B.plane(tag + "_ring", loc, 2 * Rr, ring_material(P, roll, speed, tag + "_rmat"))
    ring.scale = (S, S, S)
    if cam is not None:
        c = ring.constraints.new('TRACK_TO')
        c.target = cam
        c.track_axis = 'TRACK_Z'
        c.up_axis = 'UP_Y'
        view = (Vector(loc) - cam.location).normalized()
        ring.location = Vector(loc) + view * 0.04 * S
    halo = B.plane(tag + "_halo", loc, 14.0, halo_material(P, roll, tag + "_hmat"), rot=(0, 0, 0))
    halo.scale = (S, S, S)
    if cam is not None:
        c = halo.constraints.new('TRACK_TO')
        c.target = cam
        c.track_axis = 'TRACK_Z'
        c.up_axis = 'UP_Y'
        halo.location = Vector(loc) + view * 0.08 * S
    for o in (disk, ring, shadow, halo):
        o.visible_shadow = False
        o.visible_diffuse = False      # lighting on characters comes from our explicit area lights (clean, no fireflies)
    return dict(halo=halo, P=P, shadow=shadow, disk=disk, ring=ring, loc=Vector(loc), S=S, kind=kind)


def bh_light(ctx, bh, target, energy, size=None, shape='DISK', name="bhglow", off=None):
    """Area light placed beside the disk, aimed at target (disk glow lighting Max)."""
    S = bh["S"]
    col = bh["P"]["glow"]
    pos = bh["loc"] + (off if off is not None else Vector((0, -2.2 * S, 0.6 * S)))
    return B.area(name, tuple(pos), target, energy, col, size or 2.0 * S, shape)


# ============================================================== world / compositor
def _deep_space(nebula="#2A2A7A", nebula2="#0B5C7A", neb=0.14, seed=0.0, base="#02030A"):
    """Star field (fine dense + sparse bright) with a faint two-tone nebula."""
    w, nt, o = B._world()
    s1, tc = B._stars(nt, density=1.0, scale=430.0, size=0.06, bright=7.0, seed=seed)
    s2, _ = B._stars(nt, density=0.4, scale=110.0, size=0.07, bright=34.0, seed=seed + 11.0)
    tot = _m(nt, 'ADD', s1, s2)
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Location"].default_value = (seed * 1.7, 0, 0)
    nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 1.6
    nz.inputs["Detail"].default_value = 12.0
    nz.inputs["Roughness"].default_value = 0.62
    nz.inputs["Distortion"].default_value = 0.6
    nt.links.new(mp.outputs[0], nz.inputs["Vector"])
    cr = _ramp(nt, nz.outputs["Fac"], [(0.42, base), (0.62, nebula2), (0.80, nebula)])
    nb = nt.nodes.new("ShaderNodeEmission")
    nb.inputs["Strength"].default_value = neb
    nt.links.new(cr, nb.inputs["Color"])
    st = nt.nodes.new("ShaderNodeEmission")
    st.inputs["Color"].default_value = (1.0, 0.96, 0.9, 1)
    nt.links.new(tot, st.inputs["Strength"])
    ad = nt.nodes.new("ShaderNodeAddShader")
    nt.links.new(st.outputs[0], ad.inputs[0]); nt.links.new(nb.outputs[0], ad.inputs[1])
    nt.links.new(ad.outputs[0], o.inputs["Surface"])
    return w


def _comp(shadows, strength=0.5, threshold=1.0, size=0.7, kind="Bloom", keep_black=True):
    """Compositor bloom; glow is removed inside the shadow so the horizon stays perfectly black."""
    sc = bpy.context.scene
    vl = bpy.context.view_layer
    ng = bpy.data.node_groups.new("comp", "CompositorNodeTree")
    sc.compositing_node_group = ng
    ng.interface.new_socket("Image", in_out='OUTPUT', socket_type='NodeSocketColor')
    rl = ng.nodes.new("CompositorNodeRLayers")
    g = ng.nodes.new("CompositorNodeGlare")
    g.inputs["Type"].default_value = kind
    g.inputs["Quality"].default_value = "High"
    g.inputs["Threshold"].default_value = threshold
    g.inputs["Strength"].default_value = strength
    g.inputs["Size"].default_value = size
    go = ng.nodes.new("NodeGroupOutput")
    ng.links.new(rl.outputs["Image"], g.inputs["Image"])
    if not (shadows and keep_black):
        ng.links.new(g.outputs["Image"], go.inputs[0])
        return g
    vl.use_pass_object_index = True
    for o in shadows:
        o.pass_index = 77
    rl.update() if hasattr(rl, "update") else None
    idm = ng.nodes.new("CompositorNodeIDMask")
    idm.inputs["Index"].default_value = 77
    idm.inputs["Anti-Alias"].default_value = True
    ng.links.new(rl.outputs["Object Index"], idm.inputs["ID value"])
    mul = ng.nodes.new("ShaderNodeMix")
    mul.data_type = 'RGBA'
    mul.blend_type = 'MIX'
    ng.links.new(idm.outputs["Alpha"], mul.inputs["Factor"])
    ng.links.new(g.outputs["Glare"], mul.inputs[6])
    mul.inputs[7].default_value = (0, 0, 0, 1)
    add = ng.nodes.new("ShaderNodeMix")
    add.data_type = 'RGBA'
    add.blend_type = 'ADD'
    add.inputs["Factor"].default_value = 1.0
    ng.links.new(rl.outputs["Image"], add.inputs[6])
    ng.links.new(mul.outputs[2], add.inputs[7])
    ng.links.new(add.outputs[2], go.inputs[0])
    return g


# ============================================================== Max helpers
def _fallback_max(ctx, outfit="astronaut", expr="calm", pose="float", look=(0, 0), loc=(0, 0, 0), rot_z=0.0,
                  scale=1.0, stretch=1.0, tint=None, name="Max", **kw):
    """Stand-in astronaut (white capsule body + glass helmet) used when character.py is missing/broken."""
    root = B.empty(name, loc)
    root.rotation_euler = (0, 0, R(rot_z))
    root.scale = (scale, scale, scale * stretch)
    col = tint or "#F2F4F7"
    suit = B.pbr(name + "_suit", col, rough=0.45, coat=0.4, bump=0.05)
    dark = B.pbr(name + "_dark", "#20242C" if not tint else tint, rough=0.4)
    parts = []

    def add(o):
        B.parent(o, root, keep=False)
        parts.append(o)
        return o

    o, caps = B.capsule("legL", (-0.1, 0, 0.12), (-0.1, 0, 0.7), 0.1, suit)
    for x in [o] + caps: add(x)
    o, caps = B.capsule("legR", (0.1, 0, 0.12), (0.1, 0, 0.7), 0.1, suit)
    for x in [o] + caps: add(x)
    o, caps = B.capsule("torso", (0, 0, 0.78), (0, 0, 1.12), 0.2, suit)
    for x in [o] + caps: add(x)
    o, caps = B.capsule("armL", (-0.24, 0, 1.12), (-0.42, 0.04, 0.78), 0.075, suit)
    for x in [o] + caps: add(x)
    o, caps = B.capsule("armR", (0.24, 0, 1.12), (0.42, 0.04, 0.78), 0.075, suit)
    for x in [o] + caps: add(x)
    add(B.cube("pack", (0, 0.2, 1.0), (0.3, 0.14, 0.4), dark, bevel=0.03))
    head = add(B.sphere("helmet", (0, 0, 1.33), 0.24, suit))
    add(B.sphere("visor", (0, -0.1, 1.34), 0.19, B.pbr(name + "_vis", "#101820", rough=0.05, coat=1.0, coat_rough=0.02),
                 scale=(1.0, 0.7, 0.9)))
    eyes = []
    return {"root": root, "head": head, "eyes": eyes, "chest": parts[2], "feet": parts[0], "height": 1.5 * stretch}


def _max(ctx, **kw):
    """build_max with graceful fallback; never raises."""
    kw.setdefault("outfit", "astronaut")
    try:
        import importlib
        mod = importlib.import_module("factory.scenes.character")
        before = set(bpy.data.objects)
        try:
            return mod.build_max(ctx, **kw)
        except Exception as e:                       # partial build: remove leftovers, use stand-in
            print("space: build_max failed, using stand-in:", repr(e))
            for o in set(bpy.data.objects) - before:
                bpy.data.objects.remove(o, do_unlink=True)
    except Exception as e:
        print("space: character module unavailable, using stand-in:", repr(e))
    kw.pop("lids", None); kw.pop("mouth_open", None); kw.pop("head_tilt", None)
    return _fallback_max(ctx, **kw)


def _pivot(name, loc, rot=(0, 0, 0), scale=1.0):
    p = B.empty(name, loc)
    p.rotation_euler = tuple(R(a) for a in rot)
    p.scale = (scale, scale, scale)
    return p


def _lights_scaled(k, names=None):
    for o in bpy.data.objects:
        if o.type == 'LIGHT' and (names is None or o.name in names):
            o.data.energy *= k


# ============================================================== props: ship, arrows, streaks
def _ship(ctx, loc, rot=(0, 0, 0), scale=1.0, name="ship"):
    """Stylised spaceship, nose along local +X. Clean white/grey panels, glowing cockpit, engine glow."""
    root = B.empty(name, loc)
    root.rotation_euler = tuple(R(a) for a in rot)
    root.scale = (scale, scale, scale)
    white = B.pbr(name + "_hull", "#E9ECF0", rough=0.32, coat=0.5, coat_rough=0.12, bump=0.06, bump_scale=60, color_var=0.05)
    grey = B.pbr(name + "_grey", "#6D737D", rough=0.35, metal=0.8, bump=0.05, bump_scale=90)
    dark = B.pbr(name + "_dark", "#1A1D24", rough=0.4, metal=0.6)
    prim = B.pbr(name + "_stripe", ctx.col("primary", "#2EC5FF"), rough=0.35, coat=0.3)
    glass = B.pbr(name + "_glass", "#0A1424", rough=0.04, coat=1.0, coat_rough=0.02, spec=0.9)
    cock = B.emit(name + "_cockpit", "#FFD9A0", 7.0)
    eng = B.emit(name + "_engine", "#9CD8FF", 22.0)
    objs = []

    def add(o):
        B.parent(o, root, keep=False)
        objs.append(o)
        return o

    add(B.sphere(name + "_body", (0, 0, 0), 1.0, white, scale=(1.55, 0.42, 0.38)))
    add(B.sphere(name + "_nose", (1.38, 0, -0.01), 0.2, grey, scale=(1.4, 0.9, 0.9)))
    add(B.sphere(name + "_canopy", (0.62, 0, 0.2), 1.0, glass, scale=(0.42, 0.26, 0.2)))
    add(B.sphere(name + "_cockpit", (0.66, 0, 0.19), 1.0, cock, scale=(0.34, 0.2, 0.15)))
    for sgn in (-1, 1):
        w = B.cube(name + f"_wing{sgn}", (-0.25, sgn * 0.62, -0.05), (0.85, 0.9, 0.045), white, bevel=0.015,
                   rot=(0, 0, -sgn * 24))
        add(w)
        add(B.cube(name + f"_wstripe{sgn}", (-0.22, sgn * 0.64, -0.022), (0.5, 0.5, 0.012), prim, rot=(0, 0, -sgn * 24)))
        add(B.sphere(name + f"_tip{sgn}", (-0.62, sgn * 1.02, -0.05), 0.035,
                     B.emit(name + f"_tipl{sgn}", "#FF3030" if sgn < 0 else "#30FF60", 12.0)))
        add(B.cylinder(name + f"_nac{sgn}", (-1.22, sgn * 0.2, -0.07), 0.13, 0.5, grey, rot=(0, 90, 0)))
        add(B.cylinder(name + f"_ering{sgn}", (-1.46, sgn * 0.2, -0.07), 0.11, 0.05, dark, rot=(0, 90, 0)))
        add(B.cylinder(name + f"_eglow{sgn}", (-1.49, sgn * 0.2, -0.07), 0.095, 0.02, eng, rot=(0, 90, 0)))
        add(B.point(name + f"_eng_l{sgn}", (-1.75, sgn * 0.2, -0.07), 120 * scale ** 2 / 0.4, "#9CD8FF", 0.05))
    add(B.cube(name + "_fin", (-1.05, 0, 0.36), (0.55, 0.045, 0.36), white, bevel=0.015, rot=(0, 0, 0)))
    add(B.cylinder(name + "_ant", (-0.95, 0, 0.62), 0.008, 0.28, grey))
    return root


def _arrow(name, base, direction, length, width, color, strength=6.0):
    """Glowing 3D arrow from base along direction."""
    d = Vector(direction).normalized()
    root = B.empty(name, base)
    root.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
    m = B.emit(name + "_m", color, strength)
    sh = B.cylinder(name + "_shaft", (0, 0, 0), width * 0.5, length * 0.66, m, verts=32)
    sh.location = (0, 0, 0)
    hd = B.cone(name + "_head", (0, 0, 0), width * 1.3, 0.0, length * 0.36, m, verts=40)
    B.parent(sh, root, keep=False); B.parent(hd, root, keep=False)
    sh.location = (0, 0, length * 0.33)
    hd.location = (0, 0, length * 0.66 + length * 0.18)
    sh.rotation_euler = (0, 0, 0); hd.rotation_euler = (0, 0, 0)
    return root


def _streaks(ctx, center, axis, n, length, spread, color, strength=3.0, width=0.012, name="streak", sides=1):
    """Thin light streaks parallel to `axis` (speed lines)."""
    ax = Vector(axis).normalized()
    quat = ax.to_track_quat('Z', 'Y')
    side = quat @ Vector((1, 0, 0))
    up = quat @ Vector((0, 1, 0))
    m, nt, o = B._new_mat(name + "_m")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sp = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sp.inputs[0])
    g = _m(nt, 'MULTIPLY', _ss(nt, sp.outputs["Z"], 0.0, 0.35), _ss(nt, sp.outputs["Z"], 1.0, 0.45, 0.0, 1.0))
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*B.hexc(color), 1)
    nt.links.new(_m(nt, 'MULTIPLY', g, strength), em.inputs["Strength"])
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mx = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(g, mx.inputs[0]); nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(em.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], o.inputs["Surface"])
    out = []
    for i in range(n):
        a = ctx.rng.uniform(0, 2 * math.pi)
        rad = spread * (0.35 + 0.65 * ctx.rng.random())
        off = side * math.cos(a) * rad + up * math.sin(a) * rad
        shift = ax * ctx.rng.uniform(-0.2, 0.2) * length
        L_ = length * ctx.rng.uniform(0.5, 1.0)
        c = Vector(center) + off + shift
        cy = B.cylinder(f"{name}{i}", tuple(c), width * ctx.rng.uniform(0.6, 1.4), L_, m, verts=8)
        cy.rotation_euler = quat.to_euler()
        cy.visible_shadow = False
        out.append(cy)
    return out


def _glow_blob(cam, loc, r, color, strength=1.0, name="blob"):
    """Soft camera-facing additive glow (no occlusion), radius r."""
    m, nt, o = B._new_mat(name + "_m")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs[0])
    x, y = sep.outputs["X"], sep.outputs["Y"]
    rho = _m(nt, 'SQRT', _m(nt, 'ADD', _m(nt, 'MULTIPLY', x, x), _m(nt, 'MULTIPLY', y, y)))
    q = _m(nt, 'MULTIPLY', rho, 2.0)                   # plane half-size = 1 -> q 0..2 (corners beyond)
    f = _m(nt, 'POWER', 2.718, _m(nt, 'MULTIPLY', _m(nt, 'MULTIPLY', q, q), -3.2))
    f = _m(nt, 'MULTIPLY', f, _ss(nt, rho, 0.5, 0.35, 0.0, 1.0)) if False else f
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*B.hexc(color), 1)
    nt.links.new(_m(nt, 'MULTIPLY', f, strength), em.inputs["Strength"])
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    ad = nt.nodes.new("ShaderNodeAddShader")
    nt.links.new(tr.outputs[0], ad.inputs[0]); nt.links.new(em.outputs[0], ad.inputs[1])
    nt.links.new(ad.outputs[0], o.inputs["Surface"])
    pl = B.plane(name, loc, 2.0, m)
    pl.scale = (r, r, r)
    c = pl.constraints.new('TRACK_TO')
    c.target = cam
    c.track_axis = 'TRACK_Z'
    c.up_axis = 'UP_Y'
    pl.visible_shadow = False
    return pl


def _rim_rig(ctx, target, glow_col, glow_pos, glow_e, key_e=250, rim_e=700, fill_e=60, dist=5.0, size=1.6,
             cool=None, fade=0.0, tint=None):
    """Lighting for a lone astronaut: cool key (front-left), strong rim, disk glow (warm) from the hole, faint fill."""
    cool = cool or ctx.col("rim", "#5CC8FF")
    fill = ctx.col("fill", "#2A3B66")
    k = 1.0 - 0.85 * fade
    t = Vector(target)
    lights = []
    lights.append(B.area("key", tuple(t + Vector((-dist * 0.7, -dist, dist * 0.45))), t, key_e * k * (dist / 5) ** 2,
                         cool, size * 1.5))
    lights.append(B.area("rim", tuple(t + Vector((dist * 0.8, dist * 0.7, dist * 0.4))), t, rim_e * k * (dist / 5) ** 2,
                         cool, size))
    lights.append(B.area("fill", tuple(t + Vector((dist * 0.9, -dist * 0.6, -dist * 0.1))), t, fill_e * k * (dist / 5) ** 2,
                         fill, size * 2))
    lights.append(B.area("glow", tuple(glow_pos), t, glow_e * k, glow_col, size * 2.0))
    return lights


# ============================================================== scenes
def _glare_dict(shadows, strength=0.5, threshold=1.0, size=0.7):
    """Build the compositor (custom, masks glow inside the shadow) and hide all lights from the camera."""
    for o in bpy.data.objects:
        if o.type == 'LIGHT':
            for a in ("visible_camera", "visible_glossy", "visible_transmission", "visible_volume_scatter"):
                try:
                    setattr(o, a, False)
                except AttributeError:
                    pass
    _comp(shadows, strength, threshold, size)
    return None


def _cam_xyz(D, elev_deg, lens, tgt=(0, 0, 0), fstop=None, az=0.0):
    p = (D * math.sin(R(az)), -D * math.cos(R(az)), tgt[2] + D * math.sin(R(elev_deg)))
    return B.camera(p, tgt, lens, fstop=fstop)


def _ndc(camp, lens, nx, ny, d):
    """World point at depth d (along +Y) seen at normalised screen coords (nx right, ny up, -1..1); 9:16 frame,
    sensor 36 mm fitted to the long (vertical) side, camera looking +Y."""
    tv = 18.0 / lens
    th = tv * 9.0 / 16.0
    return (camp[0] + nx * th * d, camp[1] + d, camp[2] + ny * tv * d)


def _dir_screen(p_from, p_to, cam_pos, lens=35, sensor=36):
    """Direction on the (x right, z up) screen from one world point to another, pinhole, camera looks +Y."""
    def pr(p):
        d = p[1] - cam_pos[1]
        return ((p[0] - cam_pos[0]) / d, (p[2] - cam_pos[2]) / d)
    a, b = pr(p_from), pr(p_to)
    return (b[0] - a[0], b[1] - a[1])


def _feet_rot_y(dx, dz):
    """Euler Y (deg) turning a standing figure (feet toward -Z) so its feet point along screen dir (dx,dz)."""
    return math.degrees(math.atan2(-dx, -dz))


def black_hole(ctx, size="giant", view="wide", astronaut="none", ship=False):
    giant = size == "giant"
    kind = "giant" if giant else "small"
    _deep_space(*(("#2A2A7A", "#0B5C7A") if giant else ("#4A1E7A", "#0B3C8C")), neb=0.14,
                seed=1.0 if giant else 5.0)
    if view == "wide":
        D, elev, lens = (11.5, 3.0, 50) if giant else (10.0, 5.0, 50)
    else:
        D, elev, lens = (9.5, 6.0, 45) if not giant else (7.5, 4.0, 40)
    cam, tgt = _cam_xyz(D, elev, lens, fstop=None)
    bh = make_bh(ctx, (0, 0, 0), 1.0, kind, roll=-9.0 if giant else 10.0, cam=cam)
    camp = cam.location
    ctx_scale = 0.4
    if astronaut in ("far", "tiny", "frozen_red"):
        red = astronaut == "frozen_red"
        tint = "#FF4A2A" if red else None
        if astronaut == "far":
            mp = _ndc(camp, lens, -0.42, -0.30, 4.6)
            sc_ = 0.30
        elif astronaut == "tiny":
            mp = _ndc(camp, lens, -0.62, 0.12, 8.5)
            sc_ = 0.15
        else:
            mp = _ndc(camp, lens, -0.55, 0.08, 10.0)
            sc_ = 0.16
        dx, dz = _dir_screen(mp, (0, 0, 0), camp)
        ry = _feet_rot_y(dx, dz)
        piv = _pivot("fallpiv", mp, (0, ry, 0), sc_)
        mx = _max(ctx, expr="worried" if astronaut == "far" else ("calm" if red else "awe"), pose="float",
                  loc=(0, 0, 0), tint=tint)
        B.parent(mx["root"], piv, keep=False)
        mx["root"].location = (0, 0, -0.75)
        k = 0.35 if red else 1.0
        wp = Vector(mp)
        glow = bh["P"]["glow"] if not red else "#FF5A30"
        B.area("glow", tuple(Vector((0.0, 0, 0)) + Vector((mp[0] * 0.3, mp[1] * 0.1 - 0.3, 0.3))), mp,
               (900 if astronaut == "far" else 60) * k, glow, 1.5)
        B.area("key", (mp[0] - 1.2, mp[1] - 2.0, mp[2] + 1.6), mp, (140 if astronaut == "far" else 8) * k,
               ctx.col("rim"), 1.2)
        B.area("rim", (mp[0] + 1.5, mp[1] + 1.5, mp[2] + 1.2), mp, (180 if astronaut == "far" else 10) * k,
               ctx.col("rim"), 1.0)
        if ctx.native:
            B.animate(piv, "location", mp, (mp[0] + 0.12 * (0 - mp[0]) * 0.3, mp[1], mp[2] + 0.12 * (0 - mp[2]) * 0.3),
                      1, ctx.frames, 'LINEAR')
            B.animate(piv, "rotation_euler", (0, R(ry), 0), (R(4), R(ry + 8), R(3)), 1, ctx.frames, 'BEZIER')
        if red:
            # faint red halo so the frozen speck reads
            _glow_blob(cam, mp, 0.9, "#FF3A1A", 1.2, "halo")
    if ship:
        ctx_scale = 0.3
        sp0 = _ndc(camp, lens, 0.42, -0.42, 4.8)
        _ship(ctx, sp0, (0, 0, 196), 0.34)
        B.area("shipkey", (sp0[0] - 1.0, sp0[1] - 2.5, sp0[2] + 1.5), sp0, 60, "#FFC890", 1.5)
        B.area("shiprim", (sp0[0] - 1.5, sp0[1] + 3.0, sp0[2] + 0.5), sp0, 220, "#FFA860", 1.5)
    glare = _glare_dict([bh["shadow"]], 0.55, 1.0, 0.3)
    return {"camera": cam, "target": tgt, "subject": (0, 0, 0), "move_scale": 5.0, "glare": glare,
            "jitter_scale": ctx_scale, "light_jitter_scale": 0.3}


def astronaut_fall(ctx, expr="worried", stretch=1.0, bh="giant", view="front", arrows=False, tint=None, fade=0.0):
    giant = bh == "giant"
    kind = "giant" if giant else "small"
    _deep_space(*(("#2A2A7A", "#0B5C7A") if giant else ("#4A1E7A", "#0B3C8C")), neb=0.14,
                seed=3.0 if giant else 7.0)
    front = view == "front"
    lens = 40
    tv, th = 18.0 / lens, 18.0 / lens * 9 / 16
    mx = _max(ctx, expr=expr, pose="float", loc=(0, 0, 0), rot_z=0.0 if front else 70.0, stretch=stretch, tint=tint)
    H = float(mx.get("height", 1.5 * stretch))
    piv = _pivot("fallpiv", (0, 0, 0))
    B.parent(mx["root"], piv, keep=False)
    mx["root"].location = (0, 0, -H * 0.5)
    # Max centre and hole positions in NDC; lean of the fall axis follows from them (side view = ~30 deg diagonal)
    if front:
        mn, hn = (0.0, 0.10), (0.0, -0.36)
        lean = 0.0
    else:
        mn, hn = (-0.16, 0.16), (0.32, -0.30)
        lean = math.degrees(math.atan2((hn[0] - mn[0]) * th, -(hn[1] - mn[1]) * tv))
    ext = H * math.cos(R(lean)) + 0.5
    D = max(4.6, ext / 0.50 / (2 * tv))
    cx, cz = -mn[0] * th * D, -mn[1] * tv * D
    cam, tgt = B.camera((cx, -D, cz), (cx, 0, cz), lens, fstop=None)
    depth_h = D + (11.0 if front else 12.0) * max(1.0, D / 5.5)
    Sx = 0.115 * depth_h * (1.0 if giant else 0.78)
    hp = _ndc(cam.location, lens, hn[0], hn[1], depth_h)
    b = make_bh(ctx, hp, Sx, kind, roll=(-6.0 if front else -13.0) if giant else (7.0 if front else 12.0),
                cam=cam, tag="fb", open_deg=8.0 if front else 6.0)
    ry = -lean                                      # euler Y (deg): feet toward the hole on screen
    piv.rotation_euler = (0, R(ry), 0)
    axv = Vector((math.sin(R(lean)), 0, -math.cos(R(lean))))      # feet direction in world (screen plane)
    # lighting: cool key + strong rim + warm disk glow from the hole side
    ds = D / 4.8
    k = ds ** 2 * (0.6 + 0.4 * min(stretch, 2.0))
    fk = (1.0 - fade) ** 2
    glow = "#FF5A30" if tint else b["P"]["glow"]
    key_col = ctx.col("rim", "#5CC8FF")
    B.area("key", (-2.3 * ds, -4.2 * ds, 2.6 * ds), (0, 0, 0), 300 * k * fk, key_col, 1.6 * ds)
    B.area("rim", (2.4 * ds, 3.0 * ds, 2.0 * ds), (0, 0, 0), 900 * k * fk, "#BFE4FF", 1.2 * ds)
    B.area("rim2", (-2.6 * ds, 3.0 * ds, 1.0 * ds), (0, 0, 0), 500 * k * fk, ctx.col("key", "#FFE3C4"), 1.2 * ds)
    B.area("fillL", (3.0 * ds, -3.0 * ds, -0.5), (0, 0, 0), 60 * k * fk, ctx.col("fill", "#2A3B66"), 3.0)
    gp = tuple(axv * (H * 0.5 + 1.8 * ds) + Vector((0, 0.6, 0)))
    B.area("glow", gp, (0, 0, 0), (1500 if giant else 2200) * k * fk, glow, 2.8 * ds)
    B.area("glow2", (axv.x * 2.0, -2.6 * ds, axv.z * 2.0), (0, 0, 0), (350 if giant else 500) * k * fk, glow, 3.0)
    if stretch > 1.05:
        n_st = int(min(8, 3 + 3 * (stretch - 1.0)))
        _streaks(ctx, tuple(-axv * H * 0.55), tuple(axv), n_st, H * 1.1, 0.8 * ds,
                 "#CFE6FF" if not giant else "#FFD9A0", strength=1.0, width=0.006 * ds, name="spd")
    if arrows:
        pc = ctx.col("primary", "#2EC5FF")
        Lb, Ls = 0.42 * H, 0.2 * H
        _arrow("arrow_big", tuple(axv * (H * 0.5 + 0.10)), tuple(axv), Lb, 0.085 * H, pc, 7.0)
        _arrow("arrow_small", tuple(-axv * (H * 0.5 + 0.08 + Ls)), tuple(axv), Ls, 0.04 * H, pc, 7.0)
    if ctx.native:
        B.animate(piv, "location", (0, 0, 0), tuple(axv * 0.28), 1, ctx.frames, 'LINEAR')
        B.animate(piv, "rotation_euler", (R(-1.5), R(ry - 2.0), R(-1.0)), (R(1.5), R(ry + 2.0), R(1.0)), 1, ctx.frames)
    glare = _glare_dict([b["shadow"]], 0.5, 1.0, 0.3)
    return {"camera": cam, "target": tgt, "subject": (0, 0, 0), "move_scale": D * 0.5, "glare": glare,
            "jitter_scale": 0.5, "light_jitter_scale": 0.3}


def noodle_spiral(ctx):
    _deep_space("#4A1E7A", "#0B3C8C", neb=0.14, seed=9.0)
    lens = 38
    cam, tgt = B.camera((0, -9.4, 8.2), (0, 0, 0.7), lens, fstop=None)
    b = make_bh(ctx, (0, 0, 0), 1.0, "small", roll=-5.0, cam=cam, tag="ns", open_deg=38.0)
    root = B.empty("noodle_root", (0, 0, 0))
    n = 160
    th0, turns = math.radians(200), 1.6
    pts, radii = [], []
    for i in range(n):
        t = i / (n - 1)
        rho = 2.45 - 1.05 * t ** 0.85
        th = th0 + 2 * math.pi * turns * t
        z = 0.12 + 2.1 * (1 - t) ** 1.4
        pts.append((rho * math.cos(th), rho * math.sin(th), z))
        radii.append(0.20 * (1 - t) ** 0.75 + 0.04)
    cu = bpy.data.curves.new("noodle", 'CURVE')
    cu.dimensions = '3D'
    cu.bevel_depth = 1.0
    cu.bevel_resolution = 8
    cu.use_fill_caps = True
    sp = cu.splines.new('NURBS')
    sp.points.add(n - 1)
    for i, (p, r) in enumerate(zip(pts, radii)):
        sp.points[i].co = (*p, 1.0)
        sp.points[i].radius = r
    sp.order_u = 4
    sp.use_endpoint_u = True
    sp.resolution_u = 3
    ob = bpy.data.objects.new("noodle", cu)
    B.coll().objects.link(ob)
    # suit-white noodle with soft orange suit stripes along its length
    m, nt, o = B._new_mat("noodle_m")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sp_ = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["UV"], sp_.inputs[0])
    wv = nt.nodes.new("ShaderNodeTexWave")
    wv.inputs["Scale"].default_value = 1.0
    nt.links.new(_m(nt, 'MULTIPLY', sp_.outputs["X"], 38.0), wv.inputs["Vector"]) if False else None
    stripe = _m(nt, 'SINE', _m(nt, 'MULTIPLY', sp_.outputs["X"], 2 * math.pi * 22.0))
    mask = _ss(nt, stripe, 0.55, 0.62)
    col = _mixc(nt, mask, (*B.hexc("#F4F5F7"), 1.0), (*B.hexc("#FF8A2B"), 1.0))
    nt.links.new(col, bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.28
    bsdf.inputs["Coat Weight"].default_value = 0.8
    bsdf.inputs["Coat Roughness"].default_value = 0.08
    bsdf.inputs["Subsurface Weight"].default_value = 0.15
    bsdf.inputs["Subsurface Scale"].default_value = 0.05
    nt.links.new(bsdf.outputs[0], o.inputs["Surface"])
    ob.data.materials.append(m)
    B.parent(ob, root, keep=False)
    # helmet head at the outer end: bigger, with cartoon panicked eyes
    hp = Vector(pts[0])
    ht = (Vector(pts[1]) - hp).normalized()
    helm = B.empty("helm", tuple(hp))
    B.parent(helm, root, keep=False)
    hs = B.sphere("helmet", (0, 0, 0), 0.52, B.pbr("helm_m", "#F4F5F7", rough=0.3, coat=0.6, bump=0.03), segs=48, rings=24)
    B.parent(hs, helm, keep=False)
    vis = B.sphere("visor", (0, -0.22, 0.02), 0.39, B.pbr("vis_m", "#0B121C", rough=0.04, coat=1.0, coat_rough=0.02, spec=1.0),
                   segs=40, rings=20, scale=(1.05, 0.7, 0.95))
    B.parent(vis, helm, keep=False)
    eye_w = B.emit("eye_w", "#F8FBFF", 1.6)
    eye_p = B.pbr("eye_p", "#05070B", rough=0.2)
    for sgn in (-1, 1):
        e = B.sphere(f"eye{sgn}", (sgn * 0.125, -0.48, 0.09), 0.08, eye_w, segs=24, rings=12, scale=(1, 0.5, 1.1))
        pu = B.sphere(f"pup{sgn}", (sgn * 0.125 + sgn * 0.005, -0.51, 0.09), 0.035, eye_p, segs=16, rings=8)
        B.parent(e, helm, keep=False); B.parent(pu, helm, keep=False)
    mo = B.torus("mouth", (0, -0.5, -0.1), major=0.042, minor=0.015, m=eye_p, rot=(90, 0, 0), maj_seg=24, min_seg=8)
    B.parent(mo, helm, keep=False)
    # lights: warm disk glow + cool key + rim
    B.point("diskglow", (0, 0, 0.5), 5200, "#8FC0FF", 0.5)
    B.area("key", (-5.5, -8.0, 7.5), (0, 0, 0.5), 1400, ctx.col("rim", "#5CC8FF"), 4.0)
    B.area("rim", (5.0, 6.0, 5.0), (0, 0, 0.5), 900, "#FFE3C4", 3.0)
    if ctx.native:
        B.animate(root, "rotation_euler", (0, 0, R(-12)), (0, 0, R(14)), 1, ctx.frames)
    glare = _glare_dict([b["shadow"]], 0.5, 1.0, 0.3)
    return {"camera": cam, "target": tgt, "subject": (0, 0, 0.3), "move_scale": 6.0, "glare": glare,
            "jitter_scale": 0.5, "light_jitter_scale": 0.3}


def horizon_cross(ctx):
    _deep_space("#2A2A7A", "#0B5C7A", neb=0.13, seed=11.0)
    lens = 36
    D = 3.4
    cam, tgt = B.camera((0, -D, 4.0), (0, 8.0, 0.9), lens, fstop=None)
    S = 7.0
    loc = (0, 17.0, -1.6)
    b = make_bh(ctx, loc, S, "giant", roll=-7.0, cam=cam, tag="hc", open_deg=11.0, rout=3.8, heat_pow=2.1, base=3.4,
                fall_pow=1.9)
    mx = _max(ctx, expr="awe", pose="float", loc=(0, 0, 0), rot_z=180.0)
    H = float(mx.get("height", 1.5))
    piv = _pivot("hcpiv", (0, 0.5, 2.9), (0, 0, 0), 1.0)
    B.parent(mx["root"], piv, keep=False)
    mx["root"].location = (0, 0, -H * 0.5)
    # glow comes from in front of him (the disk), strong cool rim from above-behind camera, soft key
    B.area("glowL", (0.0, 9.0, 0.2), (0, 0.5, 2.9), 3500, "#FFB060", 5.0)
    B.area("glowH", (-3.0, 7.5, 1.0), (0, 0.5, 2.9), 1200, "#FFD090", 3.0)
    B.area("key", (-2.5, -5.5, 6.5), (0, 0.5, 2.9), 260, ctx.col("rim", "#5CC8FF"), 2.0)
    B.area("fill", (3.0, -4.0, 2.0), (0, 0.5, 2.9), 90, ctx.col("fill", "#2A3B66"), 3.0)
    if ctx.native:
        B.animate(piv, "location", (0, 0.5, 2.9), (0, 1.6, 2.95), 1, ctx.frames, 'LINEAR')
        B.animate(piv, "rotation_euler", (R(-2), R(-3), R(2)), (R(2), R(3), R(-2)), 1, ctx.frames)
    glare = _glare_dict([b["shadow"]], 0.55, 1.0, 0.3)
    return {"camera": cam, "target": tgt, "subject": (0, 0.5, 2.9), "move_scale": 3.0, "glare": glare,
            "jitter_scale": 0.35, "light_jitter_scale": 0.25}


def _cockpit(ctx, cam_pos, hx=0.40, hz=0.66):
    """Window frame + console + a friend's helmet silhouette, all in front of the camera (window plane y=0)."""
    metal = B.pbr("ck_metal", "#2B3038", rough=0.38, metal=0.85, bump=0.06, bump_scale=120, color_var=0.08)
    trim = B.pbr("ck_trim", "#4B525C", rough=0.3, metal=0.9, bump=0.04, bump_scale=200)
    rubber = B.pbr("ck_rubber", "#0E1014", rough=0.6, bump=0.1, bump_scale=60)
    T = 0.28
    big = 4.0
    parts = []
    parts.append(B.cube("ckL", (-(hx + big / 2), -T / 2, 0), (big, T, 2 * big), metal, bevel=0.02))
    parts.append(B.cube("ckR", ((hx + big / 2), -T / 2, 0), (big, T, 2 * big), metal, bevel=0.02))
    parts.append(B.cube("ckT", (0, -T / 2, hz + big / 2), (2 * hx, T, big), metal, bevel=0.02))
    parts.append(B.cube("ckB", (0, -T / 2, -(hz + big / 2)), (2 * hx, T, big), metal, bevel=0.02))
    # raised trim ring + rubber seal around the opening
    w = 0.07
    for nm, loc, sz in (("tL", (-(hx + w / 2), -T - 0.01, 0), (w, 0.05, 2 * (hz + w))),
                        ("tR", ((hx + w / 2), -T - 0.01, 0), (w, 0.05, 2 * (hz + w))),
                        ("tT", (0, -T - 0.01, hz + w / 2), (2 * hx + 2 * w, 0.05, w)),
                        ("tB", (0, -T - 0.01, -hz - w / 2), (2 * hx + 2 * w, 0.05, w))):
        parts.append(B.cube(nm, loc, sz, trim, bevel=0.012))
    s2 = 0.025
    for nm, loc, sz in (("sL", (-hx + s2 / 2, -0.12, 0), (s2, 0.2, 2 * hz)), ("sR", (hx - s2 / 2, -0.12, 0), (s2, 0.2, 2 * hz)),
                        ("sT", (0, -0.12, hz - s2 / 2), (2 * hx, 0.2, s2)), ("sB", (0, -0.12, -hz + s2 / 2), (2 * hx, 0.2, s2))):
        parts.append(B.cube(nm, loc, sz, rubber))
    # bolts
    bolt = B.pbr("ck_bolt", "#7A828C", rough=0.3, metal=1.0, bump=0.0)
    for i in range(9):
        zz = -hz + (i + 0.5) * (2 * hz) / 9
        for xx in (-(hx + 0.2), hx + 0.2):
            B.cylinder(f"bolt{i}{xx:.1f}", (xx, -T - 0.045, zz), 0.022, 0.03, bolt, rot=(90, 0, 0), verts=12)
    # thin glass pane with faint reflections
    pane = B.plane("ck_glass", (0, -0.015, 0), 1.0, B.glass("ck_g", "#EAF2FF", rough=0.0, ior=1.2, thin=True), rot=(90, 0, 0))
    pane.scale = (2 * hx + 0.1, 2 * hz + 0.1, 1.0)
    # console below the window with indicator lights
    con = B.cube("console", (0, -0.65, -hz - 0.25), (2.4, 0.9, 0.16), metal, bevel=0.03, rot=(-16, 0, 0))
    screen = B.plane("scr", (-0.33, -0.55, -hz - 0.09), 0.26, B.emit("scr_m", "#46C8FF", 1.6), rot=(74, 0, 0))
    for i in range(16):
        col = ["#FFB347", "#46C8FF", "#7CFF9A", "#FF5A5A"][i % 4]
        B.sphere(f"led{i}", (-0.12 + 0.065 * (i % 8), -0.60 - 0.07 * (i // 8), -hz - 0.145 - 0.02 * (i // 8)), 0.012,
                 B.emit(f"led_m{i}", col, 9.0), segs=10, rings=6)
    # friend's helmet + backpack seen from behind (over-the-shoulder), bottom left
    hc = _ndc(cam_pos, 30, -0.80, -0.50, 1.15)
    helm = B.pbr("fr_helm", "#4A515B", rough=0.3, coat=0.5, bump=0.03)
    suit = B.pbr("fr_suit", "#3E444D", rough=0.45, coat=0.2, bump=0.05)
    greyp = B.pbr("fr_pk", "#8E96A1", rough=0.4, metal=0.6, bump=0.04)
    B.sphere("fr_helmet", hc, 0.17, helm, segs=48, rings=24)
    B.torus("fr_neck", (hc[0], hc[1], hc[2] - 0.19), major=0.13, minor=0.028, m=greyp)
    B.sphere("fr_sh", (hc[0] + 0.02, hc[1] - 0.02, hc[2] - 0.40), 0.26, suit, segs=40, rings=20, scale=(1.5, 0.7, 0.85))
    B.cube("fr_pack", (hc[0], hc[1] - 0.2, hc[2] - 0.36), (0.30, 0.15, 0.38), greyp, bevel=0.035)
    B.sphere("fr_led", (hc[0] + 0.08, hc[1] - 0.285, hc[2] - 0.30), 0.012, B.emit("fr_led_m", "#7CFF9A", 10.0), segs=10, rings=6)
    B.cube("fr_strip", (hc[0] - 0.03, hc[1] - 0.285, hc[2] - 0.40), (0.14, 0.01, 0.025), B.emit("fr_str_m", "#FFB347", 3.0))
    return hc


def ship_watch(ctx, astronaut="frozen_red"):
    _deep_space("#2A2A7A", "#0B5C7A", neb=0.13, seed=13.0)
    lens = 30
    campos = (0.10, -1.5, 0.04)
    cam, tgt = B.camera(campos, (0.10, 10.0, 0.04), lens, fstop=None)
    hc = _cockpit(ctx, campos)
    S = 4.6
    loc = (0.6, 25.0, 0.9)
    b = make_bh(ctx, loc, S, "giant", roll=-8.0, cam=cam, tag="sw", open_deg=7.0, rout=4.2)
    red = astronaut == "frozen_red"
    mp = (loc[0] - S * 1.15, loc[1] - 3.5, loc[2] + S * 0.02)
    mx = _max(ctx, expr="calm", pose="float", loc=(0, 0, 0), tint="#FF4A2A" if red else None, rot_z=-12.0)
    piv = _pivot("frozen", mp, (0, -28, 0), 0.9)
    B.parent(mx["root"], piv, keep=False)
    mx["root"].location = (0, 0, -0.75)
    _glow_blob(cam, mp, 1.5, "#FF3A1A", 1.0, "halo")
    B.area("mkey", (mp[0] - 1.5, mp[1] - 6.0, mp[2] + 2.0), mp, 900, "#FF7A50", 3.0)
    B.area("mrim", (mp[0] + 3.0, mp[1] + 1.0, mp[2] + 1.5), mp, 700, "#FFB890", 2.0)
    # warm light from the hole through the window onto the friend + frame
    B.area("winglow", (0.3, 2.5, 0.2), hc, 150, "#FFB070", 1.4)
    B.area("intfill", (-0.6, -2.6, 1.4), (0, -0.2, 0.2), 650, "#8FA8D8", 1.6)
    B.area("intwarm", (1.4, -2.0, -0.6), (0, -0.2, 0.2), 260, "#FFB070", 1.2)
    B.area("winrim", (0.0, -0.6, 0.9), (0, -0.2, 0.0), 14, "#FFD9A8", 0.6)
    glare = _glare_dict([b["shadow"]], 0.5, 1.0, 0.3)
    return {"camera": cam, "target": tgt, "subject": (0.1, -0.2, 0.04), "move_scale": 0.9, "glare": glare,
            "jitter_scale": 0.0, "light_jitter_scale": 0.0}


def two_holes(ctx):
    _deep_space("#2A2A7A", "#4A1E7A", neb=0.14, seed=15.0)
    lens = 40
    cam, tgt = B.camera((0, -5.0, 0.1), (0, 0, 0.1), lens, fstop=None)
    cp = cam.location
    # small blue-white hole, mid distance, lower left; giant golden hole, far, upper right (cropped)
    sp_ = _ndc(cp, lens, -0.50, -0.06, 15.0)
    gp_ = _ndc(cp, lens, 0.50, 0.36, 46.0)
    bs = make_bh(ctx, sp_, 1.05, "small", roll=10.0, cam=cam, tag="th_s", open_deg=7.0)
    bg = make_bh(ctx, gp_, 7.6, "giant", roll=-9.0, cam=cam, tag="th_g", open_deg=6.0, rout=3.6)
    mx = _max(ctx, expr="awe", pose="float", loc=(0, 0, 0), head_tilt=7.0)
    H = float(mx.get("height", 1.5))
    piv = _pivot("thpiv", (0.0, 0.0, 0.0), (0, 0, 0), 1.0)
    B.parent(mx["root"], piv, keep=False)
    mx["root"].location = (0, 0, -H * 0.5)
    B.area("blue", (-3.2, 3.0, 0.4), (0, 0, 0), 1100, "#9CCBFF", 1.8)
    B.area("gold", (3.4, 4.5, 1.2), (0, 0, 0), 1500, "#FFB868", 2.4)
    B.area("key", (-1.6, -4.0, 2.6), (0, 0, 0), 260, ctx.col("key", "#FFE3C4"), 1.6)
    B.area("fill", (2.5, -3.0, -0.4), (0, 0, 0), 60, ctx.col("fill", "#2A3B66"), 3.0)
    if ctx.native:
        B.animate(piv, "location", (0, 0, -0.05), (0, 0, 0.07), 1, ctx.frames)
        B.animate(piv, "rotation_euler", (R(-1.5), R(-3), R(1.5)), (R(1.5), R(3), R(-1.5)), 1, ctx.frames)
    glare = _glare_dict([bs["shadow"], bg["shadow"]], 0.5, 1.0, 0.3)
    return {"camera": cam, "target": tgt, "subject": (0, 0, 0), "move_scale": 4.0, "glare": glare,
            "jitter_scale": 0.4, "light_jitter_scale": 0.3}
