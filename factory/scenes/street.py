"""City street scenes for What If Lab (scene name `earth.street`; earth.py forwards here).

    street(ctx, time="day", friction="normal", gravity="normal", power="on", view="street", max="none",
           focus="none", expr=None, shot="full")

time      day | night
friction  normal | zero     zero: mirror-slick road, cars skewed across the lanes, things sliding, Max slipping
gravity   normal | zero     zero: cars, bins, cups and Max hover a few tens of cm (the script's own numbers) with
                            their shadows on the road showing the gap
power     on | off (YAML booleans accepted)   off at night: windows, street lamps, signs and signals dark; car
                            headlights (own batteries) and phone torches stay on; more stars
view      street | slope | skyline     skyline = night rooftop over a city grid with an elevated train
max       none | stand | slip | float | flat       (Max = the lab's test subject, always in the shot when set)
focus     none | car | shoe | knot | screw     close-up inserts: a car, sneakers on the road, a shoelace bow,
                            the bolts on a street-sign clamp
shot      full | medium | bust     framing of Max in the street view

Built to read at phone size like the niche's viral references: one big subject (Max or a single prop) close to
camera, a bright cartoon city, and the consequence visible in frame. Deterministic (ctx.rng only).
"""
import math, os

import bpy
from mathutils import Vector, Euler

from factory.scenes import base as B

R = math.radians
_FONT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets", "fonts")
FONT_SIGN = os.path.join(_FONT_DIR, "InterDisplay-Black.otf")

WALLS = ["#E9785E", "#F2C14E", "#5FB7A6", "#8E7CC3", "#F4A6B8", "#7FB2E5", "#E8DCC8", "#C9573F", "#9CCB6B",
         "#F08A4B"]
TRIM = "#F7F3EA"
CAR_COLS = ["#E63B3B", "#2E9BE6", "#F5C518", "#FFFFFF", "#27B38A", "#FF7A29", "#7B5CE6", "#1F2A44"]
SHOPS = [("PIZZA", "#FF4D4D"), ("CAFE", "#FFB238"), ("BOOKS", "#4DD2FF"), ("TOYS", "#FF6FD8"),
         ("DONUTS", "#FF8FB1"), ("BAKERY", "#FFD166"), ("GAMES", "#7CFF6B"), ("FLOWERS", "#FF7AA2")]


def _on(v, default=True):
    if v is True or v is False:
        return v
    if v is None:
        return default
    return str(v).lower() not in ("off", "false", "0", "no", "dark", "none")


def _zero(v):
    if v is True or v is False:
        return not v          # `friction: off` read as False -> zero
    return str(v).lower() in ("zero", "off", "none", "0", "false")


# =============================================================== node helpers
def _put(sock, v):
    nt = sock.node.id_data
    if isinstance(v, bpy.types.NodeSocket):
        nt.links.new(v, sock)
    elif isinstance(v, str):
        sock.default_value = B.rgba(v)
    elif isinstance(v, (tuple, list)) and len(v) == 3 and len(sock.default_value) == 4:
        sock.default_value = (*v, 1.0)          # linear RGB from B.mix_hex / B.scale_col
    else:
        sock.default_value = v


def _m(nt, op, a, b=None, c=None):
    n = nt.nodes.new("ShaderNodeMath")
    n.operation = op
    _put(n.inputs[0], a)
    if b is not None:
        _put(n.inputs[1], b)
    if c is not None:
        _put(n.inputs[2], c)
    return n.outputs[0]


def _band(nt, f, lo, hi):
    return _m(nt, 'MULTIPLY', _m(nt, 'GREATER_THAN', f, lo), _m(nt, 'LESS_THAN', f, hi))


def _mixc(nt, fac, a, b):
    n = nt.nodes.new("ShaderNodeMix")
    n.data_type = 'RGBA'
    _put(n.inputs["Factor"], fac)
    _put(n.inputs[6], a)
    _put(n.inputs[7], b)
    return n.outputs[2]


def _mixf(nt, fac, a, b):
    n = nt.nodes.new("ShaderNodeMix")
    n.data_type = 'FLOAT'
    _put(n.inputs["Factor"], fac)
    _put(n.inputs[2], a)
    _put(n.inputs[3], b)
    return n.outputs[0]


def _pos(nt):
    g = nt.nodes.new("ShaderNodeNewGeometry")
    s = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(g.outputs["Position"], s.inputs[0])
    return s.outputs[0], s.outputs[1], s.outputs[2]


def _wnoise(nt, x, y, seed):
    c = nt.nodes.new("ShaderNodeCombineXYZ")
    _put(c.inputs[0], x)
    _put(c.inputs[1], y)
    _put(c.inputs[2], seed)
    w = nt.nodes.new("ShaderNodeTexWhiteNoise")
    w.noise_dimensions = '3D'
    nt.links.new(c.outputs[0], w.inputs["Vector"])
    return w.outputs["Value"], w.outputs["Color"]


def _rgb(nt, col):
    n = nt.nodes.new("ShaderNodeSeparateColor")
    _put(n.inputs[0], col)
    return n.outputs[0], n.outputs[1], n.outputs[2]


# =============================================================== materials
_MC = {}


def _cached(key, fn):
    if key not in _MC or _MC[key].name not in bpy.data.materials:
        _MC[key] = fn()
    return _MC[key]


def facade_mat(name, wall, lit=0.0, lit_col="#FFC98A", lit_k=7.0, cell=(2.6, 3.2), win=(0.52, 0.56), z0=4.4,
               glass="#33435E", seed=0.0, trim=TRIM):
    """One shared material for many buildings: world-aligned window grid (u = x + y, v = z), white frames and
    sills, glossy glass with random curtains, and random lit windows at night (lit = fraction lit)."""
    m, nt, o = B._new_mat(name)
    bs = nt.nodes.new("ShaderNodeBsdfPrincipled")
    px, py, pz = _pos(nt)
    u = _m(nt, 'ADD', px, py)
    v = _m(nt, 'SUBTRACT', pz, z0)
    us = _m(nt, 'DIVIDE', u, cell[0])
    vs = _m(nt, 'DIVIDE', v, cell[1])
    fu, fv = _m(nt, 'FRACT', us), _m(nt, 'FRACT', vs)
    cu, cv = _m(nt, 'FLOOR', us), _m(nt, 'FLOOR', vs)
    gn = nt.nodes.new("ShaderNodeNewGeometry")
    sn = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(gn.outputs["Normal"], sn.inputs[0])
    wall_face = _m(nt, 'LESS_THAN', _m(nt, 'ABSOLUTE', sn.outputs[2]), 0.5)
    above = _m(nt, 'MULTIPLY', _m(nt, 'GREATER_THAN', v, 0.0), wall_face)
    w2, h2 = win[0] / 2, win[1] / 2
    wmask = _m(nt, 'MULTIPLY', _m(nt, 'MULTIPLY', _band(nt, fu, 0.5 - w2, 0.5 + w2), _band(nt, fv, 0.5 - h2, 0.5 + h2)),
               above)
    fmask = _m(nt, 'MULTIPLY', _m(nt, 'MULTIPLY', _band(nt, fu, 0.5 - w2 - 0.045, 0.5 + w2 + 0.045),
                                  _band(nt, fv, 0.5 - h2 - 0.1, 0.5 + h2 + 0.045)), above)
    frame = _m(nt, 'MAXIMUM', _m(nt, 'SUBTRACT', fmask, wmask), 0.0)
    r1, rc = _wnoise(nt, cu, cv, seed)
    _, rg, rb = _rgb(nt, rc)
    curtain = _m(nt, 'GREATER_THAN', rg, 0.72)
    gcol = _mixc(nt, curtain, glass, B.mix_hex(wall, "#FFF1D6", 0.6))
    # wall: subtle plaster noise in colour
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 1.6
    wcol = _mixc(nt, _m(nt, 'MULTIPLY', nz.outputs["Fac"], 0.35), B.scale_col(wall, 0.92), B.mix_hex(wall, "#FFFFFF", 0.12))
    base = _mixc(nt, wmask, _mixc(nt, frame, wcol, trim), gcol)
    _put(bs.inputs["Base Color"], base)
    _put(bs.inputs["Roughness"], _mixf(nt, wmask, _mixf(nt, frame, 0.82, 0.45), 0.07))
    _put(bs.inputs["Coat Weight"], _m(nt, 'MULTIPLY', wmask, 0.7))
    bs.inputs["Coat Roughness"].default_value = 0.03
    if lit > 0:
        on = _m(nt, 'MULTIPLY', _m(nt, 'LESS_THAN', r1, lit), wmask)
        cool = _m(nt, 'GREATER_THAN', rb, 0.78)
        ecol = _mixc(nt, cool, lit_col, "#CFE0FF")
        _put(bs.inputs["Emission Color"], ecol)
        _put(bs.inputs["Emission Strength"], _m(nt, 'MULTIPLY', on, _m(nt, 'ADD', _m(nt, 'MULTIPLY', rg, lit_k), lit_k * 0.4)))
    nt.links.new(bs.outputs[0], o.inputs["Surface"])
    return m


def asphalt_mat(slick=False, night=False):
    def mk():
        m, nt, o = B._new_mat("asphalt_slick" if slick else "asphalt")
        bs = nt.nodes.new("ShaderNodeBsdfPrincipled")
        nz = nt.nodes.new("ShaderNodeTexNoise")
        nz.inputs["Scale"].default_value = 90.0
        nz.inputs["Detail"].default_value = 8.0
        big = nt.nodes.new("ShaderNodeTexNoise")
        big.inputs["Scale"].default_value = 0.35
        c0, c1 = ("#2C3D52", "#3D5470") if slick else ("#3A3E45", "#4A4E55")
        col = _mixc(nt, _m(nt, 'MULTIPLY', big.outputs["Fac"], 1.0), c0, c1)
        _put(bs.inputs["Base Color"], _mixc(nt, _m(nt, 'MULTIPLY', nz.outputs["Fac"], 0.5), col, B.scale_col(c1, 1.12)))
        if slick:
            # black ice, not a mirror: soft blurred reflections read as "slippery" without looking like a flood
            bs.inputs["Roughness"].default_value = 0.22
            bs.inputs["Coat Weight"].default_value = 1.0
            _put(bs.inputs["Coat Roughness"], _mixf(nt, big.outputs["Fac"], 0.03, 0.09))
            bs.inputs["Specular IOR Level"].default_value = 0.7
        else:
            _put(bs.inputs["Roughness"], _mixf(nt, big.outputs["Fac"], 0.62, 0.86))
            bp = nt.nodes.new("ShaderNodeBump")
            bp.inputs["Strength"].default_value = 0.25
            bp.inputs["Distance"].default_value = 0.004
            nt.links.new(nz.outputs["Fac"], bp.inputs["Height"])
            nt.links.new(bp.outputs[0], bs.inputs["Normal"])
        nt.links.new(bs.outputs[0], o.inputs["Surface"])
        return m
    return _cached(("asphalt", slick), mk)


def paving_mat():
    def mk():
        m, nt, o = B._new_mat("paving")
        bs = nt.nodes.new("ShaderNodeBsdfPrincipled")
        px, py, pz = _pos(nt)
        c = nt.nodes.new("ShaderNodeCombineXYZ")
        _put(c.inputs[0], px)
        _put(c.inputs[1], py)
        br = nt.nodes.new("ShaderNodeTexBrick")
        br.offset = 0.0
        for k, v in (("Scale", 1.0), ("Mortar Size", 0.012), ("Mortar Smooth", 0.2), ("Brick Width", 1.0),
                     ("Row Height", 1.0), ("Bias", 0.0)):
            br.inputs[k].default_value = v
        br.inputs["Color1"].default_value = B.rgba("#D2CCC0")
        br.inputs["Color2"].default_value = B.rgba("#C2BBAE")
        br.inputs["Mortar"].default_value = B.rgba("#8E887C")
        nt.links.new(c.outputs[0], br.inputs["Vector"])
        nt.links.new(br.outputs["Color"], bs.inputs["Base Color"])
        _put(bs.inputs["Roughness"], _mixf(nt, br.outputs["Fac"], 0.72, 0.9))
        bp = nt.nodes.new("ShaderNodeBump")
        bp.inputs["Strength"].default_value = 0.5
        bp.inputs["Distance"].default_value = 0.004
        nt.links.new(_m(nt, 'SUBTRACT', 1.0, br.outputs["Fac"]), bp.inputs["Height"])
        nt.links.new(bp.outputs[0], bs.inputs["Normal"])
        nt.links.new(bs.outputs[0], o.inputs["Surface"])
        return m
    return _cached("paving", mk)


def stripe_mat(name, a, b, width=0.45, axis=1):
    """Awning stripes along world X (axis 0) or Y (axis 1)."""
    m, nt, o = B._new_mat(name)
    bs = nt.nodes.new("ShaderNodeBsdfPrincipled")
    p = _pos(nt)
    s = _m(nt, 'GREATER_THAN', _m(nt, 'FRACT', _m(nt, 'DIVIDE', p[axis], width * 2)), 0.5)
    _put(bs.inputs["Base Color"], _mixc(nt, s, a, b))
    bs.inputs["Roughness"].default_value = 0.7
    bs.inputs["Sheen Weight"].default_value = 0.4
    nt.links.new(bs.outputs[0], o.inputs["Surface"])
    return m


def paint_mat(col):
    return _cached(("paint", col), lambda: B.pbr("paint_" + col.strip("#"), col, rough=0.22, coat=1.0,
                                                 coat_rough=0.02, bump=0.0, color_var=0.02, rough_var=0.02))


def _mat(key, **kw):
    return _cached(key, lambda: B.pbr(key, **kw))


def _emit(key, col, k):
    return _cached((key, col, k), lambda: B.emit(key, col, k))


# =============================================================== fast primitives (bmesh, no bpy.ops)
# bpy.ops primitives re-evaluate the whole scene per call, so a ~1000-object street took ~60 s to build. These build
# the same meshes through bmesh + bpy.data (same sizes, smoothing, bevel settings as factory/scenes/base.py).
import bmesh
from mathutils import Matrix


class F:
    @staticmethod
    def _obj(name, bm, m, loc, rot, smooth, sharp=None):
        me = bpy.data.meshes.new(name)
        bm.to_mesh(me)
        bm.free()
        if smooth:
            me.shade_smooth()
            if sharp is not None and hasattr(me, "set_sharp_from_angle"):
                me.set_sharp_from_angle(angle=R(sharp))
        o = bpy.data.objects.new(name, me)
        B.coll().objects.link(o)
        o.location = tuple(loc)
        o.rotation_euler = tuple(R(a) for a in rot)
        if m is not None:
            me.materials.append(m)
        return o

    @staticmethod
    def _bevel(o, w, seg):
        b = o.modifiers.new("bevel", 'BEVEL')
        b.width, b.segments, b.limit_method = w, seg, 'ANGLE'

    @staticmethod
    def cube(name, loc, size=(1, 1, 1), m=None, bevel=0.0, rot=(0, 0, 0), smooth=False):
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Diagonal((size[0], size[1], size[2], 1.0)))
        o = F._obj(name, bm, m, loc, rot, smooth or bevel > 0)
        if bevel > 0:
            F._bevel(o, bevel, 4)
        return o

    @staticmethod
    def cylinder(name, loc, r=1.0, depth=1.0, m=None, rot=(0, 0, 0), verts=64, bevel=0.0, smooth=True):
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=verts, radius1=r, radius2=r, depth=depth)
        o = F._obj(name, bm, m, loc, rot, smooth, sharp=40)
        if bevel > 0:
            F._bevel(o, bevel, 3)
        return o

    @staticmethod
    def cone(name, loc, r1=1.0, r2=0.0, depth=1.0, m=None, rot=(0, 0, 0), verts=48):
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=verts, radius1=r1, radius2=r2, depth=depth)
        return F._obj(name, bm, m, loc, rot, True)

    @staticmethod
    def sphere(name, loc, r=1.0, m=None, segs=64, rings=32, scale=None, subsurf=0, rot=(0, 0, 0)):
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=rings, radius=r)
        o = F._obj(name, bm, m, loc, rot, True)
        if scale:
            o.scale = scale
        return o

    @staticmethod
    def ico(name, loc, r=1.0, m=None, subdiv=4):
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=r)
        return F._obj(name, bm, m, loc, (0, 0, 0), True)

    @staticmethod
    def torus(name, loc, major=1.0, minor=0.1, m=None, rot=(0, 0, 0), maj_seg=96, min_seg=24):
        bm = bmesh.new()
        vs = []
        for i in range(maj_seg):
            a = 2 * math.pi * i / maj_seg
            for j in range(min_seg):
                b = 2 * math.pi * j / min_seg
                rr = major + minor * math.cos(b)
                vs.append(bm.verts.new((rr * math.cos(a), rr * math.sin(a), minor * math.sin(b))))
        for i in range(maj_seg):
            for j in range(min_seg):
                i2, j2 = (i + 1) % maj_seg, (j + 1) % min_seg
                bm.faces.new((vs[i * min_seg + j], vs[i2 * min_seg + j], vs[i2 * min_seg + j2], vs[i * min_seg + j2]))
        return F._obj(name, bm, m, loc, rot, True)

    @staticmethod
    def text3d(body, loc, size=1.0, m=None, extrude=0.05, bevel=0.01, font=None, rot=(90, 0, 0), align='CENTER'):
        cu = bpy.data.curves.new("txt", 'FONT')
        cu.body = body
        cu.align_x, cu.align_y = align, 'CENTER'
        cu.size, cu.extrude, cu.bevel_depth, cu.bevel_resolution = size, extrude, bevel, 3
        if font:
            try:
                cu.font = bpy.data.fonts.load(font, check_existing=True)
            except Exception:
                pass
        if m is not None:
            cu.materials.append(m)
        o = bpy.data.objects.new("txt", cu)
        B.coll().objects.link(o)
        o.location = tuple(loc)
        o.rotation_euler = tuple(R(a) for a in rot)
        return o


# =============================================================== geometry helpers
def _mesh(name, verts, faces, mat=None, smooth=False):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], faces)
    me.update()
    ob = bpy.data.objects.new(name, me)
    B.coll().objects.link(ob)
    if mat is not None:
        me.materials.append(mat)
    if smooth:
        me.shade_smooth()
    return ob


def _strip(name, x0, x1, y0, y1, gz, mat, dz=0.0, ny=24):
    """Ground-following quad strip x0..x1 x y0..y1 at height gz(y) + dz."""
    vs, fs = [], []
    for j in range(ny + 1):
        y = y0 + (y1 - y0) * j / ny
        vs += [(x0, y, gz(y) + dz), (x1, y, gz(y) + dz)]
        if j:
            a = 2 * (j - 1)
            fs.append((a, a + 1, a + 3, a + 2))
    return _mesh(name, vs, fs, mat)


def _box(name, c, size, mat, bevel=0.0, rot=(0, 0, 0)):
    return F.cube(name, tuple(c), tuple(size), mat, bevel=bevel, rot=rot)


def _cubes_mesh(name, centers, size, mat):
    """Many small cubes in ONE object (street-light dots, car lights in the skyline)."""
    vs, fs = [], []
    for (x, y, z), s in zip(centers, size if isinstance(size, list) else [size] * len(centers)):
        b = len(vs)
        for dx in (-s, s):
            for dy in (-s, s):
                for dz in (-s, s):
                    vs.append((x + dx, y + dy, z + dz))
        fs += [(b, b + 1, b + 3, b + 2), (b + 4, b + 6, b + 7, b + 5), (b, b + 4, b + 5, b + 1),
               (b + 2, b + 3, b + 7, b + 6), (b, b + 2, b + 6, b + 4), (b + 1, b + 5, b + 7, b + 3)]
    return _mesh(name, vs, fs, mat)


def _root(name, loc=(0, 0, 0), rot=(0, 0, 0)):
    e = B.empty(name, (0, 0, 0))
    return e


def _attach(root, objs, loc, rot):
    # The root sits at the origin unrotated here, so plain parenting keeps each part's own transform.
    # (B.parent(keep=True) reads matrix_world, which stays identity for bpy.data-made objects until a depsgraph
    # update: that collapsed every car part onto its root.)
    for o in objs:
        o.parent = root
    root.location = tuple(loc)
    root.rotation_euler = tuple(R(a) for a in rot)
    return root


def _tube(name, pts, r, mat, res=12):
    cd = bpy.data.curves.new(name, 'CURVE')
    cd.dimensions = '3D'
    cd.bevel_depth = r
    cd.bevel_resolution = 4
    cd.resolution_u = res
    sp = cd.splines.new('BEZIER')
    sp.bezier_points.add(len(pts) - 1)
    for bp, p in zip(sp.bezier_points, pts):
        bp.co = tuple(p)
        bp.handle_left_type = bp.handle_right_type = 'AUTO'
    ob = bpy.data.objects.new(name, cd)
    B.coll().objects.link(ob)
    cd.materials.append(mat)
    return ob


def _light_tag(o):
    o["no_jitter"] = True
    return o


# =============================================================== props
def car(nm, loc, yaw, col, kind="sedan", lights=False, lift=0.0, roll=0.0, pitch=0.0, beams=False):
    """Cartoon car (about 4.3 m), built around its ground contact point; returns the root empty."""
    paint = paint_mat("#FFC21A" if kind == "taxi" else col)
    glass = _mat("car_glass", color="#1B2533", rough=0.04, coat=1.0, coat_rough=0.0, bump=0.0, spec=0.8)
    tire = _mat("tire", color="#1A1B1E", rough=0.8, bump=0.3, bump_scale=200)
    hub = _mat("hub", color="#C9CED6", rough=0.25, metal=1.0, bump=0.0)
    trim = _mat("car_trim", color="#2A2D33", rough=0.5, bump=0.0)
    parts = []
    L = 4.3 if kind != "van" else 4.6
    body = _box(nm + "_body", (0, 0, 0.62), (1.86, L, 0.66), paint, bevel=0.24)
    parts.append(body)
    ch = 0.62 if kind != "van" else 0.95
    cab = _box(nm + "_cab", (0, -0.25 if kind != "van" else -0.1, 0.95 + ch / 2), (1.66, 2.3 if kind != "van" else 3.6, ch),
               glass, bevel=0.0)
    for v in cab.data.vertices:
        if v.co.z > 0:
            v.co.x *= 0.86
            v.co.y = v.co.y * (0.68 if kind != "van" else 0.92) - (0.06 if kind != "van" else 0.0)
    bv = cab.modifiers.new("bevel", 'BEVEL')
    bv.width, bv.segments = 0.1, 4
    cab.data.shade_smooth()
    parts.append(cab)
    top_z = 0.95 + ch
    ry = (2.3 * 0.68 if kind != "van" else 3.6 * 0.92)
    parts.append(_box(nm + "_roof", (0, (-0.25 - 0.06) if kind != "van" else -0.1, top_z + 0.03),
                      (1.66 * 0.86 + 0.02, ry + 0.02, 0.08), paint, bevel=0.035))
    # belt line hides the glass/body seam
    parts.append(_box(nm + "_belt", (0, -0.25 if kind != "van" else -0.1, 0.96), (1.74, 2.36 if kind != "van" else 3.66, 0.07),
                      paint, bevel=0.03))
    for sx in (-1, 1):
        for sy in (-1, 1):
            y = sy * (1.38 if kind != "van" else 1.5)
            t = F.cylinder(nm + "_tire", (sx * 0.84, y, 0.36), r=0.36, depth=0.27, m=tire, rot=(0, 90, 0), verts=48,
                           bevel=0.05)
            h = F.cylinder(nm + "_hub", (sx * 0.985, y, 0.36), r=0.19, depth=0.02, m=hub, rot=(0, 90, 0), verts=32)
            parts += [t, h]
    for sy in (-1, 1):
        parts.append(_box(nm + "_bump", (0, sy * (L / 2 + 0.04), 0.42), (1.84, 0.16, 0.2), trim, bevel=0.06))
    hl = _emit("headlight", "#FFF3D6", 14.0) if lights else _mat("headlight_off", color="#F3F1EA", rough=0.1, coat=1.0, bump=0.0)
    tl = _emit("taillight", "#FF2020", 4.0) if lights else _mat("taillight_off", color="#B3161B", rough=0.15, coat=1.0, bump=0.0)
    for sx in (-1, 1):
        parts.append(F.sphere(nm + "_hl", (sx * 0.62, L / 2 + 0.0, 0.74), 0.15, hl, segs=24, rings=12, scale=(1.0, 0.35, 0.7)))
        parts.append(F.sphere(nm + "_tl", (sx * 0.68, -L / 2 - 0.0, 0.76), 0.12, tl, segs=24, rings=12, scale=(1.2, 0.3, 0.6)))
    if kind == "taxi":
        parts.append(_box(nm + "_sign", (0, -0.35, top_z + 0.2), (0.62, 0.22, 0.2), _emit("taxisign", "#FFF0A8", 3.0)
                          if lights else _mat("taxisign_off", color="#FFF4C2", rough=0.3, bump=0.0), bevel=0.04))
        chk = _mat("taxi_check", color="#1D1D1D", rough=0.4, bump=0.0)
        for sx in (-1, 1):
            parts.append(_box(nm + "_chk", (sx * 0.94, 0.0, 0.72), (0.02, 2.6, 0.09), chk))
    if beams:
        for sx in (-1, 1):
            s = B.spot(nm + "_beam", (sx * 0.62, L / 2 + 0.15, 0.74), (sx * 0.9, L / 2 + 12.0, -0.6), energy=650,
                       color="#FFE9C4", angle=58, blend=0.5, radius=0.06)
            _light_tag(s)
            parts.append(s)
    root = _root(nm)
    return _attach(root, parts, (loc[0], loc[1], loc[2] + lift), (roll, pitch, yaw))


def tree(nm, loc, rng, night=False):
    trunk = _mat("trunk", color="#6B4A2E", rough=0.8, bump=0.6, bump_scale=60)
    leaf = _mat("leaves", color="#4FA845", rough=0.65, bump=0.5, bump_scale=40, color_var=0.3, sss=0.15)
    x, y, z = loc
    F.cylinder(nm + "_trunk", (x, y, z + 1.3), r=0.11, depth=2.6, m=trunk, verts=16)
    for k in range(4):
        c = (x + rng.uniform(-0.5, 0.5), y + rng.uniform(-0.5, 0.5), z + 2.9 + rng.uniform(-0.2, 0.7))
        o = F.ico(nm + "_crown", c, rng.uniform(0.85, 1.2), leaf, subdiv=3)
        o.scale = (1.0, 1.0, 0.85)
        B.displace(o, strength=0.35, scale=0.45, subdiv=1)
    grate = _mat("grate", color="#2B2D30", rough=0.5, metal=0.6, bump=0.0)
    _box(nm + "_grate", (x, y, z + 0.01), (1.2, 1.2, 0.03), grate)


def street_lamp(nm, x, y, z, side, lit, night):
    pole = _mat("lamp_pole", color="#24333A", rough=0.4, metal=0.5, bump=0.0, coat=0.4)
    F.cylinder(nm + "_pole", (x, y, z + 3.0), r=0.08, depth=6.0, m=pole, verts=20)
    F.cylinder(nm + "_base", (x, y, z + 0.25), r=0.16, depth=0.5, m=pole, verts=20)
    ax = x - side * 0.9
    F.cylinder(nm + "_arm", ((x + ax) / 2, y, z + 5.9), r=0.05, depth=1.8, m=pole, rot=(0, 90, 0), verts=12)
    head_m = _emit("lamp_on", "#FFD9A0", 22.0) if lit else _mat("lamp_off", color="#D8DCE0", rough=0.2, bump=0.0, coat=0.5)
    _box(nm + "_shade", (ax - side * 0.6, y, z + 5.86), (0.75, 0.38, 0.14), pole, bevel=0.05)
    _box(nm + "_glow", (ax - side * 0.6, y, z + 5.78), (0.62, 0.3, 0.04), head_m, bevel=0.01)
    if lit and night:
        s = B.spot(nm + "_spot", (ax - side * 0.6, y, z + 5.7), (ax - side * 0.6, y, z), energy=1400, color="#FFC98A",
                   angle=125, blend=0.6, radius=0.2)
        _light_tag(s)


def traffic_light(nm, x, y, z, reach, state, lit):
    """Pole at the corner + mast arm over the road (toward -x by `reach`); state red|green; lit False = dead."""
    pole = _mat("sig_pole", color="#2F3B33", rough=0.45, metal=0.4, bump=0.0, coat=0.3)
    F.cylinder(nm + "_pole", (x, y, z + 3.1), r=0.11, depth=6.2, m=pole, verts=20)
    sg = 1 if reach > 0 else -1
    reach = abs(reach)
    F.cylinder(nm + "_mast", (x - sg * reach / 2, y, z + 5.9), r=0.07, depth=reach, m=pole, rot=(0, 90, 0), verts=16)
    housing = _mat("sig_box", color="#F2C230", rough=0.4, bump=0.0, coat=0.3)
    dead = _mat("sig_dead", color="#2A2C30", rough=0.12, coat=1.0, bump=0.0)
    heads = [(x - sg * (reach - 0.6), z + 5.0), (x - sg * reach * 0.45, z + 5.0), (x - sg * 0.25, z + 2.6)]
    for i, (hx, hz) in enumerate(heads):
        _box(nm + "_box%d" % i, (hx, y - 0.02, hz), (0.42, 0.34, 1.2), housing, bevel=0.06)
        for j, (cc, key) in enumerate((("#FF2A1F", "red"), ("#FFB21A", "amber"), ("#2BFF6A", "green"))):
            on = lit and key == state
            m_ = _emit("sig_" + key, cc, 16.0) if on else (_mat("sig_" + key + "_dim", color=B.scale_col(cc, 0.35), rough=0.12,
                                                                    coat=1.0, bump=0.0) if lit else dead)
            F.sphere(nm + "_lens%d%d" % (i, j), (hx, y - 0.2, hz + 0.36 - j * 0.36), 0.13, m_, segs=24, rings=12,
                     scale=(1.0, 0.45, 1.0))
            _box(nm + "_visor%d%d" % (i, j), (hx, y - 0.3, hz + 0.5 - j * 0.36), (0.36, 0.22, 0.03), housing)
        if hz > z + 4:
            F.cylinder(nm + "_hang%d" % i, (hx, y, z + 5.75), r=0.03, depth=0.3, m=pole, verts=8)


def hydrant(nm, x, y, z):
    red = _mat("hydrant", color="#D62828", rough=0.35, coat=0.6, bump=0.05)
    F.cylinder(nm + "_b", (x, y, z + 0.35), r=0.13, depth=0.7, m=red, verts=24, bevel=0.02)
    F.sphere(nm + "_t", (x, y, z + 0.72), 0.13, red, segs=24, rings=12)
    for a in (0, 180):
        F.cylinder(nm + "_n", (x + 0.13 * math.cos(R(a)), y, z + 0.5), r=0.055, depth=0.14, m=red, rot=(0, 90, 0), verts=16)


def trash_can(nm, loc, rot=(0, 0, 0)):
    g = _mat("bin", color="#2E7D4F", rough=0.4, coat=0.4, bump=0.05)
    lid = _mat("bin_lid", color="#25603D", rough=0.4, coat=0.4, bump=0.0)
    a = F.cylinder(nm + "_body", (0, 0, 0.5), r=0.32, depth=1.0, m=g, verts=32, bevel=0.03)
    b = F.cylinder(nm + "_lid", (0, 0, 1.04), r=0.35, depth=0.1, m=lid, verts=32, bevel=0.03)
    return _attach(_root(nm), [a, b], loc, rot)


def cup(nm, loc, rot=(0, 0, 0), col="#FFFFFF"):
    p = _mat("cup_" + col, color=col, rough=0.35, coat=0.3, bump=0.0)
    sl = _mat("cup_sleeve", color="#B07A45", rough=0.8, bump=0.1)
    lid = _mat("cup_lid", color="#2B2B2B", rough=0.4, bump=0.0)
    a = F.cone(nm + "_c", (0, 0, 0.08), r1=0.045, r2=0.06, depth=0.16, m=p, verts=32)
    b = F.cylinder(nm + "_s", (0, 0, 0.085), r=0.056, depth=0.06, m=sl, verts=32)
    c = F.cylinder(nm + "_l", (0, 0, 0.165), r=0.062, depth=0.015, m=lid, verts=32)
    return _attach(_root(nm), [a, b, c], loc, rot)


def ball(nm, loc, col="#FF7A29"):
    m = _mat("ball_" + col, color=col, rough=0.5, bump=0.3, bump_scale=300)
    return F.sphere(nm, loc, 0.12, m, segs=32, rings=16)


def bench(nm, x, y, z, side):
    wood = B.wood("bench_wood", "#B07A45", "#7A4E2D", scale=4.0, rough=0.5)
    iron = _mat("bench_iron", color="#1E2326", rough=0.5, metal=0.6, bump=0.0)
    for k in range(4):
        _box(nm + "_slat%d" % k, (x + side * (-0.18 + 0.12 * k), y, z + 0.46), (0.1, 1.8, 0.04), wood, bevel=0.01)
    _box(nm + "_back", (x + side * 0.28, y, z + 0.8), (0.04, 1.8, 0.36), wood, bevel=0.01)
    for sy in (-0.8, 0.8):
        _box(nm + "_leg", (x, y + sy, z + 0.23), (0.5, 0.06, 0.46), iron)


def awning_shop(nm, x, y0, y1, z, side, label, neon, night, power, rng):
    """Shopfront on a facade at x (side = +1 right side of the road, facing -x): glowing window, door, striped
    awning, sign with 3D letters (neon at night when powered)."""
    w = (y1 - y0)
    yc = (y0 + y1) / 2
    fx = x - side * 0.06
    lit = power
    inner = _emit("shop_in_" + ("n" if night else "d"), "#FFE2B0", 2.2 if night else 0.6) if lit else \
        _mat("shop_dark", color="#141821", rough=0.05, coat=1.0, bump=0.0)
    frame = _mat("shop_frame", color="#2B2F36", rough=0.4, bump=0.0, coat=0.3)
    _box(nm + "_frame", (fx, yc, z + 1.65), (0.1, w * 0.86, 2.7), frame, bevel=0.02)
    _box(nm + "_glass", (fx - side * 0.055, yc + w * 0.08, z + 1.55), (0.02, w * 0.56, 2.2), inner)
    _box(nm + "_door", (fx - side * 0.055, yc - w * 0.3, z + 1.25), (0.02, 0.95, 2.2),
         _mat("door", color="#3B2A20", rough=0.5, bump=0.1))
    a_m = stripe_mat(nm + "_awn", neon, "#FFFFFF", width=0.32, axis=1)
    aw = _box(nm + "_awning", (fx - side * 0.65, yc, z + 3.25), (1.35, w * 0.9, 0.06), a_m, rot=(0, -side * 22, 0))
    _box(nm + "_valance", (fx - side * 1.27, yc, z + 2.93), (0.03, w * 0.9, 0.28), a_m)
    board = _mat("signboard", color="#23262C", rough=0.4, bump=0.0, coat=0.4)
    _box(nm + "_board", (fx - side * 0.05, yc, z + 3.95), (0.12, w * 0.8, 0.85), board, bevel=0.03)
    if label:
        lm = _emit("neon_" + neon, neon, 9.0) if (night and power) else _mat("letters_" + neon, color=neon, rough=0.3,
                                                                              coat=0.5, bump=0.0)
        size = min(0.62, w * 0.8 / max(3, len(label)) * 1.55)
        t = F.text3d(label, (fx - side * 0.14, yc, z + 3.95), size=size, m=lm, extrude=0.04, bevel=0.006,
                     font=FONT_SIGN, rot=(90, 0, -90 * side))
        return t


def building(nm, x0, x1, y0, y1, h, mat, side, rng, roof_bits=True):
    _box(nm, ((x0 + x1) / 2, (y0 + y1) / 2, h / 2 - 3.0), (abs(x1 - x0), abs(y1 - y0), h + 6.0), mat)
    cap = _mat("cornice", color=TRIM, rough=0.6, bump=0.05)
    fx = x0 if side > 0 else x1
    _box(nm + "_cornice", ((x0 + x1) / 2 - side * 0.12, (y0 + y1) / 2, h + 0.15),
         (abs(x1 - x0) + 0.25, abs(y1 - y0) + 0.05, 0.3), cap)
    _box(nm + "_band", (fx - side * 0.08, (y0 + y1) / 2, 4.3), (0.16, abs(y1 - y0), 0.22), cap)
    if roof_bits and rng.random() < 0.35:
        tank = _mat("tank", color="#8A5A3B", rough=0.8, bump=0.4, bump_scale=30)
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        F.cylinder(nm + "_tank", (cx, cy, h + 2.2), r=1.1, depth=2.2, m=tank, verts=24)
        F.cone(nm + "_tankroof", (cx, cy, h + 3.6), r1=1.2, r2=0.05, depth=0.7, m=tank, verts=24)
        for a in range(4):
            F.cylinder(nm + "_leg", (cx + 0.8 * math.cos(a * 1.57), cy + 0.8 * math.sin(a * 1.57), h + 0.55), r=0.06,
                       depth=1.1, m=tank, verts=8)


# =============================================================== Max
def _max(ctx, loc, pose, expr, yaw=0.0, lean=(0.0, 0.0), look=(0.0, 0.0), head_tilt=0.0):
    try:
        from factory.scenes.character import build_max
        mx = build_max(ctx, outfit="hoodie", expr=expr, pose=pose, look=look, loc=tuple(loc), rot_z=yaw,
                       head_tilt=head_tilt)
        r = mx["root"]
        r.rotation_euler = (R(lean[0]), R(lean[1]), R(yaw))
        return mx
    except Exception as e:  # noqa
        print("street: build_max failed:", e)
        m = B.fabric("max_body", "#2E9BE6")
        F.sphere("max_body", (loc[0], loc[1], loc[2] + 0.7), 0.3, m, scale=(1, 0.7, 1.9))
        F.sphere("max_head", (loc[0], loc[1], loc[2] + 1.35), 0.17, B.pbr("max_head", "#E8B08C", rough=0.5))
        return None


def _phone(nm, loc, on=True):
    """Phone torch: small slab + point light (blackout shots)."""
    _box(nm, loc, (0.075, 0.012, 0.15), _mat("phone", color="#15171B", rough=0.2, coat=1.0, bump=0.0), bevel=0.008)
    if on:
        _box(nm + "_led", (loc[0], loc[1] - 0.008, loc[2] + 0.06), (0.012, 0.004, 0.012), _emit("led", "#FFFFFF", 60.0))
        p = B.point(nm + "_torch", (loc[0], loc[1] - 0.05, loc[2] + 0.06), energy=6.0, color="#F2F6FF", radius=0.01)
        _light_tag(p)


# =============================================================== close-up inserts
def sneaker(nm, loc, yaw, side, laces="tied", tilt=(0, 0), col_acc="#2E9BE6", jeans=True):
    """One sneaker (+ jeans leg) on the ground at loc, toe toward +Y before yaw. side = -1 left / +1 right."""
    up = _mat("sneaker", color="#F4F2EC", rough=0.45, bump=0.08, bump_scale=160, coat=0.15)
    acc = _mat("sneaker_acc_" + col_acc, color=col_acc, rough=0.4, bump=0.05, coat=0.2)
    sole = _mat("sneaker_sole", color="#EFE6D2", rough=0.55, bump=0.1, bump_scale=200)
    lace = _mat("lace", color="#FAFAF7", rough=0.6, bump=0.2, bump_scale=900, sheen=0.5)
    denim = B.fabric("denim", "#2A3552", sheen=0.3, weave=150, rough=0.75)
    p = []
    p.append(_box(nm + "_sole", (0, 0.01, 0.022), (0.112, 0.31, 0.044), sole, bevel=0.018))
    toe = F.sphere(nm + "_toe", (0, 0.085, 0.055), 1.0, up, segs=40, rings=20, scale=(0.055, 0.075, 0.042))
    heel = F.sphere(nm + "_heel", (0, -0.055, 0.085), 1.0, up, segs=40, rings=20, scale=(0.054, 0.09, 0.075))
    mid = F.sphere(nm + "_mid", (0, 0.02, 0.075), 1.0, up, segs=40, rings=20, scale=(0.056, 0.085, 0.058))
    p += [toe, heel, mid]
    p.append(F.sphere(nm + "_swoosh", (side * 0.004, -0.02, 0.07), 1.0, acc, segs=32, rings=16, scale=(0.058, 0.07, 0.028)))
    p.append(F.sphere(nm + "_cap", (0, 0.12, 0.04), 1.0, acc, segs=32, rings=16, scale=(0.05, 0.04, 0.022)))
    p.append(_box(nm + "_tongue", (0, 0.0, 0.135), (0.05, 0.06, 0.012), up, rot=(-28, 0, 0), bevel=0.006))
    # laces across the instep
    for i in range(4):
        yy = 0.055 - i * 0.022
        zz = 0.112 + i * 0.012
        p.append(F.cylinder(nm + "_lace%d" % i, (0, yy, zz), r=0.0045, depth=0.075, m=lace, rot=(0, 90, 0), verts=10))
    top = Vector((0, -0.012, 0.165))
    if laces == "tied":
        for s in (-1, 1):
            lp = F.torus(nm + "_loop", (s * 0.024, -0.01, 0.168), 0.022, 0.0045, lace, rot=(70, s * 25, s * 30),
                         maj_seg=32, min_seg=8)
            p.append(lp)
            p.append(_tube(nm + "_tail", [top, top + Vector((s * 0.025, 0.02, -0.03)), top + Vector((s * 0.035, 0.03, -0.075))],
                           0.0045, lace))
        p.append(F.sphere(nm + "_knot", (0, -0.01, 0.168), 0.008, lace, segs=12, rings=8))
    else:
        # untied: tails lying open on the ground, snaking away
        for s in (-1, 1):
            p.append(_tube(nm + "_loose", [top, top + Vector((s * 0.05, 0.01, -0.06)), Vector((s * 0.09, 0.03, 0.006)),
                                           Vector((s * 0.15, -0.04, 0.005)), Vector((s * 0.2, 0.02, 0.005))], 0.0045, lace))
    if jeans:
        p.append(F.cylinder(nm + "_cuff", (0, -0.045, 0.23), r=0.07, depth=0.12, m=denim, verts=32))
        p.append(F.cylinder(nm + "_leg", (0, -0.06, 0.62), r=0.075, depth=0.7, m=denim, verts=32))
        p.append(F.sphere(nm + "_ankle", (0, -0.045, 0.165), 0.05, B.fabric("sock", "#ECE8DF", sheen=0.5), segs=24, rings=12))
    return _attach(_root(nm), p, loc, (tilt[0], tilt[1], yaw))


def sign_clamp(nm, loc, loose):
    """Street-sign post with a parking sign held by two band clamps and hex bolts. loose = bolts backing out."""
    steel = _mat("galv", color="#B8BEC6", rough=0.32, metal=1.0, bump=0.15, bump_scale=600, rough_var=0.2)
    zinc = _mat("bolt", color="#D7DCE2", rough=0.22, metal=1.0, bump=0.05, bump_scale=900)
    blue = _mat("signblue", color="#1E5FC8", rough=0.3, coat=0.5, bump=0.02)
    white = _mat("signwhite", color="#F5F7FA", rough=0.3, bump=0.0)
    x, y, z = loc
    F.cylinder(nm + "_post", (x, y, z + 1.6), r=0.04, depth=3.2, m=steel, verts=32)
    plate_rot = (0, -24, 0) if loose else (0, 0, 0)
    pz = z + 2.0 - (0.09 if loose else 0.0)
    pl = _box(nm + "_plate", (x, y - 0.05, pz), (0.46, 0.012, 0.6), blue, bevel=0.03, rot=plate_rot)
    F.text3d("P", (x, y - 0.06, pz), size=0.42, m=white, extrude=0.003, bevel=0.0, font=FONT_SIGN, rot=(90, plate_rot[1], 0))
    for k, cz in enumerate((z + 1.82, z + 2.18)):
        F.torus(nm + "_band%d" % k, (x, y, cz), 0.047, 0.008, steel, rot=(0, 0, 0), maj_seg=48, min_seg=10)
        _box(nm + "_ear%d" % k, (x, y - 0.035, cz), (0.07, 0.03, 0.03), steel, bevel=0.004)
        for s in (-1, 1):
            out = 0.0
            tilt = 0.0
            if loose:
                if k == 1 and s > 0:
                    continue                      # this one already fell out (see below)
                out = (0.045, 0.0)[k] if s > 0 else (0.03, 0.05)[k]
                tilt = (14, -10)[k] * s
            bx = x + s * 0.03
            by = y - 0.06 - out
            # hex head + washer + threaded shank sticking out
            F.cylinder(nm + "_head%d%d" % (k, s), (bx, by - 0.006, cz), r=0.011, depth=0.009, m=zinc, rot=(90, tilt, 30),
                       verts=6, bevel=0.0015)
            F.torus(nm + "_washer%d%d" % (k, s), (bx, by + 0.001, cz), 0.011, 0.0022, zinc, rot=(90, tilt, 0),
                    maj_seg=24, min_seg=8)
            if out > 0.004:
                n_thr = int(out / 0.0025)
                for t in range(n_thr):
                    F.torus(nm + "_thr%d%d%d" % (k, s, t), (bx, by + 0.004 + t * 0.0025, cz), 0.0055, 0.0011, zinc,
                            rot=(90, tilt, 0), maj_seg=16, min_seg=6)
    if loose:
        # a nut that slipped off, mid-air, and one already on the pavement
        nut = zinc
        F.cylinder(nm + "_nutfly", (x + 0.06, y - 0.12, z + 1.55), r=0.012, depth=0.009, m=nut, rot=(60, 20, 0), verts=6,
                   bevel=0.0015)
        # the bolt that fell out, tumbling past the clamp
        bx, bz = x + 0.07, z + 1.98
        F.cylinder(nm + "_fallhead", (bx, y - 0.1, bz + 0.03), r=0.011, depth=0.009, m=nut, rot=(35, 50, 0), verts=6,
                   bevel=0.0015)
        sh_ = F.cylinder(nm + "_fallshank", (bx + 0.012, y - 0.1, bz + 0.012), r=0.0055, depth=0.045, m=nut, rot=(35, 50, 0),
                         verts=16)
        F.cylinder(nm + "_nutfloor", (x + 0.1, y - 0.18, z + 0.005), r=0.012, depth=0.009, m=nut, rot=(0, 0, 18), verts=6)
    return pl


# =============================================================== the city
def _ground(gz, slick, night, x_side=8.5, y0=-40.0, y1=230.0, cross=(26.0, 36.0), slope=False):
    road = asphalt_mat(slick, night)
    _strip("road", -4.5, 4.5, y0, y1, gz, road, ny=60)
    # cross street
    cz = gz((cross[0] + cross[1]) / 2)
    _mesh("cross_road", [(-260, cross[0], cz), (260, cross[0], cz), (260, cross[1], cz), (-260, cross[1], cz)],
          [(0, 1, 2, 3)], road)
    pav = paving_mat()
    curb = _mat("curb", color="#B9B3A6", rough=0.8, bump=0.2)
    for s in (-1, 1):
        for (a, b) in ((y0, cross[0]), (cross[1], y1)):
            xa, xb = (4.5, x_side + 0.2) if s > 0 else (-x_side - 0.2, -4.5)
            _strip("sidewalk", xa, xb, a, b, gz, pav, dz=0.15, ny=30)
            xc = 4.5 * s
            vs, fs = [], []
            n = 30
            for j in range(n + 1):
                y = a + (b - a) * j / n
                vs += [(xc, y, gz(y)), (xc, y, gz(y) + 0.15)]
                if j:
                    k = 2 * (j - 1)
                    fs.append((k, k + 2, k + 3, k + 1))
            _mesh("curb", vs, fs, curb)
    # markings
    yel = _mat("paint_yellow", color="#F2C230", rough=0.55, bump=0.0)
    wht = _mat("paint_white", color="#F4F4EE", rough=0.55, bump=0.0)
    for (a, b) in ((y0, cross[0] - 4.0), (cross[1] + 4.0, y1)):
        for xo in (-0.09, 0.09):
            _strip("center", xo - 0.05, xo + 0.05, a, b, gz, yel, dz=0.006, ny=30)
        for s in (-1, 1):
            _strip("edge", s * 3.3 - 0.06, s * 3.3 + 0.06, a, b, gz, wht, dz=0.006, ny=30)
    for cy in (cross[0] - 2.2, cross[1] + 2.2):
        for i in range(-7, 8):
            xx = i * 0.6
            _strip("zebra", xx - 0.2, xx + 0.2, cy - 1.4, cy + 1.4, gz, wht, dz=0.006, ny=2)
    man = _mat("manhole", color="#3B3D40", rough=0.35, metal=0.8, bump=0.5, bump_scale=30)
    for (mx_, my) in ((1.6, 9.0), (-1.4, 44.0)):
        F.cylinder("manhole", (mx_, my, gz(my) + 0.004), r=0.4, depth=0.008, m=man, verts=40)


def _city_block(ctx, gz, night, power, rng, x_side=8.5, y0=-40.0, y1=230.0, cross=(26.0, 36.0), shops=True):
    lit = 0.0
    if night:
        lit = 0.42 if power else 0.003     # power off: only a few battery lamps / phones
    mats = [facade_mat("facade%d" % i, WALLS[i], lit=lit, seed=i * 3.7) for i in range(len(WALLS))]
    order = list(range(len(WALLS)))
    rng.shuffle(order)
    k = 0
    shop_i = 0
    shop_order = list(range(len(SHOPS)))
    rng.shuffle(shop_order)
    for side in (1, -1):
        for (a, b) in ((y0, cross[0]), (cross[1], y1)):
            y = a
            while y < b - 2.0:
                w = min(rng.uniform(7.5, 13.0), b - y)
                h = rng.choice([9.5, 12.7, 15.9, 19.1, 22.3]) + (6.4 if y > 60 else 0.0)
                yc = y + w / 2
                base = gz(yc) if gz(0) == 0 and gz(100) == 0 else min(gz(y), gz(y + w))
                x0, x1 = (x_side, x_side + 14.0) if side > 0 else (-x_side - 14.0, -x_side)
                mat = mats[order[k % len(order)]]
                k += 1
                obj_h = h
                bld = F.cube("bld", ((x0 + x1) / 2, yc, base + obj_h / 2 - 3.0), (14.0, w - 0.02, obj_h + 6.0), mat)
                cap = _mat("cornice", color=TRIM, rough=0.6, bump=0.05)
                fx = x0 if side > 0 else x1
                _box("cornice", ((x0 + x1) / 2 - side * 0.15, yc, base + obj_h + 0.15), (14.3, w + 0.04, 0.3), cap)
                _box("band", (fx - side * 0.08, yc, base + 4.3), (0.16, w - 0.02, 0.22), cap)
                if rng.random() < 0.3 and h > 12:
                    tank = _mat("tank", color="#8A5A3B", rough=0.8, bump=0.4, bump_scale=30)
                    cx_ = (x0 + x1) / 2
                    F.cylinder("tank", (cx_, yc, base + obj_h + 2.2), r=1.1, depth=2.2, m=tank, verts=24)
                    F.cone("tankroof", (cx_, yc, base + obj_h + 3.6), r1=1.2, r2=0.05, depth=0.7, m=tank, verts=24)
                if shops and -10 < y < 70 and w > 6.5:
                    label, neon = SHOPS[shop_order[shop_i % len(SHOPS)]]
                    shop_i += 1
                    awning_shop("shop%d" % shop_i, fx, y + 0.4, y + w - 0.4, base, side, label, neon, night, power, rng)
                y += w
    # far skyline towers closing the street
    tower_m = [facade_mat("tower%d" % i, c, lit=lit * 0.8, cell=(1.6, 3.4), win=(0.78, 0.72), glass="#2D4F78",
                          seed=10 + i, trim="#DCE6F0") for i, c in enumerate(("#9DB6CF", "#C7D3DD", "#7F9CB8"))]
    for i in range(16):
        tx = rng.uniform(-70, 70)
        ty = y1 + 10 + rng.uniform(0, 120)
        th = rng.uniform(45, 120)
        tw = rng.uniform(14, 26)
        F.cube("tower", (tx, ty, gz(min(ty, y1)) + th / 2 - 5), (tw, tw, th + 10), tower_m[i % 3])


def _street_furniture(ctx, gz, night, power, rng, slick, grav0, cross=(26.0, 36.0)):
    for s in (-1, 1):
        for y in (-12.0, 6.0, 20.0, 42.0, 60.0, 78.0, 96.0):
            street_lamp("lamp", s * 5.0, y + (4.0 if s < 0 else 0.0), gz(y), s, power and night, night)
        for y in (0.0, 13.0, 47.0, 66.0, 85.0, 104.0):
            tree("tree", (s * 6.7, y + (6.0 if s < 0 else 0.0), gz(y) + 0.15), rng, night)
    sig_state = "red" if night else "green"
    traffic_light("sigA", 5.2, cross[0] - 0.4, gz(cross[0]), 6.2, sig_state, power)
    traffic_light("sigB", -5.2, cross[1] + 0.4, gz(cross[1]), -6.2, sig_state, power)
    hydrant("hydrant", 5.15, 11.0, gz(11.0) + 0.15)
    bench("bench", 7.4, 16.0, gz(16.0) + 0.15, 1)
    mail = _mat("mailbox", color="#2856C8", rough=0.35, coat=0.6, bump=0.03)
    _box("mailbox", (-5.2, 14.0, gz(14.0) + 0.75), (0.5, 0.5, 1.0), mail, bevel=0.08)


# =============================================================== skyline (night rooftop)
def _skyline(ctx, power, rng, max_mode, expr, focus):
    H0 = 24.0
    lit = 0.4 if power else 0.002
    mats = [facade_mat("sky_fac%d" % i, c, lit=lit, lit_k=5.0, seed=i * 5.1, cell=(2.4, 3.2), win=(0.6, 0.6))
            for i, c in enumerate(("#6E7FA6", "#A07C90", "#7E9C8C", "#B08A6A", "#8C86B8", "#5E8AA8"))]
    glass_t = [facade_mat("sky_tow%d" % i, c, lit=lit * 0.9, cell=(1.5, 3.4), win=(0.8, 0.75),
                          glass="#22344F", seed=20 + i, trim="#B9C6D6", lit_k=5.5) for i, c in enumerate(("#8FA6C2", "#B7C3D0"))]
    road = _mat("sky_road", color="#1E2127", rough=0.7, bump=0.0)
    B.plane("city_ground", (0, 600, 0), 2400, road)
    # our roof
    roof = _mat("roof_deck", color="#5B5F66", rough=0.85, bump=0.4, bump_scale=8)
    _box("our_bld", (0, -4, H0 / 2), (16, 20, H0), mats[0])
    _box("roof", (0, -4, H0 + 0.05), (16.2, 20.2, 0.1), roof)
    par = _mat("parapet", color="#C9C1B2", rough=0.8, bump=0.2)
    _box("parapet", (0, 5.9, H0 + 0.55), (16.2, 0.3, 1.0), par)
    rail = _mat("rail", color="#2A2E33", rough=0.4, metal=0.7, bump=0.0)
    F.cylinder("rail", (0, 5.9, H0 + 1.25), r=0.03, depth=16, m=rail, rot=(0, 90, 0), verts=12)
    for i in range(-7, 8):
        F.cylinder("rail_post", (i * 1.1, 5.9, H0 + 1.15), r=0.02, depth=0.3, m=rail, verts=8)
    # roof clutter: AC units + a vent, string lights only when powered
    acm = _mat("ac", color="#B9BDC2", rough=0.4, metal=0.3, bump=0.1)
    for (ax, ay) in ((-5.5, 2.0), (-4.0, -1.5), (5.8, -3.0)):
        _box("ac", (ax, ay, H0 + 0.55), (1.2, 1.0, 1.0), acm, bevel=0.04)
    # city grid: blocks of 60 m, streets 18 m, downtown peak around (0, 380)
    lamps, carw, carr = [], [], []
    for gx in range(-9, 10):
        for gy in range(0, 12):
            bx, by = gx * 78.0, 60.0 + gy * 78.0
            dt = math.hypot(bx * 0.8, by - 380.0)
            hmax = 22 + 150 * math.exp(-(dt / 210.0) ** 2)
            for (ox, oy, w, d) in ((-15, -15, 28, 28), (15, -15, 28, 28), (-15, 15, 28, 28), (15, 15, 28, 28)):
                if rng.random() < 0.15:
                    continue
                h = rng.uniform(0.45, 1.0) * hmax
                m = glass_t[rng.randrange(2)] if h > 70 else mats[rng.randrange(len(mats))]
                F.cube("cb", (bx + ox, by + oy, h / 2), (w * rng.uniform(0.75, 0.95), d * rng.uniform(0.75, 0.95), h), m)
            # street lights + traffic on the street in front of each block
            for t in range(4):
                y_ = by - 39 + t * 19.5
                lamps.append((bx - 39 + 7.5, y_, 7.0))
                lamps.append((bx + 39 - 7.5, y_, 7.0))
            for t in range(3):
                x_ = bx - 30 + t * 22
                lamps.append((x_, by - 39 + 7.5, 7.0))
            if rng.random() < 0.7:
                cy_ = by + rng.uniform(-30, 30)
                carw.append((bx - 39 - 2.5, cy_, 0.8))
                carw.append((bx - 39 - 1.0, cy_, 0.8))
                carr.append((bx - 39 + 2.5, cy_ + 8, 0.8))
                carr.append((bx - 39 + 1.0, cy_ + 8, 0.8))
    if power:
        _cubes_mesh("street_lights", lamps, 0.55, _emit("sky_lamp", "#FFC27A", 14.0))
    _cubes_mesh("car_heads", carw, 0.35, _emit("sky_carw", "#FFF4DC", 20.0))
    _cubes_mesh("car_tails", carr, 0.3, _emit("sky_carr", "#FF2A1A", 14.0))
    # elevated train across the view (stopped, dark when the power is off)
    via = _mat("viaduct", color="#4A4E55", rough=0.7, bump=0.1)
    _box("viaduct", (0, 26, 15.0), (1400, 7.0, 1.4), via)
    for i in range(-18, 19):
        _box("pier", (i * 38.0, 26, 7.2), (2.0, 3.0, 14.4), via)
    tbody = _mat("train", color="#D8DDE3", rough=0.3, metal=0.4, bump=0.0, coat=0.6)
    twin = _emit("train_win", "#FFE9C2", 8.0) if power else _emit("train_win_emerg", "#BFD6FF", 0.7)
    for c in range(6):
        cx = -40 + c * 21.0
        _box("train", (cx, 26, 18.0), (20.0, 3.2, 3.6), tbody, bevel=0.4)
        for w_ in range(7):
            _box("train_win", (cx - 7.8 + w_ * 2.6, 24.38, 18.6), (1.8, 0.05, 1.0), twin)
    # sky + moon
    if power:
        B.world_gradient(top="#0A1230", bottom="#4A2E3E", strength=1.0, stars=0.35, seed=7.0)
    else:
        B.world_gradient(top="#050A1E", bottom="#1F3166", strength=1.0, stars=2.2, seed=7.0)   # moonlit horizon: dark towers read as silhouettes
    moon = F.sphere("moon", (-260, 1600, 420), 34.0, _emit("moon_disc", "#F4F1E6", 6.0), segs=48, rings=24)
    ms = B.sun("moonlight", (0, 0, 0), 0.18 if power else 0.55, "#9DB6FF", 1.0)
    ms.rotation_euler = Vector((-0.25, 1.0, 0.55)).normalized().to_track_quat('Z', 'Y').to_euler()
    # Max on the roof, facing camera, city behind him
    subj = Vector((0.6, 3.2, H0 + 1.15))
    if max_mode not in (None, "none"):
        e = expr or ("awe" if power else "worried")
        mx = _max(ctx, (0.65, 3.4, H0 + 0.1), "stand", e, yaw=-18.0)
        if not power:
            _phone("phone", (0.98, 3.05, H0 + 1.05), on=True)
        key = B.area("max_key", (-1.8, -0.6, H0 + 2.6), tuple(subj), 120 if power else 45,
                     "#FFD7A8" if power else "#9DB6FF", 1.2)
        rim = B.area("max_rim", (2.6, 6.8, H0 + 2.4), tuple(subj), 260 if power else 90,
                     "#FFB36B" if power else "#7FA0FF", 1.0)
        for l_ in (key, rim):
            _light_tag(l_)
        cam, tgt = B.camera((-0.25, 0.3, H0 + 1.45), (0.3, 3.4, H0 + 1.5), lens=30, fstop=4.0, focus=tuple(subj))
        move = 0.5
    else:
        subj = Vector((0, 300, 40))
        cam, tgt = B.camera((0.0, 4.5, H0 + 1.7), (0.0, 300, 22.0), lens=30, fstop=None)
        move = 0.8
    glare = {"kind": "Fog Glow", "strength": 0.55 if power else 0.4, "threshold": 1.0, "size": 0.7}
    return {"camera": cam, "target": tgt, "subject": tuple(subj), "move_scale": move, "glare": glare,
            "jitter_scale": 0.25, "light_jitter_scale": 0.0, "exposure": -0.1 if power else 1.1}


def _day_sky(strength=1.15):
    """Saturated cartoon sky: deep blue overhead, bright cyan at the horizon. The ramp is squeezed into the low
    elevations a vertical street shot actually sees (the old gradient read pale grey-blue there)."""
    w, nt, o = B._world()
    tc = B.N(nt, "ShaderNodeTexCoord", (-900, 300))
    sep = B.N(nt, "ShaderNodeSeparateXYZ", (-700, 300))
    nt.links.new(tc.outputs["Generated"], sep.inputs[0])
    mr = B.N(nt, "ShaderNodeMapRange", (-500, 300), From_Min=-0.02, From_Max=0.45)
    nt.links.new(sep.outputs["Z"], mr.inputs["Value"])
    cr = B.N(nt, "ShaderNodeValToRGB", (-300, 300))
    els = cr.color_ramp.elements
    els[0].position, els[0].color = 0.0, B.rgba("#A9DDFF")
    els[1].position, els[1].color = 1.0, B.rgba("#1A5FE8")
    mid = els.new(0.35)
    mid.color = B.rgba("#4FA6FF")
    nt.links.new(mr.outputs[0], cr.inputs["Fac"])
    bg = B.N(nt, "ShaderNodeBackground", (100, 300), Strength=strength)
    nt.links.new(cr.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs[0], o.inputs["Surface"])
    return w


# =============================================================== entry point
def street(ctx, time="day", friction="normal", gravity="normal", power="on", view="street", max="none",
           focus="none", expr=None, shot="full"):
    _MC.clear()
    rng = ctx.rng
    night = str(time).lower() == "night"
    power = _on(power)
    slick = _zero(friction)
    grav0 = _zero(gravity)
    max_mode = (max or "none") if max not in (True, False) else ("stand" if max else "none")
    focus = focus or "none"
    view = view or "street"
    if view == "skyline":
        return _skyline(ctx, power, rng, max_mode, expr, focus)

    slope_deg = 13.0 if view == "slope" else 0.0
    ts = math.tan(R(slope_deg))
    gz = (lambda y: -ts * (y - 2.0)) if slope_deg else (lambda y: 0.0)

    import time as _t
    t0 = _t.time()
    _ground(gz, slick, night)
    t1 = _t.time()
    _city_block(ctx, gz, night, power, rng)
    t2 = _t.time()
    _street_furniture(ctx, gz, night, power, rng, slick, grav0)
    t3 = _t.time()
    print("street timing: ground %.1fs city %.1fs furniture %.1fs" % (t1 - t0, t2 - t1, t3 - t2))

    # ---------------------------------------------------------------- cars
    lights = night
    cars = []
    pitch = -slope_deg
    if not slick and not grav0:
        layout = [(3.55, 13.0, 0), (3.55, 19.5, 0), (-3.55, 10.0, 180), (-3.55, 17.0, 180),
                  (-1.75, 31.0, 180), (1.75, 45.0, 0), (1.75, 62.0, 0), (-1.75, 80.0, 180)]
        if night and focus == "car":
            layout[4] = (-1.75, 22.6, 180)      # nose at the stop line under the dead signal
            layout[7] = (9.5, 29.4, 90)         # cross traffic nosing into the junction
        lifts = [0.0] * len(layout)
        tilts = [(0, 0)] * len(layout)
    elif slick:
        layout = [(2.4, 12.5, 38), (3.4, 19.5, -12), (-2.6, 10.5, 124), (-3.3, 17.5, 196),
                  (0.6, 30.0, 262), (1.9, 46.0, 18), (-0.8, 62.0, 150), (-1.75, 80.0, 180)]
        lifts = [0.0] * len(layout)
        tilts = [(0, 0)] * len(layout)
    else:
        layout = [(3.55, 13.0, 4), (3.55, 19.5, -6), (-3.55, 10.0, 176), (-3.55, 17.0, 188),
                  (-1.75, 31.0, 172), (1.75, 45.0, 8), (1.75, 62.0, 0), (-1.75, 80.0, 180)]
        lifts = [0.34, 0.22, 0.4, 0.28, 0.3, 0.36, 0.25, 0.3]
        tilts = [(4, -3), (-3, 2), (2, 5), (-4, -2), (3, 3), (-2, -4), (2, 2), (-3, 1)]
    kinds = ["sedan", "sedan", "taxi", "van", "sedan", "taxi", "sedan", "sedan"]
    cols = list(CAR_COLS)
    rng.shuffle(cols)
    if focus == "car":
        # the hero car of a car close-up gets a loud colour (a shuffled navy one disappeared into the asphalt)
        hero, hc = (4, "#F5C518") if night else (0, "#E63B3B")
        j = cols.index(hc)
        cols[hero % len(cols)], cols[j] = cols[j], cols[hero % len(cols)]
    for i, (x, y, yaw) in enumerate(layout):
        z = gz(y)
        moving = i >= 4 or slick or grav0
        beams = night and moving and i in (4, 7) and focus not in ("shoe", "knot", "screw") and view != "slope"
        cars.append(car("car%d" % i, (x, y, z), yaw, cols[i % len(cols)], kind=kinds[i], lights=lights and moving,
                        lift=lifts[i], roll=tilts[i][0], pitch=pitch + tilts[i][1], beams=beams))

    print("street timing: cars %.1fs" % (_t.time() - t3))
    t4 = _t.time()
    # ---------------------------------------------------------------- loose things
    if slick:
        trash_can("bin_slide", (-2.1, 9.2, gz(9.2) + 0.32), (90, 0, 35))
        cup("cup_slide", (-0.9, 7.6, gz(7.6) + 0.06), (90, 0, 70))
        ball("ball", (-1.6, 12.0, gz(12.0) + 0.12))
    elif grav0:
        trash_can("bin_float", (2.1, 8.8, gz(8.8) + 0.38), (8, -6, 20))
        cup("cup_float", (-0.8, 5.2, gz(5.2) + 0.92), (24, 12, 40), col="#FFFFFF")
        cup("cup_float2", (1.1, 4.6, gz(4.6) + 1.12), (-30, 8, 10), col="#E94F64")
        ball("ball", (-1.3, 7.2, gz(7.2) + 0.42))
        wm = B.glass("float_water", "#DDF2FF", rough=0.0, ior=1.333)
        for i in range(9):
            F.sphere("blob%d" % i, (rng.uniform(-2.2, -1.2), rng.uniform(8.0, 9.6), rng.uniform(0.12, 0.45)),
                     rng.uniform(0.02, 0.06), wm, segs=24, rings=12)
    else:
        trash_can("bin", (5.6, 8.6, gz(8.6) + 0.15), (0, 0, 0))

    # ---------------------------------------------------------------- Max
    MY = 6.0
    mz = gz(MY)
    subj = Vector((0, MY, mz + 1.0))
    mx = None
    pose_lean = (0.0, 0.0)
    if max_mode not in ("none", None) and focus not in ("shoe", "knot", "screw"):
        if max_mode == "slip":
            e = expr or "shock"
            pose_lean = (-14.0 - slope_deg, 8.0)
            mx = _max(ctx, (0.0, MY, mz + 0.06), "slip", e, yaw=12.0, lean=pose_lean)
            subj = Vector((0, MY, mz + 1.0))
        elif max_mode == "float":
            e = expr or "awe"
            mx = _max(ctx, (0.0, MY, mz + 0.4), "float", e, yaw=0.0, lean=(4.0, 0.0))
            subj = Vector((0, MY, mz + 1.25))
        elif max_mode == "flat":
            e = expr or "tired"
            mx = _max(ctx, (0.0, MY, mz + 0.12), "lie", e, yaw=0.0)
            subj = Vector((0, MY + 0.6, mz + 0.2))
        else:
            e = expr or ("worried" if (night and not power) else "neutral")
            mx = _max(ctx, (0.0, MY, mz), "stand", e, yaw=0.0)
            subj = Vector((0, MY, mz + 1.0))
        if night and not power and max_mode in ("stand", "float"):
            _phone("phone", (0.32, MY - 0.22, mz + 1.05))

    print("street timing: loose+max %.1fs" % (_t.time() - t4))
    # ---------------------------------------------------------------- lighting
    if night:
        if power:
            B.world_gradient(top="#0B1433", bottom="#3A2A44", strength=1.0, stars=0.4, seed=4.0)
            mo = B.sun("moonlight", (0, 0, 0), 0.12, "#8FA8FF", 1.0)
            expo = 0.35
        else:
            B.world_gradient(top="#060B1E", bottom="#0C1634", strength=1.0, stars=2.0, seed=4.0)
            mo = B.sun("moonlight", (0, 0, 0), 0.55, "#8FA8FF", 1.0)
            expo = 1.2
        mo.rotation_euler = Vector((-0.45, -0.35, 0.82)).normalized().to_track_quat('Z', 'Y').to_euler()
        moon = F.sphere("moon", (-90, 420, 160), 9.0, _emit("moon_disc", "#F4F1E6", 6.0), segs=48, rings=24)
    else:
        sun_dir = Vector((-0.25, -0.55, 0.85)).normalized()  # high, behind-left of camera: Max's face lit, building shadows fall down the street instead of across it
        _day_sky(1.15)
        s = B.sun("sun", (0, 0, 0), 4.2, "#FFF0D8", 1.6)
        s.rotation_euler = sun_dir.to_track_quat('Z', 'Y').to_euler()
        expo = -0.1
        # cartoon clouds: most of them in the strip of sky the street canyon leaves open
        cl = _mat("cloud", color="#FFFFFF", rough=0.9, bump=0.0, sss=0.3, emission="#FFFFFF", emit=0.6)
        spots = [(rng.uniform(-70, 70), rng.uniform(300, 420), rng.uniform(45, 95)) for _ in range(4)]
        spots += [(rng.uniform(-160, 160), rng.uniform(420, 600), rng.uniform(70, 150)) for _ in range(4)]
        for i, c in enumerate(spots):
            for k in range(5):
                o = F.ico("cloud%d_%d" % (i, k), (c[0] + rng.uniform(-22, 22), c[1] + rng.uniform(-6, 6), c[2] + rng.uniform(-4, 6)),
                          rng.uniform(9, 16), cl, subdiv=3)
                o.scale = (1.3, 0.7, 0.8)

    # ---------------------------------------------------------------- framing
    fstop = 4.0
    move = 0.6
    if focus == "car":
        # the most telling car: skewed (zero friction), hovering (zero gravity), at a dead junction (night)
        if night:
            # low under the dead signal, the waiting car below it; the moon sits right behind the signal head so
            # it reads as a black silhouette at phone size (from further back it was a speck in an empty sky)
            cam_p, tgt_p, lens = (2.2, 17.0, 1.2), (0.9, 25.6, 3.7), 24
            subj = Vector((1.2, 25.0, 3.0))
            fstop = 5.6
            head = Vector((2.41, 25.6, 5.0))
            md = (head - Vector(cam_p)).normalized()
            moon.location = Vector(cam_p) + md * 700.0 + Vector((-14.0, 0.0, 9.0))
            moon.scale = (2.4, 2.4, 2.4)
            sl = B.area("signal_rim", (3.5, 31.0, 7.5), (0.0, 25.6, 5.0), 160 if not power else 40, "#8FB0FF", 2.0)
            _light_tag(sl)
        elif grav0:
            cam_p, tgt_p, lens = (1.4, 5.6, 0.38), (3.3, 13.0, 0.75), 30
            subj = Vector((3.55, 13.0, 0.9))
        elif slick:
            cam_p, tgt_p, lens = (-0.6, 4.8, 1.05), (2.0, 12.6, 0.7), 32
            subj = Vector((2.4, 12.5, 0.8))
        else:
            cam_p, tgt_p, lens = (0.8, 5.0, 1.0), (3.2, 13.0, 0.8), 32
            subj = Vector((3.55, 13.0, 0.8))
        cam, tgt = B.camera(cam_p, tgt_p, lens=lens, fstop=fstop, focus=tuple(subj))
    elif focus in ("shoe", "knot"):
        pose = "slip" if (slick and focus == "shoe") else "stand"
        e = expr or ("shock" if pose == "slip" else "neutral")
        _max(ctx, (0.0, MY, mz + (0.04 if pose == "slip" else 0.0)), pose, e, yaw=10.0 if pose == "slip" else 0.0,
             lean=(-9.0, 5.0) if pose == "slip" else (0.0, 0.0))
        bpy.context.view_layer.update()
        shoes = sorted([o for o in bpy.data.objects if o.name.startswith("Max_shoe")],
                       key=lambda o: o.matrix_world.translation.x)
        lace = _mat("lace", color="#FAFAF7", rough=0.6, bump=0.2, bump_scale=900, sheen=0.5)
        foc = Vector((0.0, MY - 0.08, mz + 0.08))
        for si, sh in enumerate(shoes):
            M_ = sh.matrix_world
            P_ = lambda x, y: M_ @ Vector((x, y, math.sqrt(abs(1.0 - x * x - y * y)) * 1.04))   # (`max` is a param)
            for v in (-0.3, -0.48, -0.64):
                _tube("lace_bar", [P_(-0.42, v), P_(0.0, v - 0.03), P_(0.42, v)], 0.0042, lace, res=8)
            if focus == "knot":
                s_ = -1 if si == 0 else 1
                top = P_(0.0, -0.3)
                g = mz + 0.005
                _tube("lace_loose", [top, top + Vector((s_ * 0.03, -0.05, -0.03)), Vector((top.x + s_ * 0.07, top.y - 0.12, g)),
                                     Vector((top.x + s_ * 0.13, top.y - 0.2, g)), Vector((top.x + s_ * 0.1, top.y - 0.3, g))],
                      0.0042, lace)
                _tube("lace_loose", [top, top + Vector((-s_ * 0.02, -0.06, -0.02)), Vector((top.x - s_ * 0.02, top.y - 0.14, g)),
                                     Vector((top.x + s_ * 0.04, top.y - 0.24, g))], 0.0042, lace)
            if si == 1:
                foc = P_(0.0, -0.4)
        tgtz = mz + (0.16 if pose == "slip" else 0.1)
        cam, tgt = B.camera((0.32, MY - 1.15, mz + 0.2), (0.02, MY - 0.05, tgtz), lens=40, fstop=2.8, focus=tuple(foc))
        subj = Vector((0.0, MY - 0.05, tgtz))
        k_ = B.area("shoe_key", (-0.9, MY - 1.3, mz + 0.9), (0, MY, mz + 0.1), 50 if not night else 16, "#FFF1DE", 0.8)
        _light_tag(k_)
        move = 0.15
    elif focus == "screw":
        px, py = 4.95, 7.0
        pz = gz(py) + 0.15
        sign_clamp("sign", (px, py, pz), loose=slick)
        cz = pz + 1.82
        # tight macro: the backing-out bolts fill the frame instead of the sign plate
        cam, tgt = B.camera((px - 0.34, py - 0.40, cz + 0.07), (px + 0.03, py - 0.07, cz + 0.07), lens=60, fstop=3.2,
                            focus=(px, py - 0.09, cz + 0.05))
        subj = Vector((px, py - 0.06, cz + 0.1))
        k_ = B.area("macro_key", (px - 0.7, py - 0.6, cz + 0.6), (px, py, cz), 25, "#FFF3E0", 0.5)
        _light_tag(k_)
        move = 0.12
    elif mx is not None or max_mode not in ("none", None):
        # Max fills more of the frame and the street behind him softens, so he reads at phone size
        H = {"full": (3.3, 38, 2.8), "medium": (2.3, 45, 2.4), "bust": (1.45, 55, 2.0)}.get(shot, (3.3, 38, 2.8))
        dist, lens, fstop = H
        if max_mode == "flat":
            cam_p = (0.5, MY - 1.6, mz + 2.4)
            tgt_p = (0.0, MY + 0.5, mz + 0.2)
            lens, fstop = 32, 4.0
        else:
            ez = subj.z + (0.3 if shot == "bust" else 0.0)
            if shot == "bust":
                ez = (mz + (1.71 if max_mode == "float" else 1.31))
            cam_p = (0.35 * dist / 4.4 + 0.1, MY - dist, (mz + 0.95 if shot == "full" else ez + 0.02))
            if view == "slope":
                cam_p = (0.7, MY - dist, gz(MY - dist) + 1.25)
                tgt_p = (0.0, MY + 12.0, gz(MY - dist) + 0.2)
            if view != "slope":
                tgt_p = (0.0, MY, ez if shot == "bust" else subj.z - (0.05 if shot == "full" else -0.15))
        foc = (0.0, MY - 0.05, (mz + (1.71 if max_mode == "float" else 1.31)))
        cam, tgt = B.camera(cam_p, tgt_p, lens=lens, fstop=fstop, focus=foc)
        # face fill so Max reads at phone size in every light
        if night:
            fcol, fe = ("#FFD9B0", 40) if power else ("#AFC4FF", 16)
        else:
            fcol, fe = ("#FFF1E0", 70)
        f_ = B.area("max_fill", (cam_p[0] - 1.2, cam_p[1] + 0.4, cam_p[2] + 1.0), tuple(foc), fe, fcol, 1.4)
        _light_tag(f_)
        if night:
            r_ = B.area("max_rim", (1.6, MY + 2.4, mz + 2.4), tuple(foc), 140 if power else 50,
                        "#FFB36B" if power else "#7FA0FF", 1.0)
        else:
            # warm back light: a bright edge on hair and shoulders separates Max from the busy street
            r_ = B.area("max_rim", (1.9, MY + 2.2, mz + 2.7), tuple(foc), 260, "#FFE1B0", 1.2)
        _light_tag(r_)
        move = 0.55 if shot == "full" else 0.35
    else:
        cam, tgt = B.camera((0.6, -4.0, gz(-4.0) + 1.6), (0.0, 30.0, gz(30.0) + 3.5), lens=28, fstop=None)
        subj = Vector((0, 30, gz(30.0) + 2.0))
        move = 0.8

    glare = {"kind": "Fog Glow" if night else "Bloom", "strength": 0.5 if night else 0.18,
             "threshold": 1.0 if night else 1.5, "size": 0.6}
    return {"camera": cam, "target": tgt, "subject": tuple(subj), "move_scale": move, "glare": glare,
            "jitter_scale": 0.3, "light_jitter_scale": 0.0, "exposure": expo}
