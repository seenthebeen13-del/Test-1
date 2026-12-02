"""Cycles scene toolkit (runs inside bpy): node helpers, PBR materials, worlds, lights, camera, compositor.

Rules (see CLAUDE.md): every surface gets a PBR material with micro-variation (no flat colours),
scenes light with three-point lighting + rim, worlds are HDRI-like procedural skies or star fields.
Scene functions in the other modules only combine these helpers with parameters.
"""
import bpy, math, random, colorsys
from mathutils import Vector

R = math.radians


# ------------------------------------------------------------------ colour
def srgb_to_lin(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def hexc(h, a=None):
    """'#RRGGBB' (sRGB) -> linear RGB tuple (Blender colour sockets are linear)."""
    if isinstance(h, (tuple, list)):
        rgb = tuple(h[:3])
    else:
        h = h.lstrip('#')
        rgb = tuple(srgb_to_lin(int(h[i:i + 2], 16) / 255) for i in (0, 2, 4))
    return rgb + ((a,) if a is not None else ())


def rgba(h):
    return hexc(h, 1.0)


def mix_hex(a, b, t):
    ca, cb = hexc(a), hexc(b)
    return tuple(ca[i] * (1 - t) + cb[i] * t for i in range(3))


def scale_col(c, k):
    c = hexc(c) if isinstance(c, str) else c
    return tuple(min(1.0, x * k) for x in c[:3])


# ------------------------------------------------------------------ node helpers
def N(tree, kind, loc=(0, 0), **kw):
    """Create a node; kw sets inputs by name (underscores = spaces) or attributes (prefix a_)."""
    n = tree.nodes.new(kind)
    n.location = loc
    for k, v in kw.items():
        if k.startswith("a_"):
            setattr(n, k[2:], v)
            continue
        name = k.replace("_", " ")
        sock = n.inputs.get(name)
        if sock is None:
            raise KeyError(f"{kind} has no input {name!r}: {[i.name for i in n.inputs]}")
        sock.default_value = v
    return n


def L(tree, a, b):
    tree.links.new(a, b)


def out(n, name=0):
    return n.outputs[name]


def inp(n, name):
    return n.inputs[name]


# ------------------------------------------------------------------ materials
def _new_mat(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    o = N(nt, "ShaderNodeOutputMaterial", (600, 0))
    return m, nt, o


def pbr(name, color, rough=0.5, metal=0.0, bump=0.15, bump_scale=40.0, rough_var=0.12, color_var=0.12,
        sss=0.0, sss_radius=(1.0, 0.4, 0.2), sss_scale=0.05, coat=0.0, coat_rough=0.05, sheen=0.0,
        spec=0.5, emission=None, emit=0.0, transmission=0.0, ior=1.45, alpha=1.0, aniso=0.0,
        coords="Object", seed=0.0):
    """Principled BSDF with procedural micro-variation in colour, roughness and normal."""
    m, nt, o = _new_mat(name)
    b = N(nt, "ShaderNodeBsdfPrincipled", (300, 0))
    tc = N(nt, "ShaderNodeTexCoord", (-900, 0))
    mp = N(nt, "ShaderNodeMapping", (-700, 0))
    mp.inputs["Location"].default_value = (seed * 7.3, seed * 3.1, seed * 5.7)
    L(nt, tc.outputs[coords], mp.inputs["Vector"])
    nz = N(nt, "ShaderNodeTexNoise", (-500, 100), Scale=bump_scale, Detail=8.0, Roughness=0.6)
    L(nt, mp.outputs[0], nz.inputs["Vector"])
    nz2 = N(nt, "ShaderNodeTexNoise", (-500, -200), Scale=max(1.0, bump_scale / 12), Detail=4.0, Roughness=0.5)
    L(nt, mp.outputs[0], nz2.inputs["Vector"])
    # colour variation: base * (1 - var .. 1 + var/2)
    col = hexc(color) if isinstance(color, str) else color[:3]
    cr = N(nt, "ShaderNodeValToRGB", (-250, 250))
    cr.color_ramp.elements[0].color = (*scale_col(col, 1 - color_var), 1)
    cr.color_ramp.elements[1].color = (*scale_col(col, 1 + color_var * 0.5), 1)
    L(nt, nz2.outputs["Fac"], cr.inputs["Fac"])
    L(nt, cr.outputs["Color"], b.inputs["Base Color"])
    # roughness variation
    mr = N(nt, "ShaderNodeMapRange", (-250, 0), From_Min=0.3, From_Max=0.7,
           To_Min=max(0.0, rough - rough_var), To_Max=min(1.0, rough + rough_var))
    L(nt, nz.outputs["Fac"], mr.inputs["Value"])
    L(nt, mr.outputs[0], b.inputs["Roughness"])
    if bump > 0:
        bp = N(nt, "ShaderNodeBump", (0, -250), Strength=bump, Distance=0.02)
        L(nt, nz.outputs["Fac"], bp.inputs["Height"])
        L(nt, bp.outputs[0], b.inputs["Normal"])
    b.inputs["Metallic"].default_value = metal
    b.inputs["Specular IOR Level"].default_value = spec
    b.inputs["IOR"].default_value = ior
    b.inputs["Alpha"].default_value = alpha
    if sss > 0:
        b.inputs["Subsurface Weight"].default_value = sss
        b.inputs["Subsurface Radius"].default_value = sss_radius
        b.inputs["Subsurface Scale"].default_value = sss_scale
    if coat > 0:
        b.inputs["Coat Weight"].default_value = coat
        b.inputs["Coat Roughness"].default_value = coat_rough
    if sheen > 0:
        b.inputs["Sheen Weight"].default_value = sheen
        b.inputs["Sheen Roughness"].default_value = 0.4
    if aniso > 0:
        b.inputs["Anisotropic"].default_value = aniso
    if transmission > 0:
        b.inputs["Transmission Weight"].default_value = transmission
    if emission is not None and emit > 0:
        b.inputs["Emission Color"].default_value = rgba(emission) if isinstance(emission, str) else (*emission[:3], 1)
        b.inputs["Emission Strength"].default_value = emit
    L(nt, b.outputs[0], o.inputs["Surface"])
    m["bsdf"] = b.name
    return m


def glass(name, tint="#FFFFFF", rough=0.0, ior=1.45, thin=False):
    m, nt, o = _new_mat(name)
    b = N(nt, "ShaderNodeBsdfPrincipled", (300, 0))
    b.inputs["Base Color"].default_value = rgba(tint)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Transmission Weight"].default_value = 1.0
    b.inputs["IOR"].default_value = ior
    if thin:
        b.inputs["Thin Wall"].default_value = True
    L(nt, b.outputs[0], o.inputs["Surface"])
    return m


def emit(name, color, strength=5.0):
    m, nt, o = _new_mat(name)
    e = N(nt, "ShaderNodeEmission", (300, 0), Strength=strength)
    e.inputs["Color"].default_value = rgba(color) if isinstance(color, str) else (*color[:3], 1)
    L(nt, e.outputs[0], o.inputs["Surface"])
    return m


def holdout_black(name="void"):
    """Perfect black that still occludes (black hole horizon)."""
    m, nt, o = _new_mat(name)
    e = N(nt, "ShaderNodeEmission", (300, 0), Strength=0.0)
    L(nt, e.outputs[0], o.inputs["Surface"])
    return m


def fabric(name, color, sheen=0.8, weave=180.0, rough=0.8):
    m = pbr(name, color, rough=rough, bump=0.25, bump_scale=weave, sheen=sheen, spec=0.3, color_var=0.08)
    return m


def wood(name, color="#7A4E2D", dark="#3E2414", scale=3.0, rough=0.45):
    m, nt, o = _new_mat(name)
    b = N(nt, "ShaderNodeBsdfPrincipled", (300, 0), Roughness=rough, Coat_Weight=0.3, Coat_Roughness=0.15)
    tc = N(nt, "ShaderNodeTexCoord", (-900, 0))
    mp = N(nt, "ShaderNodeMapping", (-700, 0), Scale=(1.0, 8.0, 1.0))
    L(nt, tc.outputs["Object"], mp.inputs["Vector"])
    w = N(nt, "ShaderNodeTexWave", (-500, 0), Scale=scale, Distortion=6.0, Detail=6.0, Detail_Scale=1.5)
    w.wave_type = 'RINGS'
    L(nt, mp.outputs[0], w.inputs["Vector"])
    cr = N(nt, "ShaderNodeValToRGB", (-250, 0))
    cr.color_ramp.elements[0].color = rgba(dark)
    cr.color_ramp.elements[1].color = rgba(color)
    L(nt, w.outputs["Fac"], cr.inputs["Fac"])
    L(nt, cr.outputs["Color"], b.inputs["Base Color"])
    bp = N(nt, "ShaderNodeBump", (0, -250), Strength=0.08)
    L(nt, w.outputs["Fac"], bp.inputs["Height"])
    L(nt, bp.outputs[0], b.inputs["Normal"])
    L(nt, b.outputs[0], o.inputs["Surface"])
    return m


def metal(name, color="#C8CCD2", rough=0.25):
    return pbr(name, color, rough=rough, metal=1.0, bump=0.04, bump_scale=200, rough_var=0.08, color_var=0.05)


def set_mat(obj, m):
    if obj.data.materials:
        obj.data.materials[0] = m
    else:
        obj.data.materials.append(m)
    return obj


# ------------------------------------------------------------------ geometry
_COLL = None


def coll():
    return bpy.context.scene.collection


def _finish(o, m=None, smooth=True, subsurf=0, bevel=0.0, name=None):
    if name:
        o.name = name
    if m is not None:
        set_mat(o, m)
    if smooth and o.type == 'MESH':
        o.data.shade_smooth()
    if bevel > 0:
        b = o.modifiers.new("bevel", 'BEVEL')
        b.width = bevel
        b.segments = 4
        b.limit_method = 'ANGLE'
    if subsurf:
        s = o.modifiers.new("subsurf", 'SUBSURF')
        s.levels = subsurf
        s.render_levels = subsurf
    return o


def sphere(name, loc, r=1.0, m=None, segs=64, rings=32, scale=None, subsurf=0, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=loc, segments=segs, ring_count=rings,
                                         rotation=tuple(R(a) for a in rot))
    o = bpy.context.object
    if scale:
        o.scale = scale
    return _finish(o, m, subsurf=subsurf, name=name)


def ico(name, loc, r=1.0, m=None, subdiv=4):
    bpy.ops.mesh.primitive_ico_sphere_add(radius=r, location=loc, subdivisions=subdiv)
    return _finish(bpy.context.object, m, name=name)


def cube(name, loc, size=(1, 1, 1), m=None, bevel=0.0, rot=(0, 0, 0), smooth=False):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=tuple(R(a) for a in rot))
    o = bpy.context.object
    o.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return _finish(o, m, smooth=smooth or bevel > 0, bevel=bevel, name=name)


def cylinder(name, loc, r=1.0, depth=1.0, m=None, rot=(0, 0, 0), verts=64, bevel=0.0, smooth=True):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=depth, location=loc, vertices=verts,
                                        rotation=tuple(R(a) for a in rot))
    o = bpy.context.object
    if smooth:
        o.data.shade_smooth()
        if hasattr(o.data, "set_sharp_from_angle"):
            o.data.set_sharp_from_angle(angle=R(40))
    if bevel > 0:
        b = o.modifiers.new("bevel", 'BEVEL'); b.width = bevel; b.segments = 3; b.limit_method = 'ANGLE'
    o.name = name
    if m is not None:
        set_mat(o, m)
    return o


def cone(name, loc, r1=1.0, r2=0.0, depth=1.0, m=None, rot=(0, 0, 0), verts=48):
    bpy.ops.mesh.primitive_cone_add(radius1=r1, radius2=r2, depth=depth, location=loc, vertices=verts,
                                    rotation=tuple(R(a) for a in rot))
    return _finish(bpy.context.object, m, name=name)


def torus(name, loc, major=1.0, minor=0.1, m=None, rot=(0, 0, 0), maj_seg=96, min_seg=24):
    bpy.ops.mesh.primitive_torus_add(major_radius=major, minor_radius=minor, location=loc,
                                     rotation=tuple(R(a) for a in rot), major_segments=maj_seg, minor_segments=min_seg)
    return _finish(bpy.context.object, m, name=name)


def plane(name, loc, size=10.0, m=None, rot=(0, 0, 0), subdiv=0):
    bpy.ops.mesh.primitive_plane_add(size=size, location=loc, rotation=tuple(R(a) for a in rot))
    o = bpy.context.object
    if subdiv:
        s = o.modifiers.new("subdiv", 'SUBSURF'); s.subdivision_type = 'SIMPLE'; s.levels = s.render_levels = subdiv
    return _finish(o, m, smooth=False, name=name)


def capsule(name, a, b, r, m=None):
    """Rounded limb between points a and b."""
    a, b = Vector(a), Vector(b)
    d = b - a
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=d.length, location=(a + b) / 2, vertices=32)
    o = bpy.context.object
    o.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
    o.name = name
    o.data.shade_smooth()
    caps = []
    for p in (a, b):
        s = sphere(name + "_cap", p, r, m, segs=32, rings=16)
        caps.append(s)
    if m is not None:
        set_mat(o, m)
    return o, caps


def empty(name, loc=(0, 0, 0)):
    e = bpy.data.objects.new(name, None)
    coll().objects.link(e)
    e.location = loc
    return e


def parent(child, par, keep=True):
    if keep:
        mw = child.matrix_world.copy()
        child.parent = par
        child.matrix_world = mw
    else:
        child.parent = par
    return child


def text3d(body, loc, size=1.0, m=None, extrude=0.05, bevel=0.01, font=None, rot=(90, 0, 0), align='CENTER',
           spacing=1.0):
    bpy.ops.object.text_add(location=loc, rotation=tuple(R(a) for a in rot))
    t = bpy.context.object
    t.data.body = body
    t.data.align_x = align
    t.data.align_y = 'CENTER'
    t.data.size = size
    t.data.extrude = extrude
    t.data.bevel_depth = bevel
    t.data.bevel_resolution = 3
    t.data.space_character = spacing
    if font:
        try:
            t.data.font = bpy.data.fonts.load(font, check_existing=True)
        except Exception:
            pass
    if m is not None:
        t.data.materials.append(m)
    return t


def displace(o, strength=0.1, scale=1.0, kind='CLOUDS', mid=0.5, subdiv=3, noise_depth=2, basis=None):
    if subdiv:
        s = o.modifiers.new("dsub", 'SUBSURF'); s.levels = s.render_levels = subdiv
    tex = bpy.data.textures.new(o.name + "_dtex", kind)
    if hasattr(tex, "noise_scale"):
        tex.noise_scale = scale
    if hasattr(tex, "noise_depth"):
        tex.noise_depth = noise_depth
    if basis and hasattr(tex, "noise_basis"):
        tex.noise_basis = basis
    d = o.modifiers.new("disp", 'DISPLACE')
    d.texture = tex
    d.strength = strength
    d.mid_level = mid
    d.texture_coords = 'LOCAL'
    return d


# ------------------------------------------------------------------ worlds
def _world():
    w = bpy.context.scene.world or bpy.data.worlds.new("World")
    bpy.context.scene.world = w
    w.use_nodes = True
    nt = w.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    o = N(nt, "ShaderNodeOutputWorld", (900, 0))
    return w, nt, o


def _stars(nt, density=1.0, scale=380.0, size=0.045, bright=6.0, seed=0.0):
    """Returns an emission-strength socket of point stars on the sky sphere (direction coords)."""
    tc = N(nt, "ShaderNodeTexCoord", (-1200, 0))
    mp = N(nt, "ShaderNodeMapping", (-1000, 0))
    mp.inputs["Location"].default_value = (seed, seed * 0.37, seed * 0.71)
    L(nt, tc.outputs["Generated"], mp.inputs["Vector"])
    vo = N(nt, "ShaderNodeTexVoronoi", (-800, 0), Scale=scale, Randomness=1.0)
    L(nt, mp.outputs[0], vo.inputs["Vector"])
    # star core: 1 - smoothstep(distance)
    core = N(nt, "ShaderNodeMapRange", (-600, 100), From_Min=0.0, From_Max=size, To_Min=1.0, To_Max=0.0)
    L(nt, vo.outputs["Distance"], core.inputs["Value"])
    # keep only some cells: random colour channel threshold
    sep = N(nt, "ShaderNodeSeparateColor", (-600, -100))
    L(nt, vo.outputs["Color"], sep.inputs[0])
    keep = N(nt, "ShaderNodeMapRange", (-400, -100), From_Min=1.0 - 0.35 * density, From_Max=1.0, To_Min=0.0, To_Max=1.0)
    L(nt, sep.outputs[0], keep.inputs["Value"])
    pw = N(nt, "ShaderNodeMath", (-400, 100), a_operation='POWER')
    pw.inputs[1].default_value = 3.0
    L(nt, core.outputs[0], pw.inputs[0])
    mul = N(nt, "ShaderNodeMath", (-200, 0), a_operation='MULTIPLY')
    L(nt, pw.outputs[0], mul.inputs[0])
    L(nt, keep.outputs[0], mul.inputs[1])
    k = N(nt, "ShaderNodeMath", (0, 0), a_operation='MULTIPLY')
    k.inputs[1].default_value = bright
    L(nt, mul.outputs[0], k.inputs[0])
    return k.outputs[0], tc


def world_space(nebula="#3A2A8C", nebula2="#0E6E8C", nebula_strength=0.18, stars=1.0, seed=0.0, base="#02030A"):
    """Deep-space world: point stars + two-tone procedural nebula."""
    w, nt, o = _world()
    s_strength, tc = _stars(nt, density=stars, seed=seed)
    mp = N(nt, "ShaderNodeMapping", (-1000, -400))
    mp.inputs["Location"].default_value = (seed * 1.7, 0, 0)
    L(nt, tc.outputs["Generated"], mp.inputs["Vector"])
    nz = N(nt, "ShaderNodeTexNoise", (-800, -400), Scale=1.6, Detail=12.0, Roughness=0.62, Distortion=0.6)
    L(nt, mp.outputs[0], nz.inputs["Vector"])
    cr = N(nt, "ShaderNodeValToRGB", (-550, -400))
    els = cr.color_ramp.elements
    els[0].position = 0.42; els[0].color = rgba(base)
    els[1].position = 0.78; els[1].color = rgba(nebula)
    e3 = els.new(0.62); e3.color = (*scale_col(nebula2, 0.6), 1)
    L(nt, nz.outputs["Fac"], cr.inputs["Fac"])
    neb = N(nt, "ShaderNodeEmission", (-200, -400), Strength=nebula_strength)
    L(nt, cr.outputs["Color"], neb.inputs["Color"])
    st = N(nt, "ShaderNodeEmission", (200, 0))
    st.inputs["Color"].default_value = (1.0, 0.97, 0.92, 1)
    L(nt, s_strength, st.inputs["Strength"])
    add = N(nt, "ShaderNodeAddShader", (500, 0))
    L(nt, st.outputs[0], add.inputs[0])
    L(nt, neb.outputs[0], add.inputs[1])
    L(nt, add.outputs[0], o.inputs["Surface"])
    return w


def world_sky(sun_elev=12.0, sun_rot=0.0, strength=1.0, kind='MULTIPLE_SCATTERING', air=1.0, dust=1.0, ozone=1.0,
              sun_disc=True):
    """Physical sky (Blender 5: single/multiple scattering)."""
    w, nt, o = _world()
    sky = N(nt, "ShaderNodeTexSky", (0, 0))
    sky.sky_type = kind
    sky.sun_elevation = R(sun_elev)
    sky.sun_rotation = R(sun_rot)
    sky.sun_disc = sun_disc
    for attr, v in (("air_density", air), ("aerosol_density", dust), ("ozone_density", ozone)):
        if hasattr(sky, attr):
            setattr(sky, attr, v)
    bg = N(nt, "ShaderNodeBackground", (400, 0), Strength=strength)
    L(nt, sky.outputs[0], bg.inputs["Color"])
    L(nt, bg.outputs[0], o.inputs["Surface"])
    return w


def world_gradient(top="#0B1633", bottom="#02040A", strength=1.0, stars=0.0, seed=0.0):
    """Vertical gradient sky, optional stars (night)."""
    w, nt, o = _world()
    tc = N(nt, "ShaderNodeTexCoord", (-900, 300))
    sep = N(nt, "ShaderNodeSeparateXYZ", (-700, 300))
    L(nt, tc.outputs["Generated"], sep.inputs[0])
    mr = N(nt, "ShaderNodeMapRange", (-500, 300), From_Min=-0.1, From_Max=0.7)
    L(nt, sep.outputs["Z"], mr.inputs["Value"])
    cr = N(nt, "ShaderNodeValToRGB", (-300, 300))
    cr.color_ramp.elements[0].color = rgba(bottom)
    cr.color_ramp.elements[1].color = rgba(top)
    L(nt, mr.outputs[0], cr.inputs["Fac"])
    bg = N(nt, "ShaderNodeBackground", (200, 300), Strength=strength)
    L(nt, cr.outputs["Color"], bg.inputs["Color"])
    if stars > 0:
        s_strength, _ = _stars(nt, density=stars, seed=seed, bright=4.0)
        # fade stars toward the horizon
        hz = N(nt, "ShaderNodeMapRange", (-500, -300), From_Min=0.02, From_Max=0.3)
        L(nt, sep.outputs["Z"], hz.inputs["Value"])
        mm = N(nt, "ShaderNodeMath", (200, 0), a_operation='MULTIPLY')
        L(nt, s_strength, mm.inputs[0]); L(nt, hz.outputs[0], mm.inputs[1])
        st = N(nt, "ShaderNodeEmission", (400, 0))
        L(nt, mm.outputs[0], st.inputs["Strength"])
        add = N(nt, "ShaderNodeAddShader", (600, 100))
        L(nt, bg.outputs[0], add.inputs[0]); L(nt, st.outputs[0], add.inputs[1])
        L(nt, add.outputs[0], o.inputs["Surface"])
    else:
        L(nt, bg.outputs[0], o.inputs["Surface"])
    return w


def world_volume(density=0.01, color="#9DB8FF", aniso=0.3):
    """Thin atmospheric volume for god rays (expensive; use in interiors with a sun)."""
    w = bpy.context.scene.world
    nt = w.node_tree
    o = [n for n in nt.nodes if n.type == 'OUTPUT_WORLD'][0]
    v = N(nt, "ShaderNodeVolumePrincipled", (600, -300), Density=density, Anisotropy=aniso)
    v.inputs["Color"].default_value = rgba(color)
    L(nt, v.outputs[0], o.inputs["Volume"])


def volume_box(name, loc, size, density=0.05, color="#FFFFFF", aniso=0.2, emission=None, emit_strength=0.0,
               noise=0.0, noise_scale=2.0):
    o = cube(name, loc, size)
    m, nt, out_ = _new_mat(name + "_vol")
    v = N(nt, "ShaderNodeVolumePrincipled", (300, 0), Density=density, Anisotropy=aniso)
    v.inputs["Color"].default_value = rgba(color)
    if emission:
        v.inputs["Emission Color"].default_value = rgba(emission)
        v.inputs["Emission Strength"].default_value = emit_strength
    if noise > 0:
        nz = N(nt, "ShaderNodeTexNoise", (-300, 0), Scale=noise_scale, Detail=6.0)
        mr = N(nt, "ShaderNodeMapRange", (0, 0), From_Min=0.45, From_Max=0.75, To_Min=0.0, To_Max=density)
        L(nt, nz.outputs["Fac"], mr.inputs["Value"])
        L(nt, mr.outputs[0], v.inputs["Density"])
    L(nt, v.outputs[0], out_.inputs["Volume"])
    set_mat(o, m)
    o.visible_shadow = True
    return o


# ------------------------------------------------------------------ lights
def look_at(obj, target):
    d = Vector(target) - obj.location
    obj.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()


def area(name, loc, target, energy=500, color="#FFFFFF", size=1.0, shape='DISK', spread=180):
    ld = bpy.data.lights.new(name, 'AREA')
    ld.energy = energy
    ld.color = hexc(color)
    ld.shape = shape
    ld.size = size
    if shape in ('RECTANGLE', 'ELLIPSE'):
        ld.size_y = size
    ld.spread = R(spread)
    o = bpy.data.objects.new(name, ld)
    coll().objects.link(o)
    o.location = loc
    look_at(o, target)
    return o


def sun(name, rot=(45, 0, 30), strength=3.0, color="#FFF2DE", angle=1.0):
    ld = bpy.data.lights.new(name, 'SUN')
    ld.energy = strength
    ld.color = hexc(color)
    ld.angle = R(angle)
    o = bpy.data.objects.new(name, ld)
    coll().objects.link(o)
    o.rotation_euler = tuple(R(a) for a in rot)
    return o


def point(name, loc, energy=100, color="#FFFFFF", radius=0.1):
    ld = bpy.data.lights.new(name, 'POINT')
    ld.energy = energy
    ld.color = hexc(color)
    ld.shadow_soft_size = radius
    o = bpy.data.objects.new(name, ld)
    coll().objects.link(o)
    o.location = loc
    return o


def spot(name, loc, target, energy=1000, color="#FFFFFF", angle=40, blend=0.3, radius=0.1):
    ld = bpy.data.lights.new(name, 'SPOT')
    ld.energy = energy
    ld.color = hexc(color)
    ld.spot_size = R(angle)
    ld.spot_blend = blend
    ld.shadow_soft_size = radius
    o = bpy.data.objects.new(name, ld)
    coll().objects.link(o)
    o.location = loc
    look_at(o, target)
    return o


def three_point(target, dist=3.0, key="#FFE3C4", rim="#5CC8FF", fill="#2A3B66", key_az=-40, key_el=35,
                key_e=400, rim_e=700, fill_e=120, size=1.5, scale=1.0):
    """Key + rim (behind subject) + fill, aimed at target. Energies scale with dist^2."""
    t = Vector(target)
    k = (dist / 3.0) ** 2 * scale

    def at(az, el, d):
        az, el = R(az), R(el)
        return t + Vector((math.sin(az) * math.cos(el) * d, -math.cos(az) * math.cos(el) * d, math.sin(el) * d))

    lk = area("key", at(key_az, key_el, dist), t, key_e * k, key, size)
    lr = area("rim", at(key_az + 160, 25, dist), t, rim_e * k, rim, size * 0.7)
    lf = area("fill", at(key_az + 80, 10, dist), t, fill_e * k, fill, size * 2)
    for o in (lk, lr, lf):
        o["rig"] = "three_point"
    return lk, lr, lf


# ------------------------------------------------------------------ camera
def camera(pos, target, lens=35, fstop=None, focus=None, sensor=36):
    cd = bpy.data.cameras.new("cam")
    cd.lens = lens
    cd.sensor_width = sensor
    cd.clip_start = 0.01
    cd.clip_end = 5000
    cam = bpy.data.objects.new("cam", cd)
    coll().objects.link(cam)
    cam.location = pos
    tgt = empty("cam_target", target)
    c = cam.constraints.new('TRACK_TO')
    c.target = tgt
    c.track_axis = 'TRACK_NEGATIVE_Z'
    c.up_axis = 'UP_Y'
    bpy.context.scene.camera = cam
    if fstop:
        cd.dof.use_dof = True
        cd.dof.aperture_fstop = fstop
        if focus is not None:
            fo = empty("cam_focus", focus)
            cd.dof.focus_object = fo
        else:
            cd.dof.focus_object = tgt
    return cam, tgt


# ------------------------------------------------------------------ compositor
def glare(kind="Bloom", strength=0.6, threshold=1.0, size=0.6, quality="High", saturation=1.0):
    sc = bpy.context.scene
    ng = bpy.data.node_groups.new("comp", "CompositorNodeTree")
    sc.compositing_node_group = ng
    ng.interface.new_socket("Image", in_out='OUTPUT', socket_type='NodeSocketColor')
    rl = ng.nodes.new("CompositorNodeRLayers")
    g = ng.nodes.new("CompositorNodeGlare")
    g.inputs["Type"].default_value = kind
    g.inputs["Quality"].default_value = quality
    g.inputs["Threshold"].default_value = threshold
    g.inputs["Strength"].default_value = strength
    g.inputs["Size"].default_value = size
    g.inputs["Saturation"].default_value = saturation
    go = ng.nodes.new("NodeGroupOutput")
    ng.links.new(rl.outputs["Image"], g.inputs["Image"])
    ng.links.new(g.outputs["Image"], go.inputs[0])
    return g


# ------------------------------------------------------------------ animation helpers
def key(obj, path, frame, value, index=-1):
    setattr(obj, path, value) if index < 0 else getattr(obj, path).__setitem__(index, value)
    obj.keyframe_insert(data_path=path, frame=frame, index=index)


def animate(obj, path, v0, v1, f0, f1, interp='BEZIER'):
    """Keyframe obj.path from v0 (frame f0) to v1 (frame f1)."""
    setattr(obj, path, v0)
    obj.keyframe_insert(data_path=path, frame=f0)
    setattr(obj, path, v1)
    obj.keyframe_insert(data_path=path, frame=f1)
    ad = obj.animation_data
    if ad and ad.action:
        _set_interp(ad.action, interp)


def _fcurves(action):
    """Blender 5 layered actions: walk layers/strips/channelbags; fall back to legacy action.fcurves."""
    curves = []
    if hasattr(action, "layers") and action.layers:
        for layer in action.layers:
            for strip in layer.strips:
                for bag in getattr(strip, "channelbags", []):
                    curves.extend(bag.fcurves)
    elif hasattr(action, "fcurves"):
        curves.extend(action.fcurves)
    return curves


def _set_interp(action, interp):
    for fc in _fcurves(action):
        for kp in fc.keyframe_points:
            kp.interpolation = interp


def socket_animate(sock, v0, v1, f0, f1, owner):
    sock.default_value = v0
    sock.keyframe_insert("default_value", frame=f0)
    sock.default_value = v1
    sock.keyframe_insert("default_value", frame=f1)
