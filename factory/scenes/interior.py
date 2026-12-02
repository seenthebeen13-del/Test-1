"""Interior / prop scenes for "What If Lab": bedroom, clock, brain, gauge (Cycles, bpy).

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
    dly = fy + 0.004 * s
    gh, _ = seg_object("clock_ghost", _ghost_text(text), h, ghost, depth=0.004 * s, loc=(cx, dly + 0.002 * s, zc), ghost=True)
    d, _ = seg_object("clock_digits", text, h, lit, depth=0.006 * s, loc=(cx, dly, zc))
    out = {"digits": d, "ghost": gh, "lit": lit, "W": W, "H": H, "D": D, "front": (cx, fy, zc), "red": red, "h": h, "tw": tw,
           "split": []}
    if glitch:
        cy_ = (0.10, 0.9, 1.0)
        for nm, off, col in (("cyan", -1, (0.05, 0.9, 1.0)), ("red2", 1, (1.0, 0.1, 0.1))):
            m = B.emit("seg_" + nm, col, strength * 0.9)
            o, _ = seg_object("clock_" + nm, text, h, m, depth=0.006 * s, loc=(cx + off * 0.0035 * s, dly - 0.0015 * s, zc))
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
            amp = rng.choice([0.002, 0.004, 0.010, 0.014]) * ck["h"] / 0.045
            o.location.x = ck["front"][0] + off * amp
            o.location.z = ck["front"][2] + rng.uniform(-0.0015, 0.0015)
            o.keyframe_insert("location", frame=f)
            e2 = _emit_node(m)
            e2.inputs["Strength"].default_value = base * 0.9 * (v / base) * rng.choice([0.5, 1.0, 1.2])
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
WIN = (0.4, 1.0, 1.0, 2.1)  # back-wall window rect (u from X0, v from floor)
DOOR = (1.8, 2.7, 0.0, 2.1)  # front-wall door rect


def _wall_mat(ctx, mood, time, name="wall"):
    if mood == "hallucination":
        m = B.pbr(name, "#7A6A9A", rough=0.75, bump=0.06, bump_scale=60, color_var=0.05, coords="World")
        nt = m.node_tree
        b = nt.nodes[m["bsdf"]]
        tc = B.N(nt, "ShaderNodeTexCoord", (-1100, 400))
        mp = B.N(nt, "ShaderNodeMapping", (-900, 400), Scale=(0.9, 0.9, 0.9))
        B.L(nt, tc.outputs["World"], mp.inputs["Vector"])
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
        b.inputs["Emission Strength"].default_value = 0.10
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
    B.L(nt, g.outputs["Color"], mix.inputs["A"])
    mix.inputs["B"].default_value = (*B.hexc(c3), 1)
    B.L(nt, mix.outputs["Result"], b.inputs["Base Color"])
    B.L(nt, b.outputs[0], o.inputs["Surface"])
    return m


def _rug_mat(c1, c2):
    m, nt, o = B._new_mat("rug")
    b = B.N(nt, "ShaderNodeBsdfPrincipled", (300, 0), Roughness=0.95)
    b.inputs["Sheen Weight"].default_value = 0.5
    tc = B.N(nt, "ShaderNodeTexCoord", (-900, 0))
    wv = B.N(nt, "ShaderNodeTexWave", (-600, 100), Scale=5.5, Distortion=1.5, Detail=2.0)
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
    mp = B.N(nt, "ShaderNodeMapping", (-700, 0), Scale=(22.0, 22.0, 22.0))
    B.L(nt, tc.outputs["Object"], mp.inputs["Vector"])
    ck = B.N(nt, "ShaderNodeTexChecker", (-450, 100), Scale=1.0)
    B.L(nt, mp.outputs[0], ck.inputs["Vector"])
    vo = B.N(nt, "ShaderNodeTexVoronoi", (-450, -150), Scale=1.0)
    B.L(nt, mp.outputs[0], vo.inputs["Vector"])
    vo.feature = 'F1'
    sep = B.N(nt, "ShaderNodeSeparateColor", (-250, -150))
    B.L(nt, vo.outputs["Color"], sep.inputs[0])
    th = B.N(nt, "ShaderNodeMath", (-50, -150), a_operation='GREATER_THAN')
    th.inputs[1].default_value = 0.82
    B.L(nt, sep.outputs[0], th.inputs[0])
    mu = B.N(nt, "ShaderNodeMath", (150, -50), a_operation='MULTIPLY')
    B.L(nt, th.outputs[0], mu.inputs[0]); B.L(nt, ck.outputs["Fac"], mu.inputs[1])
    em = B.N(nt, "ShaderNodeEmission", (350, -100), Strength=6.0)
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
    _box("footboard", (BX, by0 + 0.02, 0.5), (bw + 0.02, 0.05, 0.48), wood_m, bevel=0.015)
    sheet = B.fabric("sheet", "#E9E2D2", sheet := 0.5, 300, 0.85) if False else B.fabric("sheet", "#E9E2D2", 0.5, 300, 0.85)
    _box("mattress", (BX, cy, 0.41), (bw - 0.1, by1 - by0 - 0.1, 0.22), sheet, bevel=0.045)
    # pillows
    pm = B.fabric("pillow", "#F1ECE0", 0.7, 260, 0.85)
    pm2 = B.fabric("pillow2", "#D98A4E", 0.7, 260, 0.85)
    for nm, loc, sz, rz, m in (("pillow1", (BX, 3.28, top + 0.075), (0.62, 0.40, 0.15), 0, pm),
                               ("pillow2", (BX + 0.46, 3.45, top + 0.08), (0.45, 0.30, 0.15), 8, pm2),
                               ("pillow3", (BX - 0.46, 3.43, top + 0.08), (0.45, 0.30, 0.15), -6, pm)):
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
            lw = _smooth(2.6, 2.15, y)                      # leg weight
            hl = 0.075 + 0.02 * _smooth(1.6, 2.1, y)
            leg = hl * (math.exp(-((dx - 0.115) / 0.075) ** 2) + math.exp(-((dx + 0.115) / 0.075) ** 2))
            tor = (0.13 + 0.05 * _smooth(2.35, 2.85, y)) * math.exp(-(dx / 0.185) ** 2)
            hips = 0.03 * math.exp(-((y - 2.35) / 0.2) ** 2)
            z += leg * lw + tor * (1 - lw) + hips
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
    nx, ny = 1.38, 3.40
    _box("ns_top", (nx, ny, 0.545), (0.48, 0.42, 0.04), wood_m, bevel=0.01)
    _box("ns_body", (nx, ny, 0.30), (0.44, 0.38, 0.46), wood_m, bevel=0.008)
    _box("ns_drawer", (nx, ny - 0.195, 0.38), (0.38, 0.015, 0.16), B.wood("ns_dr", "#A87848", "#6A4426", 2.4, 0.35), bevel=0.006)
    B.sphere("ns_knob", (nx, ny - 0.215, 0.38), 0.014, B.metal("knob", "#C9A24A", 0.25), segs=24, rings=12)
    B.cylinder("ns_leg", (nx, ny, 0.04), r=0.0, depth=0.0) if False else None
    top = 0.565
    out = {"top": top, "nx": nx, "ny": ny}
    if clock_text is not None:
        ck = build_clock(ctx, clock_text, (nx - 0.06, ny - 0.15, top), 1.0 * big, glitch)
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
    specs = [(-0.55, 2.0, 0.34, 0.46, ("#2B3A7A", "#E8A46A", "#F6D58A")),
             (0.15, 2.0, 0.34, 0.46, ("#1F4F5A", "#F29B7A", "#FFF0C9")),
             (0.85, 2.0, 0.34, 0.46, ("#5A2F6A", "#F2C46E", "#FFE9B8"))]
    for i, (x, z, w, h, cols) in enumerate(specs):
        _box("pf%d" % i, (x, Y1 - 0.015, z), (w + 0.04, 0.025, h + 0.04), fm, bevel=0.004)
        p = B.plane("poster%d" % i, (x, Y1 - 0.0275, z), 1.0, _poster_mat(i, *cols), rot=(90, 0, 0))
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
    _box("hall_floor", (0.35, Y0 - 1.4, -0.015), (1.8, 2.8, 0.03), hf)
    _box("hall_wl", (-0.55, Y0 - 1.4, 1.3), (0.04, 2.8, 2.6), hw)
    _box("hall_wr", (1.25, Y0 - 1.4, 1.3), (0.04, 2.8, 2.6), hw)
    _box("hall_ceil", (0.35, Y0 - 1.4, 2.6), (1.8, 2.8, 0.04), hw)
    lightcol = "#BFD2FF" if mood != "hallucination" else "#C8FFB0"
    em = B.emit("hall_light", lightcol, 9.0 if shadow else 3.0)
    _box("hall_window", (0.35, Y0 - 2.78, 1.45), (1.3, 0.04, 1.8), em)
    B.area("hall_fill", (0.35, Y0 - 2.4, 2.2), (0.35, Y0 + 1.2, 0.2), 90 if shadow else 40, lightcol, 1.2, 'RECTANGLE')
    if shadow:
        _shadow_figure(ctx, (0.40, Y0 - 1.9, 0.0))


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
    mr = B.N(nt, "ShaderNodeMapRange", (-250, 0), From_Min=0.35, From_Max=0.65, To_Min=0.55, To_Max=0.97)
    B.L(nt, nz.outputs["Fac"], mr.inputs["Value"])
    mix2 = B.N(nt, "ShaderNodeMath", (-50, -100), a_operation='MULTIPLY')
    B.L(nt, mr.outputs[0], mix2.inputs[0])
    inv = B.N(nt, "ShaderNodeMapRange", (-250, -250), From_Min=0.0, From_Max=1.0, To_Min=1.0, To_Max=0.45)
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
    parts.append(B.sphere("sf_torso", (x, y, z + 1.45), 0.22, m, scale=(0.75, 0.38, 1.35)))
    parts.append(B.sphere("sf_hips", (x, y, z + 1.05), 0.17, m, scale=(0.85, 0.5, 0.8)))
    for sx in (-1, 1):
        parts.append(B.capsule("sf_arm", (x + sx * 0.2, y, z + 1.68), (x + sx * 0.3, y, z + 0.62), 0.032, m)[0])
        parts.append(B.capsule("sf_leg", (x + sx * 0.08, y, z + 1.0), (x + sx * 0.1, y, z + 0.0), 0.06, m)[0])
    for p in parts:
        p.visible_shadow = False


def _rig_sky(ctx, time, mood):
    if time == "dawn":
        B.world_sky(sun_elev=7.0, sun_rot=180.0, strength=0.9, sun_disc=False)
    else:
        top, bot = ("#0B1633", "#1A2B58") if mood != "hallucination" else ("#1A0F33", "#2E1F5A")
        B.world_gradient(top, bot, strength=0.9, stars=1.0, seed=ctx.rng.uniform(0, 50))


def bedroom(ctx, time="night", clock="11:59", max="awake_bed", warp=0.0, mood="normal", view="wide", shadow_figure=False):
    """Cozy lived-in bedroom (see module doc). max: awake_bed|asleep|none."""
    rng = ctx.rng
    night = time != "dawn"
    hall = mood == "hallucination"
    has_body = max in ("awake_bed", "asleep")
    _rig_sky(ctx, time, mood)
    _build_walls(ctx, mood, time, warp)
    _build_floor(ctx, time, mood)
    _build_window(ctx, time, mood)
    bed = _build_bed(ctx, time, has_body, rng, blanket_col="#2E7C86" if mood != "hallucination" else "#3A7A66")
    ns = _nightstand(ctx, time, mood, clock, glitch=False)
    _lamp(ctx, time, (1.55, 3.52, 0.565), 20.0 if night else 0.0)
    _desk(ctx, time, mood)
    _plant(ctx, (1.62, 2.55, 0.0), 1.15)
    _plant(ctx, (-1.62, 2.45, 0.0), 0.9) if False else None
    _fairy_lights(ctx, time)
    _frames(ctx, time)
    _door(ctx, time, mood, open_deg=40 if shadow_figure else 28, shadow=shadow_figure, view=view)
    # rug
    rug = B.cube("rug", (BX, 1.05, 0.02), (2.2, 1.5, 0.02), _rug_mat("#C2503A", "#E8D6B0"), bevel=0.008)
    # phone on the nightstand
    phone = _box("phone", (ns["nx"] + 0.1, ns["ny"] - 0.06, ns["top"] + 0.004), (0.07, 0.15, 0.008), B.pbr("phone", "#101216", rough=0.15, coat=0.5), bevel=0.003, rot=(0, 0, 12))
    pscr = B.emit("phone_screen", "#CFE8FF" if night else "#FFFFFF", 1.8)
    ps = B.plane("phone_scr", (ns["nx"] + 0.1, ns["ny"] - 0.06, ns["top"] + 0.0085), 1.0, pscr, rot=(0, 0, 12))
    ps.scale = (0.064, 0.142, 1)
    # Max
    head_tgt = (BX, 3.22, bed["top"] + 0.19)
    mx = None
    if max in ("awake_bed", "asleep"):
        mx = _max(ctx, outfit="pajamas", expr="tired" if max == "awake_bed" else "asleep", pose="lie", look=(0, 0),
                  loc=(BX, 2.0, bed["top"]), rot_z=0.0)
        _place_lying(mx, head_tgt)
    _bedroom_lights(ctx, time, mood, warp, ns, bed, mx is not None, max, shadow_figure, view)
    if mood == "hallucination":
        _halluc_fx(ctx, warp)
    # camera
    if view == "door":
        pos, tgt, lens = (BX + 0.0, 2.85, 1.18), (0.35, Y0, 1.05), 30
        cam, t = B.camera(pos, tgt, lens, fstop=2.8, focus=(0.35, Y0 - 1.0, 1.05))
        subject, ms = (0.35, Y0, 1.05), 3.6
    else:
        pos, tgt, lens = (BX - 0.05, -0.55, 1.55), (BX + 0.05, 2.9, 0.78), 26
        if max == "asleep":
            pos, tgt = (BX - 0.05, -0.55, 1.35), (BX + 0.05, 2.9, 0.75)
        cam, t = B.camera(pos, tgt, lens, fstop=3.2, focus=(BX, 3.15, 0.7))
        subject, ms = (BX + 0.05, 2.9, 0.78), 3.6
    if night:
        gl = {"kind": "Bloom", "strength": 0.55, "threshold": 0.9, "size": 0.7}
        expo = 0.6 if not hall else 0.5
    else:
        gl = {"kind": "Bloom", "strength": 0.45, "threshold": 1.2, "size": 0.7}
        expo = 0.0
    return {"camera": cam, "target": t, "subject": subject, "move_scale": ms, "glare": gl,
            "jitter_scale": 0.5 if view == "wide" else 0.15, "light_jitter_scale": 0.0, "exposure": expo}


def _place_lying(mx, head_tgt):
    """Translate Max's root so his head sits on the pillow."""
    bpy.context.view_layer.update()
    root, head = mx["root"], mx["head"]
    hp = head.matrix_world.translation if hasattr(head, "matrix_world") else Vector(head)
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
        s = B.sun("dawn_sun", rot=(-78, 0, 18), strength=7.0, color="#FFB877", angle=1.2)
        s["no_jitter"] = True
        B.area("sky_fill", (wx, Y1 + 0.3, 1.55), (wx + 0.3, 1.0, 1.0), 700, "#A9C4FF", 0.9, 'RECTANGLE').scale = (1, 1.2, 1)
        B.area("room_bounce", (0.0, 1.2, 2.5), (0.0, 2.4, 0.3), 160, "#FFE0BE", 2.5, 'RECTANGLE')
        B.volume_box("godrays", (BX - 0.5, 2.0, 1.35), (3.0, 3.6, 2.6), density=0.02, color="#FFE8C8", aniso=0.6)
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
    B.area("phone_glow", (ns["nx"] + 0.15, ns["ny"] - 0.35, ns["top"] + 0.25), (BX, 3.2, 0.75), 18, "#9BD6FF", 0.3, 'RECTANGLE')
    if hall:
        B.area("green_wash", (-1.5, 0.3, 2.0), (0.0, 2.5, 0.8), 160, "#6CFF8A", 1.0, 'RECTANGLE')
        B.area("purple_wash", (1.6, 0.4, 1.8), (0.0, 2.5, 0.8), 190, "#B040FF", 1.0, 'RECTANGLE')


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
    _lamp(ctx, "night", (1.62, 3.55, 0.565), 60.0)
    _fairy_lights(ctx, "night")
    _frames(ctx, "night")
    _desk(ctx, "night", "normal")
    _plant(ctx, (1.62, 2.55, 0.0), 1.15)
    wx = X0 + (WIN[0] + WIN[1]) / 2
    B.sun("moon", rot=(-62, 0, 22), strength=0.5, color="#8FB0FF", angle=2.0)
    B.area("sky_fill", (wx, Y1 + 0.35, 1.55), (wx + 0.2, 1.8, 0.8), 240, "#6F90E8", 1.0, 'RECTANGLE')
    fx, fy, fz = ck["front"]
    W = ck["W"]
    # lights: soft cool rim from the window side, faint warm key above-right, red glow comes from the digits
    B.area("clk_rim", (fx - 0.45, fy + 0.05, fz + 0.18), (fx, fy - 0.02, fz), 38, ctx.col("rim"), 0.25, 'RECTANGLE')
    B.area("clk_key", (fx + 0.5, fy - 0.7, fz + 0.45), (fx, fy, fz), 22, ctx.col("key"), 0.5, 'RECTANGLE')
    B.point("clk_glow", (fx, fy - 0.14, fz), 1.6, ck["red"], 0.04)
    d = max(0.5, W * 2.3)
    cam, t = B.camera((fx - 0.05 * d, fy - d, fz + 0.045 * d), (fx, fy, fz), 50, fstop=1.8)
    if glitch:
        _animate_glitch(ctx, ck)
    return {"camera": cam, "target": t, "subject": (fx, fy, fz), "move_scale": 0.35 * max(1.0, d / 0.6),
            "glare": {"kind": "Bloom", "strength": 0.7, "threshold": 0.8, "size": 0.75}, "jitter_scale": 0.35,
            "light_jitter_scale": 0.0, "exposure": 0.6}
