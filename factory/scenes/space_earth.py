"""Earth + Moon from space (scenes `space.earth`, `space.earth_moon` once wired by the orchestrator).

Also hosts the shared procedural node-builder `T` and the detailed `moon_material()` used by earth.py.
Everything is procedural (object-space 3D noise, no UV seams), deterministic, and sun-lit by one sun lamp.
"""
import bpy, math
from mathutils import Vector

from factory.scenes import base as B

R = math.radians

# direction TOWARD the sun (world space). Camera looks +Y, so negative Y = lit face towards camera.
SUN_DIR = Vector((-0.84, -0.44, 0.30)).normalized()


# ------------------------------------------------------------------ tiny node builder
def _is_sock(x):
    return isinstance(x, bpy.types.NodeSocket)


class T:
    """Concise shader-node builder: every method returns an output socket."""

    def __init__(self, nt):
        self.nt = nt
        self._y = 0

    def node(self, kind, **kw):
        self._y -= 90
        return B.N(self.nt, kind, (-1500 + (self._y % 700), self._y), **kw)

    def put(self, sock, v):
        if _is_sock(v):
            self.nt.links.new(v, sock)
        elif v is not None:
            sock.default_value = v

    def math(self, op, a, b=0.0, c=None, clamp=False):
        n = self.node("ShaderNodeMath")
        n.operation = op
        n.use_clamp = clamp
        self.put(n.inputs[0], a)
        self.put(n.inputs[1], b)
        if c is not None:
            self.put(n.inputs[2], c)
        return n.outputs[0]

    def vmath(self, op, a, b=None, scale=None):
        n = self.node("ShaderNodeVectorMath")
        n.operation = op
        self.put(n.inputs[0], a)
        if b is not None:
            self.put(n.inputs[1], b)
        if scale is not None:
            self.put(n.inputs[3], scale)
        return n.outputs["Value"] if op in ("DOT_PRODUCT", "LENGTH", "DISTANCE") else n.outputs[0]

    def ramp(self, v, a, b, smooth=True):
        """smoothstep(a..b) -> 0..1 (a>b allowed to invert)."""
        n = self.node("ShaderNodeMapRange")
        n.interpolation_type = 'SMOOTHSTEP' if smooth else 'LINEAR'
        n.clamp = True
        self.put(n.inputs["Value"], v)
        self.put(n.inputs["From Min"], a)
        self.put(n.inputs["From Max"], b)
        return n.outputs[0]

    def remap(self, v, a, b, c, d):
        n = self.node("ShaderNodeMapRange")
        n.clamp = True
        self.put(n.inputs["Value"], v)
        n.inputs["From Min"].default_value = a
        n.inputs["From Max"].default_value = b
        n.inputs["To Min"].default_value = c
        n.inputs["To Max"].default_value = d
        return n.outputs[0]

    def noise(self, vec, scale, detail=6.0, rough=0.55, dist=0.0, lac=2.0):
        n = self.node("ShaderNodeTexNoise")
        n.noise_dimensions = '3D'
        self.put(n.inputs["Vector"], vec)
        n.inputs["Scale"].default_value = scale
        n.inputs["Detail"].default_value = detail
        n.inputs["Roughness"].default_value = rough
        n.inputs["Distortion"].default_value = dist
        n.inputs["Lacunarity"].default_value = lac
        return n.outputs[0]

    def voro(self, vec, scale, feature='F1', rnd=1.0, out="Distance"):
        n = self.node("ShaderNodeTexVoronoi")
        n.voronoi_dimensions = '3D'
        n.feature = feature
        self.put(n.inputs["Vector"], vec)
        n.inputs["Scale"].default_value = scale
        n.inputs["Randomness"].default_value = rnd
        return n.outputs[out]

    def mix(self, fac, a, b):
        """Colour mix (RGBA); a/b sockets or hex strings/rgb tuples."""
        n = self.node("ShaderNodeMix")
        n.data_type = 'RGBA'
        n.clamp_factor = True
        self.put(n.inputs[0], fac)
        self.put(n.inputs[6], self._c(a))
        self.put(n.inputs[7], self._c(b))
        return n.outputs[2]

    @staticmethod
    def _c(c):
        if _is_sock(c):
            return c
        if isinstance(c, str):
            return B.rgba(c)
        return tuple(c[:3]) + (1.0,)

    def cramp(self, fac, stops):
        n = self.node("ShaderNodeValToRGB")
        els = n.color_ramp.elements
        while len(els) < len(stops):
            els.new(0.5)
        for e, (p, col) in zip(els, stops):
            e.position = p
            e.color = self._c(col)
        self.put(n.inputs["Fac"], fac)
        return n.outputs["Color"]

    def sepz(self, vec):
        n = self.node("ShaderNodeSeparateXYZ")
        self.put(n.inputs[0], vec)
        return n.outputs["Z"]

    def lerp(self, fac, a, b):
        return self.math('ADD', self.math('MULTIPLY', a, self.math('SUBTRACT', 1.0, fac)), self.math('MULTIPLY', b, fac))


# ------------------------------------------------------------------ materials
def earth_material(climate="normal", seed=0.0, name="earth_surface"):
    m, nt, out_ = B._new_mat(name)
    t = T(nt)
    bsdf = B.N(nt, "ShaderNodeBsdfPrincipled", (500, 0))
    tc = t.node("ShaderNodeTexCoord")
    P = t.vmath('ADD', tc.outputs["Object"], (seed * 3.1, seed * 1.7, seed * 2.3))
    z = t.sepz(tc.outputs["Object"])
    lat = t.math('ABSOLUTE', z)

    # continents: warped multi-octave noise, thresholded (soft coast)
    c1 = t.noise(P, 2.0, detail=8.0, rough=0.56, dist=0.55)
    land = t.ramp(c1, 0.535, 0.55)
    shallow = t.ramp(c1, 0.49, 0.535)
    mount = t.ramp(c1, 0.59, 0.72)
    n_a = t.noise(P, 5.0, detail=6.0, rough=0.6)
    n_d = t.noise(P, 2.2, detail=5.0, rough=0.55, dist=0.4)
    n_s = t.noise(P, 9.0, detail=5.0)

    # ---- ocean colour: deep -> mid -> turquoise shallows
    ocean = t.cramp(shallow, [(0.0, "#021237"), (0.55, "#0B449A"), (0.9, "#1A78B8"), (1.0, "#2C8FBC")])
    ocean = t.mix(t.ramp(n_s, 0.35, 0.8), ocean, t.vmath('SCALE', ocean, scale=1.18))
    # ---- land colour: greens -> olive -> tan/brown, deserts at low latitude, tundra at high
    land_c = t.cramp(n_a, [(0.0, "#12401D"), (0.5, "#2C6A28"), (0.7, "#4F7A35"), (0.88, "#7E8040"), (1.0, "#9A8C55")])
    desert = t.math('MULTIPLY', t.ramp(n_d, 0.56, 0.66), t.ramp(lat, 0.50, 0.28))
    land_c = t.mix(desert, land_c, B.hexc("#C9985A"))
    land_c = t.mix(t.ramp(lat, 0.62, 0.80), land_c, B.hexc("#8C9A88"))
    land_c = t.mix(mount, land_c, B.hexc("#6E5C4B"))
    land_c = t.mix(t.ramp(mount, 0.7, 1.0), land_c, B.hexc("#BDB4A8"))
    base = t.mix(land, ocean, land_c)

    ice_th = 0.30 if climate == "ice" else 0.80
    ice = t.ramp(t.math('ADD', lat, t.math('MULTIPLY', t.math('SUBTRACT', n_s, 0.5), 0.14)), ice_th, ice_th + 0.05)
    ice_col = t.mix(t.ramp(n_a, 0.3, 0.8), B.hexc("#D8EAFB"), B.hexc("#FFFFFF"))
    base = t.mix(ice, base, ice_col)
    rough = t.lerp(land, 0.10, 0.62)
    rough = t.lerp(ice, rough, 0.34)
    height = t.math('MULTIPLY', t.noise(P, 38.0, detail=7.0, rough=0.6), t.math('MAXIMUM', land, ice))
    emit_col, emit_k = (1.0, 0.58, 0.26), 0.0

    if climate == "split":
        # north: frozen white-blue ; south: scorched rust-orange with lava cracks ; clear divide at the equator
        wob = t.math('MULTIPLY', t.math('SUBTRACT', n_s, 0.5), 0.16)
        ns = t.ramp(t.math('ADD', z, wob), -0.015, 0.025)
        sea_n = t.cramp(shallow, [(0.0, "#9FCDEC"), (0.6, "#C6E3F5"), (1.0, "#EEF7FF")])
        sea_n = t.mix(t.ramp(n_a, 0.35, 0.7), sea_n, B.hexc("#F4FAFF"))
        land_n = t.mix(t.ramp(n_a, 0.3, 0.8), B.hexc("#E4F1FB"), B.hexc("#FFFFFF"))
        north = t.mix(land, sea_n, land_n)
        veins = t.ramp(t.voro(Pw if False else P, 9.0, 'DISTANCE_TO_EDGE'), 0.03, 0.0)
        north = t.mix(t.math('MULTIPLY', veins, 0.55), north, B.hexc("#5FA3D6"))
        north = t.mix(t.math('MULTIPLY', t.ramp(n_s, 0.55, 0.8), 0.5), north, B.hexc("#8EBFE6"))
        sea_s = t.cramp(shallow, [(0.0, "#8A4A22"), (0.6, "#B8743A"), (1.0, "#D9A262")])
        land_s = t.cramp(n_a, [(0.0, "#9A4A1C"), (0.4, "#C97A32"), (0.7, "#E0A560"), (1.0, "#F0CC8A")])
        south = t.mix(land, sea_s, land_s)
        wn = t.node("ShaderNodeTexNoise")
        wn.noise_dimensions = '3D'
        wn.inputs["Scale"].default_value = 3.0
        wn.inputs["Detail"].default_value = 5.0
        t.put(wn.inputs["Vector"], P)
        Pw = t.vmath('ADD', P, t.vmath('SCALE', t.vmath('SUBTRACT', wn.outputs["Color"], (0.5, 0.5, 0.5)), scale=0.55))
        cracks_d = t.voro(Pw, 9.0, 'DISTANCE_TO_EDGE')
        cracks = t.math('MULTIPLY', t.ramp(cracks_d, 0.03, 0.0), t.ramp(t.noise(P, 3.0, detail=4.0), 0.42, 0.58))
        dune_w = t.math('SINE', t.math('ADD', t.math('MULTIPLY', t.vmath('DOT_PRODUCT', P, (0.6, 0.3, 0.74)), 38.0), t.math('MULTIPLY', n_a, 14.0)))
        dune = t.ramp(dune_w, -0.6, 0.9)
        south = t.mix(t.math('MULTIPLY', dune, 0.45), south, B.hexc("#F2C888"))
        south = t.mix(t.math('MULTIPLY', t.ramp(dune_w, -0.9, -0.3), 0.35), south, B.hexc("#6A3414"))
        south = t.mix(t.math('MULTIPLY', cracks, 0.8), south, B.hexc("#4A2410"))
        base = t.mix(ns, south, north)
        rough = t.lerp(ns, 0.55, 0.28)
        height = t.math('ADD', t.math('MULTIPLY', t.noise(P, 30.0, detail=7.0), 0.5), t.math('MULTIPLY', t.math('ADD', dune_w, 1.0), 0.5))
        # molten glow in the cracks + a hot line at the divide
        glow = t.math('MULTIPLY', cracks, t.math('SUBTRACT', 1.0, ns))
        t.put(bsdf.inputs["Emission Color"], B.rgba("#9FC8F0"))
        edge = t.math('MULTIPLY', t.ramp(t.math('ABSOLUTE', t.math('ADD', z, wob)), 0.05, 0.0), 0.7)
        emit_col, emit_k = None, t.math('MULTIPLY', ns, 0.12)
    else:
        # city lights: only on land, night side, not polar
        day = t.ramp(t.vmath('DOT_PRODUCT', B_normal(t), tuple(SUN_DIR)), -0.10, 0.14)
        pop = t.ramp(t.noise(P, 6.0, detail=5.0, rough=0.6), 0.52, 0.70)
        specks = t.ramp(t.voro(P, 75.0, 'F1', 1.0), 0.30, 0.06)
        clus = t.ramp(t.noise(P, 40.0, detail=4.0), 0.48, 0.62)
        lights = t.math('MULTIPLY', t.math('MULTIPLY', specks, t.math('MAXIMUM', clus, pop)), pop)
        lights = t.math('MULTIPLY', lights, t.math('MULTIPLY', land, t.math('MULTIPLY', t.math('SUBTRACT', 1.0, day),
                                                                         t.math('SUBTRACT', 1.0, ice))))
        emit_k = t.math('MULTIPLY', lights, 40.0 if climate == "normal" else 25.0)

    t.put(bsdf.inputs["Base Color"], base)
    t.put(bsdf.inputs["Roughness"], rough)
    bsdf.inputs["Specular IOR Level"].default_value = 0.6
    bsdf.inputs["Coat Weight"].default_value = 0.0
    bp = B.N(nt, "ShaderNodeBump", (200, -300), Strength=0.35, Distance=0.004)
    t.put(bp.inputs["Height"], height)
    nt.links.new(bp.outputs[0], bsdf.inputs["Normal"])
    if emit_col is not None:
        bsdf.inputs["Emission Color"].default_value = (*emit_col, 1.0)
    t.put(bsdf.inputs["Emission Strength"], emit_k)
    nt.links.new(bsdf.outputs[0], out_.inputs["Surface"])
    return m


def B_normal(t):
    n = t.node("ShaderNodeNewGeometry")
    return n.outputs["Normal"]


def cloud_material(climate="normal", seed=0.0):
    m, nt, out_ = B._new_mat("clouds")
    t = T(nt)
    tc = t.node("ShaderNodeTexCoord")
    P = t.vmath('ADD', tc.outputs["Object"], (seed * 1.9, seed * 2.9, seed * 0.7))
    # zonal banding: stretch noise along latitude by squashing z
    Pz = t.vmath('MULTIPLY', P, (1.0, 1.0, 1.7))
    n1 = t.noise(Pz, 3.4, detail=9.0, rough=0.62, dist=0.5)
    n2 = t.noise(P, 7.0, detail=6.0)
    dens = t.math('ADD', t.math('MULTIPLY', n1, 1.0), t.math('MULTIPLY', t.math('SUBTRACT', n2, 0.5), 0.22))
    alpha = t.ramp(dens, 0.54, 0.72)
    alpha = t.math('MULTIPLY', alpha, 0.97)
    b = B.N(nt, "ShaderNodeBsdfPrincipled", (500, 0))
    b.inputs["Base Color"].default_value = (0.95, 0.96, 0.98, 1)
    b.inputs["Roughness"].default_value = 0.9
    b.inputs["Specular IOR Level"].default_value = 0.1
    if climate == "split":
        z = t.sepz(tc.outputs["Object"])
        # thin white cloud in the north, dusty brown haze in the south
        t.put(b.inputs["Base Color"], t.mix(t.ramp(z, -0.1, 0.1), B.hexc("#9C6A44"), B.hexc("#F4F8FF")))
        alpha = t.math('MULTIPLY', alpha, t.lerp(t.ramp(z, -0.1, 0.1), 0.55, 0.8))
    t.put(b.inputs["Alpha"], alpha)
    nt.links.new(b.outputs[0], out_.inputs["Surface"])
    return m


def atmosphere_material(strength=2.2, color="#4FA8FF", power=2.6, sun_dir=SUN_DIR, name="atmo"):
    m, nt, out_ = B._new_mat(name)
    t = T(nt)
    lw = t.node("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.5
    facing = lw.outputs["Facing"]
    fall = t.math('POWER', facing, power)
    geo = t.node("ShaderNodeNewGeometry")
    sd = t.math('ADD', t.math('MULTIPLY', t.vmath('DOT_PRODUCT', geo.outputs["Normal"], tuple(sun_dir)), 0.75), 0.42)
    sd = t.math('MAXIMUM', sd, 0.06)
    em = B.N(nt, "ShaderNodeEmission", (300, 100))
    em.inputs["Color"].default_value = B.rgba(color)
    t.put(em.inputs["Strength"], t.math('MULTIPLY', sd, strength))
    tr = B.N(nt, "ShaderNodeBsdfTransparent", (300, -100))
    mx = B.N(nt, "ShaderNodeMixShader", (500, 0))
    t.put(mx.inputs[0], t.math('MULTIPLY', fall, 1.0, clamp=True))
    # fac=0 -> transparent (first), fac=1 -> emission
    nt.links.new(tr.outputs[0], mx.inputs[1])
    nt.links.new(em.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], out_.inputs["Surface"])
    return m


def moon_material(name="moon_surface", seed=0.0, bump=1.0, albedo=1.0, rad=0.55):
    """Grey regolith: layered voronoi craters (bowl + raised rim), darker maria, ejecta-bright highlands."""
    m, nt, out_ = B._new_mat(name)
    t = T(nt)
    tc = t.node("ShaderNodeTexCoord")
    P = t.vmath('ADD', t.vmath('SCALE', tc.outputs["Object"], scale=0.55 / rad), (seed * 2.3, seed * 1.1, seed * 3.7))

    def crater(scale, rnd=0.9, amp=1.0):
        d = t.voro(P, scale, 'F1', rnd)
        # bowl depth (-) inside radius ~0.28, raised rim around 0.30-0.40
        bowl = t.math('MULTIPLY', t.ramp(d, 0.30, 0.0), -0.9)
        rim = t.math('MULTIPLY', t.ramp(t.math('ABSOLUTE', t.math('SUBTRACT', d, 0.33)), 0.07, 0.0), 0.55)
        return t.math('MULTIPLY', t.math('ADD', bowl, rim), amp), d

    h1, d1 = crater(5.0, amp=1.0)
    h2, _ = crater(13.0, amp=0.55)
    h3, _ = crater(34.0, amp=0.28)
    grain = t.noise(P, 120.0, detail=3.0)
    rock = t.noise(P, 18.0, detail=8.0, rough=0.7)
    height = t.math('ADD', t.math('ADD', h1, h2), t.math('ADD', h3, t.math('MULTIPLY', t.math('ADD', rock, grain), 0.18)))
    # maria: broad low-frequency dark patches
    mar_n = t.noise(P, 1.5, detail=6.0, rough=0.55, dist=0.5)
    maria = t.ramp(mar_n, 0.52, 0.60)
    var = t.noise(P, 6.0, detail=7.0, rough=0.6)
    hl = t.cramp(var, [(0.0, "#6F6C69"), (0.5, "#9C9893"), (1.0, "#B9B5AE")])
    ma = t.cramp(var, [(0.0, "#2F2E30"), (0.5, "#454446"), (1.0, "#5A5857")])
    col = t.mix(maria, hl, ma)
    # bright young craters (rays/ejecta): inside small radius of big craters brighten
    col = t.mix(t.math('MULTIPLY', t.ramp(d1, 0.36, 0.30), 0.16), col, B.hexc("#D8D4CB"))
    if albedo != 1.0:
        col = t.vmath('SCALE', col, scale=albedo)
    b = B.N(nt, "ShaderNodeBsdfPrincipled", (500, 0))
    t.put(b.inputs["Base Color"], col)
    b.inputs["Roughness"].default_value = 0.92
    b.inputs["Specular IOR Level"].default_value = 0.15
    b.inputs["Diffuse Roughness"].default_value = 0.6
    bp = B.N(nt, "ShaderNodeBump", (300, -300), Strength=bump, Distance=0.05)
    t.put(bp.inputs["Height"], height)
    nt.links.new(bp.outputs[0], b.inputs["Normal"])
    nt.links.new(b.outputs[0], out_.inputs["Surface"])
    return m


def glow_material(name, color, strength=6.0):
    return B.emit(name, color, strength)


def shell_glow_material(color, strength=1.6, power=1.8, base=0.12, name="shell"):
    """Translucent fresnel-style glowing shell (tidal bulge etc.)."""
    m, nt, out_ = B._new_mat(name)
    t = T(nt)
    lw = t.node("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.5
    fall = t.math('ADD', t.math('POWER', lw.outputs["Facing"], power), base)
    em = B.N(nt, "ShaderNodeEmission", (300, 100), Strength=strength)
    em.inputs["Color"].default_value = B.rgba(color)
    tr = B.N(nt, "ShaderNodeBsdfTransparent", (300, -100))
    mx = B.N(nt, "ShaderNodeMixShader", (500, 0))
    t.put(mx.inputs[0], t.math('MULTIPLY', fall, 0.9, clamp=True))
    nt.links.new(tr.outputs[0], mx.inputs[1])
    nt.links.new(em.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], out_.inputs["Surface"])
    return m


# ------------------------------------------------------------------ helpers
def _hide_from_rays(o, shadow=False):
    o.visible_shadow = shadow
    o.visible_glossy = False
    o.visible_diffuse = False
    o.visible_transmission = False
    o.visible_volume_scatter = False


def _linear(obj):
    ad = obj.animation_data
    if ad and ad.action:
        B._set_interp(ad.action, 'LINEAR')


def _sun_lamp(ctx, strength=5.0, angle=0.9, color="#FFF4E4"):
    d = SUN_DIR
    s = B.sun("sun", (0, 0, 0), strength, color, angle)
    # a sun lamp shines along its -Z: point -Z at -SUN_DIR  => track so +Z = SUN_DIR
    s.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
    # blue rim from behind, palette-driven (kept very low: earthshine / limb separation)
    r = B.sun("rim_sun", (0, 0, 0), 0.35, ctx.col("rim", "#5CC8FF"), 4.0)
    r.rotation_euler = Vector((0.75, 0.55, 0.25)).normalized().to_track_quat('Z', 'Y').to_euler()
    return s


def _earth(ctx, loc=(0, 0, 0), r=1.0, tilt=23.4, climate="normal", lon=0.0, xt=9.0, axis=False, wobble=False,
           axis_len=1.45, spin_deg=9.0, seed=0.0, segs=160):
    """Build a unit Earth (scaled by r) on a tilt pivot. Returns dict(pivot, planet, clouds, axis_objs)."""
    pivot = B.empty("earth_pivot", loc)
    pivot.rotation_euler = (R(xt), R(tilt), 0.0)
    pivot.scale = (r, r, r)
    pl = B.sphere("planet", (0, 0, 0), 1.0, earth_material(climate, seed), segs=segs, rings=segs // 2)
    pl.parent = pivot
    pl.rotation_euler = (0, 0, R(lon))
    cl = B.sphere("clouds", (0, 0, 0), 1.014, cloud_material(climate, seed), segs=segs // 2 + 32, rings=segs // 4 + 16)
    cl.parent = pivot
    cl.rotation_euler = (0, 0, R(lon * 0.8 + 40))
    cl.visible_glossy = False
    at = B.sphere("atmo", (0, 0, 0), 1.05, atmosphere_material(2.4 if climate != "split" else 2.0,
                                                               "#4FA8FF" if climate != "split" else "#7FB8F0"),
                  segs=96, rings=48)
    at.parent = pivot
    _hide_from_rays(at)
    # thin inner scattering haze right on the surface (day side limb brightening)
    inner = B.sphere("atmo_inner", (0, 0, 0), 1.018, atmosphere_material(0.5, "#6CB8FF", power=6.0, name="atmo_in"),
                     segs=96, rings=48)
    inner.parent = pivot
    _hide_from_rays(inner)
    axo = []
    if axis:
        col = ctx.col("primary", "#2EC5FF")
        ax = B.cylinder("axis", (0, 0, 0), r=0.0085, depth=2.0 * axis_len, m=B.emit("axis_glow", col, 14.0), verts=16)
        ax.parent = pivot
        _hide_from_rays(ax)
        axo.append(ax)
        for sgn in (1, -1):
            tip = B.sphere("axis_tip", (0, 0, sgn * axis_len), 0.03, B.emit("axis_tip", col, 22.0), segs=20, rings=10)
            tip.parent = pivot
            _hide_from_rays(tip)
            axo.append(tip)
        # soft halo around the axis
        halo = B.cylinder("axis_halo", (0, 0, 0), r=0.03, depth=2.0 * axis_len, m=shell_glow_material(col, 2.0, 1.0, 0.0, "ax_halo"),
                          verts=24)
        halo.parent = pivot
        _hide_from_rays(halo)
        axo.append(halo)
    if ctx.native:
        f1 = max(2, ctx.frames)
        k = f1 / 180.0
        B.animate(pl, "rotation_euler", (0, 0, R(lon)), (0, 0, R(lon + spin_deg * k)), 1, f1, 'LINEAR')
        B.animate(cl, "rotation_euler", (0, 0, R(lon * 0.8 + 40)), (0, 0, R(lon * 0.8 + 40 + spin_deg * 1.5 * k)), 1, f1, 'LINEAR')
        if wobble:
            # tilt swings: Y rotation of the pivot over several keys (smooth sine-ish)
            ys = [tilt, tilt - 38, tilt + 22, tilt - 20, tilt + 8]
            for i, y in enumerate(ys):
                f = 1 + int(round((f1 - 1) * i / (len(ys) - 1)))
                pivot.rotation_euler = (R(xt), R(y), 0.0)
                pivot.keyframe_insert("rotation_euler", frame=f)
    return {"pivot": pivot, "planet": pl, "clouds": cl, "axis": axo}


def _dots(prefix, pts, r, mat, hide=True):
    objs = []
    for i, p in enumerate(pts):
        o = B.sphere(f"{prefix}{i}", p, r if not isinstance(r, (list, tuple)) else r[i], mat, segs=12, rings=6)
        if hide:
            _hide_from_rays(o)
        objs.append(o)
    return objs


def _world_stars(ctx, dark=False):
    """Star field: three star layers (bright big, medium, dust) + faint tinted nebula haze."""
    w, nt, o = B._world()
    t = T(nt)
    tc = t.node("ShaderNodeTexCoord")
    seed = ctx.rng.random() * 10
    P = t.vmath('ADD', tc.outputs["Generated"], (seed, seed * 0.37, seed * 0.71))
    total = None
    for scale, size, bright, keep, tint in ((70.0, 0.10, 60.0, 0.12, "#FFE8D0"), (190.0, 0.075, 28.0, 0.22, "#FFFFFF"),
                                            (520.0, 0.07, 10.0, 0.35, "#CFE0FF")):
        vo = t.node("ShaderNodeTexVoronoi")
        vo.voronoi_dimensions = '3D'
        vo.inputs["Scale"].default_value = scale
        t.put(vo.inputs["Vector"], P)
        core = t.math('POWER', t.ramp(vo.outputs["Distance"], size, 0.0), 2.5)
        sep = t.node("ShaderNodeSeparateColor")
        nt.links.new(vo.outputs["Color"], sep.inputs[0])
        gate = t.ramp(sep.outputs[0], 1.0 - keep, 1.0)
        mag = t.remap(sep.outputs[1], 0.0, 1.0, 0.25, 1.0)
        k = t.math('MULTIPLY', t.math('MULTIPLY', core, gate), t.math('MULTIPLY', mag, bright))
        e = B.N(nt, "ShaderNodeEmission", (200, 0))
        e.inputs["Color"].default_value = B.rgba(tint)
        t.put(e.inputs["Strength"], k)
        if total is None:
            total = e.outputs[0]
        else:
            ad = B.N(nt, "ShaderNodeAddShader", (400, 0))
            nt.links.new(total, ad.inputs[0])
            nt.links.new(e.outputs[0], ad.inputs[1])
            total = ad.outputs[0]
    # faint nebula haze
    nz = t.noise(t.vmath('SCALE', P, scale=1.4), 1.6, detail=10.0, rough=0.62, dist=0.6)
    neb = t.cramp(nz, [(0.40, ctx.col("bg", "#02030A")), (0.62, "#10204A"), (0.78, "#2A1850")])
    nb = B.N(nt, "ShaderNodeEmission", (200, -200), Strength=0.05 if dark else 0.10)
    t.put(nb.inputs["Color"], neb)
    ad = B.N(nt, "ShaderNodeAddShader", (600, 0))
    nt.links.new(total, ad.inputs[0])
    nt.links.new(nb.outputs[0], ad.inputs[1])
    nt.links.new(ad.outputs[0], o.inputs["Surface"])
    return w


# ------------------------------------------------------------------ scene: earth
def earth(ctx, view="wide", axis=False, tilt=23.4, wobble=False, climate="normal", lon=None):
    lon_p = lon
    _world_stars(ctx, dark=(view == "lonely"))
    _sun_lamp(ctx, strength=5.0 if climate != "ice" else 5.5)
    if view == "close":
        d, r, lens, xt, lon = (4.3 if axis else 3.1), 1.0, 35, 12.0, -42.0
        axis_len = 1.45
    elif view == "lonely":
        d, r, lens, xt, lon = 12.5, 1.0, 35, 8.0, -30.0
        axis_len = 1.4
    else:
        d, r, lens, xt, lon = 4.7, 1.0, 35, 9.0, -20.0
        axis_len = 1.5
    if climate == "split":
        xt, lon = 0.0, -5.0
    if lon_p is not None:
        lon = lon_p
    E = _earth(ctx, (0, 0, 0), r, tilt, climate, lon, xt, axis, wobble, axis_len, seed=0.0)
    if axis and not wobble and view != "lonely":
        _tilt_marks(ctx, tilt, axis_len)
    dz = -0.075 * 1.02 * d if view != "lonely" else -0.1 * 1.02 * d
    if view == "lonely":
        dz = 0.0
    cam, tgt = B.camera((0, -d, 0.0), (0, 0, dz), lens=lens)
    if view == "lonely":
        # Earth small and slightly low-centre in a vast dark frame
        cam.location = (0.35, -d, 0.0)
        tgt.location = (0.35, 0, -0.85)
        cam.location.z = 0.0
    return {"camera": cam, "target": tgt, "subject": (0, 0, 0),
            "move_scale": 4.0 if view != "lonely" else 14.0,
            "glare": {"kind": "Bloom", "strength": 0.30, "threshold": 1.0, "size": 0.55},
            "jitter_scale": 0.6, "light_jitter_scale": 0.0}


def _tilt_marks(ctx, tilt, axis_len):
    """Dashed vertical reference + dotted arc between vertical and the tilted axis (static, un-pivoted)."""
    ref = B.emit("tilt_ref", "#FFFFFF", 3.0)
    n = 9
    pts = [(0, 0, 1.0 + (axis_len + 0.05 - 1.0) * 0 + i * (axis_len * 0.92 / n)) for i in range(n + 1)]
    pts = [(0, 0, 0.35 + i * (axis_len * 1.0 / n)) for i in range(n + 1) if i % 2 == 0]
    dots = _dots("vref", pts, 0.012, ref)
    col = ctx.col("accent", "#FFC23D")
    arc = []
    rad = axis_len * 0.97
    k = 12
    for i in range(k + 1):
        a = R(tilt) * i / k
        arc.append((math.sin(a) * rad, 0.0, math.cos(a) * rad))
    _dots("tarc", arc, 0.016, B.emit("tilt_arc", col, 10.0))


# ------------------------------------------------------------------ scene: earth_moon
def earth_moon(ctx, bulge=False, axis=False, orbit_ring=False, recede=False, dark=False):
    _world_stars(ctx)
    lamp = _sun_lamp(ctx, strength=5.2)
    if dark:
        # sunlight gone: Earth and Moon only show as faint rim-lit silhouettes
        lamp.data.energy = 0.0
        rim = bpy.data.objects.get("rim_sun")
        if rim is not None:
            rim.data.energy = 1.4
    tilt = 23.4
    rE, rM = 1.6, 0.6
    ec = Vector((0.0, 0.0, -0.9))
    Rorb = 3.9 if not bulge else 4.0
    inc = 14.0 if not bulge else 6.0
    a_m = R(64.0)
    # orbital frame: face-on circle (XZ plane) tipped by `inc` around X
    from mathutils import Matrix
    rot = Matrix.Rotation(R(inc), 3, 'X')

    def moon_pos(rad, ang):
        return ec + rot @ Vector((math.cos(ang) * rad, 0.0, math.sin(ang) * rad))

    mp0 = moon_pos(Rorb, a_m)
    E = _earth(ctx, tuple(ec), rE, tilt, "normal", lon=-40.0, xt=9.0, axis=axis, axis_len=1.38, seed=0.0)
    if dark:
        for nm in ("atmo", "atmo_inner"):
            o = bpy.data.objects.get(nm)
            if o is not None:
                o.hide_render = True
    moon = B.sphere("moon", tuple(mp0), rM, moon_material(seed=1.3, rad=rM), segs=128, rings=64)
    moon.rotation_euler = (R(80), 0, R(-35))
    if orbit_ring:
        col = ctx.col("primary", "#2EC5FF")
        ring = B.torus("orbit_ring", tuple(ec), Rorb, 0.012, B.emit("orbit_glow", col, 7.0), rot=(90 + inc, 0, 0),
                       maj_seg=240, min_seg=10)
        _hide_from_rays(ring)
        halo = B.torus("orbit_halo", tuple(ec), Rorb, 0.05, shell_glow_material(col, 1.0, 1.0, 0.0, "ring_halo"),
                       rot=(90 + inc, 0, 0), maj_seg=240, min_seg=16)
        _hide_from_rays(halo)
    if axis:
        _tilt_marks_at(ctx, ec, tilt, 1.38 * rE)
    if bulge:
        u = (mp0 - ec).normalized()
        # ellipsoid stretched toward (and away from) the Moon
        sh = B.sphere("tide_bulge", tuple(ec), 1.0, shell_glow_material("#35B6FF", 2.6, 2.4, 0.03, "tide"), segs=96, rings=48)
        sh.rotation_euler = u.to_track_quat('Z', 'Y').to_euler()
        sh.scale = (rE * 1.08, rE * 1.08, rE * 1.42)
        _hide_from_rays(sh)
        # gravity pull: dotted lines from the bulge tip toward the Moon
        side = u.cross(Vector((0, 1, 0))).normalized()
        for off in (-1.0, 1.0):
            p0 = ec + u * (rE * 1.52) + side * off * 0.55
            p1 = mp0 - u * (rM * 1.45) + side * off * 0.16
            n = 9
            pts = [p0.lerp(p1, i / n) for i in range(0, n + 1)]
            sizes = [0.022 + 0.020 * (i / n) for i in range(0, n + 1)]
            _dots("pull", pts, sizes, B.emit("pull_glow", "#9FE0FF", 9.0))
    if recede:
        col = "#BFE4FF"
        trail = []
        szs = []
        n = 11
        for i in range(n):
            f = i / (n - 1)
            rad = Rorb + 0.62 + f * 1.3
            trail.append(tuple(moon_pos(rad, a_m)))
            szs.append(0.045 * (1.0 - 0.55 * f))
        _dots("trail", trail, szs, B.emit("trail_glow", col, 5.0))
        if ctx.native:
            f1 = max(2, ctx.frames)
            B.animate(moon, "location", tuple(moon_pos(Rorb, a_m)), tuple(moon_pos(Rorb + 1.1, a_m)), 1, f1, 'BEZIER')
        # faint arrow chevron-ish markers along the trail are the dots themselves

    d = 12.0
    dz = -0.075 * 1.02 * d
    cam, tgt = B.camera((0, -d, 0.0), (0, 0, dz + 0.0), lens=35)
    return {"camera": cam, "target": tgt, "subject": tuple(ec + Vector((0, 0, 1.0))), "move_scale": 6.0,
            "glare": {"kind": "Bloom", "strength": 0.3, "threshold": 1.0, "size": 0.55},
            "jitter_scale": 0.5, "light_jitter_scale": 0.0}


def _tilt_marks_at(ctx, c, tilt, axis_len):
    ref = B.emit("tilt_ref", "#FFFFFF", 3.0)
    pts = [(c.x, c.y, c.z + axis_len * 0.25 + i * (axis_len * 0.75 / 8)) for i in range(0, 9, 2)]
    _dots("vref", pts, 0.025, ref)
    col = ctx.col("accent", "#FFC23D")
    rad = axis_len * 0.95
    arc = []
    for i in range(13):
        a = R(tilt) * i / 12
        arc.append((c.x + math.sin(a) * rad, c.y, c.z + math.cos(a) * rad))
    _dots("tarc", arc, 0.032, B.emit("tilt_arc", col, 10.0))


# ------------------------------------------------------------------ scene: sun_earth
SUN_D, SUN_R = 16.0, 3.0      # scene distance Earth->Sun and Sun radius (diagram scale, Earth radius 1)


def sun_material(fade=0.0, strength=4.2, name="sun_surface"):
    """Photosphere: granulation cells + limb darkening, emissive. fade 0..1 eats it away with noise holes."""
    m, nt, out_ = B._new_mat(name)
    t = T(nt)
    tc = t.node("ShaderNodeTexCoord")
    P = tc.outputs["Object"]
    cells = t.ramp(t.voro(P, 9.0, 'F1', 1.0), 0.6, 0.0)
    big = t.noise(P, 1.3, detail=7.0, rough=0.6, dist=0.5)
    lw = t.node("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.5
    limb = t.math('POWER', t.math('SUBTRACT', 1.0, lw.outputs["Facing"]), 0.55)
    grain = t.math('ADD', t.math('MULTIPLY', cells, 0.55), t.math('MULTIPLY', big, 0.45))
    heat = t.math('ADD', t.math('MULTIPLY', limb, 0.7), t.math('MULTIPLY', grain, 0.3))
    col = t.cramp(heat, [(0.0, "#9A2204"), (0.35, "#F25C0C"), (0.62, "#FFA21F"), (0.9, "#FFE07A")])
    em = B.N(nt, "ShaderNodeEmission", (300, 100))
    t.put(em.inputs["Color"], col)
    t.put(em.inputs["Strength"], t.math('MULTIPLY', t.math('ADD', heat, 0.3), strength * (1.0 - 0.6 * fade)))
    if fade <= 0.0:
        nt.links.new(em.outputs[0], out_.inputs["Surface"])
        return m
    thr = 0.78 - 0.4 * fade
    keep = t.ramp(t.noise(P, 1.5, detail=8.0, rough=0.62, dist=1.2), thr + 0.03, thr - 0.03)
    tr = B.N(nt, "ShaderNodeBsdfTransparent", (300, -100))
    mx = B.N(nt, "ShaderNodeMixShader", (500, 0))
    t.put(mx.inputs[0], keep)
    nt.links.new(tr.outputs[0], mx.inputs[1])
    nt.links.new(em.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], out_.inputs["Surface"])
    return m


def _glow_billboard(name, center, radius, color, strength, cam_pos, power=2.4):
    """Soft radial glow on a camera-facing plane (additive, no hard edge), placed just behind `center`."""
    m, nt, out_ = B._new_mat(name)
    t = T(nt)
    tc = t.node("ShaderNodeTexCoord")
    d = t.vmath('LENGTH', tc.outputs["Object"])
    fall = t.math('POWER', t.math('MAXIMUM', t.math('SUBTRACT', 1.0, d), 0.0), power)
    em = B.N(nt, "ShaderNodeEmission", (300, 100))
    em.inputs["Color"].default_value = B.rgba(color)
    t.put(em.inputs["Strength"], t.math('MULTIPLY', fall, strength))
    tr = B.N(nt, "ShaderNodeBsdfTransparent", (300, -100))
    ad = B.N(nt, "ShaderNodeAddShader", (500, 0))
    nt.links.new(tr.outputs[0], ad.inputs[0])
    nt.links.new(em.outputs[0], ad.inputs[1])
    nt.links.new(ad.outputs[0], out_.inputs["Surface"])
    away = (Vector(center) - Vector(cam_pos)).normalized()
    o = B.plane(name, tuple(Vector(center) + away * SUN_R * 1.05), 2.0, m)
    o.scale = (radius, radius, radius)
    o.rotation_euler = (-away).to_track_quat('Z', 'Y').to_euler()
    _hide_from_rays(o)
    return o


def _plane_ring(name, center, radius, normal, minor, mat, halo=None):
    """Thin glowing circle (torus) in the plane with `normal`, seen only by the camera."""
    segs = max(96, min(480, int(radius * 26)))
    objs = []
    o = B.torus(name, tuple(center), radius, minor, mat, maj_seg=segs, min_seg=10)
    o.rotation_euler = normal.to_track_quat('Z', 'Y').to_euler()
    _hide_from_rays(o)
    objs.append(o)
    if halo is not None:
        h = B.torus(name + "_halo", tuple(center), radius, minor * 4.5, halo, maj_seg=segs, min_seg=14)
        h.rotation_euler = o.rotation_euler.copy()
        _hide_from_rays(h)
        objs.append(h)
    return objs


def sun_earth(ctx, sun="on", view="wide", wave=False, orbit_ring=False, path=None):
    """The Sun and Earth (diagram scale). Earth is seen from its night side, so sunlight shows as a bright crescent
    and city lights glow on the dark face.
    sun: on | fading (dissolving, light still arriving) | off (gone: dotted outline where it was)
    wave: light / gravity wavefronts as rings in the orbital plane; with sun off they are the last light still in
          flight, behind a cool 'darkness front' bubble that has not reached Earth yet (Earth stays lit).
    orbit_ring: Earth's orbit.  path: straight-line tangent from Earth (default: on when sun off, no wave, orbit)."""
    if sun is True or sun is None:          # YAML 1.1 reads `on`/`off` as booleans
        sun = "on"
    elif sun is False:
        sun = "off"
    if path is None:
        path = sun == "off" and orbit_ring and not wave
    _world_stars(ctx)
    E = Vector((0.0, 0.0, 0.0))
    S = SUN_DIR * SUN_D
    lit = sun != "off" or wave              # light already in flight still reaches Earth
    lamp = _sun_lamp(ctx, strength=7.5)
    if not lit:
        lamp.data.energy = 0.0
    _earth(ctx, tuple(E), 1.0, 23.4, "normal", lon=-35.0, xt=9.0, seed=0.0)
    if not lit:
        for nm in ("atmo", "atmo_inner"):
            o = bpy.data.objects.get(nm)
            if o is not None:
                o.hide_render = True
    # camera (framing solved numerically: Earth lower right, Sun upper left, crescent phase ~143 deg)
    w = Vector((math.cos(R(18)) * math.cos(R(18)), math.cos(R(18)) * math.sin(R(18)), math.sin(R(18))))
    if view == "close":
        C, Tg, lens, subj, ms = w * 4.2, S * 0.16, 30, E, 2.0
    else:
        C, Tg, lens, subj, ms = w * 6.0, S * 0.25, 32, S * 0.25, 4.0
    f = (Tg - C).normalized()
    right = f.cross(Vector((0, 0, 1))).normalized()
    u = SUN_DIR.normalized()
    vel = (right - u * right.dot(u)).normalized()      # Earth's orbital velocity, pointing screen-right
    nrm = u.cross(vel).normalized()                     # orbital plane normal
    # ---- the Sun
    if sun in ("on", "fading"):
        fade = 0.65 if sun == "fading" else 0.0
        so = B.sphere("sun_body", tuple(S), SUN_R, sun_material(fade), segs=128, rings=64)
        _hide_from_rays(so)
        k = 1.0 - 0.6 * fade
        _glow_billboard("sun_glow", S, SUN_R * 2.6, "#FF9A3C", 3.2 * k, C, power=2.2)
        _glow_billboard("sun_haze", S, SUN_R * 5.0, "#FF7A2A", 0.35 * k, C, power=3.0)
    else:
        # where the Sun was: a dotted outline facing the camera
        face = (C - S).normalized()
        a1 = face.cross(Vector((0, 0, 1))).normalized()
        a2 = face.cross(a1).normalized()
        pts = [tuple(S + (a1 * math.cos(2 * math.pi * i / 36) + a2 * math.sin(2 * math.pi * i / 36)) * SUN_R)
               for i in range(36)]
        _dots("sun_ghost", pts, 0.055, B.emit("sun_ghost", "#FFE2B0", 2.2))
    # ---- orbit + straight-line path
    if orbit_ring:
        col = ctx.col("primary", "#2EC5FF")
        _plane_ring("orbit", S, SUN_D, nrm, 0.022, B.emit("orbit_glow", col, 6.0),
                    shell_glow_material(col, 0.9, 1.0, 0.0, "orbit_halo"))
    if path:
        acc = ctx.col("accent", "#FFC23D")
        d = -vel                                         # head off across the frame (screen-left)
        L = 3.0 if view == "close" else 9.0          # close-up: 'barely off course'
        n = 12 if view == "close" else 26
        pts = [tuple(E + d * (1.18 + L * i / (n - 1))) for i in range(n)]
        _dots("path", pts, 0.045, B.emit("path_glow", acc, 7.0))
        tip = B.cone("path_tip", tuple(E + d * (1.18 + L + 0.45)), r1=0.2, r2=0.0, depth=0.55, m=B.emit("path_tip", acc, 4.0))
        tip.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
        _hide_from_rays(tip)
    # ---- wavefronts
    rings = []
    if wave:
        warm = B.emit("light_ring", "#FFD27A", 4.5)
        warm_h = shell_glow_material("#FFC15A", 0.35, 1.0, 0.0, "light_ring_halo")
        if sun == "off":
            radii, front = (0.66, 0.82), 0.5
        elif sun == "fading":
            radii, front = (0.32, 0.52, 0.72), 0.12
        else:
            radii, front = (0.22, 0.42, 0.62, 0.82), None
        for i, rr in enumerate(radii):
            rings += _plane_ring("light%d" % i, S, rr * SUN_D, nrm, 0.022, warm, warm_h)
        if front:
            cool = "#C08CFF"
            rings += _plane_ring("front", S, front * SUN_D, nrm, 0.03, B.emit("front_ring", cool, 6.0),
                                 shell_glow_material(cool, 0.8, 1.0, 0.0, "front_halo"))
    if ctx.native and rings:
        f1 = max(2, ctx.frames)
        for o in rings:
            r0 = o.dimensions.x / 2 if o.dimensions.x > 0 else 1.0
            s1 = 1.0 + 0.06 * SUN_D / max(1.0, r0)
            B.animate(o, "scale", (1, 1, 1), (s1, s1, s1), 1, f1, 'LINEAR')
    if path:
        d = -vel
        side = (u - d * u.dot(d)).normalized()           # in-plane, toward the Sun (the orbit bends this way)
        up = nrm if (w * 6.0).dot(nrm) > 0 else -nrm
        if view == "close":
            C, Tg, lens = E - d * 2.4 + up * 3.6 + side * 0.2, E + d * 1.9 + side * 0.2, 30
        else:
            C, Tg, lens = E - d * 3.4 + up * 6.2 + side * 0.35, E + d * 3.8 + side * 0.35, 28
        subj, ms = E + d * 2.0, 2.0
    cam, tgt = B.camera(tuple(C), tuple(Tg), lens=lens)
    if path:
        # looking down on the orbital plane, screen-up = the straight path; the orbit bends away to one side
        from mathutils import Matrix
        cam.constraints.clear()
        fwd = (Tg - C).normalized()
        upv = (d - fwd * d.dot(fwd)).normalized()
        rgt = fwd.cross(upv).normalized()
        cam.rotation_euler = Matrix((rgt, upv, -fwd)).transposed().to_euler()
    return {"camera": cam, "target": tgt, "subject": tuple(subj), "move_scale": ms,
            "glare": {"kind": "Bloom", "strength": 0.5, "threshold": 1.0, "size": 0.7},
            "jitter_scale": 0.0 if path else 0.3, "light_jitter_scale": 0.0, "exposure": 0.0 if lit else 0.6}
