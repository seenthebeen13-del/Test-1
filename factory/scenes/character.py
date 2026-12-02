"""Max - the recurring series character - plus a look-dev / close-up scene (runs inside bpy, Cycles).

    build_max(ctx, outfit, expr, pose, look, loc, rot_z(deg), scale, stretch, tint, lids, mouth_open, head_tilt, name)
    lookdev(ctx, outfit, expr, pose, shot, bg, look, stretch, tint, rim)      # scene contract function

Everything is built procedurally in joint-local coordinates (empties = joints), so poses are plain empty
rotations. Max faces -Y, Z up, feet at z=0, ~1.5 m tall (hair top). Units metres. No randomness except ctx.rng.
Rotations of the head/limb empties are degrees in the POSE table; `rot_z` and `head_tilt` are degrees too.
"""
import math
import os

import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

from factory.scenes import base as B

R = math.radians
PI = math.pi

# eye / face layout (head-centre local coordinates, face looks to -Y)
EYE_R = 0.052          # eyeball radius
EYE_X = 0.076          # eye centre |x|
EYE_Z = -0.012         # eye centre z
EYE_DEPTH = 0.027     # eye centre depth behind the skin surface
IRIS_DEG = 33.0        # iris half angle on the eyeball
HEAD_ABC = (0.190, 0.176, 0.190)
HC_Z = 1.30            # head centre height (standing)
NECK_Z = 1.07          # head pivot height


def _pal(ctx, key, default):
    return (getattr(ctx, "palette", None) or {}).get(key) or default


# ====================================================================================== expression table
# lid: upper-lid closure per eye (0 wide .. 1 shut); lo: lower lid raise 0..1; brow: (hA, tA, hB, tB) raise in
# metres / tilt in degrees (+ inner end up = worried, - inner end down = angry), A = x<0 side, B = x>0 side
# mouth: w half width, arc corner lift, open height, ot fraction of the opening above the lip line, teeth, tongue
EXPR = {
    "neutral": dict(lid=(.16, .16), lo=.0, brow=(0, 3, 0, 3), pupil=.40, mouth=dict(w=.036, arc=.005, open=0)),
    "smile": dict(lid=(.24, .24), lo=.28, brow=(.006, 4, .006, 4), pupil=.46, blush=.40,
                  mouth=dict(w=.052, arc=.015, open=0)),
    "grin": dict(lid=(.30, .30), lo=.45, brow=(.012, 5, .012, 5), pupil=.46, blush=.50,
                 mouth=dict(w=.064, arc=.017, open=.034, ot=0, teeth=1, tongue=.25)),
    "awe": dict(lid=(-.05, -.05), lo=0, brow=(.032, 8, .032, 8), pupil=.60, blush=.15,
                mouth=dict(w=.028, arc=.003, open=.040, ot=.5, tongue=.2)),
    "shock": dict(lid=(-.12, -.12), lo=0, brow=(.046, 2, .046, 2), pupil=.22,
                  mouth=dict(w=.027, arc=0, open=.078, ot=.5, tongue=.3)),
    "scared": dict(lid=(-.08, -.08), lo=0, brow=(.036, 22, .036, 22), pupil=.25, sweat=1,
                   mouth=dict(w=.048, arc=-.011, open=.054, ot=.5, teeth=.9, tongue=.15)),
    "tired": dict(lid=(.56, .56), lo=.10, brow=(-.004, 8, -.004, 8), pupil=.38, bags=.55,
                  mouth=dict(w=.034, arc=-.004, open=0)),
    "sleepy": dict(lid=(.78, .78), lo=.12, brow=(-.002, 7, -.002, 7), pupil=.36, bags=.35,
                   mouth=dict(w=.030, arc=0, open=.014, ot=.5)),
    "asleep": dict(lid=(1, 1), lo=.15, brow=(.004, 5, .004, 5), pupil=.38, blush=.12,
                   mouth=dict(w=.028, arc=.006, open=.010, ot=.5)),
    "tipsy": dict(lid=(.50, .36), lo=.30, brow=(.018, -4, -.004, 10), pupil=.52, blush=.90,
                  gaze=((.34, -.16), (.04, -.16)),
                  mouth=dict(w=.060, arc=.016, open=.030, ot=0, teeth=.6, tongue=.5, asym=.35)),
    "sad": dict(lid=(.30, .30), lo=.05, brow=(.006, 24, .006, 24), pupil=.56, bags=.15,
                mouth=dict(w=.040, arc=-.015, open=0)),
    "tear": dict(lid=(.34, .34), lo=.15, brow=(.008, 26, .008, 26), pupil=.58, tears=1, blush=.30,
                 mouth=dict(w=.042, arc=-.015, open=.022, ot=.6, tongue=.4)),
    "laugh": dict(lid=(.84, .84), lo=.88, brow=(.020, 6, .020, 6), pupil=.45, blush=.85, joy_tears=1,
                  mouth=dict(w=.068, arc=.016, open=.066, ot=0, teeth=1, tongue=.65)),
    "determined": dict(lid=(.36, .36), lo=.22, brow=(-.009, -22, -.009, -22), pupil=.36,
                       mouth=dict(w=.050, arc=.004, open=0, asym=.5)),
    "worried": dict(lid=(.12, .12), lo=0, brow=(.015, 19, .015, 19), pupil=.48,
                    mouth=dict(w=.036, arc=-.008, open=0, wave=.004)),
    "calm": dict(lid=(.40, .40), lo=.10, brow=(.004, 3, .004, 3), pupil=.42, blush=.12,
                 mouth=dict(w=.046, arc=.010, open=0)),
}

# joint angles in degrees. arm_abd/leg_abd per side (A = -X, B = +X)
POSES = {
    "stand": dict(arm_abd=(7, 7), arm_fwd=(0, 0), elbow=(10, 10), leg_abd=(2, 2), thigh=(0, 0), knee=(0, 0)),
    "float": dict(arm_abd=(40, 28), arm_fwd=(-22, -12), elbow=(28, 38), leg_abd=(13, 8), thigh=(14, 24),
                  knee=(34, 18), body_pitch=9, hip_up=0.0),
    "sit": dict(arm_abd=(8, 8), arm_fwd=(-12, -12), elbow=(40, 40), leg_abd=(3, 3), thigh=(90, 90), knee=(90, 90),
                body_dz=-0.235),
    "look_up": dict(arm_abd=(8, 8), arm_fwd=(0, 0), elbow=(12, 12), leg_abd=(2, 2), thigh=(0, 0), knee=(0, 0),
                    head_pitch=-26, gaze_up=0.55),
    "reach": dict(arm_abd=(7, 4), arm_fwd=(0, 78), elbow=(10, 6), leg_abd=(2, 2), thigh=(0, 0), knee=(0, 0),
                  head_pitch=-4),
    "lie": dict(arm_abd=(9, 9), arm_fwd=(0, 0), elbow=(8, 8), leg_abd=(3, 3), thigh=(0, 0), knee=(0, 0),
                head_pitch=18),
    "bust": dict(arm_abd=(7, 7), arm_fwd=(0, 0), elbow=(10, 10), leg_abd=(2, 2), thigh=(0, 0), knee=(0, 0)),
    # feet shooting out on a slick surface: one leg kicked forward, arms thrown out for balance
    "slip": dict(arm_abd=(96, 72), arm_fwd=(-18, 38), elbow=(38, 62), leg_abd=(14, 9), thigh=(52, -18), knee=(22, 8),
                 body_pitch=-8, head_pitch=8),
}


# ====================================================================================== mesh helpers
def _sm(me):
    for p in me.polygons:
        p.use_smooth = True


def mkobj(name, verts, faces, mat, par, loc=(0, 0, 0), rot=(0, 0, 0), scale=None, recalc=True, smooth=True, uvs=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], [tuple(f) for f in faces])
    me.update()
    if recalc:
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        bm.to_mesh(me)
        bm.free()
    if smooth:
        _sm(me)
    if uvs is not None:
        uv = me.uv_layers.new(name="UVMap")
        for li, lp in enumerate(me.loops):
            uv.data[li].uv = uvs[lp.vertex_index]
    o = bpy.data.objects.new(name, me)
    B.coll().objects.link(o)
    if mat is not None:
        o.data.materials.append(mat)
    place(o, par, loc, rot, scale)
    return o


def place(o, par, loc=(0, 0, 0), rot=(0, 0, 0), scale=None):
    o.parent = par
    o.location = loc
    o.rotation_euler = tuple(R(a) for a in rot)
    if scale is not None:
        o.scale = scale if hasattr(scale, "__len__") else (scale,) * 3
    return o


def joint(name, par, loc=(0, 0, 0), rot=(0, 0, 0)):
    e = B.empty(name, (0, 0, 0))
    e.parent = par
    e.location = loc
    e.rotation_euler = tuple(R(a) for a in rot)
    return e


def lathe(profile, sides=28):
    """Surface of revolution about Z. profile = [(r, z), ...]; r ~ 0 makes a pole."""
    verts, faces, rows = [], [], []
    for r, z in profile:
        if r < 1e-7:
            verts.append((0, 0, z))
            rows.append([len(verts) - 1])
        else:
            idx = []
            for k in range(sides):
                a = 2 * PI * k / sides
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
    return verts, faces


def limb_profile(length, r0, r1, bulge=0.0, top="round", bottom="round", n=7):
    """Profile of a capsule hanging down -Z from the origin (top joint) with end caps."""
    prof = []
    if top == "round":
        for k in range(4, 0, -1):
            a = (PI / 2) * k / 4
            prof.append((r0 * math.cos(a), r0 * math.sin(a)))
        if True:
            pass
    else:
        prof.append((0.0, 0.0))
    for i in range(n + 1):
        t = i / n
        r = r0 + (r1 - r0) * t + bulge * math.sin(PI * t)
        prof.append((r, -length * t))
    if bottom == "round":
        for k in range(1, 5):
            a = (PI / 2) * k / 4
            prof.append((r1 * math.cos(a), -length - r1 * math.sin(a)))
    else:
        prof.append((0.0, -length))
    prof = [(max(r, 0.0) if r > 1e-7 else 0.0, z) for r, z in prof]
    return prof


def limb(name, par, length, r0, r1, mat, loc=(0, 0, 0), rot=(0, 0, 0), bulge=0.0, top="round", bottom="round",
         scale=None, sides=28):
    v, f = lathe(limb_profile(length, r0, r1, bulge, top, bottom), sides)
    return mkobj(name, v, f, mat, par, loc, rot, scale)


def blob(name, par, loc, r, mat, scale=(1, 1, 1), rot=(0, 0, 0), segs=32, rings=16):
    o = B.sphere(name, (0, 0, 0), r, mat, segs=segs, rings=rings)
    return place(o, par, loc, rot, scale)


def tube(name, par, pts, radii, mat, sides=8, up=None, closed=False, smooth=True):
    pts = [Vector(p) for p in pts]
    n = len(pts)
    verts, faces = [], []
    nrm = None
    for i in range(n):
        if closed:
            t = (pts[(i + 1) % n] - pts[i - 1]).normalized()
        elif i == 0:
            t = (pts[1] - pts[0]).normalized()
        elif i == n - 1:
            t = (pts[-1] - pts[-2]).normalized()
        else:
            t = (pts[i + 1] - pts[i - 1]).normalized()
        if up is not None:
            ref = Vector(up)
        elif nrm is None:
            ref = Vector((0, 0, 1)) if abs(t.z) < 0.9 else Vector((1, 0, 0))
        else:
            ref = nrm
        nrm = (ref - t * ref.dot(t))
        if nrm.length < 1e-6:
            nrm = Vector((1, 0, 0))
        nrm.normalize()
        bn = t.cross(nrm)
        for k in range(sides):
            a = 2 * PI * k / sides
            verts.append(pts[i] + (nrm * math.cos(a) + bn * math.sin(a)) * radii[i])
    rng = range(n) if closed else range(n - 1)
    for i in rng:
        j = (i + 1) % n
        for k in range(sides):
            k2 = (k + 1) % sides
            faces.append((i * sides + k, i * sides + k2, j * sides + k2, j * sides + k))
    if not closed:
        for end, idx in ((0, 0), (n - 1, n - 1)):
            verts.append(pts[end])
            c = len(verts) - 1
            for k in range(sides):
                k2 = (k + 1) % sides
                faces.append((c, idx * sides + k, idx * sides + k2))
    return mkobj(name, verts, faces, mat, par, smooth=smooth, recalc=not closed)


def ellipse_pts(rx, ry, z, cy=0.0, n=40, cx=0.0):
    return [(cx + rx * math.cos(2 * PI * k / n), cy + ry * math.sin(2 * PI * k / n), z) for k in range(n)]


def hemisphere(name, par, R_, mat, upper=True, loc=(0, 0, 0), zcut=1e-4, segs=40, rings=20):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=rings, radius=R_)
    kill = [v for v in bm.verts if (v.co.z < -zcut if upper else v.co.z > zcut)]
    bmesh.ops.delete(bm, geom=kill, context='VERTS')
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    _sm(me)
    o = bpy.data.objects.new(name, me)
    B.coll().objects.link(o)
    if mat is not None:
        o.data.materials.append(mat)
    return place(o, par, loc)


def cut_sphere(name, par, R_, mat, zmin, loc=(0, 0, 0), segs=48, rings=24):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=rings, radius=R_)
    kill = [v for v in bm.verts if v.co.z < zmin]
    bmesh.ops.delete(bm, geom=kill, context='VERTS')
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    _sm(me)
    o = bpy.data.objects.new(name, me)
    B.coll().objects.link(o)
    if mat is not None:
        o.data.materials.append(mat)
    return place(o, par, loc)


def iris_cap(name, par, r, deg, mat, nu=48, nv=10):
    """Spherical cap around the -Y axis (the direction the eye looks)."""
    verts, faces = [], []
    for i in range(nv + 1):
        a = R(deg) * i / nv
        for k in range(nu):
            b = 2 * PI * k / nu
            verts.append((r * math.sin(a) * math.cos(b), -r * math.cos(a), r * math.sin(a) * math.sin(b)))
    for i in range(nv):
        for k in range(nu):
            k2 = (k + 1) % nu
            faces.append((i * nu + k, i * nu + k2, (i + 1) * nu + k2, (i + 1) * nu + k))
    return mkobj(name, verts, faces, mat, par, recalc=False)


# ====================================================================================== torso loft
_TORSO = [  # z, rx, ry, cy
    (0.555, .120, .100, 0.000), (0.600, .162, .124, 0.000), (0.700, .170, .128, 0.000), (0.820, .176, .130, 0.000),
    (0.930, .200, .128, 0.000), (1.000, .190, .114, 0.000), (1.045, .130, .088, 0.000), (1.085, .062, .056, 0.000),
]


class _Pchip:
    """Pure-Python PCHIP with SciPy's derivative rules (Fritsch-Carlson interior, shape-preserving ends), used when
    scipy is missing (e.g. Blender's bundled Python for local previews). Same curve as scipy.interpolate."""

    def __init__(self, x, y):
        self.x, self.y = list(map(float, x)), list(map(float, y))
        n = len(x)
        h = [self.x[k + 1] - self.x[k] for k in range(n - 1)]
        m = [(self.y[k + 1] - self.y[k]) / h[k] for k in range(n - 1)]
        sg = lambda v: (v > 0) - (v < 0)
        d = [0.0] * n
        for k in range(1, n - 1):
            if sg(m[k - 1]) != sg(m[k]) or m[k - 1] == 0 or m[k] == 0:
                d[k] = 0.0
            else:
                w1, w2 = 2 * h[k] + h[k - 1], h[k] + 2 * h[k - 1]
                d[k] = (w1 + w2) / (w1 / m[k - 1] + w2 / m[k])

        def edge(h0, h1, m0, m1):
            e = ((2 * h0 + h1) * m0 - h0 * m1) / (h0 + h1)
            if sg(e) != sg(m0):
                return 0.0
            if sg(m0) != sg(m1) and abs(e) > 3 * abs(m0):
                return 3 * m0
            return e
        d[0] = edge(h[0], h[1], m[0], m[1])
        d[-1] = edge(h[-1], h[-2], m[-1], m[-2])
        self.h, self.d = h, d

    def __call__(self, v):
        x, y, h, d = self.x, self.y, self.h, self.d
        k = max(0, min(len(h) - 1, next((i for i in range(len(h)) if v <= x[i + 1]), len(h) - 1)))
        t = (v - x[k]) / h[k]
        return ((2 * t ** 3 - 3 * t ** 2 + 1) * y[k] + (t ** 3 - 2 * t ** 2 + t) * h[k] * d[k]
                + (-2 * t ** 3 + 3 * t ** 2) * y[k + 1] + (t ** 3 - t ** 2) * h[k] * d[k + 1])


class Torso:
    def __init__(self, kx=1.0, ky=1.0):
        try:
            from scipy.interpolate import PchipInterpolator
        except ImportError:
            PchipInterpolator = _Pchip
        z = [t[0] for t in _TORSO]
        self.z0, self.z1 = z[0], z[-1]
        self.fx = PchipInterpolator(z, [t[1] * kx for t in _TORSO])
        self.fy = PchipInterpolator(z, [t[2] * ky for t in _TORSO])

    def rx(self, z):
        return float(self.fx(min(max(z, self.z0), self.z1)))

    def ry(self, z):
        return float(self.fy(min(max(z, self.z0), self.z1)))

    def front(self, x, z):
        """y of the front surface at (x, z) (negative)."""
        rx, ry = self.rx(z), self.ry(z)
        return -ry * math.sqrt(max(0.0, 1 - (x / rx) ** 2))

    def mesh(self, name, par, mat, zmin=None, sides=40, nz=18):
        z0 = zmin if zmin is not None else self.z0
        verts, faces = [], []
        zs = [z0 + (self.z1 - z0) * i / nz for i in range(nz + 1)]
        for z in zs:
            for k in range(sides):
                a = 2 * PI * k / sides
                verts.append((self.rx(z) * math.cos(a), self.ry(z) * math.sin(a), z))
        for i in range(nz):
            for k in range(sides):
                k2 = (k + 1) % sides
                faces.append((i * sides + k, i * sides + k2, (i + 1) * sides + k2, (i + 1) * sides + k))
        for zi, idx in ((zs[0], 0), (zs[-1], nz)):
            verts.append((0, 0, zi))
            c = len(verts) - 1
            for k in range(sides):
                k2 = (k + 1) % sides
                faces.append((c, idx * sides + k, idx * sides + k2))
        return mkobj(name, verts, faces, mat, par)


# ====================================================================================== materials
def _nodes(name):
    return B._new_mat(name)


def patternize(mat, stripe_hex, scale=26.0, width=0.5, axis='X'):
    """Overlay soft stripes (wave texture) on a pbr() material's base colour."""
    nt = mat.node_tree
    bsdf = [n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'][0]
    link = [l for l in nt.links if l.to_socket == bsdf.inputs["Base Color"]][0]
    src = link.from_socket
    tc = B.N(nt, "ShaderNodeTexCoord", (-900, -500))
    w = B.N(nt, "ShaderNodeTexWave", (-700, -500), Scale=scale, Distortion=0.6, Detail=1.0)
    w.wave_type = 'BANDS'
    w.bands_direction = axis
    w.wave_profile = 'SAW'
    B.L(nt, tc.outputs["Object"], w.inputs["Vector"])
    cr = B.N(nt, "ShaderNodeValToRGB", (-450, -500))
    cr.color_ramp.elements[0].position = width
    cr.color_ramp.elements[0].color = (0, 0, 0, 1)
    cr.color_ramp.elements[1].position = min(0.99, width + 0.06)
    cr.color_ramp.elements[1].color = (1, 1, 1, 1)
    B.L(nt, w.outputs["Fac"], cr.inputs["Fac"])
    mx = B.N(nt, "ShaderNodeMixRGB", (-150, -300))
    mx.inputs["Color2"].default_value = B.rgba(stripe_hex)
    B.L(nt, cr.outputs["Color"], mx.inputs["Fac"])
    B.L(nt, src, mx.inputs["Color1"])
    B.L(nt, mx.outputs["Color"], bsdf.inputs["Base Color"])
    return mat


def stretch_mapping(mat, scale):
    for n in mat.node_tree.nodes:
        if n.type == 'MAPPING':
            n.inputs["Scale"].default_value = scale


def sclera_mat(nm):
    m, nt, o = _nodes(nm)
    b = B.N(nt, "ShaderNodeBsdfPrincipled", (300, 0), Roughness=0.22)
    b.inputs["Coat Weight"].default_value = 1.0
    b.inputs["Coat Roughness"].default_value = 0.0
    b.inputs["Specular IOR Level"].default_value = 0.6
    b.inputs["Subsurface Weight"].default_value = 0.15
    b.inputs["Subsurface Scale"].default_value = 0.01
    lw = B.N(nt, "ShaderNodeLayerWeight", (-500, 0), Blend=0.55)
    cr = B.N(nt, "ShaderNodeValToRGB", (-250, 0))
    cr.color_ramp.elements[0].position = 0.04
    cr.color_ramp.elements[0].color = (*B.hexc("#E2BEB3"), 1)
    cr.color_ramp.elements[1].position = 0.45
    cr.color_ramp.elements[1].color = (*B.hexc("#F6F1EA"), 1)
    B.L(nt, lw.outputs["Facing"], cr.inputs["Fac"])
    B.L(nt, cr.outputs["Color"], b.inputs["Base Color"])
    B.L(nt, b.outputs[0], o.inputs["Surface"])
    return m


def iris_mat(nm, pupil=0.4, c_mid="#7A431F", c_ring="#D79A45", c_dark="#2A140A"):
    m, nt, o = _nodes(nm)
    b = B.N(nt, "ShaderNodeBsdfPrincipled", (500, 0), Roughness=0.12)
    b.inputs["Coat Weight"].default_value = 1.0
    b.inputs["Coat Roughness"].default_value = 0.0
    b.inputs["Specular IOR Level"].default_value = 0.8
    tc = B.N(nt, "ShaderNodeTexCoord", (-1200, 0))
    sep = B.N(nt, "ShaderNodeSeparateXYZ", (-1000, 0))
    B.L(nt, tc.outputs["Object"], sep.inputs[0])
    com = B.N(nt, "ShaderNodeCombineXYZ", (-800, 100))
    B.L(nt, sep.outputs["X"], com.inputs["X"])
    B.L(nt, sep.outputs["Z"], com.inputs["Z"])
    ln = B.N(nt, "ShaderNodeVectorMath", (-600, 100), a_operation='LENGTH')
    B.L(nt, com.outputs[0], ln.inputs[0])
    rho = B.N(nt, "ShaderNodeMath", (-400, 100), a_operation='DIVIDE')
    rho.inputs[1].default_value = EYE_R * math.sin(R(IRIS_DEG))
    B.L(nt, ln.outputs["Value"], rho.inputs[0])
    ang = B.N(nt, "ShaderNodeMath", (-600, -150), a_operation='ARCTAN2')
    B.L(nt, sep.outputs["Z"], ang.inputs[0])
    B.L(nt, sep.outputs["X"], ang.inputs[1])
    # radial fibres: noise varying fast with angle, slowly with radius
    fv = B.N(nt, "ShaderNodeCombineXYZ", (-400, -150))
    am = B.N(nt, "ShaderNodeMath", (-500, -250), a_operation='MULTIPLY')
    am.inputs[1].default_value = 5.0
    B.L(nt, ang.outputs[0], am.inputs[0])
    B.L(nt, am.outputs[0], fv.inputs["X"])
    rm = B.N(nt, "ShaderNodeMath", (-500, -350), a_operation='MULTIPLY')
    rm.inputs[1].default_value = 0.9
    B.L(nt, rho.outputs[0], rm.inputs[0])
    B.L(nt, rm.outputs[0], fv.inputs["Y"])
    nz = B.N(nt, "ShaderNodeTexNoise", (-200, -150), Scale=1.6, Detail=6.0, Roughness=0.65)
    B.L(nt, fv.outputs[0], nz.inputs["Vector"])
    cr = B.N(nt, "ShaderNodeValToRGB", (-200, 100))
    e = cr.color_ramp.elements
    e[0].position = 0.0
    e[0].color = (0.0, 0.0, 0.0, 1)
    e[1].position = 1.0
    e[1].color = (*B.hexc(c_dark), 1)
    p = max(0.05, min(0.8, pupil))
    a = e.new(p)
    a.color = (0.0, 0.0, 0.0, 1)
    a2 = e.new(p + 0.035)
    a2.color = (*B.hexc(c_ring), 1)
    a3 = e.new(0.52)
    a3.color = (*B.hexc(c_mid), 1)
    a4 = e.new(0.90)
    a4.color = (*B.hexc(c_mid), 1)
    B.L(nt, rho.outputs[0], cr.inputs["Fac"])
    mx = B.N(nt, "ShaderNodeMixRGB", (50, 50), Fac=0.55)
    mx.blend_type = 'MULTIPLY'
    B.L(nt, cr.outputs["Color"], mx.inputs["Color1"])
    fm = B.N(nt, "ShaderNodeMapRange", (-50, -200), To_Min=0.6, To_Max=1.5)
    B.L(nt, nz.outputs["Fac"], fm.inputs["Value"])
    fcol = B.N(nt, "ShaderNodeCombineColor", (100, -200))
    for ch in ("Red", "Green", "Blue"):
        B.L(nt, fm.outputs[0], fcol.inputs[ch])
    B.L(nt, fcol.outputs[0], mx.inputs["Color2"])
    B.L(nt, mx.outputs["Color"], b.inputs["Base Color"])
    B.L(nt, mx.outputs["Color"], b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value = 0.18
    B.L(nt, b.outputs[0], o.inputs["Surface"])
    return m


def soft_decal_mat(nm, color, alpha=0.5, power=1.6, rough=0.55):
    m, nt, o = _nodes(nm)
    tc = B.N(nt, "ShaderNodeTexCoord", (-900, 0))
    sub = B.N(nt, "ShaderNodeVectorMath", (-700, 0), a_operation='DISTANCE')
    sub.inputs[1].default_value = (0.5, 0.5, 0.0)
    B.L(nt, tc.outputs["UV"], sub.inputs[0])
    mr = B.N(nt, "ShaderNodeMapRange", (-500, 0), From_Min=0.0, From_Max=0.5, To_Min=1.0, To_Max=0.0, a_clamp=True)
    B.L(nt, sub.outputs["Value"], mr.inputs["Value"])
    pw = B.N(nt, "ShaderNodeMath", (-300, 0), a_operation='POWER')
    pw.inputs[1].default_value = power
    B.L(nt, mr.outputs[0], pw.inputs[0])
    mu = B.N(nt, "ShaderNodeMath", (-150, 0), a_operation='MULTIPLY')
    mu.inputs[1].default_value = alpha
    B.L(nt, pw.outputs[0], mu.inputs[0])
    b = B.N(nt, "ShaderNodeBsdfPrincipled", (100, 100), Roughness=rough)
    b.inputs["Base Color"].default_value = B.rgba(color)
    b.inputs["Specular IOR Level"].default_value = 0.3
    tr = B.N(nt, "ShaderNodeBsdfTransparent", (100, -100))
    mx = B.N(nt, "ShaderNodeMixShader", (350, 0))
    B.L(nt, mu.outputs[0], mx.inputs["Fac"])
    B.L(nt, tr.outputs[0], mx.inputs[1])
    B.L(nt, b.outputs[0], mx.inputs[2])
    B.L(nt, mx.outputs[0], o.inputs["Surface"])
    return m


def clear_glass(nm, ior=1.33, tint="#FFFFFF"):
    """Refractive glass that does not black out shadows (shadow rays pass through)."""
    m, nt, o = _nodes(nm)
    g = B.N(nt, "ShaderNodeBsdfPrincipled", (100, 100), Roughness=0.0)
    g.inputs["Base Color"].default_value = B.rgba(tint)
    g.inputs["Transmission Weight"].default_value = 1.0
    g.inputs["IOR"].default_value = ior
    tr = B.N(nt, "ShaderNodeBsdfTransparent", (100, -100))
    lp = B.N(nt, "ShaderNodeLightPath", (-100, 0))
    mx = B.N(nt, "ShaderNodeMixShader", (350, 0))
    B.L(nt, lp.outputs["Is Shadow Ray"], mx.inputs["Fac"])
    B.L(nt, g.outputs[0], mx.inputs[1])
    B.L(nt, tr.outputs[0], mx.inputs[2])
    B.L(nt, mx.outputs[0], o.inputs["Surface"])
    return m


def wet_mat(nm, tint="#EAF6FF"):
    """Readable water droplet: fresnel glossy over a faint translucent film (no refraction noise)."""
    m, nt, o = _nodes(nm)
    gl = B.N(nt, "ShaderNodeBsdfGlossy", (100, 100), Roughness=0.03)
    tr = B.N(nt, "ShaderNodeBsdfTransparent", (100, -100))
    tr.inputs["Color"].default_value = B.rgba(tint)
    gl2 = B.N(nt, "ShaderNodeBsdfGlossy", (100, -300), Roughness=0.25)
    gl2.inputs["Color"].default_value = B.rgba(tint)
    lw = B.N(nt, "ShaderNodeLayerWeight", (-200, 200), Blend=0.3)
    mu = B.N(nt, "ShaderNodeMath", (0, 200), a_operation='MULTIPLY_ADD')
    mu.inputs[1].default_value = 0.7
    mu.inputs[2].default_value = 0.3
    B.L(nt, lw.outputs["Fresnel"], mu.inputs[0])
    mx = B.N(nt, "ShaderNodeMixShader", (350, 0))
    B.L(nt, mu.outputs[0], mx.inputs["Fac"])
    B.L(nt, tr.outputs[0], mx.inputs[1])
    B.L(nt, gl.outputs[0], mx.inputs[2])
    B.L(nt, mx.outputs[0], o.inputs["Surface"])
    return m


def bubble_mat(nm, tint="#F2F8FF"):
    """Thin helmet glass: physical Fresnel glossy over a (barely tinted) transparent shader -> only faint
    reflections face-on, brighter rim reflections at grazing angles."""
    m, nt, o = _nodes(nm)
    gl = B.N(nt, "ShaderNodeBsdfGlossy", (100, 100), Roughness=0.04)
    gl.inputs["Color"].default_value = (1, 1, 1, 1)
    tr = B.N(nt, "ShaderNodeBsdfTransparent", (100, -100))
    tr.inputs["Color"].default_value = B.rgba(tint)
    fr = B.N(nt, "ShaderNodeFresnel", (-200, 200), IOR=1.45)
    mu = B.N(nt, "ShaderNodeMath", (0, 200), a_operation='MULTIPLY')
    mu.inputs[1].default_value = 0.9
    B.L(nt, fr.outputs[0], mu.inputs[0])
    mx = B.N(nt, "ShaderNodeMixShader", (350, 0))
    B.L(nt, mu.outputs[0], mx.inputs["Fac"])
    B.L(nt, tr.outputs[0], mx.inputs[1])
    B.L(nt, gl.outputs[0], mx.inputs[2])
    B.L(nt, mx.outputs[0], o.inputs["Surface"])
    return m


def tint_materials(mats, tint):
    """Multiply every material's colours toward `tint` and darken a little (gravitational redshift)."""
    tc = B.hexc(tint)
    k = 0.82
    mulc = tuple(min(1.0, (0.28 + 0.72 * c) * k + 0.02) for c in tc) + (1,)
    mulc = tuple(mulc[i] if i == 3 else (0.12 + 0.88 * tc[i]) * k for i in range(4))
    for m in mats:
        if not m.use_nodes:
            continue
        nt = m.node_tree
        targets = []
        for n in list(nt.nodes):
            if n.type == 'BSDF_PRINCIPLED':
                targets.append((n, "Base Color"))
                if n.inputs["Emission Strength"].default_value > 0 or n.inputs["Emission Color"].is_linked:
                    targets.append((n, "Emission Color"))
            elif n.type in ('EMISSION', 'BSDF_GLOSSY', 'BSDF_DIFFUSE'):
                targets.append((n, "Color"))
        for n, sock in targets:
            s = n.inputs[sock]
            mx = nt.nodes.new("ShaderNodeMixRGB")
            mx.blend_type = 'MULTIPLY'
            mx.inputs["Fac"].default_value = 1.0
            mx.inputs["Color2"].default_value = mulc
            mx.location = (n.location.x - 200, n.location.y - 400)
            if s.is_linked:
                src = s.links[0].from_socket
                nt.links.new(src, mx.inputs["Color1"])
            else:
                mx.inputs["Color1"].default_value = s.default_value
            nt.links.new(mx.outputs["Color"], s)


# ====================================================================================== build_max
def build_max(ctx, outfit="hoodie", expr="neutral", pose="stand", look=(0.0, 0.0), loc=(0, 0, 0), rot_z=0.0,
              scale=1.0, stretch=1.0, tint=None, lids=None, mouth_open=None, head_tilt=0.0, name="Max"):
    mats_before = set(m.name for m in bpy.data.materials)
    outfit = outfit if outfit in ("hoodie", "pajamas", "astronaut") else "hoodie"
    ex = dict(EXPR.get(expr, EXPR["neutral"]))
    bust = pose in ("bust", "bust_up")
    pose_key = "look_up" if pose == "bust_up" else pose
    P = dict(POSES.get(pose_key, POSES["stand"]))
    look = tuple(look) if look is not None else (0.0, 0.0)
    nm = name

    # ---------------------------------------------------------------- palette / materials
    skin_hex = _pal(ctx, "skin", "#E8B08C")
    prim = _pal(ctx, "primary", "#2EC5FF")
    accent = _pal(ctx, "accent", "#FFC23D")
    danger = _pal(ctx, "danger", "#FF4D4D")
    M = {}
    M["skin"] = B.pbr(nm + "_skin", skin_hex, rough=0.42, bump=0.035, bump_scale=320, rough_var=0.06, color_var=0.035,
                      sss=0.28, sss_radius=(1.0, 0.35, 0.2), sss_scale=0.04, spec=0.45, coat=0.05, coat_rough=0.35)
    M["lip"] = B.pbr(nm + "_lip", B.mix_hex(skin_hex, "#9E3F45", 0.62), rough=0.35, bump=0.02, sss=0.2,
                     sss_scale=0.02, spec=0.5, coat=0.15, coat_rough=0.2)
    M["hair"] = B.pbr(nm + "_hair", "#3A2314", rough=0.34, bump=0.6, bump_scale=420, rough_var=0.14, color_var=0.25,
                      sheen=0.12, coat=0.22, coat_rough=0.2, aniso=0.55, spec=0.5)
    stretch_mapping(M["hair"], (1.0, 0.07, 1.0))
    M["brow"] = B.pbr(nm + "_brow", "#2B1A10", rough=0.45, bump=0.3, bump_scale=500, sheen=0.3)
    M["teeth"] = B.pbr(nm + "_teeth", "#F3EEE4", rough=0.28, bump=0.02, coat=0.3, coat_rough=0.1, sss=0.1,
                       sss_scale=0.01)
    M["mouth"] = B.pbr(nm + "_mouth", "#3A0D14", rough=0.5, bump=0.0)
    M["tongue"] = B.pbr(nm + "_tongue", "#D8666F", rough=0.38, bump=0.08, bump_scale=700, sss=0.3, sss_scale=0.01)
    M["lash"] = B.pbr(nm + "_lash", "#22130C", rough=0.5, bump=0.0)
    M["sclera"] = sclera_mat(nm + "_sclera")
    pupil = ex.get("pupil", 0.4)
    M["iris"] = iris_mat(nm + "_iris", pupil)
    M["blush"] = soft_decal_mat(nm + "_blush", B.mix_hex(skin_hex, "#E8456A", 0.7) if False else "#E9707A", 0.55)
    M["bags"] = soft_decal_mat(nm + "_bags", "#8C5F7E", 0.45, 1.3)
    M["tear"] = wet_mat(nm + "_tear")
    M["white"] = B.pbr(nm + "_white", "#F2F2F0", rough=0.42, bump=0.05, coat=0.3, coat_rough=0.2)
    dark = "#262B35"
    if outfit == "hoodie":
        M["top"] = B.fabric(nm + "_hoodie", B.scale_col(prim, 0.78), sheen=0.35, weave=170)
        M["rib"] = B.fabric(nm + "_rib", B.mix_hex(prim, "#102030", 0.30), sheen=0.7, weave=420)
        M["string"] = B.fabric(nm + "_string", "#ECE8DF", sheen=0.5, weave=300)
        M["pants"] = B.fabric(nm + "_jeans", "#2A3552", sheen=0.3, weave=150, rough=0.75)
        M["shoe"] = B.pbr(nm + "_shoe", "#F4F2EC", rough=0.42, bump=0.06, bump_scale=120, coat=0.2)
        M["sole"] = B.pbr(nm + "_sole", B.mix_hex("#EFE3C7", accent, 0.25), rough=0.55, bump=0.04)
    elif outfit == "pajamas":
        base = B.mix_hex(prim, "#FFFFFF", 0.80)
        stripe = B.scale_col(prim, 0.62)
        M["top"] = patternize(B.fabric(nm + "_pj", base, sheen=0.4, weave=190), stripe, scale=42, width=0.60)
        M["rib"] = B.fabric(nm + "_pjrib", B.scale_col(prim, 0.7), sheen=0.4, weave=380)
        M["pants"] = patternize(B.fabric(nm + "_pjp", base, sheen=0.4, weave=190), stripe, scale=42, width=0.60)
        M["shoe"] = B.fabric(nm + "_slipper", B.mix_hex(accent, "#FFFFFF", 0.25), sheen=1.0, weave=200)
        M["sole"] = M["shoe"]
        M["string"] = M["white"]
    else:  # astronaut
        M["top"] = B.pbr(nm + "_suit", "#F1F3F5", rough=0.52, bump=0.30, bump_scale=240, rough_var=0.1,
                         color_var=0.04, sheen=0.35, coat=0.12, coat_rough=0.3, spec=0.4)
        M["rib"] = B.pbr(nm + "_suitrib", "#C4CBD3", rough=0.5, bump=0.4, bump_scale=300)
        M["pants"] = M["top"]
        M["accent"] = B.pbr(nm + "_stripe", accent, rough=0.45, bump=0.1, bump_scale=200, coat=0.15)
        M["seam"] = B.pbr(nm + "_seam", "#9EA7B2", rough=0.55, bump=0.05)
        M["metal"] = B.metal(nm + "_metal", "#C9CED6", 0.22)
        M["panel"] = B.pbr(nm + "_panel", "#2B313B", rough=0.4, bump=0.03, coat=0.3)
        M["shoe"] = M["top"]
        M["sole"] = B.pbr(nm + "_boot", "#2A2F38", rough=0.6, bump=0.15, bump_scale=90)
        M["bubble"] = bubble_mat(nm + "_bubble")
        M["btn"] = [B.emit(nm + "_btn%d" % i, c, 5.0) for i, c in enumerate((danger, accent, "#59F2A0", "#6ED2FF"))]
        M["screen"] = B.emit(nm + "_screen", "#4FE3D0", 1.6)

    # ---------------------------------------------------------------- hierarchy
    root = B.empty(nm, (0, 0, 0))
    root["max"] = True
    posee = joint(nm + "_pose", root)
    stre = joint(nm + "_stretch", posee, (0, 0, NECK_Z))      # pivot: neck base, so the head stays put
    body = joint(nm + "_body", stre, (0, 0, -NECK_Z))
    # joints are built with identity parents, so keep local offsets (body sits at world origin of stretch pivot)
    body_dz = P.get("body_dz", 0.0)
    body.location = (0, 0, -NECK_Z + body_dz)
    stre.location = (0, 0, NECK_Z)
    if body_dz:
        stre.location = (0, 0, NECK_Z + body_dz)
        body.location = (0, 0, -NECK_Z)
    body.rotation_euler = (R(P.get("body_pitch", 0)), 0, 0)

    kx = {"hoodie": 1.0, "pajamas": 0.95, "astronaut": 1.10}[outfit]
    ky = {"hoodie": 1.0, "pajamas": 0.95, "astronaut": 1.14}[outfit]
    T = Torso(kx, ky)

    # ---------------------------------------------------------------- torso
    torso_mat = M["top"]
    zmin = 0.60 if bust else None
    T.mesh(nm + "_torso", body, torso_mat, zmin=zmin)
    if bust:
        # closed shoulder line is enough; chest bottom hidden by framing
        pass

    # neck + head joint
    headE = joint(nm + "_head", body, (0, 0, NECK_Z))
    headE.rotation_euler = (R(P.get("head_pitch", 0)), R(head_tilt), 0)
    v, f = lathe([(0, -0.07), (0.052, -0.06), (0.053, 0.0), (0.050, 0.07), (0, 0.08)], 24)
    mkobj(nm + "_neck", v, f, M["skin"], headE)
    hc = joint(nm + "_hc", headE, (0, 0, HC_Z - NECK_Z))
    # stretch: the head is only partly stretched (keeps the face appealing)
    sx, sz = stretch ** -0.5, stretch
    stre.scale = (sx, sx, sz)
    cx, cz = stretch ** -0.18, stretch ** 0.35
    headE.scale = (cx / sx, cx / sx, cz / sz)

    # ---------------------------------------------------------------- head (deformed sphere + BVH for decals)
    a, b, c = HEAD_ABC
    nu, nv = 72, 44
    hv, hf = [], []

    def head_pt(d):
        x, y, z = d
        px, py, pz = a * x, b * y, c * z
        if z < 0:
            t = -z
            px *= 1 - 0.20 * t ** 1.5
            py *= 1 - 0.07 * t ** 1.2
        px *= 1 + 0.035 * math.exp(-((z + 0.25) / 0.35) ** 2)
        if y > 0:
            py *= 1 + 0.07 * y
        else:
            py *= 1 - 0.05 * (-y)
        return (px, py, pz)

    hv.append(head_pt((0, 0, 1)))
    for i in range(1, nv):
        ph = PI * i / nv
        for k in range(nu):
            th = 2 * PI * k / nu
            hv.append(head_pt((math.sin(ph) * math.cos(th), math.sin(ph) * math.sin(th), math.cos(ph))))
    hv.append(head_pt((0, 0, -1)))
    for k in range(nu):
        hf.append((0, 1 + (k + 1) % nu, 1 + k))
    for i in range(nv - 2):
        for k in range(nu):
            k2 = (k + 1) % nu
            hf.append((1 + i * nu + k, 1 + i * nu + k2, 1 + (i + 1) * nu + k2, 1 + (i + 1) * nu + k))
    last = len(hv) - 1
    for k in range(nu):
        hf.append((last, 1 + (nv - 2) * nu + k, 1 + (nv - 2) * nu + (k + 1) % nu))
    ho_ = mkobj(nm + "_head_mesh", hv, hf, M["skin"], hc)
    bvh = BVHTree.FromPolygons([v.co.copy() for v in ho_.data.vertices], [tuple(p.vertices) for p in ho_.data.polygons])

    def surf(x, z, off=0.0):
        hit = bvh.ray_cast(Vector((x, -1.0, z)), Vector((0, 1, 0)))
        if hit[0] is None:
            return Vector((x, -0.15, z)), Vector((0, -1, 0))
        return hit[0] + hit[1] * off, hit[1]

    def patch(name, rows, mat, off, uvs=None, wrap=False):
        """Conforming decal: rows of (x,z) points, each cast onto the face; returns the object."""
        verts, faces = [], []
        nr, nc = len(rows), len(rows[0])
        for r_ in rows:
            for (x_, z_) in r_:
                verts.append(surf(x_, z_, off)[0])
        for i in range(nr - 1):
            for j in range(nc - 1):
                faces.append((i * nc + j, i * nc + j + 1, (i + 1) * nc + j + 1, (i + 1) * nc + j))
        return mkobj(name, verts, faces, mat, hc, recalc=False, uvs=uvs)

    def radial_decal(name, cx_, cz_, rx_, rz_, mat, off=0.0008, rot_deg=0.0, nrings=5, nseg=24):
        rows, uvs = [], []
        cr_, sr_ = math.cos(R(rot_deg)), math.sin(R(rot_deg))
        for i in range(nrings + 1):
            r_ = (i + 0.0) / nrings
            row = []
            for k in range(nseg + 1):
                th = 2 * PI * k / nseg
                u, w = r_ * math.cos(th), r_ * math.sin(th)
                x_, z_ = u * rx_, w * rz_
                row.append((cx_ + x_ * cr_ - z_ * sr_, cz_ + x_ * sr_ + z_ * cr_))
                uvs.append((0.5 + 0.5 * u, 0.5 + 0.5 * w))
            rows.append(row)
        return patch(name, rows, mat, off, uvs=uvs)

    # ---------------------------------------------------------------- ears, nose
    for s in (-1, 1):
        ear = blob(nm + "_ear", hc, (s * 0.181, 0.012, -0.022), 0.042, M["skin"], (0.42, 0.55, 1.05), (0, 0, s * -12))
        blob(nm + "_ear_in", hc, (s * 0.1895, 0.006, -0.022), 0.026, B.pbr(nm + "_earin", B.mix_hex(skin_hex, "#D4766E", 0.4),
             rough=0.5, sss=0.3, sss_scale=0.03) if False else M["lip"], (0.25, 0.5, 1.0), (0, 0, s * -12))
    nose_p, nose_n = surf(0, -0.052)
    blob(nm + "_nose", hc, nose_p + nose_n * 0.001, 0.021, M["skin"], (0.95, 1.0, 0.82), (-10, 0, 0))

    # ---------------------------------------------------------------- eyes
    lid_in = lids if lids is not None else ex["lid"]
    if not isinstance(lid_in, (tuple, list)):
        lid_in = (lid_in, lid_in)
    gaze = ex.get("gaze", ((0, 0), (0, 0)))
    gaze_up = P.get("gaze_up", 0.0)
    eyes_info = {}
    for si, s in enumerate((-1, 1)):
        ez = EYE_Z
        sp, _ = surf(s * EYE_X, ez)
        cen = (s * EYE_X, sp.y + EYE_DEPTH, ez)
        eg = joint(nm + "_eye", hc, cen, (0, 0, s * -6))
        ball = blob(nm + "_ball", eg, (0, 0, 0), EYE_R, M["sclera"], segs=48, rings=24)
        gx = look[0] + gaze[si][0]
        gz = look[1] + gaze[si][1] + gaze_up
        ball.rotation_euler = (R(-gz * 20), 0, R(gx * 24 - s * 0.0))
        iris_cap(nm + "_iris", ball, EYE_R * 1.004, IRIS_DEG, M["iris"])
        lid_v = max(-0.3, min(1.0, lid_in[si]))
        Eup = 60.0 - 98.0 * lid_v - gz * 9.0
        Eup = min(Eup, 74.0)
        Elo = -36.0 + 24.0 * ex.get("lo", 0.0) + (3.0 if lid_v > 0.5 else 0.0)
        Rl = EYE_R * 1.016
        up = hemisphere(nm + "_lid", eg, Rl, M["skin"], upper=True)
        sol = up.modifiers.new("solid", 'SOLIDIFY')
        sol.thickness = 0.0018
        sol.offset = 1.0
        up.rotation_euler = (R(-Eup), 0, 0)
        ring = B.torus(nm + "_lash", (0, 0, 0), major=Rl + 0.0012, minor=0.0036, m=M["lash"], maj_seg=64, min_seg=10)
        place(ring, up, (0, 0, 0), (0, 0, 0))
        lo_ = hemisphere(nm + "_lolid", eg, Rl, M["skin"], upper=False)
        sol = lo_.modifiers.new("solid", 'SOLIDIFY')
        sol.thickness = 0.0018
        sol.offset = 1.0
        lo_.rotation_euler = (R(-Elo), 0, 0)
        eyes_info[si] = (cen, Eup, Elo)

    # ---------------------------------------------------------------- brows
    bw = ex["brow"]
    arch = ex.get("arch", 0.004)
    for si, s in enumerate((-1, 1)):
        h, tl = bw[si * 2], bw[si * 2 + 1]
        zb = EYE_Z + 0.072 + h
        xin, xout = 0.028, 0.120
        n = 10
        pts, rad = [], []
        for i in range(n):
            t = i / (n - 1)
            xx = xin + (xout - xin) * t
            zz = zb + arch * math.sin(PI * t) + math.tan(R(tl)) * (0.5 - t) * (xout - xin) - 0.014 * t * t
            p, nrm = surf(s * xx, zz, 0.0034)
            pts.append(p)
            rad.append(0.0036 + 0.0040 * math.sin(PI * (0.1 + 0.8 * t)) ** 0.7)
        tube(nm + "_brow", hc, pts, rad, M["brow"], sides=8)

    # ---------------------------------------------------------------- mouth
    mo = dict(ex["mouth"])
    if mouth_open is not None:
        mo["open"] = float(mouth_open) * 0.075
        if mo.get("ot") is None:
            mo["ot"] = 0.3
        mo.setdefault("tongue", 0.3)
    w = mo["w"]
    z0 = -0.100
    asym, wave = mo.get("asym", 0.0), mo.get("wave", 0.0)
    openh = mo.get("open", 0.0)
    ot = mo.get("ot", 0.0)
    ncol = 26

    def zc(u):
        return z0 + mo["arc"] * u * u + asym * 0.008 * u + wave * math.sin(PI * 1.5 * u)

    xs = [-math.cos(PI * i / (ncol - 1)) for i in range(ncol)]       # u in [-1,1], dense at the corners
    prof = lambda u: max(0.0, 1 - u * u) ** 0.65
    top = [(w * u, zc(u) + openh * ot * prof(u)) for u in xs]
    bot = [(w * u, zc(u) - openh * (1 - ot) * prof(u)) for u in xs]
    if openh > 0.004:
        def lerp_rows(c1, c2, k):
            return [[(c1[j][0] + (c2[j][0] - c1[j][0]) * i / k, c1[j][1] + (c2[j][1] - c1[j][1]) * i / k)
                     for j in range(len(c1))] for i in range(k + 1)]
        patch(nm + "_mouth", lerp_rows(top, bot, 5), M["mouth"], 0.0009)
        tongue = mo.get("tongue", 0)
        if tongue > 0:
            tt = [(bx, bz + (tz - bz) * min(0.6, 0.22 + 0.45 * tongue)) for (tx, tz), (bx, bz) in zip(top, bot)]
            tt = [(x_, z_) if i not in (0, len(tt) - 1) else (x_, z_) for i, (x_, z_) in enumerate(tt)]
            patch(nm + "_tongue", lerp_rows(tt, bot, 3), M["tongue"], 0.0013)
        teeth = mo.get("teeth", 0)
        if teeth > 0:
            th_ = 0.016 * teeth
            tb = [(tx, max(tz - th_ * prof(tx / w) ** 0.5, bz + 0.003)) for (tx, tz), (bx, bz) in zip(top, bot)]
            patch(nm + "_teeth", lerp_rows(top, tb, 3), M["teeth"], 0.0015)
        pts_t = [surf(x_, z_, 0.0022)[0] for x_, z_ in top]
        pts_b = [surf(x_, z_, 0.0022)[0] for x_, z_ in bot]
        tube(nm + "_lip_up", hc, pts_t, [0.0022 + 0.0030 * math.sin(PI * i / (ncol - 1)) ** 0.5 for i in range(ncol)],
             M["lip"], sides=8)
        tube(nm + "_lip_lo", hc, pts_b, [0.0022 + 0.0042 * math.sin(PI * i / (ncol - 1)) ** 0.5 for i in range(ncol)],
             M["lip"], sides=8)
    else:
        pts = [surf(x_, z_, 0.0018)[0] for x_, z_ in top]
        tube(nm + "_lip", hc, pts, [0.0022 + 0.0022 * math.sin(PI * i / (ncol - 1)) ** 0.6 for i in range(ncol)],
             M["lip"], sides=8)

    # ---------------------------------------------------------------- blush, eye bags, tears
    bl = ex.get("blush", 0.0)
    if bl > 0.01:
        m_ = soft_decal_mat(nm + "_blushx", "#E8707A", 0.30 + 0.55 * bl)
        for s in (-1, 1):
            radial_decal(nm + "_blush", s * 0.108, -0.052, 0.046, 0.030, m_, rot_deg=s * 12)
    bg_ = ex.get("bags", 0.0)
    if bg_ > 0.01:
        m_ = soft_decal_mat(nm + "_bagsx", "#7C5278", 0.30 + 0.5 * bg_, 1.2)
        for s in (-1, 1):
            radial_decal(nm + "_bags", s * 0.080, -0.055, 0.040, 0.012, m_, off=0.0006)
    if ex.get("tears") or ex.get("joy_tears") or ex.get("sweat"):
        drop_prof = [(0, 0), (0.55, 0.06), (0.95, 0.3), (1.0, 0.62), (0.80, 0.98), (0.40, 1.3), (0.12, 1.55), (0, 1.66)]
        dv, df = lathe([(r_, z_) for r_, z_ in drop_prof], 16)

        def drop(nm_, x_, z_, size, flip=1):
            p, nrm = surf(x_, z_, 0.0)
            o = mkobj(nm + nm_, [(vx * size, vy * size, vz * size) for vx, vy, vz in dv], df, M["tear"], hc,
                      loc=p + nrm * 0.0025, scale=(1, 0.8, 1))
            return o

        def stream(pts2, r0):
            ps = [surf(x_, z_, 0.0012)[0] for x_, z_ in pts2]
            tube(nm + "_stream", hc, ps, [r0 * (0.55 + 0.45 * math.sin(PI * (i + 0.5) / len(ps))) for i in range(len(ps))],
                 M["tear"], sides=8)
        if ex.get("tears"):
            for s, sz in ((-1, 1.0), (1, 0.8)):
                stream([(s * 0.092, -0.050), (s * 0.095, -0.064), (s * 0.098, -0.080), (s * 0.100, -0.096)], 0.0035)
                drop("_tear", s * 0.100, -0.108, 0.0075 * sz)
                # welling at the lower lid
                pl, nl = surf(s * 0.078, -0.048)
                blob(nm + "_well", hc, pl + nl * 0.0006, 0.026, M["tear"], (1.3, 0.35, 0.22), (0, 0, 0), segs=24, rings=12)
        if ex.get("joy_tears"):
            for s in (-1, 1):
                drop("_jtear", s * 0.126, -0.036, 0.0055)
                pl, nl = surf(s * 0.078, -0.050)
                blob(nm + "_well", hc, pl + nl * 0.0004, 0.022, M["tear"], (1.2, 0.32, 0.2), segs=24, rings=12)
        if ex.get("sweat"):
            drop("_sweat", 0.118, 0.138, 0.0085)

    # ---------------------------------------------------------------- hair (metaball cap + clumps)
    mb = bpy.data.metaballs.new(nm + "_hairmb")
    mb.resolution = 0.011
    mb.render_resolution = 0.011
    mb.threshold = 0.6
    ho = bpy.data.objects.new(nm + "_hair", mb)
    B.coll().objects.link(ho)

    def hb(co, half, rot=(0, 0, 0), stiff=2.0):
        e = mb.elements.new(type='ELLIPSOID')
        e.co = co
        e.radius = 0.1
        e.size_x, e.size_y, e.size_z = (half[0] / 0.057, half[1] / 0.057, half[2] / 0.057)
        e.stiffness = stiff
        from mathutils import Euler
        e.rotation = Euler(tuple(R(q) for q in rot)).to_quaternion()

    hb((0, 0.045, 0.150), (0.200, 0.172, 0.105))                     # top cap
    hb((0, 0.095, 0.030), (0.176, 0.125, 0.130))                     # back / nape
    hb((-0.172, 0.005, 0.085), (0.030, 0.075, 0.062))                # temples
    hb((0.172, 0.005, 0.085), (0.030, 0.075, 0.062))
    # swooping quiff over the forehead (viewer's right to left) + front tuft
    hb((-0.045, -0.118, 0.182), (0.070, 0.040, 0.040), (0, 8, 20))
    hb((0.030, -0.124, 0.184), (0.060, 0.038, 0.038), (0, -6, -14))
    hb((0.092, -0.104, 0.170), (0.045, 0.042, 0.042), (0, -10, -30))
    hb((0.000, -0.050, 0.236), (0.080, 0.080, 0.042))
    hb((-0.030, -0.030, 0.256), (0.036, 0.040, 0.044), (0, 0, 30))
    hb((0.050, 0.060, 0.236), (0.050, 0.060, 0.040))
    hb((-0.115, -0.070, 0.180), (0.050, 0.045, 0.045), (0, 0, 30))
    place(ho, hc)
    ho.data.materials.append(M["hair"])

    # ---------------------------------------------------------------- body: arms
    arms = {}
    for si, s in enumerate((-1, 1)):
        sh = joint(nm + "_shoulder", body, (s * 0.190 * (1.0 if outfit != "astronaut" else 1.04), 0.0, 0.962))
        # abduction: A (-X) arm rotates +Y, B (+X) arm -Y
        sh.rotation_euler = (R(-P["arm_fwd"][si]), R(-s * P["arm_abd"][si]), 0)
        sleeve_r0, sleeve_r1, sleeve_r2 = (0.060, 0.054, 0.049) if outfit != "astronaut" else (0.068, 0.062, 0.056)
        sleeve_mat = M["top"]
        limb(nm + "_uparm", sh, 0.205 if not bust else 0.34, sleeve_r0, sleeve_r1 if not bust else sleeve_r0 * 0.97, sleeve_mat, bulge=0.002)
        if outfit == "astronaut":
            for zz in (-0.11,):
                B.torus(nm + "_armband", (0, 0, 0), major=sleeve_r0 * 0.99, minor=0.012, m=M["accent"], maj_seg=40, min_seg=10)
                place(bpy.context.object, sh, (0, 0, zz))
        if bust:
            continue
        el = joint(nm + "_elbow", sh, (0, 0, -0.205), (-P["elbow"][si], 0, 0))
        limb(nm + "_forearm", el, 0.185, sleeve_r1, sleeve_r2, sleeve_mat, bottom="flat")
        wr = joint(nm + "_wrist", el, (0, 0, -0.188))
        cuff = M["rib"]
        B.torus(nm + "_cuff", (0, 0, 0), major=sleeve_r2 * 0.97, minor=0.0135 if outfit != "astronaut" else 0.016,
                m=cuff if outfit != "astronaut" else M["metal"], maj_seg=40, min_seg=12)
        place(bpy.context.object, wr, (0, 0, 0.002))
        # hand: mitten palm + thumb (+ glove for the suit)
        hmat = M["skin"] if outfit != "astronaut" else M["top"]
        hs = 1.22 if outfit != "astronaut" else 1.40
        limb(nm + "_palm", wr, 0.060 * hs, 0.031 * hs, 0.026 * hs, hmat, loc=(0, 0.0, 0.012), bulge=0.003, scale=(1, 0.72, 1))
        limb(nm + "_thumb", wr, 0.032 * hs, 0.0115 * hs, 0.0095 * hs, hmat, loc=(-s * 0.024 * hs, -0.011 * hs, -0.012),
             rot=(-18, 0, s * 28))
        for fi, fx in enumerate((-0.0155, -0.005, 0.0055, 0.0165)):
            limb(nm + "_fing", wr, 0.030 * hs, 0.0068 * hs, 0.0058 * hs, hmat, loc=(fx * hs, -0.007 * hs, -0.052 * hs),
                 rot=(-8 - fi % 2 * 3, 0, 0), sides=14)
        arms[si] = (sh, el, wr)

    # ---------------------------------------------------------------- body: legs
    feet_marker = None
    if not bust:
        for si, s in enumerate((-1, 1)):
            hip = joint(nm + "_hip", body, (s * 0.080, 0.0, 0.600),
                        (-P["thigh"][si], 0, 0))
            hip.rotation_euler = (R(-P["thigh"][si]), R(-s * P["leg_abd"][si]), 0)
            lr0, lr1, lr2 = (0.072, 0.064, 0.054) if outfit != "astronaut" else (0.082, 0.074, 0.064)
            limb(nm + "_thigh", hip, 0.300, lr0, lr1, M["pants"])
            kn = joint(nm + "_knee", hip, (0, 0, -0.300), (P["knee"][si], 0, 0))
            limb(nm + "_shin", kn, 0.207, lr1, lr2, M["pants"], bottom="flat")
            an = joint(nm + "_ankle", kn, (0, 0, -0.213), (P["thigh"][si] - P["knee"][si], 0, 0))
            hem = M["rib"] if outfit != "pajamas" else M["rib"]
            B.torus(nm + "_hem", (0, 0, 0), major=lr2 * 0.99, minor=0.012, m=hem if outfit != "astronaut" else M["metal"],
                    maj_seg=40, min_seg=10)
            place(bpy.context.object, an, (0, 0, 0.01))
            if outfit == "astronaut":
                B.torus(nm + "_shinband", (0, 0, 0), major=lr1 * 0.98, minor=0.012, m=M["accent"], maj_seg=40, min_seg=10)
                place(bpy.context.object, kn, (0, 0, -0.10))
            big = 1.18 if outfit == "astronaut" else 1.0
            # shoe: body, toe cap, sole
            blob(nm + "_shoe", an, (0, -0.030 * big, -0.036), 1.0, M["shoe"], (0.054 * big, 0.098 * big, 0.050 * big))
            blob(nm + "_toe", an, (0, -0.088 * big, -0.050), 1.0, M["shoe"], (0.050 * big, 0.050 * big, 0.036 * big))
            blob(nm + "_sole", an, (0, -0.036 * big, -0.066), 1.0, M["sole"], (0.057 * big, 0.112 * big, 0.022 * big))
            if outfit == "astronaut":
                B.torus(nm + "_bootring", (0, 0, 0), major=0.056, minor=0.011, m=M["metal"], maj_seg=40, min_seg=10)
                place(bpy.context.object, an, (0, 0, 0.0))

    # ---------------------------------------------------------------- outfit details
    if outfit == "hoodie":
        # hem + collar/hood bunched around the neck + pocket + drawstrings
        if not bust:
            hz = 0.585
            hem = B.torus(nm + "_hoodhem", (0, 0, 0), major=1.0, minor=0.016, m=M["rib"], maj_seg=48, min_seg=10)
            place(hem, body, (0, 0, hz), scale=(T.rx(hz) * 0.99, T.ry(hz) * 0.99, 1.0))
            # minor radius gets squashed by the non-uniform scale: acceptable, it reads as a wide rib band
            pz = 0.700
            pk = blob(nm + "_pocket", body, (0, T.front(0, pz) + 0.003, pz), 1.0, M["top"], (0.118, 0.034, 0.072), (-8, 0, 0))
        hood = B.torus(nm + "_hood", (0, 0, 0), major=0.108, minor=0.040, m=M["top"], maj_seg=48, min_seg=24)
        place(hood, body, (0, 0.022, 1.032), (14, 0, 0), (1.0, 1.12, 0.95))
        col = B.torus(nm + "_collar", (0, 0, 0), major=0.076, minor=0.020, m=M["rib"], maj_seg=40, min_seg=12)
        place(col, body, (0, -0.008, 1.056), (6, 0, 0))
        for s in (-1, 1):
            zs = [1.040 - 0.20 * (i / 8) for i in range(9)]
            pts = []
            for i, z_ in enumerate(zs):
                x_ = s * (0.034 + 0.004 * math.sin(i * 0.7))
                pts.append((x_, T.front(x_, z_) - 0.006 - 0.002 * i * 0.2, z_))
            tube(nm + "_string", body, pts, [0.0042] * len(pts), M["string"], sides=8)
            ag = B.cylinder(nm + "_aglet", (0, 0, 0), r=0.0062, depth=0.026, m=M["white"], verts=14)
            place(ag, body, (pts[-1][0], pts[-1][1], pts[-1][2] - 0.010), (4, 0, 0))
    elif outfit == "pajamas":
        col = B.torus(nm + "_collar", (0, 0, 0), major=0.074, minor=0.019, m=M["rib"], maj_seg=40, min_seg=12)
        place(col, body, (0, -0.006, 1.052), (8, 0, 0))
        if not bust:
            for k_ in range(3):
                z_ = 0.90 - k_ * 0.085
                bt = B.cylinder(nm + "_button", (0, 0, 0), r=0.0085, depth=0.005, m=M["white"], rot=(90, 0, 0), verts=16)
                place(bt, body, (0, T.front(0, z_) - 0.001, z_))
            hz = 0.598
            hem = B.torus(nm + "_pjhem", (0, 0, 0), major=1.0, minor=0.012, m=M["rib"], maj_seg=48, min_seg=10)
            place(hem, body, (0, 0, hz), scale=(T.rx(hz) * 0.99, T.ry(hz) * 0.99, 1.0))
    else:
        # astronaut: seams, stripes, control box, backpack, helmet + collar ring
        for zr in ((0.66, 0.012), (0.945, 0.010)) if not bust else ((0.945, 0.010),):
            ptsr = [(T.rx(zr[0]) * 1.004 * math.cos(2 * PI * k / 48), T.ry(zr[0]) * 1.004 * math.sin(2 * PI * k / 48), zr[0])
                    for k in range(48)]
            tube(nm + "_belt", body, ptsr, [zr[1]] * 48, M["seam"] if zr[0] > 0.9 else M["panel"], sides=8, up=(0, 0, 1),
                 closed=True)
        for s in (-1, 1):
            zs = [1.01 - 0.30 * i / 10 for i in range(11)]
            pts = []
            for z_ in zs:
                x_ = s * 0.075
                pts.append((x_, T.front(x_, z_) - 0.002, z_))
            if not bust:
                tube(nm + "_seam", body, pts, [0.0045] * len(pts), M["seam"], sides=6)
        # chest stripe in accent colour
        zr = 0.985 if not bust else 0.985
        ptsr = [(T.rx(zr) * 1.006 * math.cos(2 * PI * k / 48), T.ry(zr) * 1.006 * math.sin(2 * PI * k / 48), zr) for k in range(48)]
        tube(nm + "_chestband", body, ptsr, [0.011] * 48, M["accent"], sides=8, up=(0, 0, 1), closed=True)
        # control box
        cz = 0.835
        cy = T.front(0, cz)
        box = B.cube(nm + "_ctrl", (0, 0, 0), (0.125, 0.034, 0.090), M["panel"], bevel=0.007)
        place(box, body, (0, cy - 0.006, cz), (-4, 0, 0))
        frame = B.cube(nm + "_ctrlframe", (0, 0, 0), (0.138, 0.026, 0.103), M["metal"], bevel=0.007)
        place(frame, body, (0, cy - 0.002, cz), (-4, 0, 0))
        scr = B.cube(nm + "_screen", (0, 0, 0), (0.060, 0.004, 0.026), M["screen"], bevel=0.002)
        place(scr, body, (0, cy - 0.0245, cz + 0.026), (-4, 0, 0))
        for i_, (bx, bz) in enumerate(((-0.036, -0.018), (-0.012, -0.018), (0.012, -0.018), (0.036, -0.018))):
            bt = B.cylinder(nm + "_btn", (0, 0, 0), r=0.0085, depth=0.007, m=M["btn"][i_ % 4], rot=(90, 0, 0), verts=18)
            place(bt, body, (bx, cy - 0.0245, cz + bz - 0.005), (-4, 0, 0))
        bar = B.cube(nm + "_bar", (0, 0, 0), (0.090, 0.004, 0.008), M["accent"], bevel=0.002)
        place(bar, body, (0, cy - 0.0245, cz - 0.034), (-4, 0, 0))
        # backpack
        pk = B.cube(nm + "_pack", (0, 0, 0), (0.270, 0.120, 0.360), M["top"], bevel=0.035)
        place(pk, body, (0, T.ry(0.86) + 0.065, 0.86))
        pk2 = B.cube(nm + "_packplate", (0, 0, 0), (0.200, 0.016, 0.240), M["panel"], bevel=0.006)
        place(pk2, body, (0, T.ry(0.86) + 0.130, 0.86))
        for s in (-1, 1):
            cyl = B.cylinder(nm + "_tank", (0, 0, 0), r=0.030, depth=0.26, m=M["metal"], verts=24)
            place(cyl, body, (s * 0.082, T.ry(0.86) + 0.145, 0.86))
            hose = [(s * 0.10, T.ry(0.86) + 0.05, 0.98), (s * 0.15, T.ry(0.9) + 0.0, 1.0), (s * 0.17, -0.02, 0.95),
                    (s * 0.17, -0.07, 0.90)]
            tube(nm + "_hose", body, hose, [0.012] * 4, M["panel"], sides=8)
        # neck collar cone + ring + helmet bubble
        cone = lathe([(0.0, 1.045), (0.118, 1.045), (0.150, 1.095), (0.150, 1.130), (0.0, 1.130)], 40)
        mkobj(nm + "_neckcone", cone[0], cone[1], M["top"], body)
        zc_ = HC_Z - 0.205 + 0.0
        ring = B.torus(nm + "_collarring", (0, 0, 0), major=0.158, minor=0.021, m=M["metal"], maj_seg=64, min_seg=16)
        place(ring, body, (0, 0.0, zc_ + 0.0))
        helmet = cut_sphere(nm + "_helmet", hc, 0.262, M["bubble"], zmin=-0.205 + 0.0, loc=(0, 0.004, 0.0))
        helmet.location = (0, 0.004, 0.0)
        helmet.name = nm + "_helmet"

    # ---------------------------------------------------------------- markers (for the return value)
    def marker(n_, par, loc_):
        e = joint(nm + "_m_" + n_, par, loc_)
        return e
    m_head = marker("head", hc, (0, 0, 0))
    m_eyes = marker("eyes", hc, (0, -0.14, EYE_Z))
    m_chest = marker("chest", body, (0, -0.10, 0.88))
    m_feet = marker("feet", body, (0, 0, 0))
    m_top = marker("top", hc, (0, 0, 0.212))
    m_back = marker("back", hc, (0, 0.19, -0.02))

    # ---------------------------------------------------------------- pose transforms + root
    if pose == "lie":
        posee.rotation_euler = (R(-90), 0, 0)
        posee.location = (0, -0.60, 0.14)
    root.location = loc
    root.rotation_euler = (0, 0, R(rot_z))
    root.scale = (scale,) * 3
    posee.parent = root

    # tint (redshift) over every material created for this build
    if tint:
        mats = [m for m in bpy.data.materials if m.name not in mats_before]
        tint_materials(mats, tint)

    bpy.context.view_layer.update()
    wp = lambda e: tuple(e.matrix_world.translation)
    head_w, eyes_w, chest_w, feet_w, top_w, back_w = (wp(m_head), wp(m_eyes), wp(m_chest), wp(m_feet), wp(m_top), wp(m_back))
    height = (Vector(top_w) - Vector(feet_w)).length
    return {"root": root, "head": head_w, "eyes": eyes_w, "chest": chest_w, "feet": feet_w, "height": height,
            "top": top_w, "back_of_head": back_w, "markers": {"head": m_head, "eyes": m_eyes}}


# ====================================================================================== look-dev scene
def _cove(name, mat, floor_z, ywall=3.4, half_w=7.0, height=7.0, arc_r=1.5):
    """Seamless cyclorama: floor sweeping up into the back wall."""
    prof = [(-6.0, floor_z), (ywall - arc_r, floor_z)]
    for k in range(1, 13):
        a = (PI / 2) * k / 12
        prof.append((ywall - arc_r + arc_r * math.sin(a), floor_z + arc_r - arc_r * math.cos(a)))
    prof.append((ywall, floor_z + height))
    verts, faces = [], []
    for (y, z) in prof:
        verts.append((-half_w, y, z))
        verts.append((half_w, y, z))
    for i in range(len(prof) - 1):
        faces.append((2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2))
    o = mkobj(name, verts, faces, mat, None, recalc=False)
    return o


def lookdev(ctx, outfit="hoodie", expr="neutral", pose=None, shot="bust", bg="studio", look=(0, 0), stretch=1.0,
            tint=None, rim=None):
    palette = getattr(ctx, "palette", {}) or {}
    prim = palette.get("primary", "#2EC5FF")
    accent = palette.get("accent", "#FFC23D")
    key_c = ctx.col("key", "#FFE3C4")
    rim_c = rim or ctx.col("rim", "#5CC8FF")
    fill_c = ctx.col("fill", "#2A3B66")
    if pose is None:
        pose = "bust" if shot == "bust" else "stand"
    float_pose = pose == "float"
    lie = pose == "lie"
    lift = 0.0
    if float_pose and shot == "full":
        lift = 0.0
    mx = build_max(ctx, outfit=outfit, expr=expr, pose=pose, look=tuple(look), stretch=stretch, tint=tint,
                   loc=(0, 0, lift))
    eyes = Vector(mx["eyes"])
    head = Vector(mx["head"])
    feet = Vector(mx["feet"])
    floor_z = min(feet.z, 0.0) - 0.0
    if float_pose:
        floor_z = feet.z - 0.55
    if lie:
        floor_z = -0.32

    # ------------------------------------------------------------------ framing
    if shot == "bust":
        lens, fstop = 62.0, 2.0
        dist = float(os.environ.get("MAXDBG_DIST", 1.72))
        tgt = Vector((0.0, eyes.y, eyes.z - (0.115 if dist > 1 else 0.0)))
        focus = tuple(eyes)
        cam_pos = Vector((0.0, tgt.y - dist, tgt.z + 0.03))
        lt_target = head + Vector((0, 0, -0.02))
        key_dist = 2.6
        move = 0.5
    elif shot == "medium":
        lens, fstop = 50.0, 2.8
        dist = 1.75
        tgt = Vector((0.0, 0.0, head.z - 0.20))
        focus = tuple(eyes)
        cam_pos = Vector((0.0, -dist, tgt.z + 0.06))
        lt_target = Vector((0, 0, head.z - 0.25))
        key_dist = 3.0
        move = 0.7
    else:
        lens, fstop = 35.0, 4.0
        top_z = mx["top"][2] + 0.04
        bot_z = min(feet.z, mx["feet"][2]) - 0.06
        if lie:
            top_z = max(top_z, 1.6)
        hh = top_z - bot_z
        mid = (top_z + bot_z) / 2
        dist = hh * (1.30 if float_pose else 1.18) * lens / 36.0
        tgt = Vector((0.0, 0.0, mid))
        focus = tuple(Vector((0, 0, mid)))
        cam_pos = Vector((0.0, -dist, mid + 0.10))
        lt_target = Vector((0, 0, mid))
        key_dist = max(3.4, hh * 1.7)
        move = 0.9
    if lie:
        # camera above looking down, head toward the top of frame
        mid = Vector(((head.x + feet.x) / 2, (head.y + feet.y) / 2, 0.1))
        lens, fstop = 35.0, 4.0
        span = abs(head.y - feet.y) + 0.5
        dist = span * 1.12 * lens / 36.0
        tgt = Vector((0, mid.y + 0.02, 0.1))
        cam_pos = Vector((0.0, mid.y - dist * 0.30, 0.1 + dist * 0.95))
        focus = tuple(Vector((0, head.y - 0.1, 0.2)))
        lt_target = Vector((0, mid.y, 0.1))
        key_dist = 3.4
        move = 0.8

    # ------------------------------------------------------------------ background
    bgc = B.mix_hex(ctx.col("bg", "#050A1A"), prim, 0.40)
    if bg == "night":
        B.world_gradient(top="#10224F", bottom="#050A18", strength=1.0, stars=1.3, seed=3.0)
        if not float_pose:
            B.plane("night_ground", (0, 0, floor_z), 40, B.pbr("night_ground", "#0F1A33", rough=0.8, bump=0.05))
    elif bg == "warm":
        B.world_gradient(top="#1A0D07", bottom="#0C0604", strength=0.8)
        wall = B.pbr("warm_wall", "#2A1608", rough=0.9, bump=0.0)
        B.plane("warm_wall", (0, 4.2, floor_z + 2.5), 20, wall, rot=(90, 0, 0))
        B.plane("warm_floor", (0, 0, floor_z), 30, B.pbr("warm_floor", "#3A2210", rough=0.5, bump=0.02))
        cols = ["#FFB05A", "#FF8A3D", "#FFD79A", "#FF6B6B", "#FFC27A", "#E8913A"]
        z_lo, z_hi = floor_z + 0.2, floor_z + 3.3
        for i in range(34):
            r_ = 0.07 + ctx.rng.random() * 0.2
            p = (ctx.rng.uniform(-2.0, 2.0), 4.0 + ctx.rng.random() * 1.4, ctx.rng.uniform(z_lo, z_hi))
            B.sphere("bokeh%d" % i, p, r_, B.emit("bokeh%d" % i, cols[i % len(cols)], 5.0 + ctx.rng.random() * 8.0),
                     segs=20, rings=10)
        for k_, (px, pz_, col_) in enumerate(((-1.0, 0.8, "#FFE2B0"), (1.3, 1.4, "#FFC27A"), (0.2, 2.2, "#FFB05A"))):
            B.sphere("lamp%d" % k_, (px, 3.7, floor_z + pz_), 0.11, B.emit("lamp%d" % k_, col_, 18.0), segs=20, rings=10)
    else:  # studio
        B.world_gradient(top="#141C2E", bottom="#080B12", strength=0.7)
        cyc_c = B.mix_hex(ctx.col("bg", "#050A1A"), prim, 0.28)
        cyc = B.pbr("studio_cyc", cyc_c, rough=0.85, bump=0.02, bump_scale=30, color_var=0.03)
        _cove("studio_cyc", cyc, floor_z)
        glow = B.area("bgglow", (0.0, 1.35, floor_z + 1.9), (0, 3.4, floor_z + 1.5), energy=200, color=B.mix_hex(rim_c, prim, 0.5),
                      size=3.2, shape='DISK', spread=150)
        glow["no_jitter"] = True
        glow2 = B.area("bgglow2", (0.0, 0.9, floor_z + 0.1), (0, 3.4, floor_z + 0.4), energy=70, color=accent, size=3.0,
                       shape='DISK', spread=160)
        glow2["no_jitter"] = True

    # ------------------------------------------------------------------ lighting
    k = (key_dist / 3.0) ** 2
    t = lt_target
    lk, lr, lf = B.three_point(t, key_dist, key_c, rim_c, fill_c, key_az=-38, key_el=26,
                               key_e=150 if shot == "bust" else 190, rim_e=620, fill_e=120, size=1.6)
    # second, warm accent rim from the opposite side + a tiny catch-light over the camera
    az = R(-130)
    pos2 = t + Vector((math.sin(az) * key_dist * 0.9, -math.cos(az) * key_dist * 0.9, key_dist * 0.35))
    B.area("rim2", pos2, t, 380 * k, accent, 1.0)
    cl_pos = cam_pos + Vector((0.18, 0.0, 0.32))
    cl = B.area("catch", cl_pos, eyes, 55 * (dist if shot == "bust" else 2.0) ** 2 / 3.0 if shot == "bust" else 40, "#FFFFFF", 0.10)
    cl["no_jitter"] = True
    # warm low bounce (floor / hoodie) so eye sockets never go grey
    B.area("bounce", t + Vector((0.0, -key_dist * 0.8, -key_dist * 0.45)), t, 260 * k, key_c, 1.8)
    # soft top light for the hair crown
    B.area("hairlight", t + Vector((0.2, 0.9, 1.6 * key_dist / 3.0)), t, 120 * k, rim_c, 0.8)

    # ------------------------------------------------------------------ props
    if lie:
        top_z = mx["back_of_head"][2]
        mattress_top = 0.0
        # mattress + sheet, pillow under the head
        mat_c = B.scale_col(B.mix_hex(prim, "#6B7FA8", 0.45), 0.55)
        sheet = B.fabric("sheet", mat_c, sheen=0.7, weave=120, rough=0.85)
        mb = B.cube("mattress", (0, mid.y, -0.11), (1.5, 2.3, 0.22), sheet, bevel=0.04)
        pil_c = B.fabric("pillow", "#F6F3EE", sheen=0.9, weave=160, rough=0.85)
        ph_ = max(0.07, top_z - mattress_top + 0.02)
        pb = B.sphere("pillow", (0, head.y + 0.07, mattress_top + (top_z - mattress_top - 0.03) / 2 - 0.0), 1.0, pil_c,
                      segs=48, rings=24, scale=(0.27, 0.21, max(0.05, (top_z - mattress_top + 0.045) / 2)))
        blanket = B.fabric("blanket", B.mix_hex(prim, "#FFFFFF", 0.35), sheen=0.9, weave=90, rough=0.85)
        B.sphere("blanket", (0, mid.y - 0.62, 0.0), 1.0, blanket, segs=48, rings=24, scale=(0.50, 0.34, 0.075)) if False else None

    glare = {"kind": "Bloom", "strength": 0.22, "threshold": 1.4, "size": 0.35}
    cam, tg = B.camera(tuple(cam_pos), tuple(tgt), lens, fstop=fstop, focus=focus)
    out = {"camera": cam, "target": tg, "subject": tuple(tgt), "move_scale": move, "glare": glare}
    if lie:
        out["exposure"] = -0.5
    return out
