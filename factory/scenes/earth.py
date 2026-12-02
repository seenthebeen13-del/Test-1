"""Earth-surface night scenes: night_coast, reef, night_sky (see script wil-002-moon-gone).

All geometry/shading is procedural and deterministic (ctx.rng + mathutils.noise with fixed offsets).
"""
import bpy, bmesh, math
from mathutils import Vector, Matrix, noise as mnoise

from factory.scenes import base as B
from factory.scenes.space_earth import T, moon_material, shell_glow_material, _hide_from_rays

R = math.radians
_BMAX = max


# ------------------------------------------------------------------ shared helpers
def _max(ctx, **kw):
    """Build Max (real character if available, else a stand-in). Returns the result dict."""
    try:
        from factory.scenes.character import build_max
        return build_max(ctx, **kw)
    except Exception as e:  # noqa
        print("build_max unavailable, using stand-in:", e)
        loc = kw.get("loc", (0, 0, 0))
        rz = kw.get("rot_z", 0.0)
        root = B.empty("Max", loc)
        root.rotation_euler = (0, 0, R(rz))
        m = B.fabric("max_body", "#C8472A")
        body = B.sphere("max_body", (0, 0, 0.55), 0.3, m, scale=(1, 0.7, 1.7))
        head = B.sphere("max_head", (0, 0, 1.38), 0.15, B.pbr("max_head", ctx.col("skin", "#E8B08C"), rough=0.5))
        for o in (body, head):
            B.parent(o, root)
        return {"root": root, "head": head, "eyes": None, "chest": body, "feet": root, "height": 1.5}


def _gen_dir(t, tc):
    return t.vmath('NORMALIZE', tc.outputs["Generated"])


def night_world(ctx, moon_dir=None, fade=False, stars=1.0, moon_glow=1.0, top="#050C20", horizon="#12284A",
                sky_k=1.0, milky=None, seed=None):
    """Night sky world: gradient + 3 star layers + optional moon halo + optional Milky Way band.

    moon_fade: Value node output socket (0..1) multiplier for moon glow/sky (animated for moon_fade shots).
    milky: dict(normal=Vector, center=Vector, strength=float) or None.
    """
    w, nt, o = B._world()
    t = T(nt)
    moon_fade = None
    if fade:
        fv = nt.nodes.new("ShaderNodeValue")
        fv.label = "moon_fade"
        fv.outputs[0].default_value = 1.0
        moon_fade = fv.outputs[0]
    tc = t.node("ShaderNodeTexCoord")
    D = _gen_dir(t, tc)
    seed = ctx.rng.random() * 10 if seed is None else seed
    Ds = t.vmath('ADD', D, (seed, seed * 0.37, seed * 0.71))
    z = t.sepz(D)
    hz = t.ramp(z, -0.05, 0.75)
    base = t.cramp(t.math('POWER', hz, 0.6), [(0.0, ctx.col("bg", "#02040A")), (0.25, horizon), (1.0, top)])
    k = sky_k
    if moon_fade is not None:
        k = t.math('MULTIPLY', moon_fade_mix(t, moon_fade, 0.45, 1.0), sky_k)
    bg_e = B.N(nt, "ShaderNodeBackground", (200, 300))
    t.put(bg_e.inputs["Color"], base)
    t.put(bg_e.inputs["Strength"], k)
    total = bg_e.outputs[0]

    def add(sh):
        nonlocal total
        ad = B.N(nt, "ShaderNodeAddShader", (700, 0))
        nt.links.new(total, ad.inputs[0])
        nt.links.new(sh, ad.inputs[1])
        total = ad.outputs[0]

    horizon_fade = t.ramp(z, 0.00, 0.18)
    d = max(0.2, stars)
    star_layers = ((70.0, 0.10, 70.0, 0.10 * d, "#FFE8D0"), (190.0, 0.075, 30.0, 0.22 * d, "#FFFFFF"),
                   (520.0, 0.07, 12.0, 0.36 * d, "#CFE0FF"), (1100.0, 0.06, 5.0, 0.30 * d, "#FFFFFF"))
    mw = None
    if milky:
        N_ = tuple(Vector(milky["normal"]).normalized())
        C_ = tuple(Vector(milky["center"]).normalized())
        bd = t.math('ABSOLUTE', t.vmath('DOT_PRODUCT', D, N_))
        band = t.ramp(bd, 0.34, 0.0)                               # soft band
        core = t.ramp(bd, 0.11, 0.0)
        bulge = t.ramp(t.vmath('DOT_PRODUCT', D, C_), -0.2, 0.95)
        mw = (band, core, bulge)
    for scale, size, bright, keep, tint in star_layers:
        vo = t.node("ShaderNodeTexVoronoi")
        vo.voronoi_dimensions = '3D'
        vo.inputs["Scale"].default_value = scale
        t.put(vo.inputs["Vector"], Ds)
        cr = t.math('POWER', t.ramp(vo.outputs["Distance"], size, 0.0), 2.5)
        sep = t.node("ShaderNodeSeparateColor")
        nt.links.new(vo.outputs["Color"], sep.inputs[0])
        kk = keep
        if mw:
            kk = t.math('ADD', keep, t.math('MULTIPLY', mw[0], 0.5))
        gate = t.ramp(sep.outputs[0], t.math('SUBTRACT', 1.0, kk) if mw else 1.0 - keep, 1.0)
        mag = t.remap(sep.outputs[1], 0.0, 1.0, 0.25, 1.0)
        kstr = t.math('MULTIPLY', t.math('MULTIPLY', cr, gate), t.math('MULTIPLY', mag, bright * (1.0 + 0.0 * d)))
        kstr = t.math('MULTIPLY', kstr, horizon_fade)
        e = B.N(nt, "ShaderNodeEmission", (400, 0))
        e.inputs["Color"].default_value = B.rgba(tint)
        t.put(e.inputs["Strength"], kstr)
        add(e.outputs[0])
    if mw:
        band, core, bulge = mw
        # dust lanes + mottling
        dust = t.noise(Ds, 9.0, detail=12.0, rough=0.66, dist=0.35)
        lanes = t.ramp(dust, 0.36, 0.62)                         # 0 = dark lane
        mott = t.noise(Ds, 38.0, detail=7.0, rough=0.62)
        glow = t.math('MULTIPLY', band, t.math('ADD', 0.35, t.math('MULTIPLY', bulge, 1.0)))
        glow = t.math('MULTIPLY', glow, t.math('ADD', 0.45, t.math('MULTIPLY', lanes, 0.6)))
        glow = t.math('MULTIPLY', glow, t.math('ADD', 0.75, t.math('MULTIPLY', mott, 0.5)))
        glow = t.math('ADD', glow, t.math('MULTIPLY', t.math('MULTIPLY', core, lanes), 0.55))
        col = t.cramp(t.math('MULTIPLY', glow, 1.1), [(0.0, "#050A1C"), (0.4, "#1A2C78"), (0.75, "#5063B0"), (1.0, "#C8BCD6")])
        g = B.N(nt, "ShaderNodeEmission", (400, -300))
        t.put(g.inputs["Color"], col)
        t.put(g.inputs["Strength"], t.math('MULTIPLY', t.math('MULTIPLY', glow, horizon_fade), milky.get("strength", 0.8) * 0.12))
        add(g.outputs[0])
        # extra dense star dust inside the band
        vo = t.node("ShaderNodeTexVoronoi")
        vo.voronoi_dimensions = '3D'
        vo.inputs["Scale"].default_value = 900.0
        t.put(vo.inputs["Vector"], Ds)
        cr = t.math('POWER', t.ramp(vo.outputs["Distance"], 0.09, 0.0), 2.0)
        e = B.N(nt, "ShaderNodeEmission", (400, -450))
        e.inputs["Color"].default_value = B.rgba("#FFF4E0")
        t.put(e.inputs["Strength"], t.math('MULTIPLY', t.math('MULTIPLY', cr, band), t.math('MULTIPLY', lanes, 30.0)))
        add(e.outputs[0])
    if milky:
        ag = B.N(nt, "ShaderNodeEmission", (400, -800))
        ag.inputs["Color"].default_value = B.rgba("#2E7A6E")
        t.put(ag.inputs["Strength"], t.math('MULTIPLY', t.ramp(z, 0.22, 0.0), 0.22))
        add(ag.outputs[0])
        wb = B.N(nt, "ShaderNodeEmission", (400, -900))
        wb.inputs["Color"].default_value = B.rgba("#3A5FB0")
        t.put(wb.inputs["Strength"], t.math('MULTIPLY', t.ramp(t.math('ABSOLUTE', t.vmath('DOT_PRODUCT', D, N_)), 0.7, 0.0), 0.05))
        add(wb.outputs[0])
    if moon_dir is not None:
        md = tuple(Vector(moon_dir).normalized())
        dd = t.vmath('DOT_PRODUCT', D, md)
        halo = t.math('POWER', t.ramp(dd, 0.90, 1.0), 3.0)       # wide scattering halo
        halo2 = t.math('POWER', t.ramp(dd, 0.99, 1.0), 2.5)      # tight glow
        gl = t.math('ADD', t.math('MULTIPLY', halo, 0.45), t.math('MULTIPLY', halo2, 1.2))
        gk = moon_glow
        if moon_fade is not None:
            gk = t.math('MULTIPLY', moon_fade, moon_glow)
        e = B.N(nt, "ShaderNodeEmission", (400, -600))
        e.inputs["Color"].default_value = B.rgba("#8FB4FF")
        t.put(e.inputs["Strength"], t.math('MULTIPLY', gl, gk))
        add(e.outputs[0])
    nt.links.new(total, o.inputs["Surface"])
    return w, moon_fade


def moon_fade_mix(t, fade, lo, hi):
    """lo + (hi-lo)*fade"""
    return t.math('ADD', lo, t.math('MULTIPLY', fade, hi - lo))


def value_node(w_or_nt, name, v):
    nt = w_or_nt
    n = nt.nodes.new("ShaderNodeValue")
    n.label = name
    n.outputs[0].default_value = v
    return n


def _grid_mesh(name, x0, x1, y0, y1, nx, ny, hfun, mat=None):
    """Triangulated-quad grid with z = hfun(x, y) (python), shade smooth."""
    xs = [x0 + (x1 - x0) * i / nx for i in range(nx + 1)]
    ys = [y0 + (y1 - y0) * j / ny for j in range(ny + 1)]
    verts = [(x, y, hfun(x, y)) for y in ys for x in xs]
    faces = []
    w = nx + 1
    for j in range(ny):
        for i in range(nx):
            a = j * w + i
            faces.append((a, a + 1, a + w + 1, a + w))
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    o = bpy.data.objects.new(name, me)
    B.coll().objects.link(o)
    for p in me.polygons:
        p.use_smooth = True
    if mat:
        me.materials.append(mat)
    return o


def _fbm(x, y, z=0.0, oct=5, lac=2.0, gain=0.5):
    s, a, f = 0.0, 0.5, 1.0
    for _ in range(oct):
        s += a * mnoise.noise(Vector((x * f, y * f, z * f)))
        a *= gain
        f *= lac
    return s


def _lightlink(light_obj, receivers):
    """Restrict a light to the given objects (Cycles light linking)."""
    col = bpy.data.collections.new(light_obj.name + "_recv")
    bpy.context.scene.collection.children.link(col)
    for ob in receivers:
        # move into the receiver collection (also stays rendered)
        for c in list(ob.users_collection):
            c.objects.unlink(ob)
        col.objects.link(ob)
    light_obj.light_linking.receiver_collection = col
    return col


def _moon_dir(az_deg, el_deg):
    az, el = R(az_deg), R(el_deg)
    return Vector((math.sin(az) * math.cos(el), math.cos(az) * math.cos(el), math.sin(el)))


# ------------------------------------------------------------------ materials: coast
def sand_material(shore_y, hw_y, wet_w, slope, dry="#8A8B86", name="sand"):
    """Night sand: dry/wet/hw-mark by world Y (beach profile known analytically)."""
    m, nt, out_ = B._new_mat(name)
    t = T(nt)
    b = B.N(nt, "ShaderNodeBsdfPrincipled", (600, 0))
    geo = t.node("ShaderNodeNewGeometry")
    pos = geo.outputs["Position"]
    y = t.vmath('SEPARATE_XYZ', pos) if False else None
    sx = t.node("ShaderNodeSeparateXYZ")
    nt.links.new(pos, sx.inputs[0])
    yy = sx.outputs["Y"]
    n_big = t.noise(pos, 0.35, detail=5.0)
    n_mid = t.noise(pos, 3.0, detail=6.0)
    n_fine = t.noise(pos, 90.0, detail=3.0)
    # wetness: 1 near/below the waterline, fading back up the beach over wet_w metres; edge wobbles
    yw = t.math('ADD', yy, t.math('MULTIPLY', t.math('SUBTRACT', n_mid, 0.5), 2.2))
    wet = t.ramp(yw, shore_y - wet_w, shore_y - wet_w * 0.65)
    wet_lo = t.ramp(yw, shore_y - wet_w * 0.9, shore_y - wet_w * 0.25)
    wet = t.math('MAXIMUM', wet, 0.0)
    wet_amt = t.math('MULTIPLY', wet, 0.75)
    wet_amt = t.math('ADD', wet_amt, t.math('MULTIPLY', wet_lo, 0.25))
    # high-water mark: dark band of debris at hw_y (if inside beach)
    hw = t.ramp(t.math('ABSOLUTE', t.math('SUBTRACT', yw, hw_y)), 1.1, 0.25)
    hw = t.math('MULTIPLY', hw, t.ramp(n_fine, 0.2, 0.5))
    dry_c = t.cramp(n_big, [(0.0, dry), (1.0, B.mix_hex(dry, "#B5A585", 0.8))])
    dry_c = t.mix(t.ramp(n_mid, 0.3, 0.8), dry_c, t.vmath('SCALE', dry_c, scale=0.7))
    wet_c = t.vmath('SCALE', dry_c, scale=0.38)
    base = t.mix(wet_amt, dry_c, wet_c)
    base = t.mix(hw, base, B.hexc("#1A1812"))
    t.put(b.inputs["Base Color"], base)
    rough = t.lerp(wet_amt, 0.9, 0.06)
    rough = t.lerp(hw, rough, 0.95)
    t.put(b.inputs["Roughness"], rough)
    b.inputs["Specular IOR Level"].default_value = 0.5
    bp = B.N(nt, "ShaderNodeBump", (300, -300), Strength=0.5, Distance=0.02)
    hh = t.math('ADD', t.math('MULTIPLY', n_fine, 0.35), t.math('MULTIPLY', t.noise(pos, 22.0, detail=5.0), 0.5))
    t.put(bp.inputs["Height"], hh)
    nt.links.new(bp.outputs[0], b.inputs["Normal"])
    nt.links.new(b.outputs[0], out_.inputs["Surface"])
    return m


def water_material(shore_y, slope, time_node_name="wtime", name="sea"):
    """Dark glossy sea with fine ripples, shore foam band and animated swash (time Value node)."""
    m, nt, out_ = B._new_mat(name)
    t = T(nt)
    geo = t.node("ShaderNodeNewGeometry")
    pos = geo.outputs["Position"]
    sp = t.node("ShaderNodeSeparateXYZ")
    nt.links.new(pos, sp.inputs[0])
    yy, xx = sp.outputs["Y"], sp.outputs["X"]
    tv = nt.nodes.new("ShaderNodeValue")
    tv.name = time_node_name
    tv.label = time_node_name
    tv.outputs[0].default_value = 0.0
    tsec = tv.outputs[0]
    # ripple normal (two moving noise layers, stretched across the view direction so the moon path glitters)
    p2 = t.vmath('MULTIPLY', pos, (0.7, 3.4, 1.0))
    off = t.vmath('ADD', p2, t.vmath('MULTIPLY', B_vec(t, tsec), (0.0, 1.0, 0.0)))
    n1 = t.noise(t.vmath('ADD', off, (0.0, 0.0, 0.0)), 1.6, detail=6.0, rough=0.55)
    n2 = t.noise(t.vmath('ADD', p2, B_vec(t, t.math('MULTIPLY', tsec, -0.6))), 7.0, detail=4.0, rough=0.5)
    ht = t.math('ADD', t.math('MULTIPLY', n1, 1.0), t.math('MULTIPLY', n2, 0.35))
    bp = B.N(nt, "ShaderNodeBump", (300, -300), Strength=1.2, Distance=0.3)
    t.put(bp.inputs["Height"], ht)
    # shoreline: depth = (y - shore_y) * slope, runup oscillates over time
    swash = t.math('MULTIPLY', t.math('SINE', t.math('ADD', t.math('MULTIPLY', tsec, 1.3), t.math('MULTIPLY', xx, 0.05))), 0.45)
    depth = t.math('SUBTRACT', t.math('MULTIPLY', t.math('SUBTRACT', yy, shore_y), slope), t.math('MULTIPLY', swash, 0.0))
    foamn = t.noise(t.vmath('ADD', pos, B_vec(t, t.math('MULTIPLY', tsec, 0.25))), 6.0, detail=7.0, rough=0.6)
    foam = t.ramp(t.math('ADD', depth, t.math('MULTIPLY', t.math('SUBTRACT', foamn, 0.5), 0.35)), 0.30, 0.0)
    foam = t.math('MULTIPLY', foam, t.ramp(foamn, 0.35, 0.65))
    # wave-line foam bands further out
    bands = t.ramp(t.math('SINE', t.math('ADD', t.math('MULTIPLY', yy, 1.1), t.math('MULTIPLY', tsec, -1.6))), 0.88, 1.0)
    bands = t.math('MULTIPLY', t.math('MULTIPLY', bands, t.ramp(depth, 1.6, 0.35)), t.ramp(foamn, 0.5, 0.8))
    foam = t.math('MAXIMUM', foam, t.math('MULTIPLY', bands, 0.6))
    b = B.N(nt, "ShaderNodeBsdfPrincipled", (600, 0))
    deep = t.cramp(t.ramp(depth, 0.0, 1.2), [(0.0, "#0E2A33"), (1.0, "#020A16")])
    t.put(b.inputs["Base Color"], t.mix(foam, deep, B.hexc("#8FA8B8")))
    t.put(b.inputs["Roughness"], t.lerp(foam, 0.11, 0.7))
    b.inputs["IOR"].default_value = 1.333
    b.inputs["Specular IOR Level"].default_value = 0.6
    nt.links.new(bp.outputs[0], b.inputs["Normal"])
    b.inputs["Emission Color"].default_value = B.rgba("#9DB4D0")
    t.put(b.inputs["Emission Strength"], t.math('MULTIPLY', foam, 0.35))
    # translucent at the thin shore: blend to transparent so wet sand shows through
    tr = B.N(nt, "ShaderNodeBsdfTransparent", (600, -200))
    mx = B.N(nt, "ShaderNodeMixShader", (850, 0))
    thin = t.math('MULTIPLY', t.ramp(depth, 0.18, 0.0), t.math('SUBTRACT', 1.0, foam))
    t.put(mx.inputs[0], t.math('MULTIPLY', thin, 0.75))
    nt.links.new(b.outputs[0], mx.inputs[1])
    nt.links.new(tr.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], out_.inputs["Surface"])
    return m, tv


def B_vec(t, scalar):
    """Value -> (0, v, 0)-style vector via Combine XYZ."""
    c = t.node("ShaderNodeCombineXYZ")
    t.put(c.inputs["X"], scalar)
    t.put(c.inputs["Y"], scalar)
    t.put(c.inputs["Z"], 0.0)
    return c.outputs[0]


# ------------------------------------------------------------------ scene: night_coast
def night_coast(ctx, moon=True, moon_fade=False, max="look_up", tide="high", stars=1.0):
    low = tide == "low"
    slope = 0.055
    shore_y = 36.0 if low else 5.0          # waterline (z=0 sea level at this y)
    hw_y = 22.0 if low else 5.0                               # old high-water mark
    cam_y = -6.5
    hmf = lambda y: (shore_y - y) * slope
    # ---- sky / moon
    az, el = 9.0, 6.8
    md = _moon_dir(az, el)
    cam_pos = Vector((0.0, cam_y, hmf(cam_y) + 1.15))
    wtree_fade = None
    has_light = moon
    fade_holder = None
    world_fade = None
    # world with a Value node that drives moon glow / sky level
    w_fade_val = None
    # build world; for moon_fade we need a node in the world tree to keyframe
    w, fade_sock = night_world(ctx, md if moon else None, bool(moon and moon_fade and ctx.native), stars,
                               top="#040A1E" if moon else "#050D24", horizon="#12305A" if moon else "#16305C",
                               sky_k=0.75 if moon else 0.8, moon_glow=1.0 if moon else 0.0)
    if fade_sock is not None:
        f1 = _BMAX(2, ctx.frames)
        for fr, v in ((1, 1.0), (int(f1 * 0.85), 0.0), (f1, 0.0)):
            fade_sock.default_value = v
            fade_sock.keyframe_insert("default_value", frame=fr)
    # ---- terrain
    def sand_h(x, y):
        h = hmf(y)
        # beach profile: steeper berm near the old high-water line, dunes behind, gentle flat out to sea
        h += 0.04 * math.exp(-((y - hw_y) / 0.9) ** 2) if low else 0.0
        h += _fbm(x * 0.35, y * 0.35, 3.1, 4) * 0.28
        h += _fbm(x * 2.2, y * 0.9, 7.7, 3) * 0.045          # ripples
        if y < -9:
            h += (-9 - y) * 0.06
        h = _BMAX(h, -2.5)
        return h
    msand = sand_material(shore_y, hw_y, 26.0 if low else 3.2, slope)
    ys0, ys1 = -16.0, (shore_y + 40.0)
    sand = _grid_mesh("sand", -42.0, 42.0, ys0, ys1, 210, int((ys1 - ys0) / 0.4), sand_h, msand)
    sea_mat, tnode = water_material(shore_y, slope)
    # near sea: wave-displaced plane (Ocean modifier) ; far sea: flat plane
    sea = B.plane("sea", (0, shore_y + 60, 0.02), 120.0, sea_mat)
    sea.dimensions = (110.0, 130.0, 0.0)
    sea.location = (0, shore_y + 80, 0.0)
    osc = sea.modifiers.new("ocean", 'OCEAN')
    osc.geometry_mode = 'GENERATE'
    osc.repeat_x = 3
    osc.repeat_y = 3
    osc.resolution = 12
    osc.spatial_size = 60
    osc.wave_scale = 0.9 if not low else 0.5
    osc.choppiness = 1.1
    osc.wind_velocity = 6.0
    osc.size = 1.0
    osc.random_seed = 7
    osc.time = 0.0
    sea.scale = (1.0, 1.0, 1.0)
    far = B.plane("sea_far", (0, shore_y + 1300, -0.02), 3000.0, sea_mat)
    far.dimensions = (3000.0, 2600.0, 0.0)
    far.location = (0, shore_y + 1330, -0.03)
    if ctx.native:
        f1 = _BMAX(2, ctx.frames)
        osc.time = 0.0
        osc.keyframe_insert("time", frame=1)
        osc.time = f1 / 60.0 * 1.2
        osc.keyframe_insert("time", frame=f1)
        tnode.outputs[0].default_value = 0.0
        tnode.outputs[0].keyframe_insert("default_value", frame=1)
        tnode.outputs[0].default_value = f1 / 60.0
        tnode.outputs[0].keyframe_insert("default_value", frame=f1)
        B._set_interp(tnode.id_data.animation_data.action, 'LINEAR') if tnode.id_data.animation_data else None
        if osc.id_data.animation_data:
            B._set_interp(osc.id_data.animation_data.action, 'LINEAR')
    # headlands (dark silhouettes)
    _headlands(ctx, shore_y)
    if low:
        _low_tide_props(ctx, sand_h, hw_y, shore_y)
    # ---- lights
    if moon:
        ms = B.sun("moonlight", (0, 0, 0), 3.2, "#B8D0FF", 2.6)
        ms.rotation_euler = md.to_track_quat('Z', 'Y').to_euler()
        # Moon disc: separate lamp (receivers = moon mesh only) so its camera-facing side is lit like a full moon
    mpos = cam_pos + md * 420.0
    mr = 420.0 * math.tan(R(3.9))
    moon_o = B.sphere("moon", tuple(mpos), mr, moon_material(seed=0.4, bump=0.9, albedo=1.9, rad=mr), segs=128, rings=64)
    moon_o.rotation_euler = (R(70), 0, R(-25))
    if moon:
        # the glow shell + the moon-only key lamp
        halo = None
        # camera-invisible emissive twin: only glossy (water) rays see it => broad shimmering moon path
        refl = B.sphere("moon_refl", tuple(mpos), mr * 0.9, B.emit("moon_refl", "#C8DBFF", 12.0), segs=32, rings=16)
        refl.visible_camera = False
        moon_o.visible_glossy = False
        refl.visible_diffuse = False
        refl.visible_shadow = False
        refl.visible_transmission = False
        lamp = B.sun("moon_key", (0, 0, 0), 3.4, "#FFFFFF", 0.8)
        toward_cam = (cam_pos - mpos).normalized()
        lamp_dir = (toward_cam + Vector((-0.45, 0.0, 0.18))).normalized()   # slightly side-lit => craters read, near-full phase
        lamp.rotation_euler = (-lamp_dir).to_track_quat('-Z', 'Y').to_euler() if False else lamp_dir.to_track_quat('Z', 'Y').to_euler()
        _lightlink(lamp, [moon_o])
        lamp["no_jitter"] = True
        # moon fade: dissolve moon + halo, dim the lamps
        if moon_fade and ctx.native:
            f1 = _BMAX(2, ctx.frames)
            for lo in (ms, ):
                ld = lo.data
                ld.energy = 3.2
                ld.keyframe_insert("energy", frame=1)
                ld.energy = 0.0
                ld.keyframe_insert("energy", frame=f1)
            _fade_object(moon_o, f1)
            _fade_object(refl, f1)
            B._set_interp(ms.data.animation_data.action, 'LINEAR') if ms.data.animation_data else None
    else:
        moon_o.hide_render = True
        moon_o.visible_camera = False
    # fill lights keep it readable on a phone (palette-driven, low)
    sk = 0.6 if moon else 0.45
    # ---- subject(s)
    mx_root = None
    ground_y = -1.6
    mxz = hmf(ground_y)
    subject = (0.0, 3.0, mxz + 0.9)
    mxres = None
    if max in ("look_up", "flashlight"):
        pose = "look_up" if max == "look_up" else "stand"
        expr = "awe" if max == "look_up" else "worried"
        loc = (-0.55, ground_y, mxz)
        rz = 180.0 - 22.0 if max == "look_up" else 180.0 - 35.0
        try:
            mxres = _max(ctx, outfit="hoodie", expr=expr, pose=pose, look=(0.0, 0.0), loc=loc, rot_z=rz)
        except Exception as e:  # noqa
            print("max failed", e)
            mxres = _max(ctx, loc=loc, rot_z=rz)
        subject = (loc[0], loc[1], mxz + 0.8)
        if max == "look_up":
            # soft cool key from camera-left + warm-neutral fill so the hoodie reads against the dark beach
            B.area("max_key", (-3.0, -3.2, mxz + 2.6), (loc[0], loc[1], mxz + 1.0), 520 * sk, "#9DB4E8", 3.0)
            B.area("max_rim", (2.4, 5.5, mxz + 2.2), (loc[0], loc[1], mxz + 1.1), 260 * sk, ctx.col("rim", "#7FD0FF"), 1.4)
        else:
            _flashlight(ctx, loc, rz, mxz, mxres)
            B.area("max_key", (-3.0, -3.2, mxz + 2.6), (loc[0], loc[1], mxz + 1.0), 38, ctx.col("fill", "#5A7CC0"), 3.0)
    # ambient (starlight) fill from above, cool, low
    amb = {"look_up": 520, "flashlight": 330, "none": 560}.get(max, 300) * (0.85 if moon else 1.0)
    sk_l = B.sun("starlight", (0, 0, 0), ({"look_up": 0.42, "flashlight": 0.22, "none": 0.5}.get(max, 0.4) * (1.0 if moon else 0.9)) * (2.2 if low else 1.0),
                 "#7A96D8", 45.0)
    sk_l.rotation_euler = Vector((-0.25, -0.5, 0.85)).normalized().to_track_quat('Z', 'Y').to_euler()
    cam, tgt = B.camera(tuple(cam_pos), (0.0, 60.0, cam_pos.z + 60.0 * 0.051), lens=35)
    if low:
        cam.location = (0.0, -4.0, hmf(-4.0) + 2.6)
        tgt.location = (0.0, 60.0, cam.location.z + 3.3)
    exposure = 0.0 if moon else (1.0 if low else 0.5)
    if max == "flashlight":
        exposure = 0.9
    return {"camera": cam, "target": tgt, "subject": subject, "move_scale": 4.5,
            "glare": {"kind": "Bloom", "strength": 0.45, "threshold": 0.9, "size": 0.6},
            "jitter_scale": 0.5, "light_jitter_scale": 0.0, "exposure": exposure,
            }


def _fade_object(obj, f1):
    """Fade an object's material to transparent over the shot via an animated mix factor."""
    me = obj.data
    for m in me.materials:
        nt = m.node_tree
        outn = [n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'][0]
        src = outn.inputs["Surface"].links[0].from_socket
        tr = nt.nodes.new("ShaderNodeBsdfTransparent")
        mx = nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(src, mx.inputs[1])
        nt.links.new(tr.outputs[0], mx.inputs[2])
        nt.links.new(mx.outputs[0], outn.inputs["Surface"])
        mx.inputs[0].default_value = 0.0
        mx.inputs[0].keyframe_insert("default_value", frame=1)
        mx.inputs[0].default_value = 1.0
        mx.inputs[0].keyframe_insert("default_value", frame=int(f1 * 0.85))
        mx.inputs[0].default_value = 1.0
        mx.inputs[0].keyframe_insert("default_value", frame=f1)


def _flashlight(ctx, loc, rz, ground_z, mxres):
    """Torch: spot light + faint volumetric cone, held in front of Max's chest (he faces +Y at rot_z~180)."""
    ang = R(rz - 180.0)
    # Max faces +Y rotated by (rz-180) about Z : forward vector
    fwd = Vector((-math.sin(ang), math.cos(ang), 0.0))
    right = Vector((fwd.y, -fwd.x, 0.0))
    hand = Vector(loc) + fwd * 0.38 + right * 0.2 + Vector((0, 0, ground_z - loc[2] + 1.0 + 0.0))
    hand.z = ground_z + 0.98
    aim = hand + fwd * 7.0 + Vector((0, 0, -0.9))
    sp = B.spot("torch", tuple(hand), tuple(aim), energy=2600, color="#FFF1D6", angle=34, blend=0.35, radius=0.06)
    sp["no_jitter"] = True
    # torch body
    d = (aim - hand).normalized()
    body = B.cylinder("torch_body", tuple(hand - d * 0.05), r=0.028, depth=0.17, m=B.metal("torch_metal", "#2A2F36", 0.35))
    body.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
    lens = B.cylinder("torch_lens", tuple(hand + d * 0.05), r=0.032, depth=0.02, m=B.emit("torch_lens", "#FFF4DC", 60.0))
    lens.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
    # volumetric beam: cone mesh with a thin scattering volume (lit by the spot)
    length = 8.0
    tipr = math.tan(R(17)) * length
    cone = B.cone("beam", tuple(hand + d * length * 0.5), r1=0.02, r2=tipr, depth=length,
                  m=None, verts=48)
    cone.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
    vm = bpy.data.materials.new("beam_vol")
    vm.use_nodes = True
    nt = vm.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    o = nt.nodes.new("ShaderNodeOutputMaterial")
    v = nt.nodes.new("ShaderNodeVolumePrincipled")
    v.inputs["Density"].default_value = 0.06
    v.inputs["Anisotropy"].default_value = 0.55
    v.inputs["Color"].default_value = B.rgba("#DDE8FF")
    nt.links.new(v.outputs[0], o.inputs["Volume"])
    cone.data.materials.clear()
    cone.data.materials.append(vm)
    # cone points tip=r2 (+Z) toward the aim: flip so the narrow end is at the hand
    cone.rotation_euler = (-d).to_track_quat('Z', 'Y').to_euler()
    cone.visible_shadow = False
    # soft warm pool light on the sand ahead (cheap bounce, palette key)
    B.point("torch_bounce", tuple(aim * 0.7 + hand * 0.3 + Vector((0, 0, 0.5))), 18, ctx.col("key", "#FFE3C4"), 0.6)


# ------------------------------------------------------------------ headlands
def _low_tide_props(ctx, sand_h, hw_y, shore_y):
    """Stranded rowing boat, exposed pier posts with barnacle band, seaweed + shell line at the old high-water mark."""
    rng = ctx.rng
    # --- rowing boat
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=4, radius=1.0)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z > 0.12], context='VERTS')
    for v in bm.verts:
        v.co = Vector((v.co.x * 1.35, v.co.y * 0.62, v.co.z * 0.42))
        if abs(v.co.x) > 1.0:
            v.co.z += (abs(v.co.x) - 1.0) * 0.45      # raised bow / stern
    plank = B.pbr("boat_wood", "#5A3A22", rough=0.7, bump=0.5, bump_scale=30, color_var=0.3)
    bx, by = 1.2, 31.0
    bz = sand_h(bx, by)
    boat = _bm_object("boat", bm, plank, loc=(bx, by, bz + 0.12))
    sol = boat.modifiers.new("solid", 'SOLIDIFY')
    sol.thickness = 0.05
    sol.offset = -1.0
    boat.rotation_euler = (R(7), R(-5), R(28))
    boat.scale = (2.4, 2.4, 2.4)
    paint = B.pbr("boat_paint", "#2A6F9A", rough=0.5, bump=0.1)
    rim = B.torus("boat_rim", (bx, by, bz + 0.12), 1.0, 0.025, paint, maj_seg=64, min_seg=8)
    rim.scale = (1.35, 0.62, 1.0)
    rim.parent = boat
    rim.location = (0, 0, 0.12)
    rim.matrix_parent_inverse = Matrix.Identity(4)
    for k in (-0.35, 0.35):
        th = B.cube(f"thwart{k}", (0, k * 1.5, 0.0), (0.12, 0.8, 0.04), plank)
        th.parent = boat
        th.location = (k * 1.5, 0, 0.0)
    oar = B.cylinder("oar", (bx - 0.5, by - 1.2, bz + 0.12), r=0.025, depth=2.2, m=plank)
    oar.rotation_euler = (R(80), R(0), R(28 + 70))
    # --- pier posts (exposed, barnacle band)
    post = _post_material()
    for i in range(5):
        px, py = -3.2 + rng.uniform(-0.1, 0.1), 30.0 + i * 2.2
        pz = sand_h(px, py)
        h = 3.2 - i * 0.15
        pst = B.cylinder(f"post{i}", (px, py, pz + h * 0.75 - 0.3), r=0.3, depth=h * 1.5, m=post, verts=16)
        pst.scale = (1.0, 1.0, 1.0)
    beam = B.cube("pier_beam", (-3.2, 34.0, sand_h(-3.2, 34.0) + 3.9), (0.4, 11.0, 0.3), B.pbr("beam", "#3A2A1C", rough=0.8, bump=0.4))
    beam.rotation_euler = (R(0), R(0), R(0))
    # --- seaweed + shells along the high-water mark
    weed = B.pbr("seaweed", "#1D2A1A", rough=0.6, bump=0.5, bump_scale=60)
    shell = B.pbr("shell", "#D8CDB8", rough=0.35, bump=0.2, coat=0.3)
    for i in range(70):
        x = rng.uniform(-14, 14)
        y = hw_y + rng.uniform(-0.45, 0.45)
        z = sand_h(x, y)
        if i % 3:
            o = B.ico(f"weed{i}", (x, y, z + 0.03), rng.uniform(0.2, 0.5), weed, subdiv=2)
            o.scale = (rng.uniform(1.0, 2.6), rng.uniform(0.5, 1.2), 0.22)
            o.rotation_euler = (0, 0, rng.uniform(0, 3.14))
        else:
            o = B.ico(f"shell{i}", (x, y, z + 0.02), rng.uniform(0.07, 0.14), shell, subdiv=2)
            o.scale = (1.0, 0.8, 0.45)
    # cool fill so props read on a phone
    B.area("prop_fill", (0.0, 8.0, 6.5), (0.0, 26.0, 0.5), 2600, "#7F9CD8", 10.0)
    # motivated light: a small town on the far shore (warm lights) + its low warm glow raking the wet sand
    town = B.emit("town_lights", "#FFB45E", 60.0)
    for i in range(70):
        cl = rng.choice([-150, 40, 150, 230])
        x = cl + rng.gauss(0, 35)
        y = shore_y + 460 + rng.uniform(-12, 12)
        z = rng.uniform(1.0, 9.0)
        o = B.sphere(f"tl{i}", (x, y, z), rng.uniform(0.7, 1.4), town, segs=8, rings=4)
        o.visible_shadow = False
    glow = B.sun("town_glow", (0, 0, 0), 1.6, "#FF9A50", 6.0)
    glow.rotation_euler = _moon_dir(24.0, 4.0).to_track_quat('Z', 'Y').to_euler()


def _post_material():
    m, nt, out_ = B._new_mat("pier_post")
    t = T(nt)
    tc = t.node("ShaderNodeTexCoord")
    z = t.sepz(tc.outputs["Object"])
    n = t.noise(tc.outputs["Object"], 40.0, detail=6.0)
    band = t.math('MULTIPLY', t.ramp(z, -1.6, -1.2), t.ramp(z, -0.1, -0.5))
    bar = t.math('MULTIPLY', band, t.ramp(n, 0.35, 0.55))
    wood = t.cramp(t.noise(tc.outputs["Object"], 8.0, detail=5.0), [(0.0, "#2A1D14"), (1.0, "#5A4630")])
    col = t.mix(bar, wood, B.hexc("#8A877A"))
    b = B.N(nt, "ShaderNodeBsdfPrincipled", (500, 0))
    t.put(b.inputs["Base Color"], col)
    b.inputs["Roughness"].default_value = 0.75
    bp = B.N(nt, "ShaderNodeBump", (300, -300), Strength=0.6, Distance=0.02)
    t.put(bp.inputs["Height"], t.math('ADD', n, t.math('MULTIPLY', bar, 0.6)))
    nt.links.new(bp.outputs[0], b.inputs["Normal"])
    nt.links.new(b.outputs[0], out_.inputs["Surface"])
    return m


def _headlands(ctx, shore_y):
    mat = B.pbr("headland", "#04070D", rough=0.95, bump=0.3, bump_scale=8, color_var=0.3)
    far_y = shore_y + 520.0
    specs = ((-330, far_y, 70, 340, 130, 7.0), (-120, far_y + 250, 40, 260, 80, 3.0), (330, far_y + 320, 50, 300, 90, 11.0))
    for i, (x, y, hgt, sx, sy, sd) in enumerate(specs):
        def h(px, py, x0=x, y0=y, hg=hgt, sx_=sx, sy_=sy, sd_=sd):
            u = (px - x0) / sx_
            v = (py - y0) / sy_
            base = math.exp(-(u * u * 1.6 + v * v * 1.4)) * hg
            return base * (0.75 + 0.5 * (_fbm(px * 0.01, py * 0.01, sd_, 5) + 0.3)) - 1.0 + 0.0
        o = _grid_mesh(f"headland{i}", x - sx * 1.6, x + sx * 1.6, y - sy * 2.0, y + sy * 2.0, 70, 60, h, mat)
        o.visible_shadow = False


# ------------------------------------------------------------------ scene: reef
def _bm_object(name, bm, mat, smooth=True, loc=(0, 0, 0)):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    me.materials.append(mat)
    o = bpy.data.objects.new(name, me)
    B.coll().objects.link(o)
    o.location = loc
    return o


def _branch_coral(rng, depth=4, base_r=0.09, length=0.55, spread=0.62, fan=3):
    bm = bmesh.new()

    def seg(p, d, r0, r1, ln):
        up = d.normalized()
        q = up.to_track_quat('Z', 'Y').to_matrix().to_4x4()
        mat = Matrix.Translation(p + up * ln * 0.5) @ q
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=8, radius1=r0, radius2=r1, depth=ln, matrix=mat)
        return p + up * ln

    def grow(p, d, r, ln, lvl):
        if lvl == 0:
            tip = p
            bmesh.ops.create_uvsphere(bm, u_segments=8, v_segments=6, radius=r * 0.95,
                                      matrix=Matrix.Translation(tip))
            return
        e = seg(p, d, r, r * 0.72, ln)
        k = 2 if lvl > 1 else rng.choice([1, 2])
        for i in range(k + (1 if (lvl == depth and fan > 2) else 0)):
            ax = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-0.3, 0.3))).normalized()
            nd = (d.normalized() + ax * spread * rng.uniform(0.6, 1.3)).normalized()
            if nd.z < 0.15:
                nd.z = 0.15 + abs(nd.z) * 0.2
            grow(e, nd, r * 0.72, ln * rng.uniform(0.72, 0.9), lvl - 1)
    grow(Vector((0, 0, 0)), Vector((rng.uniform(-0.2, 0.2), rng.uniform(-0.2, 0.2), 1)), base_r, length, depth)
    return bm


def _brain_coral(rng, r=0.45):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=5, radius=r)
    off = rng.uniform(0, 100)
    for v in bm.verts:
        p = v.co.copy()
        if p.z < -0.05 * r:
            p.z = -0.05 * r + (p.z + 0.05 * r) * 0.0
        n = p.normalized() if p.length > 1e-5 else Vector((0, 0, 1))
        # gyri: ridges at the zero-crossings of a warped noise field
        w = _fbm(p.x * 2.0 + off, p.y * 2.0, p.z * 2.0, 2) * 0.6
        g = mnoise.noise((p * (7.0 / r * 0.45)) + Vector((w, w, w)) + Vector((off, 0, 0)))
        ridge = 1.0 - min(1.0, abs(g) * 3.2)
        disp = 1.0 + 0.10 * ridge + 0.05 * _fbm(p.x * 3, p.y * 3, off, 2)
        v.co = Vector((p.x * disp * 1.15, p.y * disp * 1.15, max(p.z, -0.04 * r) * disp * 0.8))
    return bm


def _fan_object(name, mat, size=0.9):
    """Sea fan: a bent plane; the material's alpha makes the net/fan shape."""
    bm = bmesh.new()
    nx, ny = 24, 24
    verts = []
    for j in range(ny + 1):
        row = []
        for i in range(nx + 1):
            u = i / nx - 0.5
            v = j / ny
            x = u * size * 1.35
            z = v * size
            y = 0.06 * math.sin(u * 5.0 + 1.0) + 0.14 * u * u
            row.append(bm.verts.new((x, y, z)))
        verts.append(row)
    for j in range(ny):
        for i in range(nx):
            bm.faces.new((verts[j][i], verts[j][i + 1], verts[j + 1][i + 1], verts[j + 1][i]))
    return bm


def _anemone(rng, n=34, r=0.16, h=0.16):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=16, radius1=r * 1.05, radius2=r * 0.7, depth=h,
                          matrix=Matrix.Translation((0, 0, h * 0.5)))
    for i in range(n):
        a = rng.uniform(0, math.tau)
        rr = r * math.sqrt(rng.random()) * 0.92
        base = Vector((math.cos(a) * rr, math.sin(a) * rr, h))
        lean = Vector((math.cos(a), math.sin(a), 0)) * rng.uniform(0.15, 0.55)
        d = (Vector((0, 0, 1)) + lean + Vector((rng.uniform(-0.3, 0.3), rng.uniform(-0.3, 0.3), 0))).normalized()
        ln = rng.uniform(0.18, 0.30)
        q = d.to_track_quat('Z', 'Y').to_matrix().to_4x4()
        bmesh.ops.create_cone(bm, cap_ends=True, segments=5, radius1=0.012, radius2=0.004, depth=ln,
                              matrix=Matrix.Translation(base + d * ln * 0.5) @ q)
    return bm


def coral_materials(ctx):
    pal = {}
    pal["pink"] = B.pbr("coral_pink", "#E8457F", rough=0.45, bump=0.3, bump_scale=60, sss=0.55, sss_scale=0.08,
                        sss_radius=(1.0, 0.25, 0.3), emission="#FF4F8F", emit=0.35)
    pal["orange"] = B.pbr("coral_orange", "#F2702A", rough=0.5, bump=0.3, bump_scale=70, sss=0.5, sss_scale=0.08,
                          sss_radius=(1.0, 0.4, 0.15), emission="#FF7A25", emit=0.3)
    pal["purple"] = B.pbr("coral_purple", "#8A3FD0", rough=0.45, bump=0.3, bump_scale=60, sss=0.5, sss_scale=0.08,
                          sss_radius=(0.6, 0.2, 1.0), emission="#A24CFF", emit=0.35)
    pal["teal"] = B.pbr("coral_teal", "#1FC7B6", rough=0.5, bump=0.3, bump_scale=60, sss=0.4, sss_scale=0.08,
                        emission="#2FE8D0", emit=0.2)
    return pal


def _brain_material(base, ridge_col):
    m = B.pbr("brain_coral", base, rough=0.55, bump=0.4, bump_scale=18, sss=0.45, sss_scale=0.06, color_var=0.2,
              emission=ridge_col, emit=0.25)
    return m


def _fan_material(color, name):
    m, nt, out_ = B._new_mat(name)
    t = T(nt)
    tc = t.node("ShaderNodeTexCoord")
    uv = tc.outputs["Generated"]
    sx = t.node("ShaderNodeSeparateXYZ")
    nt.links.new(uv, sx.inputs[0])
    # Generated coords of the bent plane: x,z in 0..1
    gx, gz = sx.outputs["X"], sx.outputs["Z"]
    cx = t.math('SUBTRACT', gx, 0.5)
    rad = t.math('POWER', t.math('ADD', t.math('MULTIPLY', cx, cx), t.math('MULTIPLY', t.math('SUBTRACT', gz, 0.18), t.math('SUBTRACT', gz, 0.18))), 0.5)
    fanmask = t.ramp(rad, 0.62, 0.52)                         # round fan outline
    pos2 = t.node("ShaderNodeCombineXYZ")
    t.put(pos2.inputs["X"], gx)
    t.put(pos2.inputs["Y"], gz)
    t.put(pos2.inputs["Z"], 0.0)
    net = t.ramp(t.voro(t.vmath('MULTIPLY', pos2.outputs[0], (1.0, 1.0, 1.0)), 16.0, 'DISTANCE_TO_EDGE'), 0.07, 0.02)
    ribs = t.ramp(t.math('ABSOLUTE', t.math('SINE', t.math('MULTIPLY', t.math('ARCTAN2', cx, t.math('SUBTRACT', gz, 0.1)), 14.0))), 0.15, 0.55)
    alpha = t.math('MULTIPLY', fanmask, t.math('MAXIMUM', net, t.math('MULTIPLY', ribs, 0.0)))
    b = B.N(nt, "ShaderNodeBsdfPrincipled", (500, 0))
    b.inputs["Base Color"].default_value = B.rgba(color)
    b.inputs["Roughness"].default_value = 0.5
    b.inputs["Subsurface Weight"].default_value = 0.4
    b.inputs["Emission Color"].default_value = B.rgba(color)
    b.inputs["Emission Strength"].default_value = 0.5
    t.put(b.inputs["Alpha"], alpha)
    nt.links.new(b.outputs[0], out_.inputs["Surface"])
    m.use_backface_culling = False
    return m


def _anemone_material(tip, base):
    m, nt, out_ = B._new_mat("anemone")
    t = T(nt)
    tc = t.node("ShaderNodeTexCoord")
    z = t.sepz(tc.outputs["Object"])
    col = t.cramp(t.ramp(z, 0.12, 0.42), [(0.0, base), (1.0, tip)])
    b = B.N(nt, "ShaderNodeBsdfPrincipled", (500, 0))
    t.put(b.inputs["Base Color"], col)
    b.inputs["Roughness"].default_value = 0.4
    b.inputs["Subsurface Weight"].default_value = 0.5
    t.put(b.inputs["Emission Color"], col)
    t.put(b.inputs["Emission Strength"], t.math('MULTIPLY', t.ramp(z, 0.18, 0.40), 3.0))
    nt.links.new(b.outputs[0], out_.inputs["Surface"])
    return m


def _egg_meshes(ctx, mats):
    """Three small clump meshes (sphere clusters), shared by linked objects."""
    rng = ctx.rng
    meshes = []
    for v in range(3):
        bm = bmesh.new()
        n = [5, 7, 4][v]
        for i in range(n):
            p = Vector((rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 1))) * 0.35
            rr = rng.uniform(0.6, 1.0)
            bmesh.ops.create_icosphere(bm, subdivisions=1, radius=rr, matrix=Matrix.Translation(p))
        me = bpy.data.meshes.new(f"egg_bundle{v}")
        bm.to_mesh(me)
        bm.free()
        for p in me.polygons:
            p.use_smooth = True
        me.materials.append(mats[v % len(mats)])
        meshes.append(me)
    return meshes


def reef(ctx, spawning=True, moonlight=True):
    rng = ctx.rng
    ml = moonlight
    # ---- world: dark teal water colour
    w, nt, o = B._world()
    bgn = B.N(nt, "ShaderNodeBackground", (200, 0), Strength=1.0)
    bgn.inputs["Color"].default_value = B.rgba("#04222B" if ml else "#031720")
    nt.links.new(bgn.outputs[0], o.inputs["Surface"])
    # ---- floor
    sand_m = B.pbr("reef_sand", "#A9A58E" if ml else "#8C8873", rough=0.9, bump=0.5, bump_scale=60, color_var=0.15)

    def fh(x, y):
        return 0.08 * _fbm(x * 0.6, y * 0.6, 2.2, 4) + 0.025 * math.sin(x * 5.5 + _fbm(x, y, 4, 3) * 4) * (1.0 if y > 0 else 0.5)
    floor = _grid_mesh("floor", -14, 14, -4, 34, 120, 160, fh, sand_m)
    # ---- coral field
    pal = coral_materials(ctx)
    keys = ["pink", "orange", "purple", "teal"]
    brain_m = [_brain_material("#E8A06A", "#FF8040"), _brain_material("#D875B8", "#FF5BA8"), _brain_material("#6FA8A0", "#35E0C8")]
    fan_m = [_fan_material("#C23A9E", "fan_a"), _fan_material("#FF5A6A", "fan_b"), _fan_material("#9A4CE0", "fan_c")]
    anem_m = [_anemone_material("#FF8AD0", "#6A2A7A"), _anemone_material("#9AFFE8", "#1A5A58"), _anemone_material("#FFB060", "#7A2A20")]
    spots = []

    def free(x, y, rr):
        return all((x - a) ** 2 + (y - b) ** 2 > (rr + c) ** 2 for a, b, c in spots)
    placed = 0
    attempts = 0
    plan = [("branch", 38), ("brain", 13), ("fan", 12), ("anem", 16)]
    for kind, count in plan:
        k = 0
        while k < count and attempts < 4000:
            attempts += 1
            y = 1.0 + 24.0 * rng.random() ** 1.7
            xspan = 1.8 + y * 0.45
            x = rng.uniform(-xspan, xspan)
            sc = rng.uniform(0.6, 1.25) * (1.0 + y * 0.01)
            rr = 0.42 * sc
            if not free(x, y, rr):
                continue
            spots.append((x, y, rr))
            z = fh(x, y) - 0.03
            if kind == "branch":
                mat = pal[keys[k % 4]]
                bm = _branch_coral(rng, depth=rng.choice([4, 4, 5]), base_r=0.075 * sc, length=0.30 * sc, spread=0.95)
                ob = _bm_object(f"branch{k}", bm, mat, loc=(x, y, z))
                ss = ob.modifiers.new("ss", 'SUBSURF')
                ss.levels = 1
                ss.render_levels = 1
                B.displace(ob, strength=0.05 * sc, scale=0.12, subdiv=0)
                ob.scale = (1.0, 1.0, rng.uniform(0.8, 1.15))
            elif kind == "brain":
                bm = _brain_coral(rng, 0.42 * sc)
                ob = _bm_object(f"brain{k}", bm, brain_m[k % 3], loc=(x, y, z + 0.01))
                ob.rotation_euler = (0, 0, rng.uniform(0, 6.28))
            elif kind == "fan":
                bm = _fan_object(f"fan{k}", None, 1.0 * sc)
                ob = _bm_object(f"fan{k}", bm, fan_m[k % 3], loc=(x, y, z))
                ob.rotation_euler = (0, 0, rng.uniform(-1.0, 1.0) + math.pi * 0.0)
                ob.visible_shadow = True
            else:
                bm = _anemone(rng, 34, 0.17 * sc, 0.16 * sc)
                ob = _bm_object(f"anem{k}", bm, anem_m[k % 3], loc=(x, y, z))
            k += 1
    # rocks / tiny filler
    rock_m = B.pbr("reef_rock", "#3A3F44", rough=0.85, bump=0.6, bump_scale=14)
    for i in range(14):
        x, y = rng.uniform(-9, 9), rng.uniform(2, 26)
        s = rng.uniform(0.2, 0.7)
        r_ = B.ico(f"rock{i}", (x, y, fh(x, y) + s * 0.1), s, rock_m, subdiv=3)
        r_.scale = (rng.uniform(0.9, 1.6), rng.uniform(0.8, 1.3), rng.uniform(0.4, 0.7))
        B.displace(r_, strength=0.25, scale=0.6, subdiv=1)
    # ---- light: moonlight shafts through a camera-invisible dappled "surface"
    sun_dir = Vector((-0.22, 0.62, 0.78)).normalized()
    sunl = B.sun("moonlight", (0, 0, 0), 4.0 if ml else 0.6, "#9CC8FF", 3.0)
    sunl.rotation_euler = sun_dir.to_track_quat('Z', 'Y').to_euler()
    ceil_m, cnt, cout = B._new_mat("surface_mask")
    ct = T(cnt)
    ctc = ct.node("ShaderNodeTexCoord")
    cp = ct.vmath('MULTIPLY', ctc.outputs["Object"], (1.0, 1.0, 0.0))
    stripes = ct.noise(ct.vmath('MULTIPLY', cp, (0.5, 1.2, 1.0)), 0.9, detail=5.0, rough=0.5, dist=0.6)
    alpha = ct.ramp(stripes, 0.46, 0.60)
    cb = B.N(cnt, "ShaderNodeBsdfPrincipled", (300, 0))
    ct.put(cb.inputs["Alpha"], alpha)
    cb.inputs["Base Color"].default_value = (0, 0, 0, 1)
    cnt.links.new(cb.outputs[0], cout.inputs["Surface"])
    ceil = B.plane("surface", (0, 12, 9.5), 60.0, ceil_m)
    ceil.visible_camera = False
    # ---- visible light shafts (slanted emissive-scatter cylinders)
    if ml:
        for i in range(7):
            sx = rng.uniform(-6, 6)
            sy = rng.uniform(4, 20)
            sh = B.cylinder(f"shaft{i}", (sx, sy, 4.2), r=rng.uniform(0.5, 1.3), depth=10.0, m=_shaft_material(i), verts=24)
            sh.rotation_euler = (R(-12), R(10), 0)
            sh.visible_shadow = False
    # ---- volume
    vol = B.volume_box("water", (0, 11, 4.2), (30, 40, 9.0), density=0.075 if ml else 0.035, color="#2A8FA8", aniso=0.55)
    # ---- artificial / palette lights (diver-less ambient fills so the colours read)
    B.area("reef_key", (-4.0, -2.5, 3.0), (0, 9, 0.8), 650 if ml else 280, ctx.col("key", "#FFE3C4"), 3.5)
    B.area("reef_fill", (4.5, 3.0, 4.0), (0, 10, 0.5), 520 if ml else 240, "#2FA8D8", 4.0)
    B.area("reef_rim", (0, 20, 3.0), (0, 8, 1.0), 800 if ml else 380, ctx.col("rim", "#5CC8FF"), 3.0)
    # ---- spawning
    if spawning:
        _spawn(ctx, ml, fh)
    cam, tgt = B.camera((0.0, -1.8, 0.75), (0.0, 9.0, 1.15), lens=32)
    return {"camera": cam, "target": tgt, "subject": (0.0, 7.0, 1.4), "move_scale": 6.0,
            "glare": {"kind": "Bloom", "strength": 0.55, "threshold": 0.8, "size": 0.7},
            "jitter_scale": 0.5, "light_jitter_scale": 0.0, "exposure": 0.0 if ml else 0.3}


def _shaft_material(i):
    m, nt, out_ = B._new_mat(f"shaft{i}")
    t = T(nt)
    tc = t.node("ShaderNodeTexCoord")
    z = t.sepz(tc.outputs["Object"])
    fade = t.math('MULTIPLY', t.ramp(z, -5.0, -1.0), t.ramp(z, 5.0, 2.5))
    nz = t.noise(t.vmath('MULTIPLY', tc.outputs["Object"], (1.0, 1.0, 0.15)), 2.0 + i * 0.3, detail=3.0)
    v = B.N(nt, "ShaderNodeVolumePrincipled", (400, 0))
    v.inputs["Color"].default_value = B.rgba("#7FD0E8")
    v.inputs["Emission Color"].default_value = B.rgba("#8FD8FF")
    t.put(v.inputs["Density"], t.math('MULTIPLY', fade, 0.05))
    t.put(v.inputs["Emission Strength"], t.math('MULTIPLY', t.math('MULTIPLY', fade, t.ramp(nz, 0.3, 0.7)), 0.5))
    nt.links.new(v.outputs[0], out_.inputs["Volume"])
    return m


def _spawn(ctx, ml, fh):
    rng = ctx.rng
    egg_pink = B.emit("egg_pink", "#FF7FC4", 12.0)
    egg_white = B.emit("egg_white", "#FFF0F8", 18.0)
    egg_peach = B.emit("egg_peach", "#FFB7A0", 12.0)
    meshes = _egg_meshes(ctx, [egg_pink, egg_white, egg_peach])
    f1 = max(2, ctx.frames)
    secs = f1 / 60.0
    n = 380
    for i in range(n):
        y = rng.uniform(1.0, 16.0)
        xs = 1.6 + y * 0.45
        x = rng.uniform(-xs, xs)
        z = rng.uniform(0.15, 5.0) if ml else rng.uniform(0.2, 4.5)
        s = rng.uniform(0.007, 0.018) * (1.0 + y * 0.02)
        o = bpy.data.objects.new(f"egg{i}", meshes[i % 3])
        B.coll().objects.link(o)
        o.location = (x, y, z)
        o.scale = (s, s, s)
        o.rotation_euler = (rng.uniform(0, 3), rng.uniform(0, 3), rng.uniform(0, 3))
        _hide_from_rays(o)
        o.visible_shadow = False
        if ctx.native:
            if ml:
                v = (rng.uniform(-0.03, 0.03), rng.uniform(-0.03, 0.03), rng.uniform(0.28, 0.55))   # synchronized upward rise
            else:
                th = rng.uniform(0, math.tau)
                sp = rng.uniform(0.02, 0.2)
                v = (math.cos(th) * sp, math.sin(th) * sp, rng.uniform(-0.12, 0.14))       # aimless drift
            o.keyframe_insert("location", frame=1)
            o.location = (x + v[0] * secs, y + v[1] * secs, z + v[2] * secs)
            o.keyframe_insert("location", frame=f1)
    # fix interpolation of all egg curves (linear drift)
    for ob in bpy.data.objects:
        if ob.name.startswith("egg") and ob.animation_data and ob.animation_data.action:
            B._set_interp(ob.animation_data.action, 'LINEAR')
    # sparse bright "hero" eggs near camera for depth
    for i in range(36):
        x = rng.uniform(-1.8, 1.8)
        y = rng.uniform(1.0, 4.5)
        z = rng.uniform(0.3, 2.2)
        s = rng.uniform(0.012, 0.024)
        o = bpy.data.objects.new(f"egg_h{i}", meshes[i % 3])
        B.coll().objects.link(o)
        o.location = (x, y, z)
        o.scale = (s, s, s)
        _hide_from_rays(o)
        if ctx.native:
            o.keyframe_insert("location", frame=1)
            vz = rng.uniform(0.3, 0.5) if ml else rng.uniform(-0.1, 0.1)
            o.location = (x, y, z + vz * secs)
            o.keyframe_insert("location", frame=f1)
            if o.animation_data:
                B._set_interp(o.animation_data.action, 'LINEAR')


# ------------------------------------------------------------------ scene: night_sky
def night_sky(ctx, milky_way=True):
    mw = {"normal": Vector((0.78, 0.12, -0.28)), "center": Vector((-0.2, 0.9, 0.3)), "strength": 0.9} if milky_way else None
    w, _ = night_world(ctx, None, False, 1.2 if milky_way else 1.4, top="#040A1A", horizon="#1A3F5E", sky_k=1.0, milky=mw)
    # faint airglow near horizon
    # terrain: rolling hills in layers (dark silhouettes), pines, tiny Max on a hill
    hill_m = B.pbr("hill_dark", "#0B111C", rough=0.95, bump=0.4, bump_scale=12, color_var=0.3)
    cam_pos = Vector((0.0, 0.0, 2.2))

    def terr(x, y):
        base = 0.0
        # gentle rolling hills with a crest on the left carrying Max
        h = 2.2 * math.exp(-(((x + 5.5) / 5.0) ** 2 + ((y - 24.0) / 9.0) ** 2))
        h += 1.6 * _fbm(x * 0.05, y * 0.05, 5.5, 4)
        h += 3.0 * math.exp(-(((y - 80.0) / 30.0) ** 2)) * (0.5 + 0.5 * math.sin(x * 0.02 + 1.0))
        h += 7.0 * math.exp(-(((y - 190.0) / 60.0) ** 2)) * (0.6 + 0.8 * _fbm(x * 0.012, y * 0.01, 1.0, 4) + 0.3)
        h += 0.15 * _fbm(x * 0.6, y * 0.6, 2.2, 3)
        return h + 0.2
    hills = _grid_mesh("hills", -260, 260, -10, 420, 160, 150, terr, hill_m)
    hills.visible_shadow = True
    # pines (silhouette cones in clusters)
    tree_m = B.pbr("pine_dark", "#030609", rough=1.0, bump=0.2, color_var=0.2)
    meshes = []
    for v in range(3):
        bm = bmesh.new()
        hgt = [4.5, 6.0, 3.6][v]
        for k in range(5):
            f = k / 4
            bmesh.ops.create_cone(bm, cap_ends=True, segments=7, radius1=(1.3 - f * 0.9) * hgt / 4.5, radius2=0.0 + 0.05,
                                  depth=hgt * 0.38,
                                  matrix=Matrix.Translation((0, 0, hgt * (0.22 + f * 0.62))))
        bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=0.12, radius2=0.1, depth=hgt * 0.3,
                              matrix=Matrix.Translation((0, 0, hgt * 0.1)))
        me = bpy.data.meshes.new(f"pine{v}")
        bm.to_mesh(me)
        bm.free()
        me.materials.append(tree_m)
        meshes.append(me)
    rng = ctx.rng
    for i in range(130):
        x = rng.uniform(-110, 110) if i % 2 else rng.uniform(-45, 45)
        y = rng.uniform(34, 170)
        if abs(x + 5.5) < 4.0 and abs(y - 24) < 7:       # keep the lookout crest clear
            continue
        o = bpy.data.objects.new(f"pine{i}", meshes[i % 3])
        B.coll().objects.link(o)
        s = rng.uniform(0.45, 1.1) * (1.0 + y / 140.0)
        o.location = (x, y, terr(x, y) - 0.1)
        o.scale = (s, s, s * rng.uniform(0.9, 1.4))
        o.rotation_euler = (0, 0, rng.uniform(0, 6.28))
        o.visible_shadow = False
    # tiny Max on the crest, silhouette looking up
    mx_loc = (-5.5, 24.0, terr(-5.5, 24.0))
    try:
        _max(ctx, outfit="hoodie", expr="awe", pose="look_up", loc=mx_loc, rot_z=180.0 + 15.0, scale=1.0)
    except Exception as e:  # noqa
        print("max failed", e)
    # very faint cold fill so the silhouettes get a hint of rim from the sky glow
    B.area("sky_glow", (0, 10, 40), (0, 20, 0), 900, "#5A7FC0", 60.0)
    sl = B.sun("starlight", (0, 0, 0), 0.22, "#6A8CC8", 30.0)
    sl.rotation_euler = Vector((-0.2, -0.5, 0.85)).normalized().to_track_quat('Z', 'Y').to_euler()
    # camera: crane_down by our own animation (pitch from deep sky to horizon)
    pitch_hi, pitch_lo = 40.0, 6.0
    cam_obj, tgt = B.camera((0.0, 0.0, 2.6), (0.0, 80.0, 2.6 + 80.0 * math.tan(R(24.0))), lens=26)
    res = {"camera": cam_obj, "target": tgt, "subject": (0.0, 40.0, 4.0), "move_scale": 4.0,
           "glare": {"kind": "Bloom", "strength": 0.35, "threshold": 0.9, "size": 0.5},
           "jitter_scale": 0.0, "light_jitter_scale": 0.0, "exposure": 0.9}
    if ctx.native:
        res["camera_animated"] = True
        f1 = max(2, ctx.frames)
        for frame, p, cz in ((1, pitch_hi, 3.2), (f1, pitch_lo, 1.6)):
            tgt.location = (0.0, 80.0, cz + 80.0 * math.tan(R(p)))
            tgt.keyframe_insert("location", frame=frame)
            cam_obj.location = (0.0, 0.0, cz)
            cam_obj.keyframe_insert("location", frame=frame)
    else:
        tgt.location = (0.0, 80.0, 2.6 + 80.0 * math.tan(R(22.0)))
    return res


# ------------------------------------------------------------------ city street (factory/scenes/street.py)
def street(ctx, **kw):
    """City street day/night with friction, gravity and power switches; see street.py for the parameters."""
    from factory.scenes import street as ST
    return ST.street(ctx, **kw)
