"""Interior / prop scenes for "What If Lab": bedroom, clock, brain, gauge, kitchen (Cycles, bpy).

All scenes return the blender_job contract dict: camera, target, subject, move_scale, glare (+ optional
jitter_scale, light_jitter_scale, exposure).  Deterministic (ctx.rng only).  Max comes from character.build_max
when it imports, otherwise a stand-in (capsule + sphere) is used.
"""
import math, os

import bpy
from mathutils import Vector, noise as mnoise

from factory.scenes import base as B

R = math.radians
_FONT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets", "fonts")
FONT_BLACK = os.path.join(_FONT_DIR, "InterDisplay-Black.otf")
FONT_BOLD = os.path.join(_FONT_DIR, "Inter-Bold.otf")


# =============================================================== generic helpers
def _smooth(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a) if b != a else 0.0))
    return t * t * (3 - 2 * t)


def _mesh_obj(name, verts, faces, mat=None, smooth=False):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    ob = bpy.data.objects.new(name, me)
    B.coll().objects.link(ob)
    if mat is not None:
        me.materials.append(mat)
    if smooth:
        me.shade_smooth()
    return ob


def _grid(name, origin, u, v, step, mat, inward=None, hole=None, z_fn=None, smooth=False):
    """Planar grid from origin spanned by vectors u,v (lengths = extents). hole=(a0,a1,b0,b1) in metres removes quads.
    z_fn(a,b)->offset along the normal (for blankets/curtains)."""
    u, v, o = Vector(u), Vector(v), Vector(origin)
    nu, nv = max(1, round(u.length / step)), max(1, round(v.length / step))
    un, vn = u.normalized(), v.normalized()
    n = un.cross(vn)
    verts = []
    for j in range(nv + 1):
        for i in range(nu + 1):
            a, b = u.length * i / nu, v.length * j / nv
            p = o + un * a + vn * b
            if z_fn:
                p = p + n * z_fn(a, b)
            verts.append(tuple(p))
    flip = inward is not None and n.dot(Vector(inward)) < 0
    faces = []
    for j in range(nv):
        for i in range(nu):
            a, b = u.length * (i + 0.5) / nu, v.length * (j + 0.5) / nv
            if hole and hole[0] < a < hole[1] and hole[2] < b < hole[3]:
                continue
            f = (j * (nu + 1) + i, j * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i)
            faces.append(tuple(reversed(f)) if flip else f)
    return _mesh_obj(name, verts, faces, mat, smooth)


def _box(name, loc, size, m, bevel=0.0, rot=(0, 0, 0)):
    return B.cube(name, loc, size, m, bevel=bevel, rot=rot)


def _red(ctx, k=1.0):
    r, g, b = B.hexc(ctx.col("danger", "#FF4D4D"))
    return (min(1, r * k), g * 0.28 * k, b * 0.22 * k)


def _hide_shadow(o):
    o.visible_shadow = False
    return o


def _set_emit_strength(mat, s):
    for n in mat.node_tree.nodes:
        if n.type == 'EMISSION':
            n.inputs["Strength"].default_value = s


def _emit_node(mat):
    for n in mat.node_tree.nodes:
        if n.type == 'EMISSION':
            return n


def _unit_dir(az, el):
    az, el = R(az), R(el)
    return Vector((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el)))


# =============================================================== character hook
def _standin(ctx, pose="lie", loc=(0, 0, 0), rot_z=0.0, **kw):
    root = B.empty("max_root", loc)
    body, caps = B.capsule("max_body", (0, 0.0, 0.2), (0, 0.0, 1.2), 0.2, B.pbr("standin", ctx.col("skin"), rough=0.6))
    head = B.sphere("max_head", (0, 0, 1.4), 0.12, B.pbr("standin_h", ctx.col("skin"), rough=0.5))
    for o in [body, head] + caps:
        B.parent(o, root)
    if pose == "lie":
        root.rotation_euler = (R(-90), 0, R(rot_z))
    else:
        root.rotation_euler = (0, 0, R(rot_z))
    return {"root": root, "head": head, "eyes": None, "chest": body, "feet": root, "height": 1.5}


def _max(ctx, **kw):
    try:
        from factory.scenes import character as CH
        return CH.build_max(ctx, **kw)
    except Exception as e:  # noqa
        print("interior: using stand-in Max (%s)" % e)
        return _standin(ctx, **kw)


# =============================================================== 7-segment digits (in-world)
_SEG = {"0": "abcdef", "1": "bc", "2": "abged", "3": "abgcd", "4": "fgbc", "5": "afgcd", "6": "afgedc",
        "7": "abc", "8": "abcdefg", "9": "abfgcd"}


def _hexseg(cx, cz, L, t, horizontal):
    h = t / 2
    if horizontal:
        return [(cx - L / 2, cz), (cx - L / 2 + h, cz + h), (cx + L / 2 - h, cz + h), (cx + L / 2, cz),
                (cx + L / 2 - h, cz - h), (cx - L / 2 + h, cz - h)]
    return [(cx, cz + L / 2), (cx + h, cz + L / 2 - h), (cx + h, cz - L / 2 + h), (cx, cz - L / 2),
            (cx - h, cz - L / 2 + h), (cx - h, cz + L / 2 - h)]


def seg_polys(text, h, ghost=False):
    """Return (polys, width). polys are 2D (x, z) hexagons laid left->right, z in 0..h."""
    w = h * 0.52
    t = h * 0.15
    gap = t * 0.18
    adv = w + h * 0.20
    polys, x = [], 0.0
    for ch in text:
        if ch == ":":
            cw = t * 1.2
            for zc in (h * 0.32, h * 0.68):
                s = t * 0.62
                polys.append([(x + cw / 2 - s / 2, zc - s / 2), (x + cw / 2 + s / 2, zc - s / 2),
                              (x + cw / 2 + s / 2, zc + s / 2), (x + cw / 2 - s / 2, zc + s / 2)])
            x += cw + h * 0.20
            continue
        if ch == " ":
            x += adv
            continue
        segs = "abcdefg" if ghost else _SEG.get(ch, "")
        Lh, Lv = w - t - 2 * gap, h / 2 - t - 2 * gap
        spec = {"a": (x + w / 2, h - t / 2, Lh, True), "g": (x + w / 2, h / 2, Lh, True), "d": (x + w / 2, t / 2, Lh, True),
                "f": (x + t / 2, h * 0.75 - t / 4, Lv, False), "b": (x + w - t / 2, h * 0.75 - t / 4, Lv, False),
                "e": (x + t / 2, h * 0.25 + t / 4, Lv, False), "c": (x + w - t / 2, h * 0.25 + t / 4, Lv, False)}
        for sname in segs:
            cx, cz, L, hor = spec[sname]
            polys.append(_hexseg(cx, cz, L, t, hor))
        x += adv
    width = x - h * 0.20
    return polys, width


def seg_object(name, text, h, mat, depth=0.006, ghost=False, slant=0.10, loc=(0, 0, 0), centered=True):
    polys, width = seg_polys(text, h, ghost)
    ox = -width / 2 if centered else 0.0
    verts, faces = [], []
    for p in polys:
        base = len(verts)
        n = len(p)
        for (x, z) in p:
            verts.append((x + ox + (z - h / 2) * slant, 0.0, z - h / 2))          # front (towards -Y camera)
        for (x, z) in p:
            verts.append((x + ox + (z - h / 2) * slant, depth, z - h / 2))        # back
        faces.append(tuple(range(base, base + n)))
        faces.append(tuple(range(base + 2 * n - 1, base + n - 1, -1)))
        for i in range(n):
            j = (i + 1) % n
            faces.append((base + i, base + n + i, base + n + j, base + j))
    ob = _mesh_obj(name, verts, faces, mat)
    ob.location = loc
    return ob, width


def _seg_mats(ctx, color, strength=14.0):
    lit = B.emit("seg_lit", color, strength)
    ghost = B.emit("seg_ghost", color, strength * 0.012)
    return lit, ghost


def build_clock(ctx, text, loc, scale=1.0, glitch=False, strength=14.0, brand=True):
    """Bedside digital clock facing -Y. loc = centre of the front face bottom (on the nightstand top, centre). Returns dict."""
    s = scale
    h = 0.045 * s
    polys, tw = seg_polys(text, h)
    W, D, H = tw + 0.07 * s, 0.085 * s, h + 0.05 * s
    red = _red(ctx)
    cx, cy, cz = loc
    # housing: glossy black plastic
    plastic = B.pbr("clock_plastic", "#0C0D10", rough=0.18, coat=0.8, coat_rough=0.04, bump=0.02, bump_scale=300,
                    spec=0.6, rough_var=0.06, color_var=0.15)
    body = _box("clock_body", (cx, cy + D / 2, cz + H / 2), (W, D, H), plastic, bevel=0.012 * s)
    fy = cy  # front plane
    lip = B.pbr("clock_lip", "#16181D", rough=0.3, coat=0.5, bump=0.02, bump_scale=200)
    lw = 0.008 * s
    for nm, l, sz in (("t", (cx, fy - 0.003 * s, cz + H - 0.012 * s), (W - 0.006 * s, 0.012 * s, lw)),
                      ("b", (cx, fy - 0.003 * s, cz + 0.012 * s), (W - 0.006 * s, 0.012 * s, lw)),
                      ("l", (cx - W / 2 + 0.012 * s, fy - 0.003 * s, cz + H / 2), (lw, 0.012 * s, H - 0.012 * s)),
                      ("r", (cx + W / 2 - 0.012 * s, fy - 0.003 * s, cz + H / 2), (lw, 0.012 * s, H - 0.012 * s))):
        _box("clock_lip_" + nm, l, sz, lip, bevel=0.002 * s)
    # smoked glass window
    smoke = B.glass("clock_glass", "#9A9AA2", rough=0.02, thin=True)
    gl = _hide_shadow(B.plane("clock_pane", (cx, fy - 0.0105 * s, cz + H / 2), 1.0, smoke, rot=(90, 0, 0)))
    gl.scale = (W - 0.02 * s, H - 0.02 * s, 1)
    # buttons on top
    for i, bx in enumerate((-0.3, -0.12, 0.06)):
        B.cylinder("clock_btn%d" % i, (cx + bx * W * 0.8, cy + D * 0.5, cz + H + 0.003 * s), r=0.011 * s, depth=0.008 * s,
                   m=B.pbr("clock_btn", "#2A2C33", rough=0.4, coat=0.3))
    # digits
    lit, ghost = _seg_mats(ctx, red, strength)
    zc = cz + H / 2
    dly = fy - 0.0075 * s
    gh, _ = seg_object("clock_ghost", _ghost_text(text), h, ghost, depth=0.004 * s, loc=(cx, dly + 0.0005 * s, zc), ghost=True)
    d, _ = seg_object("clock_digits", text, h, lit, depth=0.006 * s, loc=(cx, dly, zc))
    out = {"digits": d, "ghost": gh, "lit": lit, "W": W, "H": H, "D": D, "front": (cx, fy, zc), "red": red, "h": h, "tw": tw,
           "split": []}
    if glitch:
        cy_ = (0.10, 0.9, 1.0)
        for nm, off, col in (("cyan", -1, (0.05, 0.9, 1.0)), ("red2", 1, (1.0, 0.1, 0.1))):
            m = B.emit("seg_" + nm, col, strength * 0.45)
            o, _ = seg_object("clock_" + nm, text, h, m, depth=0.006 * s, loc=(cx + off * 0.0022 * s, dly - 0.0015 * s, zc))
            out["split"].append((o, m, off))
    return out


def _ghost_text(text):
    return "".join(":" if c == ":" else ("8" if c.strip() else " ") for c in text)


def _animate_glitch(ctx, ck, text_digits_obj=None):
    """Flicker + RGB-split jitter over ctx.frames (native only)."""
    if not ctx.native:
        return
    n = ctx.frames
    rng = ctx.rng
    f = 1
    lit = ck["lit"]
    en = _emit_node(lit)
    base = en.inputs["Strength"].default_value
    while f <= n:
        v = base * (rng.choice([0.05, 0.3, 1.0, 1.0, 1.0, 0.6]) if rng.random() < 0.35 else 1.0)
        en.inputs["Strength"].default_value = v
        en.inputs["Strength"].keyframe_insert("default_value", frame=f)
        for (o, m, off) in ck["split"]:
            amp = rng.choice([0.0015, 0.003, 0.006, 0.009]) * ck["h"] / 0.045
            o.location.x = ck["front"][0] + off * amp
            o.location.z = ck["front"][2] + rng.uniform(-0.0015, 0.0015)
            o.keyframe_insert("location", frame=f)
            e2 = _emit_node(m)
            e2.inputs["Strength"].default_value = base * 0.45 * (v / base) * rng.choice([0.5, 1.0, 1.2])
            e2.inputs["Strength"].keyframe_insert("default_value", frame=f)
        f += rng.choice([1, 2, 3, 4, 6])
    _linear(ck["digits"]); [_linear(o) for o, m, off in ck["split"]]
    for mat in [lit] + [m for o, m, off in ck["split"]]:
        _linear_mat(mat)


def _linear(obj):
    ad = obj.animation_data
    if ad and ad.action:
        B._set_interp(ad.action, 'CONSTANT')


def _linear_mat(mat):
    ad = mat.node_tree.animation_data
    if ad and ad.action:
        B._set_interp(ad.action, 'CONSTANT')


# =============================================================== bedroom pieces
X0, X1, Y0, Y1, ZH = -1.9, 1.9, -1.2, 3.7, 2.7
BX = 0.15                   # bed centre x
WIN = (0.3, 1.1, 0.9, 2.2)  # back-wall window rect (u from X0, v from floor)
DOOR = (1.8, 2.7, 0.0, 2.1)  # front-wall door rect


def _wall_mat(ctx, mood, time, name="wall"):
    if mood == "hallucination":
        m = B.pbr(name, "#7A6A9A", rough=0.75, bump=0.06, bump_scale=60, color_var=0.05, coords="Object")
        nt = m.node_tree
        b = nt.nodes[m["bsdf"]]
        tc = B.N(nt, "ShaderNodeTexCoord", (-1100, 400))
        mp = B.N(nt, "ShaderNodeMapping", (-900, 400), Scale=(0.9, 0.9, 0.9))
        B.L(nt, tc.outputs["Object"], mp.inputs["Vector"])
        nz = B.N(nt, "ShaderNodeTexNoise", (-700, 400), Scale=1.3, Detail=4.0, Roughness=0.55, Distortion=1.2)
        nz.noise_dimensions = '4D'
        B.L(nt, mp.outputs[0], nz.inputs["Vector"])
        cr = nt.nodes.new("ShaderNodeValToRGB")
        cr.location = (-450, 400)
        els = cr.color_ramp.elements
        els[0].position = 0.38; els[0].color = (*B.hexc("#5B2F8F"), 1)
        els[1].position = 0.62; els[1].color = (*B.hexc("#8CD04A"), 1)
        e3 = els.new(0.5); e3.color = (*B.hexc("#2F8C7A"), 1)
        B.L(nt, nz.outputs["Fac"], cr.inputs["Fac"])
        B.L(nt, cr.outputs["Color"], b.inputs["Base Color"])
        b.inputs["Emission Color"].default_value = (0.5, 0.2, 0.7, 1)
        B.L(nt, cr.outputs["Color"], b.inputs["Emission Color"])
        b.inputs["Emission Strength"].default_value = 0.035
        m["noise"] = nz.name
        return m
    if time == "dawn":
        return B.pbr(name, "#E9D5BA", rough=0.85, bump=0.05, bump_scale=140, color_var=0.04)
    return B.pbr(name, "#7C8BAA", rough=0.85, bump=0.05, bump_scale=140, color_var=0.04)


def _poster_mat(i, c1, c2, c3):
    m, nt, o = B._new_mat("poster%d" % i)
    b = B.N(nt, "ShaderNodeBsdfPrincipled", (300, 0), Roughness=0.55)
    tc = B.N(nt, "ShaderNodeTexCoord", (-900, 0))
    sep = B.N(nt, "ShaderNodeSeparateXYZ", (-700, 0))
    B.L(nt, tc.outputs["UV"], sep.inputs[0])
    g = nt.nodes.new("ShaderNodeValToRGB"); g.location = (-450, 150)
    g.color_ramp.elements[0].color = (*B.hexc(c1), 1)
    g.color_ramp.elements[1].color = (*B.hexc(c2), 1)
    B.L(nt, sep.outputs["Y"], g.inputs["Fac"])
    # disc
    vs = B.N(nt, "ShaderNodeVectorMath", (-700, -250), a_operation='SUBTRACT')
    vs.inputs[1].default_value = (0.5, 0.42, 0)
    B.L(nt, tc.outputs["UV"], vs.inputs[0])
    ln = B.N(nt, "ShaderNodeVectorMath", (-500, -250), a_operation='LENGTH')
    B.L(nt, vs.outputs[0], ln.inputs[0])
    mr = B.N(nt, "ShaderNodeMapRange", (-300, -250), From_Min=0.2, From_Max=0.215, To_Min=1.0, To_Max=0.0)
    B.L(nt, ln.outputs["Value"], mr.inputs["Value"])
    mix = B.N(nt, "ShaderNodeMix", (-50, 0), a_data_type='RGBA')
    B.L(nt, mr.outputs[0], mix.inputs["Factor"])
    B.L(nt, g.outputs["Color"], mix.inputs[6])
    mix.inputs[7].default_value = (*B.hexc(c3), 1)
    B.L(nt, mix.outputs[2], b.inputs["Base Color"])
    B.L(nt, b.outputs[0], o.inputs["Surface"])
    return m


def _rug_mat(c1, c2):
    m, nt, o = B._new_mat("rug")
    b = B.N(nt, "ShaderNodeBsdfPrincipled", (300, 0), Roughness=0.95)
    b.inputs["Sheen Weight"].default_value = 0.5
    tc = B.N(nt, "ShaderNodeTexCoord", (-900, 0))
    wv = B.N(nt, "ShaderNodeTexWave", (-600, 100), Scale=3.5, Distortion=2.5, Detail=2.0)
    wv.wave_type = 'BANDS'
    wv.bands_direction = 'X'
    B.L(nt, tc.outputs["Object"], wv.inputs["Vector"])
    cr = nt.nodes.new("ShaderNodeValToRGB"); cr.location = (-350, 100)
    cr.color_ramp.elements[0].color = (*B.hexc(c1), 1)
    cr.color_ramp.elements[1].color = (*B.hexc(c2), 1)
    cr.color_ramp.interpolation = 'EASE'
    B.L(nt, wv.outputs["Fac"], cr.inputs["Fac"])
    B.L(nt, cr.outputs["Color"], b.inputs["Base Color"])
    nz = B.N(nt, "ShaderNodeTexNoise", (-600, -200), Scale=260.0, Detail=3.0)
    B.L(nt, tc.outputs["Object"], nz.inputs["Vector"])
    bp = B.N(nt, "ShaderNodeBump", (0, -250), Strength=0.6, Distance=0.01)
    B.L(nt, nz.outputs["Fac"], bp.inputs["Height"])
    B.L(nt, bp.outputs[0], b.inputs["Normal"])
    B.L(nt, b.outputs[0], o.inputs["Surface"])
    return m


def _skyline_mat(night=True):
    m, nt, o = B._new_mat("skyline")
    tc = B.N(nt, "ShaderNodeTexCoord", (-900, 0))
    mp = B.N(nt, "ShaderNodeMapping", (-700, 0), Scale=(90.0, 90.0, 90.0))
    B.L(nt, tc.outputs["Object"], mp.inputs["Vector"])
    ck = B.N(nt, "ShaderNodeTexChecker", (-450, 100), Scale=1.0)
    B.L(nt, mp.outputs[0], ck.inputs["Vector"])
    vo = B.N(nt, "ShaderNodeTexVoronoi", (-450, -150), Scale=1.0)
    B.L(nt, mp.outputs[0], vo.inputs["Vector"])
    vo.feature = 'F1'
    sep = B.N(nt, "ShaderNodeSeparateColor", (-250, -150))
    B.L(nt, vo.outputs["Color"], sep.inputs[0])
    th = B.N(nt, "ShaderNodeMath", (-50, -150), a_operation='GREATER_THAN')
    th.inputs[1].default_value = 0.9
    B.L(nt, sep.outputs[0], th.inputs[0])
    mu = B.N(nt, "ShaderNodeMath", (150, -50), a_operation='MULTIPLY')
    B.L(nt, th.outputs[0], mu.inputs[0]); B.L(nt, ck.outputs["Fac"], mu.inputs[1])
    em = B.N(nt, "ShaderNodeEmission", (350, -100), Strength=3.0)
    em.inputs["Color"].default_value = (1.0, 0.72, 0.38, 1)
    tr = B.N(nt, "ShaderNodeBsdfDiffuse", (350, 100))
    tr.inputs["Color"].default_value = (*B.hexc("#0A1022"), 1)
    mx = B.N(nt, "ShaderNodeMixShader", (600, 0))
    B.L(nt, mu.outputs[0], mx.inputs["Fac"]); B.L(nt, tr.outputs[0], mx.inputs[1]); B.L(nt, em.outputs[0], mx.inputs[2])
    B.L(nt, mx.outputs[0], o.inputs["Surface"])
    return m


def _build_walls(ctx, mood, time, warp, hall=True):
    wm = _wall_mat(ctx, mood, time)
    step = 0.05 if warp > 0 else 0.1
    L = []
    L.append(_grid("wall_back", (X0, Y1, 0), (X1 - X0, 0, 0), (0, 0, ZH), step, wm, (0, -1, 0), hole=WIN))
    L.append(_grid("wall_front", (X0, Y0, 0), (X1 - X0, 0, 0), (0, 0, ZH), step, wm, (0, 1, 0), hole=DOOR))
    L.append(_grid("wall_left", (X0, Y0, 0), (0, Y1 - Y0, 0), (0, 0, ZH), step, wm, (1, 0, 0)))
    L.append(_grid("wall_right", (X1, Y0, 0), (0, Y1 - Y0, 0), (0, 0, ZH), step, wm, (-1, 0, 0)))
    cm = B.pbr("ceiling", "#D8D8DE" if mood != "hallucination" else "#7A6A9A", rough=0.9, bump=0.03, bump_scale=100, color_var=0.03)
    if mood == "hallucination":
        cm = wm
    L.append(_grid("ceiling", (X0, Y0, ZH), (X1 - X0, 0, 0), (0, Y1 - Y0, 0), step, cm, (0, 0, -1)))
    if warp > 0:
        _breathe(ctx, L, warp, wm)
    # baseboards (skip door opening)
    bb = B.pbr("baseboard", "#F0EEE8", rough=0.5, bump=0.02, bump_scale=60)
    _box("bb_back", ((X0 + X1) / 2, Y1 - 0.01, 0.05), (X1 - X0, 0.02, 0.1), bb, bevel=0.004)
    _box("bb_left", (X0 + 0.01, (Y0 + Y1) / 2, 0.05), (0.02, Y1 - Y0, 0.1), bb, bevel=0.004)
    _box("bb_right", (X1 - 0.01, (Y0 + Y1) / 2, 0.05), (0.02, Y1 - Y0, 0.1), bb, bevel=0.004)
    _box("bb_front_l", ((X0 - 0.1) / 2 + 0.0, Y0 + 0.01, 0.05), (-0.1 - X0, 0.02, 0.1), bb, bevel=0.004)
    _box("bb_front_r", ((0.8 + X1) / 2, Y0 + 0.01, 0.05), (X1 - 0.8, 0.02, 0.1), bb, bevel=0.004)
    return wm


def _breathe(ctx, walls, warp, wm):
    """Walls/ceiling bulge and breathe: noise displacement drifting + radial wave."""
    for o in walls:
        tex = bpy.data.textures.new(o.name + "_tex", 'CLOUDS')
        tex.noise_scale = 0.9
        tex.noise_depth = 2
        e = B.empty(o.name + "_texctl", (0, 0, 0))
        d = o.modifiers.new("breathe", 'DISPLACE')
        d.texture = tex
        d.direction = 'NORMAL'
        d.strength = 0.34 * warp
        d.mid_level = 0.45
        d.texture_coords = 'OBJECT'
        d.texture_coords_object = e
        if ctx.native:
            B.animate(e, "location", (0, 0, 0), (0.7, 0.3, 0.35), 1, ctx.frames, 'LINEAR')
        else:
            e.location = (0.35, 0.15, 0.1)
        w = o.modifiers.new("wave", 'WAVE')
        w.use_normal = True
        w.use_normal_x = w.use_normal_y = w.use_normal_z = True
        w.use_x = w.use_y = True
        w.height = 0.07 * warp
        w.width = 0.9
        w.narrowness = 1.8
        w.speed = 0.012
        w.time_offset = 0
        w.start_position_x = 0.0
        w.start_position_y = 0.0
        w.falloff_radius = 0.0
        w.use_cyclic = True
    # animate the colour noise of the walls
    if ctx.native and "noise" in wm:
        nz = wm.node_tree.nodes[wm["noise"]]
        B.socket_animate(nz.inputs["W"], 0.0, 1.8, 1, ctx.frames, wm)
        B._set_interp(wm.node_tree.animation_data.action, 'LINEAR')


def _build_floor(ctx, time, mood):
    wm = B.wood("floor_wood", color="#9A6A40" if time == "dawn" else "#7A5232", dark="#4A2E1A", scale=2.2, rough=0.38)
    n = 20
    pw = (X1 - X0) / n
    rng = ctx.rng
    for i in range(n):
        x = X0 + pw * (i + 0.5)
        cut = rng.uniform(1.6, 3.3)
        segs = [(Y0, Y0 + cut), (Y0 + cut, Y1)]
        for k, (a, b) in enumerate(segs):
            _box("plank_%d_%d" % (i, k), (x, (a + b) / 2, 0.0), (pw - 0.004, b - a - 0.004, 0.03), wm, bevel=0.002)


def _build_window(ctx, time, mood):
    frame = B.pbr("win_frame", "#F2F0EA", rough=0.4, bump=0.02, bump_scale=80)
    wx, wy = (X0 + (WIN[0] + WIN[1]) / 2), Y1
    ww, wz0, wz1 = WIN[1] - WIN[0], WIN[2], WIN[3]
    t, d = 0.05, 0.10
    zc = (wz0 + wz1) / 2
    _box("wf_l", (wx - ww / 2 + t / 2, wy - 0.05, zc), (t, d, wz1 - wz0), frame, bevel=0.004)
    _box("wf_r", (wx + ww / 2 - t / 2, wy - 0.05, zc), (t, d, wz1 - wz0), frame, bevel=0.004)
    _box("wf_t", (wx, wy - 0.05, wz1 - t / 2), (ww, d, t), frame, bevel=0.004)
    _box("wf_b", (wx, wy - 0.05, wz0 + t / 2), (ww, d, t), frame, bevel=0.004)
    _box("wf_m", (wx, wy - 0.05, zc), (t * 0.6, d * 0.6, wz1 - wz0), frame, bevel=0.003)
    _box("wf_h", (wx, wy - 0.05, zc + 0.1), (ww, d * 0.6, t * 0.6), frame, bevel=0.003)
    _box("sill", (wx, wy - 0.12, wz0 - 0.01), (ww + 0.2, 0.2, 0.04), frame, bevel=0.008)
    # curtains
    cc = "#C9B8A0" if time == "dawn" else "#8A7F8F"
    cm = B.fabric("curtain", cc, sheen=0.6, weave=260, rough=0.9)

    def fold(a0, a1):
        def f(a, b):
            return 0.035 * math.sin(a * 2 * math.pi / 0.16 + 0.8) * (0.6 + 0.4 * math.sin(b * 2.1)) + 0.02 * a
        return f

    for nm, x0, w in (("L", wx - ww / 2 - 0.45, 0.45), ("R", wx + ww / 2, 0.45)):
        o = _grid("curtain" + nm, (x0, wy - 0.17, 2.4), (w, 0, 0), (0, 0, -2.3), 0.025, cm, None, z_fn=lambda a, b, w=w: 0.0, smooth=True)
        # fold geometry (offset along y)
        me = o.data
        for v in me.vertices:
            a = v.co.x - x0
            v.co.y -= 0.03 * math.sin(a * 2 * math.pi / 0.14) * (0.8 + 0.3 * math.sin(v.co.z * 1.7))
        me.update()
        so = o.modifiers.new("solid", 'SOLIDIFY'); so.thickness = 0.01
        o.visible_shadow = False
    B.cylinder("curtain_rod", (wx, wy - 0.17, 2.43), r=0.012, depth=ww + 1.3, m=B.metal("rod", "#2B2B30", 0.4), rot=(0, 90, 0))
    # outside: skyline + sky
    if True:
        sk = B.plane("skyline", (wx + 3.0, Y1 + 25, 8), 70, _skyline_mat(), rot=(90, 0, 0))
        sk.scale = (1.0, 0.25, 1.0)
        sk.location = (wx + 3, Y1 + 28, 6.2)
        sk.visible_shadow = False
        for i in range(7):
            bx = wx - 21 + i * 7 + ctx.rng.uniform(-1, 1)
            h = ctx.rng.uniform(5, 11)
            b = _box("bld%d" % i, (bx, Y1 + 24 + ctx.rng.uniform(-3, 3), h / 2 - 1.5), (ctx.rng.uniform(3.5, 5.5), 3.0, h), _skyline_mat())
            b.visible_shadow = False


def _build_bed(ctx, time, has_body, rng, blanket_col="#2E7C86"):
    wood_m = B.wood("bed_wood", color="#8A5A34", dark="#4A2C18", scale=2.0, rough=0.4)
    top = 0.52
    bw, by0, by1 = 1.5, 1.55, 3.64
    cy = (by0 + by1) / 2
    _box("bed_base", (BX, cy, 0.30), (bw, by1 - by0, 0.22), wood_m, bevel=0.015)
    for sx in (-1, 1):
        for sy in (by0 + 0.05, by1 - 0.05):
            _box("bed_leg", (BX + sx * (bw / 2 - 0.04), sy, 0.1), (0.07, 0.07, 0.2), wood_m, bevel=0.01)
    _box("headboard", (BX, by1 - 0.03, 0.78), (bw + 0.06, 0.07, 1.08), wood_m, bevel=0.02)
    _box("footboard", (BX, by0 + 0.02, 0.44), (bw + 0.02, 0.05, 0.34), wood_m, bevel=0.015)
    sheet = B.fabric("sheet", "#E9E2D2", sheet := 0.5, 300, 0.85) if False else B.fabric("sheet", "#E9E2D2", 0.5, 300, 0.85)
    _box("mattress", (BX, cy, 0.41), (bw - 0.1, by1 - by0 - 0.1, 0.22), sheet, bevel=0.045)
    # pillows
    pm = B.fabric("pillow", "#F1ECE0", 0.7, 260, 0.85)
    pm2 = B.fabric("pillow2", "#D98A4E", 0.7, 260, 0.85)
    for nm, loc, sz, rz, m in (("pillow1", (BX, 3.30, top + 0.055), (0.66, 0.42, 0.13), 0, pm),
                               ("pillow2", (BX + 0.50, 3.45, top + 0.07), (0.45, 0.30, 0.14), 8, pm2),
                               ("pillow3", (BX - 0.50, 3.43, top + 0.07), (0.45, 0.30, 0.14), -6, pm)):
        p = B.cube(nm, loc, sz, m, bevel=0.06, rot=(0, 0, rz))
        s = p.modifiers.new("sub", 'SUBSURF'); s.levels = s.render_levels = 2
        # soften
        B.displace(p, 0.012, 0.15, subdiv=0)
    # blanket with body lumps
    bm = B.fabric("blanket", blanket_col, 0.9, 220, 0.88)
    y_a, y_b = 1.62, 2.92
    wx = 1.8
    seed = rng.uniform(0, 100)

    def zf(a, b):
        x = BX - wx / 2 + a
        y = y_a + b
        dx = x - BX
        ad = abs(dx)
        z = 0.025 + 0.012 * mnoise.noise((x * 5 + seed, y * 5, 1.0))
        t = max(0.0, ad - 0.68) / 0.22
        z -= 0.34 * (t ** 0.75)
        if has_body:
            prof = 0.255 + 0.015 * _smooth(1.6, 2.0, y) - 0.02 * _smooth(2.3, 2.0, y) * 0.0
            lw = _smooth(2.55, 2.1, y)                       # slightly narrower over the legs
            sig = 0.20 + 0.07 * (1 - lw)
            z += prof * math.exp(-(dx / sig) ** 4 * 0.5) * (1.0 - 0.08 * math.cos((y - 2.0) * 9) * lw)
            z *= 1.0 - 0.9 * _smooth(1.62, 1.72, -y + 3.4) * 0.0
        else:
            z += 0.045 * mnoise.fractal((x * 2.2 + seed, y * 2.2, 3.0), 0.5, 2.0, 3) + 0.04 * math.exp(-((dx + 0.3) / 0.25) ** 2) * _smooth(2.0, 2.6, y)
        # folded cuff at the top edge
        z += 0.035 * math.exp(-((y - (y_b - 0.045)) / 0.05) ** 2) * (1 if y < y_b else 0)
        # foot end drapes
        z -= 0.2 * _smooth(1.72, 1.62, y)
        z += 0.012 * mnoise.noise((x * 14, y * 14, seed))
        return max(z, -0.2)

    bl = _grid("blanket", (BX - wx / 2, y_a, top), (wx, 0, 0), (0, y_b - y_a, 0), 0.03, bm, None, z_fn=zf, smooth=True)
    so = bl.modifiers.new("solid", 'SOLIDIFY'); so.thickness = 0.035; so.offset = 1
    sb = bl.modifiers.new("sub", 'SUBSURF'); sb.levels = sb.render_levels = 1
    return {"top": top, "pillow": (BX, 3.28, top + 0.15), "cy": cy}


def _nightstand(ctx, time, mood, clock_text, glitch=False, big=1.0):
    wood_m = B.wood("ns_wood", color="#9A6B40", dark="#5A381E", scale=2.2, rough=0.35)
    nx, ny = 1.22, 3.42
    _box("ns_top", (nx, ny, 0.545), (0.48, 0.42, 0.04), wood_m, bevel=0.01)
    _box("ns_body", (nx, ny, 0.30), (0.44, 0.38, 0.46), wood_m, bevel=0.008)
    _box("ns_drawer", (nx, ny - 0.195, 0.38), (0.38, 0.015, 0.16), B.wood("ns_dr", "#A87848", "#6A4426", 2.4, 0.35), bevel=0.006)
    B.sphere("ns_knob", (nx, ny - 0.215, 0.38), 0.014, B.metal("knob", "#C9A24A", 0.25), segs=24, rings=12)
    B.cylinder("ns_leg", (nx, ny, 0.04), r=0.0, depth=0.0) if False else None
    top = 0.565
    out = {"top": top, "nx": nx, "ny": ny}
    if clock_text is not None:
        ck = build_clock(ctx, clock_text, (nx - 0.02, ny - 0.15, top), 1.0 * big, glitch)
        out["clock"] = ck
    return out


def _lamp(ctx, time, loc, on_power):
    x, y, z = loc
    B.cylinder("lamp_base", (x, y, z + 0.02), r=0.05, depth=0.04, m=B.pbr("lamp_base", "#C9B58A", rough=0.3, metal=0.8))
    B.cylinder("lamp_stem", (x, y, z + 0.16), r=0.01, depth=0.28, m=B.pbr("lamp_stem", "#C9B58A", rough=0.3, metal=0.8))
    sh = B.pbr("lampshade", "#F0D9B0", rough=0.9, emission="#FFB45A", emit=on_power, transmission=0.0)
    B.cone("lamp_shade", (x, y, z + 0.37), r1=0.11, r2=0.075, depth=0.15, m=sh)
    if on_power > 0:
        B.point("lamp_light", (x, y, z + 0.36), energy=on_power * 5.0, color="#FFA855", radius=0.06)


def _plant(ctx, loc, scale=1.0):
    x, y, z = loc
    pot = B.pbr("pot", "#D8C8B0", rough=0.55, bump=0.08, bump_scale=80, coat=0.2)
    B.cone("pot", (x, y, z + 0.17 * scale), r1=0.11 * scale, r2=0.15 * scale, depth=0.34 * scale, m=pot)
    soil = B.pbr("soil", "#241810", rough=0.95, bump=0.4, bump_scale=200)
    B.cylinder("soil", (x, y, z + 0.33 * scale), r=0.145 * scale, depth=0.02, m=soil)
    leaf = B.pbr("leaf", "#2E7A3A", rough=0.4, sss=0.4, sss_radius=(0.4, 0.8, 0.2), sss_scale=0.02, bump=0.1, bump_scale=60,
                 spec=0.6)
    rng = ctx.rng
    for i in range(16):
        az = rng.uniform(0, 360)
        tilt = rng.uniform(20, 55)
        h = rng.uniform(0.28, 0.5) * scale
        o = B.sphere("leaf%d" % i, (x + math.cos(R(az)) * 0.05 * scale, y + math.sin(R(az)) * 0.05 * scale, z + 0.36 * scale + h * 0.4),
                     1.0, leaf, segs=24, rings=12, scale=(0.05 * scale, 0.012 * scale, h * 0.5))
        o.rotation_euler = (R(-tilt) * math.sin(R(az)) * 0 + R(tilt) * math.cos(R(az)), R(tilt) * math.sin(R(az)), R(az))
        o.rotation_euler = (math.sin(R(az)) * R(-tilt), math.cos(R(az)) * R(tilt), 0)
        o.location = (x + math.cos(R(az)) * (0.04 + h * 0.35 * math.sin(R(tilt))), y + math.sin(R(az)) * (0.04 + h * 0.35 * math.sin(R(tilt))),
                      z + 0.36 * scale + h * 0.45 * math.cos(R(tilt)))


def _desk(ctx, time, mood):
    wood_m = B.wood("desk_wood", color="#B98A5A", dark="#7A5230", scale=2.0, rough=0.4)
    dx, dy = -1.34, 3.35
    _box("desk_top", (dx, dy, 0.74), (1.1, 0.6, 0.04), wood_m, bevel=0.01)
    for sx in (-1, 1):
        _box("desk_leg", (dx + sx * 0.5, dy + 0.25, 0.36), (0.04, 0.04, 0.72), B.metal("deskleg", "#1E2024", 0.4), bevel=0.004)
        _box("desk_leg2", (dx + sx * 0.5, dy - 0.25, 0.36), (0.04, 0.04, 0.72), B.metal("deskleg", "#1E2024", 0.4), bevel=0.004)
    # laptop
    al = B.metal("laptop_al", "#B8BCC4", 0.3)
    lx, ly, lz = dx + 0.05, dy + 0.02, 0.76
    _box("lap_base", (lx, ly, lz + 0.006), (0.32, 0.22, 0.012), al, bevel=0.004)
    scr_col = (0.55, 0.85, 1.0) if time == "night" else (0.9, 0.95, 1.0)
    # lid (opened ~105 deg), facing -Y toward camera
    ang = 105
    lid = B.empty("lap_lid", (lx, ly + 0.11, lz + 0.012))
    lid.rotation_euler = (R(ang), 0, 0)
    c = _box("lap_lidback", (0, -0.0, 0.0), (0.32, 0.215, 0.008), al, bevel=0.003)
    c.location = (0, 0, 0)
    c.location = (0.0, 0.0, 0.1075)
    B.parent(c, lid, keep=False)
    c.location = (0.0, 0.0, 0.1075)
    scr = B.emit("laptop_screen", scr_col, 2.2 if time == "night" else 1.0)
    sp = B.plane("lap_screen", (0, 0.0, 0.1075), 1.0, scr, rot=(0, 0, 0))
    sp.scale = (0.30, 0.19, 1)
    sp.location = (0, 0.0045, 0.1075)
    sp.rotation_euler = (R(180), 0, 0)
    B.parent(sp, lid, keep=False)
    sp.rotation_euler = (R(180), 0, 0)
    if time == "night":
        B.area("lap_glow", (lx, ly - 0.35, lz + 0.22), (lx, ly - 1.5, lz - 0.1), 7, "#8FD0FF", 0.3, 'RECTANGLE')
    # chair + mug + books
    B.cylinder("mug", (dx + 0.40, dy - 0.12, 0.8), r=0.035, depth=0.09, m=B.pbr("mug", "#E8E0D0", rough=0.2, coat=0.6))
    for i in range(3):
        _box("book%d" % i, (dx - 0.42, dy + 0.1, 0.775 + 0.03 * i), (0.2, 0.15, 0.028), B.pbr("book%d" % i, ["#8A2F2F", "#2F5A8A", "#D8B24A"][i], rough=0.6), bevel=0.002, rot=(0, 0, 4 * i))
    # shelf over desk
    # small desk lamp
    B.cylinder("dlamp_base", (dx - 0.3, dy + 0.2, 0.765), r=0.05, depth=0.02, m=B.pbr("dl", "#222428", rough=0.3, metal=0.8))


def _fairy_lights(ctx, time):
    m = B.emit("fairy", "#FFC47A", 60.0 if time == "night" else 25.0)
    n = 26
    x0, x1, z0 = -1.35, 1.55, 2.28
    for i in range(n):
        t = i / (n - 1)
        x = x0 + (x1 - x0) * t
        z = z0 - 0.18 * math.sin(t * math.pi * 3) ** 2 * 0.8 - 0.07 * math.sin(t * math.pi) * 0.3
        z = z0 - 0.12 * abs(math.sin(t * math.pi * 3))
        B.sphere("fl%d" % i, (x, Y1 - 0.04, z), 0.014, m, segs=12, rings=6)
    # wire
    pts = [(x0 + (x1 - x0) * t / 60, Y1 - 0.045, z0 - 0.12 * abs(math.sin(t / 60 * math.pi * 3))) for t in range(61)]
    cd = bpy.data.curves.new("wire", 'CURVE'); cd.dimensions = '3D'; cd.bevel_depth = 0.0025
    sp = cd.splines.new('POLY'); sp.points.add(len(pts) - 1)
    for p, co in zip(sp.points, pts):
        p.co = (*co, 1)
    ob = bpy.data.objects.new("wire", cd); B.coll().objects.link(ob)
    cd.materials.append(B.pbr("wire", "#1A1A1A", rough=0.5))


def _frames(ctx, time):
    rng = ctx.rng
    fm = B.pbr("pframe", "#1D1D22", rough=0.35, bump=0.02, bump_scale=100)
    specs = [(-0.35, 2.0, 0.34, 0.46, ("#2B3A7A", "#E8A46A", "#F6D58A")),
             (0.25, 2.0, 0.34, 0.46, ("#1F4F5A", "#F29B7A", "#FFF0C9")),
             (0.85, 2.0, 0.34, 0.46, ("#5A2F6A", "#F2C46E", "#FFE9B8"))]
    for i, (x, z, w, h, cols) in enumerate(specs):
        _box("pf%d" % i, (x, Y1 - 0.015, z), (w + 0.04, 0.025, h + 0.04), fm, bevel=0.004)
        p = B.plane("poster%d" % i, (x, Y1 - 0.0345, z), 1.0, _poster_mat(i, *cols), rot=(90, 0, 0))
        p.scale = (w, h, 1)
        p.rotation_euler = (R(90), 0, R(180))
    # side wall corkboard/shelf with books on right wall
    sh = B.wood("shelf", "#B98A5A", "#7A5230", 2.0, 0.4)
    _box("shelf", (X1 - 0.1, 2.2, 1.55), (0.2, 1.0, 0.03), sh, bevel=0.004)
    for i in range(7):
        _box("sb%d" % i, (X1 - 0.1, 1.8 + i * 0.055, 1.63), (0.14, 0.04, 0.2 + 0.03 * ((i * 5) % 3)),
             B.pbr("sb%d" % i, ["#C8553D", "#3D7A8C", "#E8C766", "#5A4A8C", "#3F6E4A"][i % 5], rough=0.6), bevel=0.002)
    # round mirror / clock-free wall decor left
    _box("pennant", (X0 + 0.02, 1.4, 1.7), (0.02, 0.5, 0.35), B.pbr("pennant", "#D1503F", rough=0.7), rot=(0, 0, 0))


def _door(ctx, time, mood, open_deg=38, shadow=False, view="wide"):
    dm = B.pbr("door", "#F4F1EA", rough=0.4, bump=0.04, bump_scale=70)
    hx, hy = -0.1 + 0.0, Y0
    # frame
    for nm, loc, sz in (("dfl", (-0.1 - 0.03, Y0, 1.05), (0.06, 0.12, 2.1)), ("dfr", (0.8 + 0.03, Y0, 1.05), (0.06, 0.12, 2.1)),
                        ("dft", (0.35, Y0, 2.13), (1.0, 0.12, 0.06))):
        _box(nm, loc, sz, dm, bevel=0.004)
    hinge = B.empty("door_hinge", (-0.1, Y0 - 0.02, 0))
    leaf = _box("door_leaf", (0.45, 0, 1.03), (0.9, 0.04, 2.06), dm, bevel=0.004)
    B.parent(leaf, hinge, keep=False)
    leaf.location = (0.45, 0.0, 1.03)
    hinge.rotation_euler = (0, 0, R(open_deg))
    hinge.rotation_euler = (0, 0, R(-open_deg))
    B.sphere("door_knob", (0, 0, 0), 0.03, B.metal("dknob", "#C9A24A", 0.25), segs=20, rings=10)
    kn = bpy.context.object
    B.parent(kn, hinge, keep=False)
    kn.location = (0.82, -0.04, 1.0)
    # hallway
    hw = B.pbr("hall_wall", "#46506A" if mood != "hallucination" else "#4A3A66", rough=0.9, bump=0.03, bump_scale=100)
    hf = B.wood("hall_floor", "#6A4A30", "#3A2616", 2.0, 0.4)
    _box("hall_floor", (0.35, Y0 - 1.45, -0.015), (1.8, 2.8, 0.03), hf)
    _box("hall_wl", (-0.55, Y0 - 1.45, 1.3), (0.04, 2.8, 2.6), hw)
    _box("hall_wr", (1.25, Y0 - 1.45, 1.3), (0.04, 2.8, 2.6), hw)
    _box("hall_ceil", (0.35, Y0 - 1.45, 2.6), (1.8, 2.8, 0.04), hw)
    lightcol = "#BFD2FF" if mood != "hallucination" else "#C8FFB0"
    em = B.emit("hall_light", lightcol, 7.0 if shadow else 3.0)
    _box("hall_window", (0.35, Y0 - 2.78, 1.45), (1.3, 0.04, 1.8), em)
    B.area("hall_fill", (0.35, Y0 - 2.4, 2.2), (0.35, Y0 + 1.2, 0.2), 45 if shadow else 40, lightcol, 1.2, 'RECTANGLE')
    if shadow:
        _shadow_figure(ctx, (0.52, Y0 - 1.7, 0.0))


def _shadow_figure(ctx, loc):
    x, y, z = loc
    m, nt, o = B._new_mat("shadow_fig")
    tc = B.N(nt, "ShaderNodeTexCoord", (-900, 0))
    mp = B.N(nt, "ShaderNodeMapping", (-700, 0), Scale=(2.5, 2.5, 1.2))
    B.L(nt, tc.outputs["Object"], mp.inputs["Vector"])
    nz = B.N(nt, "ShaderNodeTexNoise", (-500, 0), Scale=3.0, Detail=6.0, Roughness=0.6, Distortion=1.0)
    nz.noise_dimensions = '4D'
    B.L(nt, mp.outputs[0], nz.inputs["Vector"])
    fr = B.N(nt, "ShaderNodeLayerWeight", (-500, -250), Blend=0.55)
    mr = B.N(nt, "ShaderNodeMapRange", (-250, 0), From_Min=0.35, From_Max=0.65, To_Min=0.82, To_Max=1.0)
    B.L(nt, nz.outputs["Fac"], mr.inputs["Value"])
    mix2 = B.N(nt, "ShaderNodeMath", (-50, -100), a_operation='MULTIPLY')
    B.L(nt, mr.outputs[0], mix2.inputs[0])
    inv = B.N(nt, "ShaderNodeMapRange", (-250, -250), From_Min=0.0, From_Max=1.0, To_Min=1.0, To_Max=0.7)
    B.L(nt, fr.outputs["Facing"], inv.inputs["Value"])
    B.L(nt, inv.outputs[0], mix2.inputs[1])
    tr = B.N(nt, "ShaderNodeBsdfTransparent", (100, 100))
    bk = B.N(nt, "ShaderNodeBsdfDiffuse", (100, -100))
    bk.inputs["Color"].default_value = (0.002, 0.002, 0.004, 1)
    mx = B.N(nt, "ShaderNodeMixShader", (350, 0))
    B.L(nt, mix2.outputs[0], mx.inputs["Fac"]); B.L(nt, tr.outputs[0], mx.inputs[1]); B.L(nt, bk.outputs[0], mx.inputs[2])
    B.L(nt, mx.outputs[0], o.inputs["Surface"])
    parts = []
    parts.append(B.sphere("sf_head", (x, y, z + 2.02), 0.095, m, scale=(0.85, 0.95, 1.25)))
    parts.append(B.capsule("sf_neck", (x, y, z + 1.85), (x, y, z + 1.72), 0.035, m)[0])
    parts.append(B.sphere("sf_torso", (x, y, z + 1.45), 0.22, m, scale=(0.5, 0.3, 1.4)))
    parts.append(B.sphere("sf_hips", (x, y, z + 1.05), 0.17, m, scale=(0.55, 0.35, 0.8)))
    for sx in (-1, 1):
        parts.append(B.capsule("sf_arm", (x + sx * 0.2, y, z + 1.68), (x + sx * 0.26, y, z + 0.45), 0.026, m)[0])
        parts.append(B.capsule("sf_leg", (x + sx * 0.08, y, z + 1.0), (x + sx * 0.1, y, z + 0.0), 0.06, m)[0])
    for p in parts:
        p.visible_shadow = False


def _rig_sky(ctx, time, mood):
    if time == "dawn":
        B.world_gradient(top="#8FB0E8", bottom="#FFB07A", strength=1.6)
    else:
        top, bot = ("#0B1633", "#1A2B58") if mood != "hallucination" else ("#1A0F33", "#2E1F5A")
        B.world_gradient(top, bot, strength=0.9, stars=1.0, seed=ctx.rng.uniform(0, 50))


def bedroom(ctx, time="night", clock=None, max="awake_bed", warp=0.0, mood="normal", view="wide", shadow_figure=False):
    """Cozy lived-in bedroom (see module doc). max: awake_bed|asleep|none."""
    rng = ctx.rng
    night = time != "dawn"
    clock = clock or ("7:02" if time == "dawn" else "11:59")
    hall = mood == "hallucination"
    has_body = max in ("awake_bed", "asleep")
    _rig_sky(ctx, time, mood)
    _build_walls(ctx, mood, time, warp)
    _build_floor(ctx, time, mood)
    _build_window(ctx, time, mood)
    bed = _build_bed(ctx, time, has_body, rng, blanket_col="#2E7C86" if mood != "hallucination" else "#3A7A66")
    ns = _nightstand(ctx, time, mood, clock, glitch=False, big=1.6)
    _lamp(ctx, time, (1.37, 3.56, 0.565), 20.0 if night else 0.0)
    _desk(ctx, time, mood)
    _plant(ctx, (1.62, 2.55, 0.0), 1.15)
    _plant(ctx, (-1.62, 2.45, 0.0), 0.9) if False else None
    _fairy_lights(ctx, time)
    _frames(ctx, time)
    _door(ctx, time, mood, open_deg=72 if shadow_figure else 28, shadow=shadow_figure, view=view)
    # rug
    rug = B.cube("rug", (BX, 1.05, 0.02), (2.2, 1.5, 0.02), _rug_mat("#A9654C", "#D3C2A0"), bevel=0.008)
    # phone on the nightstand
    phone = _box("phone", (ns["nx"] + 0.13, ns["ny"] - 0.14, ns["top"] + 0.004), (0.07, 0.15, 0.008), B.pbr("phone", "#101216", rough=0.15, coat=0.5), bevel=0.003, rot=(0, 0, 12))
    pscr = B.emit("phone_screen", "#CFE8FF" if night else "#FFFFFF", 1.8)
    ps = B.plane("phone_scr", (ns["nx"] + 0.13, ns["ny"] - 0.14, ns["top"] + 0.0085), 1.0, pscr, rot=(0, 0, 12))
    ps.scale = (0.064, 0.142, 1)
    # Max
    head_tgt = (BX, 3.33, bed["top"] + 0.15 - 0.015)
    mx = None
    if max in ("awake_bed", "asleep"):
        mx = _max(ctx, outfit="pajamas", expr="tired" if max == "awake_bed" else "asleep", pose="lie", look=(0, 0),
                  loc=(BX, 2.0, bed["top"]), rot_z=0.0, lids=(0.12, 0.12) if max == "awake_bed" else None)
        if view == "bedside" and max == "awake_bed":
            _turn_head(mx, 68.0)
        mx["root"].location = (BX, 2.60, bed["top"])
    if view == "bedside" and ns.get("clock"):
        _bedside_clock(ctx, ns)
    _bedroom_lights(ctx, time, mood, warp, ns, bed, mx is not None, max, shadow_figure, view)
    if view == "bedside":
        _bedside_extras(ctx)
    if mood == "hallucination":
        _halluc_fx(ctx, warp)
    # camera
    if view == "bedside":
        pos, tgt, lens = (1.62, 3.28, 0.84), (0.15, 3.27, 0.68), 28
        cam, t = B.camera(pos, tgt, lens, fstop=2.0, focus=(0.15, 3.23, 0.86))
        subject, ms = (0.15, 3.27, 0.8), 0.9
        gl = {"kind": "Bloom", "strength": 0.55, "threshold": 0.9, "size": 0.7}
        return {"camera": cam, "target": t, "subject": subject, "move_scale": ms, "glare": gl,
                "jitter_scale": 0.12, "light_jitter_scale": 0.0, "exposure": 0.0}
    if view == "door":
        pos, tgt, lens = (BX + 0.0, 2.85, 1.18), (0.35, Y0, 1.05), 30
        cam, t = B.camera(pos, tgt, lens, fstop=2.8, focus=(0.35, Y0 - 1.0, 1.05))
        subject, ms = (0.35, Y0, 1.05), 3.6
    else:
        pos, tgt, lens = (BX - 0.05, 0.0, 2.15), (BX + 0.15, 2.85, 0.62), 25
        if max == "asleep":
            pos, tgt = (BX - 0.05, 0.0, 1.95), (BX + 0.05, 2.85, 0.62)
        cam, t = B.camera(pos, tgt, lens, fstop=3.2, focus=(BX, 3.15, 0.7))
        subject, ms = (BX + 0.05, 2.85, 0.62), 3.4
    if night:
        gl = {"kind": "Bloom", "strength": 0.55, "threshold": 0.9, "size": 0.7}
        expo = 0.6 if not hall else -0.3
    else:
        gl = {"kind": "Bloom", "strength": 0.45, "threshold": 1.2, "size": 0.7}
        expo = -0.5
    return {"camera": cam, "target": t, "subject": subject, "move_scale": ms, "glare": gl,
            "jitter_scale": 0.5 if view == "wide" else 0.15, "light_jitter_scale": 0.0, "exposure": expo}


def _turn_head(mx, deg):
    """Yaw Max's head about the body axis so his face turns towards +X (the bedside camera / clock)."""
    he = bpy.data.objects.get("Max_head")
    mk = (mx.get("markers") or {})
    if he is None or "eyes" not in mk:
        return
    best = None
    for sgn in (1, -1):
        he.rotation_euler.z = R(sgn * deg)
        bpy.context.view_layer.update()
        ex = mk["eyes"].matrix_world.translation.x - mk["head"].matrix_world.translation.x
        if best is None or ex > best[0]:
            best = (ex, sgn)
    he.rotation_euler.z = R(best[1] * deg)
    bpy.context.view_layer.update()


def _bedside_clock(ctx, ns):
    """Lift the clock on a book stack and turn it to face the bedside camera (+X)."""
    ck = ns["clock"]
    cx, cy, cz = ck["front"][0], ck["front"][1], ns["top"]
    _box("bs_plinth", (cx + 0.02, cy + 0.0, ns["top"] + 0.04), (0.10, 0.24, 0.08), B.pbr("bs_plinth", "#3A2A20", rough=0.5), bevel=0.004)
    piv = B.empty("bs_clock_pivot", (cx, cy + 0.04, ns["top"]))
    bpy.context.view_layer.update()
    for o in list(bpy.data.objects):
        if o.name.startswith("clock_") and o.parent is None and o.type != 'LIGHT':
            B.parent(o, piv)
    piv.location = (cx, cy + 0.04, ns["top"] + 0.08)
    piv.rotation_euler = (0, 0, R(90))
    piv.scale = (0.62, 0.62, 0.62)
    ck["front"] = (cx, cy, cz + 0.08 + ck["H"] / 2)


def _bedside_extras(ctx):
    """Cool light on Max's face + fairy-light bokeh strand on the far wall for the bedside view."""
    B.area("face_cool", (1.05, 2.95, 1.05), (0.15, 3.25, 0.78), 18, "#9BD6FF", 0.35, 'RECTANGLE')
    bk = [B.emit("bs_bokeh%d" % i, c, 45.0) for i, c in enumerate(("#FFC47A", "#FFB35A", "#9BD6FF"))]
    for i in range(18):
        B.sphere("bs_bk", (X0 + 0.04, ctx.rng.uniform(1.8, 3.5), ctx.rng.uniform(0.9, 1.9)), 0.014, bk[i % 3], segs=10, rings=6)


def _place_lying(mx, head_tgt):
    """Translate Max's root so his head sits on the pillow."""
    bpy.context.view_layer.update()
    root, head = mx["root"], mx["head"]
    hp = mx.get("back_of_head") or head
    hp = hp.matrix_world.translation if hasattr(hp, "matrix_world") else Vector(hp)
    root.location = root.location + (Vector(head_tgt) - Vector(hp))
    bpy.context.view_layer.update()


def _bedroom_lights(ctx, time, mood, warp, ns, bed, has_max, max_mode, shadow, view):
    key, rim, fill = ctx.col("key"), ctx.col("rim"), ctx.col("fill")
    hall = mood == "hallucination"
    wx = X0 + (WIN[0] + WIN[1]) / 2
    for o in list(bpy.data.objects):
        pass
    if time == "dawn":
        # low warm sun through the window + soft sky fill + god rays volume
        s = B.sun("dawn_sun", rot=(0, 0, 0), strength=30.0, color="#FFA860", angle=1.0)
        s.rotation_euler = (Vector((0.1, 3.1, 0.65)) - Vector((-1.1, 3.7, 1.5))).to_track_quat('-Z', 'Y').to_euler()
        s["no_jitter"] = True
        B.area("sky_fill", (wx, Y1 + 0.3, 1.55), (wx + 0.3, 1.0, 1.0), 120, "#A9C4FF", 0.9, 'RECTANGLE').scale = (1, 1.2, 1)
        B.area("room_bounce", (0.0, 1.2, 2.5), (0.0, 2.4, 0.3), 40, "#FFE0BE", 2.5, 'RECTANGLE')
        B.volume_box("godrays", (BX - 0.5, 2.0, 1.35), (3.0, 3.6, 2.6), density=0.045, color="#FFE8C8", aniso=0.6)
        return
    # --- night ---
    moon_col = "#8FB0FF" if not hall else "#B7A0FF"
    B.sun("moon", rot=(-62, 0, 22), strength=0.45 if not hall else 0.5, color=moon_col, angle=2.0)
    B.area("sky_fill", (wx, Y1 + 0.35, 1.55), (wx + 0.2, 1.8, 0.8), 260, "#6F90E8" if not hall else "#8F6FE8", 1.0, 'RECTANGLE')
    B.area("ceil_fill", (0.0, 1.5, 2.6), (0.0, 1.5, 0.0), 45, fill, 3.0, 'RECTANGLE')
    # clock glow (red, low) and phone glow (cyan)
    ck = ns.get("clock")
    cc = _red(ctx)
    if ck:
        x, y, z = ck["front"]
        B.point("clock_glow", (x, y - 0.18, z + 0.02), 3.0, cc, 0.05)
        B.area("clock_wash", (x, y - 0.5, z + 0.1), (BX, 3.2, 0.7), 14, "#FF3A2A", 0.35, 'RECTANGLE')
    if view != "bedside":
      B.area("phone_glow", (ns["nx"] + 0.15, ns["ny"] - 0.35, ns["top"] + 0.25), (BX, 3.2, 0.75), 18, "#9BD6FF", 0.3, 'RECTANGLE')
    if hall:
        B.area("green_wash", (-1.5, 0.3, 2.0), (0.0, 2.5, 0.8), 70, "#6CFF8A", 1.0, 'RECTANGLE')
        B.area("purple_wash", (1.6, 0.4, 1.8), (0.0, 2.5, 0.8), 85, "#B040FF", 1.0, 'RECTANGLE')


def _halluc_fx(ctx, warp):
    pass


# =============================================================== clock (macro)
def clock(ctx, text="72:00:00", glitch=False):
    """Macro of the bedside digital clock, bokeh bedroom behind (f/1.8)."""
    rng = ctx.rng
    _rig_sky(ctx, "night", "normal")
    _build_walls(ctx, "normal", "night", 0.0)
    _build_floor(ctx, "night", "normal")
    _build_window(ctx, "night", "normal")
    _build_bed(ctx, "night", False, rng)
    ns = _nightstand(ctx, "night", "normal", text, glitch=glitch, big=1.0)
    ck = ns["clock"]
    _lamp(ctx, "night", (1.62, 3.55, 0.565), 8.0)
    _fairy_lights(ctx, "night")
    _frames(ctx, "night")
    _desk(ctx, "night", "normal")
    _plant(ctx, (1.62, 2.55, 0.0), 1.15)
    wx = X0 + (WIN[0] + WIN[1]) / 2
    B.sun("moon", rot=(-62, 0, 22), strength=0.12, color="#8FB0FF", angle=2.0)
    B.area("sky_fill", (wx, Y1 + 0.35, 1.55), (wx + 0.2, 1.8, 0.8), 15, "#6F90E8", 1.0, 'RECTANGLE')
    fx, fy, fz = ck["front"]
    W = ck["W"]
    bk = [B.emit("bokeh%d" % i, c, 28.0) for i, c in enumerate(("#FFC47A", "#FFB35A", "#9BD6FF"))]
    for i in range(16):
        B.sphere("bokeh", (fx + rng.uniform(-0.3, 0.3), Y1 - 0.05, rng.uniform(0.62, 0.95)), 0.014, bk[i % 3], segs=10, rings=6)
    # lights: soft cool rim from the window side, faint warm key above-right, red glow comes from the digits
    B.area("clk_rim", (fx - 0.45, fy + 0.05, fz + 0.18), (fx, fy - 0.02, fz), 24, ctx.col("rim"), 0.25, 'RECTANGLE')
    B.area("clk_key", (fx + 0.5, fy - 0.7, fz + 0.45), (fx, fy, fz), 7, ctx.col("key"), 0.5, 'RECTANGLE')
    B.point("clk_glow", (fx, fy - 0.10, fz + 0.16), 0.9, ck["red"], 0.04)
    d = max(0.5, W * 2.3)
    cam, t = B.camera((fx - 0.05 * d, fy - d, fz + 0.045 * d), (fx, fy, fz), 50, fstop=1.8)
    if glitch:
        _animate_glitch(ctx, ck)
    return {"camera": cam, "target": t, "subject": (fx, fy, fz), "move_scale": 0.35 * max(1.0, d / 0.6),
            "glare": {"kind": "Bloom", "strength": 0.35, "threshold": 1.0, "size": 0.6}, "jitter_scale": 0.35,
            "light_jitter_scale": 0.0, "exposure": 0.0}


# =============================================================== brain
def _brain_shape(px, py, pz, side):
    """unit-sphere point -> hemisphere surface point (brain frame: X width, Y length (front = -Y), Z up). side=-1 left, +1 right."""
    x, y, z = px, py, pz
    # medial flattening
    if x * -side > 0.55:
        x = -side * (0.55 + (x * -side - 0.55) * 0.10)
    ax, ay, az = 0.29, 0.66, 0.40
    X = x * ax
    Y = y * ay
    Z = z * az
    if Z < 0:
        Z *= 0.62
    # frontal fullness and occipital taper
    if y < 0:
        X *= 1.0 + 0.0 * -y
    else:
        X *= 1.0 - 0.12 * y
    # temporal lobe bulge (low, lateral, mid)
    lat = max(0.0, x * side)
    if Z < 0.0:
        Z -= 0.10 * math.exp(-((y - 0.1) / 0.5) ** 2) * lat * 0.9
    # tilt the underside to rise at the front (orbitofrontal) 
    Z += 0.06 * max(0.0, -y) * (1 if Z < 0 else 0)
    return X + side * 0.30, Y, Z


def _brain_hemisphere(ctx, side, name, mat, subdiv, seed):
    import bmesh
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=1.0)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    n = len(me.vertices)
    depth_attr = me.attributes.new("depth", 'FLOAT', 'POINT')
    off = Vector((seed * 3.1 + (4.7 if side > 0 else 0.0), seed * 1.7, seed * 0.9))
    noise = mnoise.noise
    for i, v in enumerate(me.vertices):
        p = v.co
        sx, sy, sz = _brain_shape(p.x, p.y, p.z, side)
        P = Vector((sx, sy, sz)) * 5.2 + off
        # domain-warped worm field: zero contours of 3D noise = winding sulci
        w = mnoise.noise_vector(P * 0.45)
        q = P + w * 0.9
        g1 = abs(noise(q))
        g2 = abs(noise(q * 2.1 + Vector((9.3, 1.1, 4.4))))
        h1 = _smooth(0.0, 0.16, g1)
        h2 = _smooth(0.0, 0.20, g2)
        h = h1 * 0.78 + h2 * 0.22
        # fewer folds near the medial wall
        med = _smooth(0.45, 0.0, abs(sx - side * 0.30)) if False else 0.0
        r = 1.0 + 0.085 * (h - 0.65)
        cx, cy, cz = side * 0.30, 0.0, 0.0
        dx, dy, dz = sx - cx, sy - cy, sz - cz
        v.co = (cx + dx * r, cy + dy * r, cz + dz * r)
        depth_attr.data[i].value = h
    for p in me.polygons:
        p.use_smooth = True
    me.update()
    ob = bpy.data.objects.new(name, me)
    B.coll().objects.link(ob)
    me.materials.append(mat)
    return ob


def _brain_material(ctx, power, name="brain"):
    prim = ctx.col("primary", "#2EC5FF")
    m = B.pbr(name, "#D98B96", rough=0.32, bump=0.18, bump_scale=70, sss=0.5, sss_radius=(1.0, 0.25, 0.15), sss_scale=0.05,
              coat=0.85, coat_rough=0.04, spec=0.6, color_var=0.07, coords="Object")
    nt = m.node_tree
    b = nt.nodes[m["bsdf"]]
    at = B.N(nt, "ShaderNodeAttribute", (-900, 700))
    at.attribute_name = "depth"
    at.attribute_type = 'GEOMETRY'
    # sulci darker/redder, gyri lighter
    cr = nt.nodes.new("ShaderNodeValToRGB"); cr.location = (-650, 700)
    cr.color_ramp.elements[0].color = (*B.hexc("#8E2F48"), 1)
    cr.color_ramp.elements[1].color = (*B.hexc("#F0A2A8"), 1)
    cr.color_ramp.elements[0].position = 0.15
    cr.color_ramp.elements[1].position = 0.85
    B.L(nt, at.outputs["Fac"], cr.inputs["Fac"])
    # firing mask: 4D noise thresholded by power (animated W flickers it)
    tc = B.N(nt, "ShaderNodeTexCoord", (-1200, 300))
    mp = B.N(nt, "ShaderNodeMapping", (-1000, 300), Scale=(1.0, 1.0, 1.0))
    B.L(nt, tc.outputs["Object"], mp.inputs["Vector"])
    nz = B.N(nt, "ShaderNodeTexNoise", (-800, 300), Scale=3.2, Detail=3.0, Roughness=0.5, Distortion=0.5)
    nz.noise_dimensions = '4D'
    B.L(nt, mp.outputs[0], nz.inputs["Vector"])
    lo = 0.60 - 0.35 * power          # power 1 -> lit nearly everywhere; 0.2 -> only islands
    mk = B.N(nt, "ShaderNodeMapRange", (-550, 300), From_Min=lo, From_Max=lo + 0.10, To_Min=0.0, To_Max=1.0)
    B.L(nt, nz.outputs["Fac"], mk.inputs["Value"])
    # dead patches: where the field is very low, desaturate / darken the tissue
    dead = B.N(nt, "ShaderNodeMapRange", (-550, 50), From_Min=0.52, From_Max=0.38, To_Min=0.0, To_Max=1.0)
    B.L(nt, nz.outputs["Fac"], dead.inputs["Value"])
    dk = B.N(nt, "ShaderNodeMath", (-300, 50), a_operation='MULTIPLY')
    dk.inputs[1].default_value = max(0.0, 1.0 - power) * 0.7
    B.L(nt, dead.outputs[0], dk.inputs[0])
    dk2 = B.N(nt, "ShaderNodeMath", (-200, 50), a_operation='ADD')
    dk2.use_clamp = True
    dk2.inputs[1].default_value = max(0.0, 1.0 - power) * 0.5
    B.L(nt, dk.outputs[0], dk2.inputs[0])
    mix = B.N(nt, "ShaderNodeMix", (-80, 500), a_data_type='RGBA')
    B.L(nt, dk2.outputs[0], mix.inputs["Factor"])
    B.L(nt, cr.outputs["Color"], mix.inputs[6])
    mix.inputs[7].default_value = (*B.hexc("#4B4658"), 1)
    B.L(nt, mix.outputs[2], b.inputs["Base Color"])
    # emission along the sulci where the mask is on
    inv = B.N(nt, "ShaderNodeMath", (-450, 650), a_operation='SUBTRACT')
    inv.inputs[0].default_value = 1.0
    B.L(nt, at.outputs["Fac"], inv.inputs[1])
    sq = B.N(nt, "ShaderNodeMath", (-300, 650), a_operation='POWER')
    sq.inputs[1].default_value = 1.6
    B.L(nt, inv.outputs[0], sq.inputs[0])
    em = B.N(nt, "ShaderNodeMath", (-120, 450), a_operation='MULTIPLY')
    B.L(nt, sq.outputs[0], em.inputs[0]); B.L(nt, mk.outputs[0], em.inputs[1])
    ek = B.N(nt, "ShaderNodeMath", (80, 450), a_operation='MULTIPLY')
    ek.inputs[1].default_value = 4.5 * (0.35 + 0.65 * power)
    B.L(nt, em.outputs[0], ek.inputs[0])
    b.inputs["Emission Color"].default_value = (*B.hexc(prim), 1)
    B.L(nt, ek.outputs[0], b.inputs["Emission Strength"])
    m["noise"] = nz.name
    return m


def _filaments(ctx, power, cfg):
    """Glowing neural arcs hovering over the cortex (count ~ power), 6 flicker groups."""
    rng = ctx.rng
    prim = ctx.col("primary", "#2EC5FF")
    acc = ctx.col("accent", "#FFC23D")
    n_total = 90
    n_show = max(7, int(n_total * (power ** 0.9)))
    mats = []
    for g in range(6):
        c = B.mix_hex(prim, "#FFFFFF", 0.05 + 0.08 * (g % 2)) if g != 5 else B.hexc(acc)
        mats.append(B.emit("neuron%d" % g, c, 2.0 + 7.0 * power))
    ax, ay, az = 0.29, 0.66, 0.40
    spark_m = B.emit("synapse", B.mix_hex(prim, "#FFFFFF", 0.6), 4.0 + 14.0 * power)

    def surf(side):
        # random point on cortex
        while True:
            u = Vector((rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 1)))
            if u.length > 1e-3:
                u.normalize()
                break
        sx, sy, sz = _brain_shape(u.x, u.y, u.z, side)
        return Vector((sx, sy, sz)), Vector((sx - side * 0.30, sy, sz)).normalized()

    for i in range(n_show):
        side = -1 if rng.random() < 0.5 else 1
        a, na = surf(side)
        # b near a: perturb in tangent space
        for _ in range(8):
            b, nb = surf(side)
            if 0.22 < (a - b).length < 0.62:
                break
        pts = []
        N_ = 16
        for k in range(N_ + 1):
            t = k / N_
            p = a.lerp(b, t)
            nrm = (na.lerp(nb, t)).normalized()
            lift = 0.035 + 0.11 * math.sin(math.pi * t)
            p = p + nrm * lift + Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1))) * 0.004
            pts.append(p)
        cd = bpy.data.curves.new("fil%d" % i, 'CURVE')
        cd.dimensions = '3D'
        cd.bevel_depth = rng.uniform(0.0018, 0.0034)
        cd.bevel_resolution = 2
        sp = cd.splines.new('BEZIER')
        sp.bezier_points.add(len(pts) - 1)
        for bp, co in zip(sp.bezier_points, pts):
            bp.co = co
            bp.handle_left_type = bp.handle_right_type = 'AUTO'
        cd.materials.append(mats[i % 6])
        ob = bpy.data.objects.new("fil%d" % i, cd)
        B.coll().objects.link(ob)
        cfg["objs"].append(ob)
        # synapse sparks at both ends
        for pnt in (pts[0], pts[-1]):
            sph = B.sphere("syn", pnt, rng.uniform(0.006, 0.011), spark_m, segs=10, rings=6)
            cfg["objs"].append(sph)
    return mats


def _brain_flicker(ctx, mats, power):
    if not ctx.native:
        return
    rng = ctx.rng
    n = ctx.frames
    for m in mats:
        en = _emit_node(m)
        base = en.inputs["Strength"].default_value
        f = 1
        while f <= n:
            lo = 0.04 if power < 0.5 else 0.5
            en.inputs["Strength"].default_value = base * (rng.uniform(lo, 1.0) if rng.random() < (0.55 if power < 0.5 else 0.2) else 1.0)
            en.inputs["Strength"].keyframe_insert("default_value", frame=f)
            f += rng.choice([2, 3, 5, 8])
        _linear_mat(m)


def _battery(ctx, loc, level, scale=1.0, rot=(0, 0, 0)):
    s = scale
    root = B.empty("battery", loc)
    root.rotation_euler = tuple(R(a) for a in rot)
    W, H, D = 0.95 * s, 0.40 * s, 0.14 * s
    shell = B.pbr("batt_shell", "#2B3038", rough=0.18, metal=0.9, coat=0.6, coat_rough=0.05, bump=0.01, bump_scale=300)
    out = _box("batt_shell", (0, 0, 0), (W, D, H), shell, bevel=0.05 * s)
    cav = _box("batt_cavity", (0, -0.03 * s, 0), (W - 0.09 * s, D, H - 0.09 * s), None, bevel=0.03 * s)
    bo = out.modifiers.new("cut", 'BOOLEAN')
    bo.operation = 'DIFFERENCE'; bo.object = cav; bo.solver = 'EXACT'
    cav.hide_render = True; cav.hide_viewport = True
    # terminal
    _box("batt_term", (W / 2 + 0.03 * s, 0, 0), (0.07 * s, D * 0.8, H * 0.42), shell, bevel=0.02 * s)
    # glass cover over the cavity front
    gl = _hide_shadow(B.plane("batt_glass", (0, -D / 2 + 0.012 * s, 0), 1.0, B.glass("batt_glass", "#E8F0FF", 0.18, thin=True), rot=(90, 0, 0)))
    gl.scale = (W - 0.07 * s, H - 0.07 * s, 1)
    # cells: 4 slots, outlines + the nearly-empty red sliver
    iw, ih = W - 0.15 * s, H - 0.15 * s
    red = B.emit("batt_red", (1.0, 0.07, 0.05), 22.0)
    sliver_w = max(0.018 * s, iw * level)
    sl = _box("batt_sliver", (-iw / 2 + sliver_w / 2, -0.01 * s, 0), (sliver_w, D * 0.5, ih), red, bevel=0.012 * s)
    dim = B.pbr("batt_dim", "#12151A", rough=0.3, coat=0.5)
    for i in range(1, 4):
        _box("batt_div", (-iw / 2 + iw * i / 4, 0.0, 0), (0.008 * s, D * 0.55, ih), dim)
    _box("batt_back", (0, D * 0.2, 0), (W - 0.1 * s, 0.01, H - 0.1 * s), B.pbr("batt_back", "#08090C", rough=0.4))
    lt = B.point("batt_glow", (-iw / 2 + sliver_w, -0.3 * s, 0.25 * s), 14 * s * s, "#FF2A18", 0.05)
    for ob in list(bpy.data.objects):
        if ob.name.startswith("batt_") and ob.parent is None and ob is not cav:
            B.parent(ob, root)
    B.parent(cav, root)
    if ctx.native:
        en = _emit_node(red)
        base = en.inputs["Strength"].default_value
        for f in range(1, ctx.frames + 1, 3):
            en.inputs["Strength"].default_value = base * (0.7 + 0.3 * math.sin(f / ctx.fps * 2 * math.pi * 1.2))
            en.inputs["Strength"].keyframe_insert("default_value", frame=f)
    return root


def _melting_clock(ctx, loc, r=0.26):
    rng = ctx.rng
    root = B.empty("mclock", loc)
    # polar grid disc with a drooping lower half
    rings, segs = 28, 72
    verts, faces = [], []
    seed = rng.uniform(0, 50)
    for i in range(rings + 1):
        rr = r * i / rings
        for j in range(segs):
            a = 2 * math.pi * j / segs
            x, z = rr * math.cos(a), rr * math.sin(a)
            droop = max(0.0, -z / r + 0.15)
            drip = 0.55 * r * droop ** 1.6 * (0.55 + 0.45 * (mnoise.noise((x * 7 + seed, 0, 0.3)) + 0.5))
            sag = 0.12 * r * math.sin(a) * 0.0
            verts.append((x * (1 + 0.1 * droop), 0.0, z - drip))
    for i in range(rings):
        for j in range(segs):
            a = i * segs + j
            b = i * segs + (j + 1) % segs
            faces.append((a, b, b + segs, a + segs))
    # fix the tiny centre cap quad degeneracy: ring 0 collapses to a point (acceptable)
    face_m, nt, o = B._new_mat("mclock_face")
    bs = B.N(nt, "ShaderNodeBsdfPrincipled", (300, 0), Roughness=0.35)
    bs.inputs["Coat Weight"].default_value = 0.6
    tc = B.N(nt, "ShaderNodeTexCoord", (-900, 0))
    sp = B.N(nt, "ShaderNodeSeparateXYZ", (-700, 0))
    B.L(nt, tc.outputs["Object"], sp.inputs[0])
    at = B.N(nt, "ShaderNodeMath", (-500, -100), a_operation='ARCTAN2')
    B.L(nt, sp.outputs["Z"], at.inputs[0]); B.L(nt, sp.outputs["X"], at.inputs[1])
    k = B.N(nt, "ShaderNodeMath", (-320, -100), a_operation='MULTIPLY')
    k.inputs[1].default_value = 12.0 / (2 * math.pi)
    B.L(nt, at.outputs[0], k.inputs[0])
    fr = B.N(nt, "ShaderNodeMath", (-150, -100), a_operation='FRACT')
    B.L(nt, k.outputs[0], fr.inputs[0])
    d = B.N(nt, "ShaderNodeMath", (30, -100), a_operation='SUBTRACT')
    d.inputs[1].default_value = 0.5
    B.L(nt, fr.outputs[0], d.inputs[0])
    ab = B.N(nt, "ShaderNodeMath", (200, -100), a_operation='ABSOLUTE')
    B.L(nt, d.outputs[0], ab.inputs[0])
    tk = B.N(nt, "ShaderNodeMath", (360, -100), a_operation='LESS_THAN')
    tk.inputs[1].default_value = 0.04
    B.L(nt, ab.outputs[0], tk.inputs[0])
    mix = B.N(nt, "ShaderNodeMix", (500, 100), a_data_type='RGBA')
    B.L(nt, tk.outputs[0], mix.inputs["Factor"])
    mix.inputs[6].default_value = (*B.hexc("#E9E1CF"), 1)
    mix.inputs[7].default_value = (*B.hexc("#2A2A30"), 1)
    B.L(nt, mix.outputs[2], bs.inputs["Base Color"])
    B.L(nt, bs.outputs[0], o.inputs["Surface"])
    me = bpy.data.meshes.new("mclock")
    me.from_pydata(verts, [], faces)
    me.update()
    me.materials.append(face_m)
    ob = bpy.data.objects.new("mclock_face", me)
    B.coll().objects.link(ob)
    so = ob.modifiers.new("solid", 'SOLIDIFY'); so.thickness = 0.03
    sb = ob.modifiers.new("sub", 'SUBSURF'); sb.levels = sb.render_levels = 1
    me.shade_smooth()
    B.parent(ob, root)
    # hands (one drooping), bezel fragments
    gold = B.pbr("mc_gold", "#E0A53A", rough=0.25, metal=1.0, coat=0.3)
    h1 = _box("mc_h1", (r * 0.12, -0.02, r * 0.22), (0.018, 0.012, r * 0.55), gold, bevel=0.004, rot=(0, -25, 0))
    h2 = _box("mc_h2", (-r * 0.2, -0.02, -r * 0.05), (0.014, 0.012, r * 0.8), gold, bevel=0.004, rot=(0, 78, 0))
    for h in (h1, h2):
        B.parent(h, root)
    B.sphere("mc_hub", (0, -0.025, 0), 0.02, gold, segs=16, rings=8)
    B.parent(bpy.context.object, root)
    amb = B.emit("mc_shard", ctx.col("accent", "#FFC23D"), 6.0)
    for i in range(14):
        a = rng.uniform(0, 2 * math.pi)
        rr = r * rng.uniform(1.0, 1.9)
        sh = B.cube("shard", (rr * math.cos(a), rng.uniform(-0.08, 0.08), rr * math.sin(a) - r * 0.2),
                    (rng.uniform(0.02, 0.06), 0.006, rng.uniform(0.01, 0.03)), B.pbr("shard", "#E9E1CF", rough=0.3, coat=0.5), bevel=0.002,
                    rot=(rng.uniform(0, 90), rng.uniform(0, 90), rng.uniform(0, 90)))
        B.parent(sh, root)
    if ctx.native:
        B.animate(root, "rotation_euler", (0, 0, R(-6)), (0, 0, R(6)), 1, ctx.frames, 'LINEAR')
    return root


def brain(ctx, power=1.0, battery=None, clock=False):
    """Stylised wet brain floating in a dark void; neurons glow with `power`; optional battery icon and melting clock."""
    rng = ctx.rng
    power = max(0.0, min(1.0, float(power)))
    prim = ctx.col("primary", "#2EC5FF")
    subdiv = 7 if ctx.quality == "final" else 6
    seed = rng.uniform(0, 20)
    # world: near-black navy gradient
    B.world_gradient(top="#04060F", bottom="#02030A", strength=0.35)
    mat = _brain_material(ctx, power)
    pivot = B.empty("brain_pivot", (0, 0, 0))
    hemis = [_brain_hemisphere(ctx, -1, "brain_L", mat, subdiv, seed), _brain_hemisphere(ctx, 1, "brain_R", mat, subdiv, seed)]
    # cerebellum (fine ridges) + stem
    cb_mat = B.pbr("cerebellum", "#C47A86", rough=0.35, coat=0.7, coat_rough=0.06, sss=0.4, sss_scale=0.04, bump=0.5, bump_scale=140, spec=0.6)
    cb = B.sphere("cerebellum", (0, 0.50, -0.30), 1.0, cb_mat, segs=96, rings=48, scale=(0.30, 0.20, 0.15))
    me = cb.data
    for v in me.vertices:
        v.co.z += 0.012 * math.sin(v.co.z * 150 + v.co.x * 6 + 0.4 * mnoise.noise((v.co.x * 5, v.co.y * 5, v.co.z * 5)))
    me.update()
    objs = hemis + [cb]
    fil = {"objs": []}
    mats = _filaments(ctx, power, fil)
    for o in objs + fil["objs"]:
        B.parent(o, pivot)
    _brain_flicker(ctx, mats, power)
    # animated neural noise
    if ctx.native:
        nz = mat.node_tree.nodes[mat["noise"]]
        B.socket_animate(nz.inputs["W"], 0.0, 2.4 if power < 0.5 else 1.2, 1, ctx.frames, mat)
        B._set_interp(mat.node_tree.animation_data.action, 'LINEAR')
        B.animate(pivot, "rotation_euler", (0, 0, R(-62)), (0, 0, R(-48)), 1, ctx.frames, 'LINEAR')
    with_bottom = battery is not None or clock
    cz = 0.78 if with_bottom else 0.28
    pivot.location = (0, 0, cz)
    pivot.rotation_euler = (R(-8), R(-14), R(-55))
    pivot.scale = (1.0, 1.0, 1.0) if with_bottom else (1.1, 1.1, 1.1)
    if not ctx.native:
        pivot.rotation_euler = (R(-8), R(-14), R(-55))
    # lights: warm key, cyan rim, violet fill
    tgt = (0, 0, cz)
    B.area("key", (-1.8, -2.4, cz + 1.8), tgt, 330 * (0.18 + 0.82 * power), ctx.col("key"), 1.6)
    B.area("rim", (1.9, 2.0, cz + 1.2), tgt, 900, prim, 1.2)
    B.area("rim2", (-2.0, 1.6, cz + 0.2), tgt, 380, ctx.col("accent") if False else "#8A5CFF", 1.0)
    B.area("fill", (1.2, -2.6, cz - 0.6), tgt, 70, ctx.col("fill"), 2.5)
    # reflective floor + bokeh dust
    fl = B.plane("floor", (0, 0, -1.25), 14, B.pbr("void_floor", "#07090F", rough=0.12, coat=0.0, bump=0.02, spec=0.9), rot=(0, 0, 0))
    spm = [B.emit("dust%d" % i, c, 4.0) for i, c in enumerate((prim, "#8A5CFF", ctx.col("accent"), "#FFFFFF"))]
    for i in range(70):
        p = (rng.uniform(-3.5, 3.5), rng.uniform(0.5, 6.0), rng.uniform(-1.0, 3.0))
        B.sphere("dust", p, rng.uniform(0.012, 0.04), spm[i % 4], segs=10, rings=6)
    # bottom props
    if battery is not None and clock:
        _battery(ctx, (-0.3, -0.2, -0.38), float(battery), 0.78, (6, 0, -6))
        _melting_clock(ctx, (0.62, -0.1, -0.33), 0.2)
    elif battery is not None:
        _battery(ctx, (0, -0.2, -0.56), float(battery), 0.85, (6, 0, -5))
    elif clock:
        _melting_clock(ctx, (0.0, -0.1, -0.36), 0.28)
    cam, t = B.camera((0.0, -3.6, 0.2), (0, 0, 0.20 if with_bottom else 0.2), 36, fstop=2.8)
    return {"camera": cam, "target": t, "subject": (0, 0, cz), "move_scale": 2.4,
            "glare": {"kind": "Bloom", "strength": 0.5, "threshold": 1.0, "size": 0.6},
            "jitter_scale": 0.25, "light_jitter_scale": 0.3, "exposure": 0.2}


# =============================================================== gauge
def _gauge_ang(v):
    """value 0..1 -> math angle (deg) in the XZ plane seen from -Y: 225 (lower-left) clockwise to -45 (lower-right)."""
    return 225.0 - 270.0 * v


def _prism(name, poly, depth, y0, mat):
    verts, faces = [], []
    n = len(poly)
    for (x, z) in poly:
        verts.append((x, y0, z))
    for (x, z) in poly:
        verts.append((x, y0 + depth, z))
    faces.append(tuple(range(n)))
    faces.append(tuple(range(2 * n - 1, n - 1, -1)))
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, n + i, n + j, j))
    return _mesh_obj(name, verts, faces, mat)


def _wedge(v0, v1, r0, r1):
    a0, a1 = R(_gauge_ang(v0)), R(_gauge_ang(v1))
    pts = []
    k = 3
    outer = [(r1 * math.cos(a0 + (a1 - a0) * i / k), r1 * math.sin(a0 + (a1 - a0) * i / k)) for i in range(k + 1)]
    inner = [(r0 * math.cos(a0 + (a1 - a0) * i / k), r0 * math.sin(a0 + (a1 - a0) * i / k)) for i in reversed(range(k + 1))]
    return outer + inner


def _seg_color(v):
    g, y, r = (0.07, 0.85, 0.30), (1.0, 0.72, 0.08), (1.0, 0.10, 0.06)
    if v < 0.55:
        t = _smooth(0.0, 0.55, v)
        return tuple(g[i] * (1 - t * 0.0) for i in range(3)) if v < 0.35 else tuple(g[i] * (1 - _smooth(0.35, 0.55, v)) + y[i] * _smooth(0.35, 0.55, v) for i in range(3))
    if v < 0.72:
        t = _smooth(0.55, 0.72, v)
        return tuple(y[i] * (1 - t) + r[i] * t for i in range(3)) if False else y
    t = _smooth(0.70, 0.80, v)
    return tuple(y[i] * (1 - t) + r[i] * t for i in range(3))


def gauge(ctx, value=0.86, label="IMPAIRMENT", unit=None, invert=False):
    """Photoreal dial gauge: chrome bezel, glass dome, glowing green->yellow->red arc, needle swinging to `value`.
    unit: small line under the label (default: "% BAC EQUIV." for IMPAIRMENT, none otherwise).
    invert: red at the low end (for readings where LOW is bad, e.g. urine output)."""
    value = max(0.0, min(1.0, float(value)))
    if unit is None:
        unit = "% BAC EQUIV." if label == "IMPAIRMENT" else ""
    n = ctx.frames
    # ---- world: nearly black
    B.world_gradient(top="#030409", bottom="#010103", strength=0.4)
    R_ = 0.5
    chrome = B.pbr("chrome", "#E4E8EE", rough=0.07, metal=1.0, bump=0.01, bump_scale=300, rough_var=0.03, color_var=0.03)
    satin = B.pbr("satin", "#2B2E34", rough=0.35, metal=1.0, bump=0.02, bump_scale=400, aniso=0.5)
    # backing dash: dark leather
    dash = B.pbr("dash", "#0E0F12", rough=0.55, bump=0.5, bump_scale=420, sheen=0.3, spec=0.4, coords="Object")
    B.plane("dash", (0, 0.2, 0), 9, dash, rot=(90, 0, 0))
    # housing tube
    B.cylinder("g_tube", (0, 0.11, 0), r=R_ + 0.07, depth=0.22, m=satin, rot=(90, 0, 0))
    B.torus("g_bezel", (0, -0.0, 0), major=R_ + 0.045, minor=0.035, m=chrome, rot=(90, 0, 0))
    B.torus("g_bezel_in", (0, -0.005, 0), major=R_ + 0.01, minor=0.014, m=B.pbr("bezel_in", "#08090B", rough=0.3, metal=0.0), rot=(90, 0, 0))
    B.torus("g_outer", (0, 0.04, 0), major=R_ + 0.075, minor=0.02, m=satin, rot=(90, 0, 0))
    for i in range(4):
        a = R(45 + 90 * i)
        B.sphere("screw", ((R_ + 0.115) * math.cos(a) * 1.0, 0.0, (R_ + 0.115) * math.sin(a)), 0.016, chrome, segs=16, rings=8)
    # face
    face = B.pbr("g_face", "#111317", rough=0.65, bump=0.03, bump_scale=900, spec=0.35, aniso=0.4, color_var=0.08)
    B.cylinder("g_face", (0, 0.02, 0), r=R_, depth=0.02, m=face, rot=(90, 0, 0))
    # subtle radial gradient disc (inner glow ring)
    ring = B.pbr("g_ring", "#07080A", rough=0.5)
    B.cylinder("g_ring", (0, 0.0075, 0), r=R_ - 0.02, depth=0.002, m=ring, rot=(90, 0, 0))
    # coloured arc segments
    nseg = 54
    gap = 0.0016
    seg_data = []
    for i in range(nseg):
        v0, v1 = i / nseg + gap, (i + 1) / nseg - gap
        vm = (i + 0.5) / nseg
        col = _seg_color(1.0 - vm if invert else vm)
        m = B.emit("seg%d" % i, col, 0.5)
        o = _prism("seg%d" % i, _wedge(v0, v1, 0.385, 0.44), 0.006, 0.0, m)
        o.location.y = -0.004
        seg_data.append((vm, m, col))
    # ticks
    tick_m = B.pbr("tick", "#F4F4F4", rough=0.5, emission="#FFFFFF", emit=0.6)
    ticks = []
    for i in range(51):
        v = i / 50
        major = i % 5 == 0
        a = R(_gauge_ang(v))
        r0, r1 = 0.455, 0.455 + (0.042 if major else 0.022)
        w = 0.0042 if major else 0.0024
        ca, sa = math.cos(a), math.sin(a)
        nx, nz = -sa, ca
        poly = [(r0 * ca - nx * w, r0 * sa - nz * w), (r1 * ca - nx * w, r1 * sa - nz * w),
                (r1 * ca + nx * w, r1 * sa + nz * w), (r0 * ca + nx * w, r0 * sa + nz * w)]
        ticks.append(poly)
    verts, faces = [], []
    for poly in ticks:
        b0 = len(verts)
        for (x, z) in poly:
            verts.append((x, -0.002, z))
        for (x, z) in poly:
            verts.append((x, 0.003, z))
        faces += [(b0, b0 + 1, b0 + 2, b0 + 3), (b0 + 7, b0 + 6, b0 + 5, b0 + 4)]
        for i in range(4):
            j = (i + 1) % 4
            faces.append((b0 + i, b0 + 4 + i, b0 + 4 + j, b0 + j))
    _mesh_obj("g_ticks", verts, faces, tick_m)
    # numbers + label
    txt_m = B.pbr("g_txt", "#EDEDED", rough=0.5, emission="#FFFFFF", emit=0.35)
    for i, num in enumerate(("0", "20", "40", "60", "80", "100")):
        v = i / 5
        a = R(_gauge_ang(v))
        rr = 0.325
        t = B.text3d(num, (rr * math.cos(a), -0.003, rr * math.sin(a)), size=0.036, m=txt_m, extrude=0.0015, bevel=0.0, font=FONT_BOLD)
    B.text3d(label, (0, -0.003, -0.20), size=0.050, m=txt_m, extrude=0.002, bevel=0.0, font=FONT_BLACK, spacing=1.12)
    if unit:
        B.text3d(unit, (0, -0.003, -0.265), size=0.024, m=B.pbr("g_txt2", "#9AA0AA", rough=0.5, emission="#9AA0AA", emit=0.3),
                 extrude=0.001, bevel=0.0, font=FONT_BOLD, spacing=1.2)
    # needle
    nd = B.pbr("needle", "#FF4A1C", rough=0.22, coat=0.8, coat_rough=0.05, emission="#FF3A10", emit=0.9, bump=0.0)
    poly = [(-0.010, -0.085), (-0.018, -0.03), (-0.013, 0.0), (-0.0035, 0.43), (0.0035, 0.43), (0.013, 0.0), (0.018, -0.03), (0.010, -0.085)]
    needle = _prism("needle", poly, 0.008, 0.0, nd)
    piv = B.empty("needle_pivot", (0, -0.016, 0))
    B.parent(needle, piv, keep=False)
    needle.location = (0, 0, 0)
    hub = B.sphere("hub", (0, -0.026, 0), 0.036, chrome, segs=32, rings=16, scale=(1, 0.55, 1))
    B.sphere("hub_cap", (0, -0.034, 0), 0.014, B.pbr("hubcap", "#0A0A0C", rough=0.3), segs=16, rings=8, scale=(1, 0.4, 1))

    def phi(v):
        return R(-135.0 + 270.0 * v)

    if not ctx.native:
        piv.rotation_euler = (0, phi(value), 0)
        for vm, m, col in seg_data:
            _set_emit_strength(m, 4.2 if vm <= value else 0.22)
    else:
        # damped-spring swing with ~9% overshoot over the first 72% of frames
        T = max(2, int(n * 0.72))
        track = []
        for f in range(1, n + 1):
            t = min(1.0, (f - 1) / (T - 1))
            x = 1.0 - math.exp(-6.2 * t) * math.cos(8.2 * t) if t < 1.0 else 1.0
            x = x * (0.0 if f == 1 else 1.0)
            v = max(0.0, min(1.0, value * x))
            track.append(v)
            piv.rotation_euler = (0, phi(v), 0)
            piv.keyframe_insert("rotation_euler", frame=f)
        B._set_interp(piv.animation_data.action, 'LINEAR')
        for vm, m, col in seg_data:
            en = _emit_node(m)
            lit = [(f + 1) for f, v in enumerate(track) if v >= vm]
            cur = None
            for f in range(1, n + 1):
                on = track[f - 1] >= vm
                if on != cur:
                    if cur is not None:
                        en.inputs["Strength"].default_value = 4.2 if not on else 0.22
                        en.inputs["Strength"].keyframe_insert("default_value", frame=f - 1)
                    en.inputs["Strength"].default_value = 4.2 if on else 0.22
                    en.inputs["Strength"].keyframe_insert("default_value", frame=f)
                    cur = on
            _linear_mat(m)
    # glass dome
    gm = B.glass("g_glass", "#FFFFFF", rough=0.0, ior=1.5, thin=True)
    dome = B.sphere("g_dome", (0, 0.0, 0), R_ + 0.015, gm, segs=96, rings=48, scale=(1, 0.16, 1))
    _hide_shadow(dome)
    # lights: low-key
    tgt = (0, 0, 0)
    B.area("g_soft", (1.2, -2.5, 1.4), tgt, 70, "#FFFFFF", 0.35, 'RECTANGLE').scale = (1.0, 0.18, 1.0)     # reflection strip in glass
    B.spot("g_key", (-1.8, -2.6, 1.6), tgt, 260, ctx.col("key"), 28, 0.6, 0.15)
    B.area("g_rim", (1.6, 1.6, 0.4), tgt, 600, ctx.col("rim"), 0.9)
    cam, t = B.camera((0.12, -3.3, 0.18), (0, 0, -0.06), 52, fstop=2.8)
    return {"camera": cam, "target": t, "subject": (0, 0, 0), "move_scale": 1.4,
            "glare": {"kind": "Bloom", "strength": 0.6, "threshold": 1.0, "size": 0.7},
            "jitter_scale": 0.3, "light_jitter_scale": 0.0, "exposure": 0.2}


# =============================================================== kitchen (glass of water on the counter)
_GH = 0.125      # glass height (m)


def _r_out(z):
    return 0.0335 + (0.0400 - 0.0335) * (z / _GH)


def _r_in(z):
    return _r_out(z) - 0.0024


def _lathe_obj(name, profile, mat, sides=96):
    """Surface of revolution about Z from [(r, z), ...] (r ~ 0 = pole), outward normals, smooth with sharp rims."""
    verts, faces, rows = [], [], []
    for r, z in profile:
        if r < 1e-7:
            verts.append((0.0, 0.0, z))
            rows.append([len(verts) - 1])
        else:
            idx = []
            for k in range(sides):
                a = 2 * math.pi * k / sides
                verts.append((r * math.cos(a), r * math.sin(a), z))
                idx.append(len(verts) - 1)
            rows.append(idx)
    for i in range(len(rows) - 1):
        a, b = rows[i], rows[i + 1]
        for k in range(sides):
            k2 = (k + 1) % sides
            if len(a) == 1 and len(b) == 1:
                continue
            if len(a) == 1:
                faces.append((a[0], b[k2], b[k]))
            elif len(b) == 1:
                faces.append((a[k], a[k2], b[0]))
            else:
                faces.append((a[k], a[k2], b[k2], b[k]))
    ob = _mesh_obj(name, verts, faces, mat, smooth=True)
    if hasattr(ob.data, "set_sharp_from_angle"):
        ob.data.set_sharp_from_angle(angle=R(50))
    return ob


def _glass_profile():
    p = [(0.0, 0.0), (0.028, 0.0), (0.0325, 0.0012), (0.0335, 0.004)]
    for z in (0.02, 0.05, 0.08, 0.11, _GH - 0.002):
        p.append((_r_out(z), z))
    p += [(_r_out(_GH) - 0.0003, _GH), (_r_out(_GH) - 0.0012, _GH + 0.0006), (_r_in(_GH) + 0.0003, _GH)]
    for z in (0.11, 0.08, 0.05, 0.025, 0.016):
        p.append((_r_in(z), z))
    p += [(_r_in(0.016) - 0.003, 0.0125), (0.0, 0.0135)]
    return p


def _water_profile(level):
    """Water body overlapping the inner wall by 0.6 mm (clean refraction), meniscus climbing the wall."""
    rr = lambda z: _r_in(z) + 0.0006
    p = [(0.0, 0.0118), (rr(0.016) - 0.002, 0.0118), (rr(0.016), 0.016)]
    for z in (0.03, 0.05, 0.07, 0.09, 0.11):
        if z < level - 0.004:
            p.append((rr(z), z))
    p += [(rr(level - 0.002), level - 0.002), (_r_in(level) - 0.0012, level + 0.0016),
          (_r_in(level) - 0.006, level + 0.0003), (0.0, level)]
    return p


def _tile_mat(name, col="#EEF1F0", col2="#E2E8E6", grout="#B4B8B6"):
    """Glossy subway tiles (0.15 x 0.075 m) on a wall in the XZ plane."""
    m, nt, o = B._new_mat(name)
    b = B.N(nt, "ShaderNodeBsdfPrincipled", (300, 0))
    tc = B.N(nt, "ShaderNodeTexCoord", (-900, 0))
    mp = B.N(nt, "ShaderNodeMapping", (-700, 0))
    mp.inputs["Rotation"].default_value = (R(90), 0.0, 0.0)
    B.L(nt, tc.outputs["Object"], mp.inputs["Vector"])
    br = B.N(nt, "ShaderNodeTexBrick", (-450, 0))
    br.offset = 0.5
    for k, v in (("Scale", 1.0), ("Mortar Size", 0.0035), ("Mortar Smooth", 0.3), ("Brick Width", 0.15),
                 ("Row Height", 0.075), ("Bias", 0.0)):
        br.inputs[k].default_value = v
    br.inputs["Color1"].default_value = B.rgba(col)
    br.inputs["Color2"].default_value = B.rgba(col2)
    br.inputs["Mortar"].default_value = B.rgba(grout)
    B.L(nt, mp.outputs[0], br.inputs["Vector"])
    B.L(nt, br.outputs["Color"], b.inputs["Base Color"])
    rmap = B.N(nt, "ShaderNodeMapRange", (-200, -150))
    rmap.inputs["To Min"].default_value = 0.08
    rmap.inputs["To Max"].default_value = 0.7
    B.L(nt, br.outputs["Fac"], rmap.inputs["Value"])
    B.L(nt, rmap.outputs[0], b.inputs["Roughness"])
    bp = B.N(nt, "ShaderNodeBump", (0, -300), Strength=0.6, Distance=0.002)
    inv = B.N(nt, "ShaderNodeMath", (-200, -300), a_operation='SUBTRACT')
    inv.inputs[0].default_value = 1.0
    B.L(nt, br.outputs["Fac"], inv.inputs[1])
    B.L(nt, inv.outputs[0], bp.inputs["Height"])
    B.L(nt, bp.outputs[0], b.inputs["Normal"])
    b.inputs["Coat Weight"].default_value = 0.6
    b.inputs["Coat Roughness"].default_value = 0.05
    B.L(nt, b.outputs[0], o.inputs["Surface"])
    return m


def _faucet(x, y, chrome):
    cd = bpy.data.curves.new("faucet_curve", 'CURVE')
    cd.dimensions = '3D'
    cd.bevel_depth = 0.011
    cd.bevel_resolution = 6
    cd.resolution_u = 24
    sp = cd.splines.new('BEZIER')
    pts = [(x, y, 0.0), (x, y, 0.29), (x, y - 0.06, 0.365), (x, y - 0.14, 0.33), (x, y - 0.16, 0.265)]
    sp.bezier_points.add(len(pts) - 1)
    for bp, p in zip(sp.bezier_points, pts):
        bp.co = p
        bp.handle_left_type = bp.handle_right_type = 'AUTO'
    ob = bpy.data.objects.new("faucet", cd)
    B.coll().objects.link(ob)
    ob.data.materials.append(chrome)
    B.cylinder("faucet_base", (x, y, 0.012), r=0.026, depth=0.024, m=chrome, verts=48, bevel=0.003)
    B.cylinder("faucet_tip", (x, y - 0.16, 0.262), r=0.0135, depth=0.018, m=chrome, verts=32)
    B.cylinder("faucet_lever", (x + 0.03, y, 0.16), r=0.006, depth=0.07, m=chrome, rot=(0, 70, 0), verts=24)
    return ob


def kitchen(ctx, power="on", glass="full"):
    """Close-up of a glass of water on a kitchen counter; faucet, lemons and a bright window soft behind it.
    power: on (daylight + warm key) | off (night, moonlight only).  glass: full | half | empty."""
    rng = ctx.rng
    if power is True or power is False:     # YAML 1.1 reads `on`/`off` as booleans
        power = "on" if power else "off"
    on = power != "off"
    if on:
        B.world_sky(sun_elev=32.0, sun_rot=160.0, strength=0.22, sun_disc=False)
    else:
        B.world_gradient(top="#0B1633", bottom="#03060E", strength=0.22)
    # ---- counter, wall with a window behind the counter
    stone = B.pbr("counter", "#2C3130", rough=0.24, bump=0.03, bump_scale=320, color_var=0.10, coat=0.55, coat_rough=0.05)
    B.cube("counter", (0.0, 0.25, -0.02), (2.6, 1.4, 0.04), stone, bevel=0.003)
    B.cube("counter_front", (0.0, -0.45, -0.32), (2.6, 0.02, 0.56), B.pbr("cab", "#5E7F72", rough=0.45, bump=0.05))
    WY, W0, W1, Z0, Z1 = 0.63, -0.55, 0.55, 0.16, 1.15
    tiles = _tile_mat("tiles")
    paint = B.pbr("wall", "#EFE9DF", rough=0.8, bump=0.04, bump_scale=220)
    B.cube("wall_low", (0.0, WY, Z0 / 2), (2.6, 0.02, Z0), tiles)
    B.cube("wall_l", ((W0 - 1.3) / 2, WY, (Z0 + 2.0) / 2), (W0 + 1.3, 0.02, 2.0 - Z0), tiles)
    B.cube("wall_r", ((W1 + 1.3) / 2, WY, (Z0 + 2.0) / 2), (1.3 - W1, 0.02, 2.0 - Z0), tiles)
    B.cube("wall_top", (0.0, WY, (Z1 + 2.0) / 2), (W1 - W0, 0.02, 2.0 - Z1), paint)
    frame_m = B.pbr("win_frame", "#F4F1EA", rough=0.35, bump=0.02)
    B.cube("sill", (0.0, WY - 0.03, Z0 + 0.012), (W1 - W0 + 0.08, 0.10, 0.024), frame_m, bevel=0.004)
    for nm, loc, size in (("fr_l", (W0, WY + 0.02, (Z0 + Z1) / 2), (0.04, 0.07, Z1 - Z0)),
                          ("fr_r", (W1, WY + 0.02, (Z0 + Z1) / 2), (0.04, 0.07, Z1 - Z0)),
                          ("fr_t", (0.0, WY + 0.02, Z1), (W1 - W0, 0.07, 0.04)),
                          ("fr_m", (0.0, WY + 0.04, (Z0 + Z1) / 2), (0.025, 0.04, Z1 - Z0)),
                          ("fr_h", (0.0, WY + 0.04, 0.66), (W1 - W0, 0.04, 0.025))):
        B.cube(nm, loc, size, frame_m, bevel=0.003)
    # garden outside (soft green bokeh by day, dark shapes by night)
    leaf = B.pbr("bush", "#3F7A3A" if on else "#0E1A14", rough=0.7, bump=0.4, bump_scale=60, color_var=0.25, sss=0.1)
    for i in range(9):
        B.sphere("bush%d" % i, (rng.uniform(-1.3, 1.3), rng.uniform(1.6, 2.8), rng.uniform(-0.1, 0.55)),
                 rng.uniform(0.35, 0.7), leaf, segs=24, rings=12)
    # ---- props behind the glass
    chrome = B.pbr("chrome", "#E4E8EE", rough=0.06, metal=1.0, bump=0.005, bump_scale=300, rough_var=0.02, color_var=0.02)
    _faucet(-0.17, 0.50, chrome)
    bowl = B.pbr("bowl", "#F3EFE8", rough=0.18, coat=0.6, bump=0.02)
    _lathe_obj("bowl", [(0.0, 0.0), (0.045, 0.0), (0.085, 0.03), (0.11, 0.07), (0.106, 0.072), (0.08, 0.034),
                        (0.042, 0.008), (0.0, 0.008)], bowl, sides=64).location = (0.22, 0.34, 0.0)
    lemon = B.pbr("lemon", "#F2C21E", rough=0.42, bump=0.35, bump_scale=180, color_var=0.15, sss=0.05, coat=0.2)
    for i, (dx, dy, dz) in enumerate(((-0.03, -0.01, 0.05), (0.035, 0.02, 0.05), (0.0, 0.03, 0.085))):
        B.sphere("lemon%d" % i, (0.22 + dx, 0.34 + dy, dz), 0.036, lemon, segs=32, rings=16, scale=(1.0, 1.0, 1.25),
                 rot=(rng.uniform(-30, 30), 80, rng.uniform(0, 180)))
    board = B.wood("board", "#A8743F", "#6B4422", scale=6.0, rough=0.5)
    B.cube("board", (0.40, WY - 0.05, 0.16), (0.26, 0.018, 0.33), board, bevel=0.006, rot=(-10, 0, 4))
    pot = B.pbr("pot", "#B5653F", rough=0.7, bump=0.2, bump_scale=90)
    B.cylinder("pot", (-0.36, 0.44, 0.05), r=0.05, depth=0.10, m=pot, verts=40, bevel=0.004)
    herb = B.pbr("herb", "#4E8F3A", rough=0.55, sss=0.15, color_var=0.2)
    for i in range(14):
        B.sphere("herb%d" % i, (-0.36 + rng.uniform(-0.05, 0.05), 0.44 + rng.uniform(-0.05, 0.05), 0.12 + rng.uniform(0, 0.09)),
                 rng.uniform(0.018, 0.03), herb, segs=12, rings=6, scale=(1.0, 0.5, 1.6))
    # ---- the glass + water
    gm = B.glass("glass", "#FFFFFF", rough=0.0, ior=1.5)
    _lathe_obj("glass", _glass_profile(), gm, sides=128)
    wm = B.glass("water", "#EAF6FF", rough=0.0, ior=1.333)
    level = {"full": 0.104, "half": 0.064}.get(glass)
    if level:
        _lathe_obj("water", _water_profile(level), wm, sides=128)
    else:
        # just emptied: a thin film at the bottom + droplets clinging to the inner wall
        _lathe_obj("water_film", [(0.0, 0.0128), (_r_in(0.016) - 0.0025, 0.0128), (_r_in(0.016) - 0.0035, 0.0142),
                                  (0.0, 0.0146)], wm, sides=96)
        for i in range(16):
            z = rng.uniform(0.022, 0.11)
            a = rng.uniform(0, 2 * math.pi)
            rd = rng.uniform(0.0012, 0.0028)
            rr = _r_in(z) - rd * 0.35
            B.sphere("drop%d" % i, (rr * math.cos(a), rr * math.sin(a), z), rd, wm, segs=16, rings=8,
                     scale=(1.0, 1.0, 1.35))
    # ---- lights
    if on:
        sun_d = Vector((0.28, -1.0, -0.62)).normalized()          # direction the sunlight travels (through the window)
        s = B.sun("kitchen_sun", (0, 0, 0), 2.6, "#FFE4BF", 2.2)
        s.rotation_euler = (-sun_d).to_track_quat('Z', 'Y').to_euler()
        s["no_jitter"] = True
        B.area("window_fill", (0.0, WY + 0.15, 0.62), (0.0, 0.0, 0.08), 38, "#CFE2FF", 1.0, 'RECTANGLE')
        B.area("key", (-0.45, -0.38, 0.42), (0.0, 0.0, 0.06), 9, ctx.col("key", "#FFE3C4"), 0.45)
        B.area("glass_strip", (0.32, -0.10, 0.10), (0.0, 0.0, 0.06), 6, "#FFFFFF", 0.25, 'RECTANGLE').scale = (0.15, 1.0, 1.0)
        expo = -0.35
    else:
        mo = B.sun("moon", (0, 0, 0), 0.35, "#8FB0FF", 1.5)
        mo.rotation_euler = Vector((0.3, 1.0, 0.75)).normalized().to_track_quat('Z', 'Y').to_euler()
        B.area("window_fill", (0.0, WY + 0.2, 0.6), (0.0, 0.0, 0.08), 9, "#6F90E8", 1.0, 'RECTANGLE')
        B.area("glass_strip", (0.32, -0.10, 0.10), (0.0, 0.0, 0.06), 0.8, "#9DB8FF", 0.25, 'RECTANGLE').scale = (0.15, 1.0, 1.0)
        expo = 0.9
    cam, t = B.camera((0.0, -0.50, 0.165), (0.0, 0.0, 0.064), lens=50, fstop=2.2, focus=(0.0, -0.036, 0.06))
    return {"camera": cam, "target": t, "subject": (0.0, 0.0, 0.065), "move_scale": 0.2,
            "glare": {"kind": "Bloom", "strength": 0.35, "threshold": 1.2, "size": 0.6},
            "jitter_scale": 0.25, "light_jitter_scale": 0.0, "exposure": expo}
