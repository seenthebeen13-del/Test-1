"""Reusable sets, cast, props and camera for spec-driven stills (Blender 4.0, cinematic EEVEE look).

Import AFTER bpy.ops.wm.read_factory_settings(); everything works on bpy.context.scene.
`build_shot(spec)` turns one shot's "scene" dict into a lit, framed scene. See pipeline/README.md for the schema.
"""
import bpy, bmesh, os, sys, math, random

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(REPO, "deep-sea-diver", "blender"))
import chars, cinematic                      # noqa: E402
from chars import mat, hexc, part            # noqa: E402
from props import diver, helmet, YELLOW      # noqa: E402

R = math.radians
FONT_BOLD = "/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf"
FONT_REG = "/usr/share/fonts/opentype/inter/Inter-Regular.otf"


def _sc():
    return bpy.context.scene


_FONT_CANDIDATES = [FONT_BOLD, "C:/Windows/Fonts/segoeuib.ttf", "C:/Windows/Fonts/arialbd.ttf",
                    "/System/Library/Fonts/Supplemental/Arial Bold.ttf"]


def _font(path):
    for p in [path] + _FONT_CANDIDATES:
        if os.path.exists(p):
            return bpy.data.fonts.get(os.path.basename(p)) or bpy.data.fonts.load(p)
    return None      # Blender's built-in font


# ------------------------------------------------------------------ primitives
def camera(pos, target, lens=35, fstop=None):
    bpy.ops.object.camera_add(location=pos); cam = bpy.context.object; _sc().camera = cam
    cam.data.lens = lens
    t = bpy.data.objects.new("cam_target", None); _sc().collection.objects.link(t); t.location = target
    c = cam.constraints.new('TRACK_TO'); c.target = t; c.track_axis = 'TRACK_NEGATIVE_Z'; c.up_axis = 'UP_Y'
    if fstop:
        cam.data.dof.use_dof = True; cam.data.dof.focus_object = t; cam.data.dof.aperture_fstop = fstop
    return cam


def box(name, pos, size, color, bevel=0.02, rot=(0, 0, 0)):
    return part("cube", name, pos, (size[0]/2, size[1]/2, size[2]/2), mat(name + "_m", hexc(color)), None,
                rot=tuple(R(a) for a in rot), bevel=bevel)


def emissive(name, color, strength):
    m = bpy.data.materials.new(name); m.use_nodes = True; m["custom"] = True
    m.diffuse_color = (*hexc(color), 1)     # the cinematic pass reads this; without it glowing text turns grey
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*hexc(color), 1)
    b.inputs["Emission Color"].default_value = (*hexc(color), 1); b.inputs["Emission Strength"].default_value = strength
    return m


def text(body, pos, size, color, bold=True, rot=(90, 0, 0), emit=None):
    bpy.ops.object.text_add(location=pos, rotation=tuple(R(a) for a in rot)); t = bpy.context.object
    t.data.body = body; t.data.align_x = 'CENTER'; t.data.align_y = 'CENTER'; t.data.size = size
    f = _font(FONT_BOLD if bold else FONT_REG)
    if f: t.data.font = f
    t.data.materials.append(emissive(f"txt_{color}_{len(bpy.data.materials)}", color, emit) if emit else mat(f"txt_{color}", hexc(color)))
    return t


def bubbles(n, xr=(-1, 1), zr=(0, 3), yr=(-0.5, 1), size=(0.02, 0.07), seed=1):
    rnd = random.Random(seed); m = mat("bubble", hexc("#9FD3F0"))
    for i in range(n):
        r = rnd.uniform(*size)
        part("uv_sphere", f"b{i}", (rnd.uniform(*xr), rnd.uniform(*yr), rnd.uniform(*zr)), (r, r, r), m, None, segments=12, ring_count=8)


def phone(pos, rot, lines, glow="#2A6FDB", screen="#0E1B2E", scale=1.0):
    """Phone with a readable emissive screen. lines = [[text, size, color], ...] top to bottom."""
    root = bpy.data.objects.new("phone", None); _sc().collection.objects.link(root)
    root.location = pos; root.rotation_euler = tuple(R(a) for a in rot); root.scale = (scale,) * 3
    part("cube", "phone_body", (0, 0, 0), (0.36, 0.03, 0.74), mat("phone_body", hexc("#151515")), root, bevel=0.05)
    scr = part("cube", "phone_screen", (0, -0.031, 0), (0.33, 0.002, 0.7), mat("phone_screen_m", hexc(screen)), root, bevel=0.03)
    scr.data.materials[0] = emissive("phone_glow", screen, 0.15)
    z = 0.5
    for body, size, color in lines:
        t = text(body, (0, 0, 0), size, color, emit=0.9); t.parent = root
        t.location = (0, -0.04, z); t.rotation_euler = (R(90), 0, 0)
        z -= size * 1.6
    L = cinematic._light('AREA', "phone_light", (0, 0, 0), (0, 0, 0), 6, hexc(glow), size=0.4)
    L.parent = root; L.location = (0, -0.3, 0); L.rotation_euler = (R(-90), 0, 0)
    return root


# ------------------------------------------------------------------ cast
def person(cast):
    """cast = {"name": "Eli", "as": "Eli" (base look from chars.CAST, optional), "look": {...overrides},
               "pos": [x,y,z], "rot": deg, "expr": neutral|smile|tear|shock|frown, "arms": {"1": [y,x], "-1": [y,x]}}"""
    name = cast["name"]
    base = chars.CAST.get(cast.get("as", name), {})
    c = chars.character(name, **{**base, **cast.get("look", {})})
    c.location = cast.get("pos", (0, 0, 0)); c.rotation_euler = (0, 0, R(cast.get("rot", 0)))
    s = cast.get("scale", 1.0); c.scale = (s, s, s)
    for o in c.children_recursive:
        if o.name.endswith("_shadow"): o.hide_render = True
    for side, ang in cast.get("arms", {}).items():
        bpy.data.objects[f"{name}_armpivot{side}"].rotation_euler = (R(ang[1] if len(ang) > 1 else 0), R(ang[0]), 0)
    expression(name, cast.get("expr", "neutral"))
    return c


def expression(name, expr):
    c = bpy.data.objects[name]; hz = c["head_z"]; ink = mat("ink", hexc(chars.INK))
    mouth = bpy.data.objects[f"{name}_mouth"]
    if expr in ("smile", "tear"):
        mouth.hide_render = True
        m = part("torus", f"{name}_smile", (0, -0.3, hz-0.1), (0.075, 0.02, 0.05), ink, c, rot=(R(90), 0, 0), major_radius=1, minor_radius=0.2)
        bm = bmesh.new(); bm.from_mesh(m.data)
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.y > 0.05], context='VERTS'); bm.to_mesh(m.data); bm.free()
    if expr == "tear":
        part("uv_sphere", f"{name}_tear", (0.12, -0.3, hz-0.05), (0.018, 0.012, 0.03), mat("tear", hexc("#BFE6FF")), c)
    if expr == "shock":
        mouth.hide_render = True
        part("uv_sphere", f"{name}_omouth", (0, -0.3, hz-0.13), (0.05, 0.012, 0.065), ink, c)
        for s in (-1, 1):
            bpy.data.objects[f"{name}_eyew{s}"].scale = (0.075, 0.03, 0.095)
            bpy.data.objects[f"{name}_pupil{s}"].scale = (0.02, 0.015, 0.025)
            b = bpy.data.objects[f"{name}_brow{s}"]; b.location.z += 0.05
    if expr == "frown":
        for s in (-1, 1):
            b = bpy.data.objects[f"{name}_brow{s}"]; b.rotation_euler = (0, s * R(-14), 0)


# ------------------------------------------------------------------ sets
def set_bedroom_night():
    cinematic._world(_sc(), top=(0.01, 0.015, 0.035), bottom=(0.004, 0.005, 0.012), strength=0.6)
    box("floor", (0, 0, -0.05), (12, 12, 0.1), "#3A2E28", bevel=0)
    box("wall_back", (0, 3, 2), (12, 0.1, 4.2), "#2B3445", bevel=0)
    box("wall_left", (-3.5, 0, 2), (0.1, 12, 4.2), "#2B3445", bevel=0)
    box("window", (1.6, 2.94, 2.3), (1.4, 0.02, 1.5), "#0B1630", bevel=0).data.materials[0] = emissive("moon_glass", "#3D5A9E", 2.0)
    box("bed", (-1.2, 1.4, 0.3), (2.0, 2.6, 0.6), "#2E4A6B")
    box("blanket", (-1.2, 1.0, 0.65), (2.05, 1.8, 0.14), "#4C6E99")
    box("pillow", (-1.2, 2.4, 0.72), (1.2, 0.5, 0.22), "#D8D8D8", bevel=0.08)
    box("nightstand", (0.35, 2.2, 0.35), (0.7, 0.6, 0.7), "#5A4232")
    cinematic._light('AREA', "moonlight", (2.5, 1.5, 3.5), (R(50), 0, R(120)), 120, (0.5, 0.65, 1.0), size=2)


def set_kitchen_dawn():
    cinematic._world(_sc(), top=(0.35, 0.28, 0.2), bottom=(0.08, 0.06, 0.05))
    box("floor", (0, 0, -0.05), (12, 12, 0.1), "#7A6A58", bevel=0)
    box("wall_back", (0, 3, 2), (12, 0.1, 4.2), "#C9B79C", bevel=0)
    box("wall_right", (3.5, 0, 2), (0.1, 12, 4.2), "#BFAE93", bevel=0)
    box("window", (-1.6, 2.94, 2.2), (1.6, 0.02, 1.4), "#FFD9A0", bevel=0).data.materials[0] = emissive("dawn_glass", "#FFC680", 4.0)
    box("counter", (1.4, 2.6, 0.5), (3.6, 0.7, 1.0), "#6B4F3A")
    box("countertop", (1.4, 2.6, 1.03), (3.7, 0.75, 0.06), "#D6CFC2")
    box("fridge", (3.0, 2.5, 1.0), (0.9, 0.8, 2.0), "#E9E9E9", bevel=0.05)
    box("table", (0, 0.4, 0.75), (1.8, 1.1, 0.07), "#8A5A3A")
    for x in (-0.8, 0.8):
        for y in (-0.05, 0.85):
            box(f"leg{x}{y}", (x, y, 0.37), (0.07, 0.07, 0.74), "#6E4630", bevel=0.01)
    bpy.ops.mesh.primitive_cylinder_add(location=(0, 0.4, 2.6), vertices=24); lamp = bpy.context.object
    lamp.scale = (0.25, 0.25, 0.12); lamp.data.materials.append(emissive("pendant", "#FFE2B0", 3.0))
    cinematic._light('SUN', "dawn_sun", (0, 0, 6), (R(60), R(-20), R(200)), 3.0, (1.0, 0.78, 0.55), size=R(3))
    cinematic._light('POINT', "pendant_light", (0, 0.4, 2.4), (0, 0, 0), 250, (1.0, 0.86, 0.65), size=0.3)
    cinematic._light('AREA', "fill", (-2, -4, 2.5), (R(70), 0, R(-25)), 150, (0.85, 0.9, 1.0), size=3)


def set_underwater(density=0.09, color=(0.16, 0.32, 0.2)):
    cinematic._world(_sc(), top=(0.04, 0.12, 0.09), bottom=(0.003, 0.01, 0.008))
    cinematic._water_volume(density, color=color, aniso=0.6)
    cinematic._sand_floor(-1.9)
    rnd = random.Random(3)
    for i in range(5):
        part("uv_sphere", f"silt{i}", (rnd.uniform(-2, 2), rnd.uniform(0, 3), -1.95), (rnd.uniform(0.5, 1.1), 0.5, 0.2), mat("rock", hexc("#1E1A14")), None)
    cinematic._light('SUN', "surface", (0, 0, 10), (R(10), 0, 0), 0.6, (0.6, 0.9, 0.7), size=R(2))
    cinematic._light('AREA', "key", (-2.5, -4, 3), (R(55), 0, R(-30)), 120, (0.7, 0.95, 0.85), size=3)


def set_studio(top="#1C4A73", bottom="#0B1A2E", floor="#13263D"):
    """Clean gradient backdrop for explainers and product shots."""
    cinematic._world(_sc(), top=hexc(top), bottom=hexc(bottom))
    box("floor", (0, 0, -0.05), (30, 30, 0.1), floor, bevel=0)
    cinematic._light('AREA', "key", (-3, -4, 4), (R(50), 0, R(-35)), 600, (1.0, 0.96, 0.9), size=3)
    cinematic._light('AREA', "rim", (3, 3, 3), (R(-55), 0, R(140)), 400, (0.55, 0.8, 1.0), size=2)
    cinematic._light('AREA', "fill", (0, -6, 1), (R(85), 0, 0), 120, (0.8, 0.88, 1.0), size=6)


def set_end_card(channel_name="EVERY LEVEL", sub="STORIES", line1="Full story:", line2=""):
    cinematic._world(_sc(), top=(0.02, 0.1, 0.17), bottom=(0.002, 0.008, 0.02))
    for i, col in enumerate(["#1C4A73", "#25608F", "#2F77AA", YELLOW]):
        box(f"step{i}", (-1.1 + i*0.75, 0.6, -2.2 + (i+1)*0.22), (0.7, 0.5, (i+1)*0.44), col)
    text(channel_name, (0, 0, 1.1), 0.5, YELLOW)
    text(sub, (0, 0, 0.55), 0.36, "#FFFFFF")
    if line1: text(line1, (0, 0, -0.2), 0.17, "#9FD3F0", bold=False)
    if line2: text(line2, (0, 0, -0.48), 0.2, "#FFFFFF")
    cinematic._light('SPOT', "card_spot", (0, -3, 4), (R(40), 0, 0), 1200, (1.0, 0.95, 0.85), size=0.3, spot=R(70))
    cinematic._light('AREA', "card_fill", (0, -5, 0), (R(90), 0, 0), 80, (0.6, 0.85, 1.0), size=6)
    camera((0, -6, 0.2), (0, 0, 0.2), lens=40)




def _sky(top, bottom, strength=1.0):
    cinematic._world(_sc(), top=hexc(top), bottom=hexc(bottom), strength=strength)


def _sea(color="#0A2A40"):
    bpy.ops.mesh.primitive_plane_add(size=400, location=(0, 0, -0.02)); sea = bpy.context.object; sea.name = "sea"
    m = bpy.data.materials.new("sea"); m.use_nodes = True; m["custom"] = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*hexc(color), 1); b.inputs["Roughness"].default_value = 0.35
    wave = nt.nodes.new("ShaderNodeTexWave"); wave.inputs["Scale"].default_value = 0.6; wave.inputs["Distortion"].default_value = 6
    bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.25
    nt.links.new(wave.outputs["Fac"], bump.inputs["Height"]); nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
    sea.data.materials.append(m)


def set_offshore_deck(time="day"):
    if time == "sunrise":
        _sky("#F2A15C", "#2A2F4A"); sun_rot, sun_col, sun_e = (R(82), 0, R(160)), (1.0, 0.7, 0.45), 3.5
    else:
        _sky("#2F6FA8", "#8DB6D4", 0.7); sun_rot, sun_col, sun_e = (R(40), R(10), R(150)), (1.0, 0.96, 0.9), 3.0
    _sea()
    box("deck", (0, 2, 1.0), (10, 8, 0.25), "#5C6670", bevel=0.03)
    for x in (-4, 4):
        box(f"leg{x}", (x, 2, -0.5), (0.6, 0.6, 3), "#3B434B", bevel=0.02)
    for i in range(11):
        box(f"rail{i}", (-5 + i, -1.95, 1.6), (0.06, 0.06, 0.9), YELLOW, bevel=0.01)
    box("rail_top", (0, -1.95, 2.05), (10, 0.07, 0.07), YELLOW, bevel=0.01)
    box("crane_base", (3.2, 4.5, 2.2), (0.8, 0.8, 2.2), "#E0B320")
    box("crane_arm", (1.6, 4.5, 3.4), (3.6, 0.3, 0.3), "#E0B320", rot=(0, -12, 0))
    part("cylinder", "helipad", (-2.2, 3.4, 1.14), (1.6, 1.6, 0.02), mat("helipad", hexc("#2D3238")), None, vertices=48)
    text("H", (-2.2, 3.4, 1.17), 1.2, "#F4F4F4", rot=(0, 0, 0))
    cinematic._light('SUN', "sun", (0, 0, 10), sun_rot, sun_e, sun_col, size=R(2))
    cinematic._light('AREA', "fill", (-3, -6, 3), (R(70), 0, R(-25)), 300, (0.8, 0.9, 1.0), size=4)


def set_pool():
    _sky("#7F97A6", "#56707F", 0.6)
    # deck around a real pool basin (pool spans x -3..3, y 0..5)
    for nm, pos, size in (("deck_l", (-6.5, 2.5, -0.05), (7, 20, 0.1)), ("deck_r", (6.5, 2.5, -0.05), (7, 20, 0.1)),
                          ("deck_f", (0, -5, -0.05), (6, 10, 0.1)), ("deck_b", (0, 8.5, -0.05), (6, 7, 0.1))):
        box(nm, pos, size, "#D9DDE0", bevel=0)
    box("pool_basin", (0, 2.5, -1.45), (6, 5, 0.1), "#7FC6E4", bevel=0)
    for nm, pos, size in (("pool_wall_l", (-3.05, 2.5, -0.75), (0.1, 5, 1.5)), ("pool_wall_r", (3.05, 2.5, -0.75), (0.1, 5, 1.5)),
                          ("pool_wall_f", (0, -0.05, -0.75), (6.2, 0.1, 1.5)), ("pool_wall_b", (0, 5.05, -0.75), (6.2, 0.1, 1.5))):
        box(nm, pos, size, "#8FD0EA", bevel=0)
    box("wall_back", (0, 6, 2.5), (20, 0.1, 5), "#B8CBD6", bevel=0)
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 2.5, -0.12)); w = bpy.context.object; w.name = "pool_water"; w.scale = (6, 5, 1)
    m = bpy.data.materials.new("pool_water"); m.use_nodes = True; m["custom"] = True; b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*hexc("#0F6FA8"), 1); b.inputs["Roughness"].default_value = 0.3
    b.inputs["Emission Color"].default_value = (*hexc("#1E9AD6"), 1); b.inputs["Emission Strength"].default_value = 0.6
    w.data.materials.append(m)
    for i in range(5):
        box(f"lane{i}", (-2.4 + i*1.2, 2.5, -0.1), (0.06, 5, 0.04), "#E23B3B" if i % 2 else "#F4F4F4", bevel=0)
    for i in range(8):
        part("cylinder", f"ceiling_light{i}", (-3 + (i % 4)*2, 1 + (i // 4)*3, 4.8), (0.3, 0.3, 0.05), mat("ceil", hexc("#FFFFFF")), None, vertices=24)
    cinematic._light('AREA', "ceiling", (0, 2, 4.5), (0, 0, 0), 500, (0.95, 0.98, 1.0), size=6)
    cinematic._light('AREA', "fill", (0, -5, 2), (R(80), 0, 0), 200, (0.85, 0.95, 1.0), size=4)


def set_porch_sunset():
    _sky("#F7A25E", "#3B2F55")
    box("ground", (0, 0, -0.05), (40, 40, 0.1), "#4D6B3A", bevel=0)
    box("house", (0, 4, 1.6), (5.5, 3.5, 3.2), "#E8DCC5", bevel=0.02)
    box("roof", (0, 4, 3.55), (6.2, 4.2, 0.35), "#7A3B2E", bevel=0.05)
    box("porch", (0, 1.7, 0.2), (5.5, 1.6, 0.4), "#9A7550", bevel=0.02)
    for x in (-2.6, 2.6):
        box(f"post{x}", (x, 1.0, 1.6), (0.15, 0.15, 2.8), "#F2EEE6", bevel=0.01)
    box("porch_roof", (0, 1.6, 3.05), (5.8, 1.9, 0.12), "#7A3B2E", bevel=0.02)
    box("door", (0.8, 2.24, 1.4), (0.9, 0.06, 1.9), "#5A3A28", bevel=0.01)
    box("window_l", (-1.4, 2.24, 1.6), (1.0, 0.04, 0.9), "#FFD9A0", bevel=0).data.materials[0] = emissive("warm_window", "#FFC680", 3.0)
    cinematic._light('SUN', "sunset", (0, 0, 8), (R(80), 0, R(205)), 4.0, (1.0, 0.62, 0.35), size=R(3))
    cinematic._light('AREA', "fill", (-2, -6, 2), (R(75), 0, R(-20)), 260, (0.7, 0.75, 1.0), size=4)


def set_kitchen_night():
    set_kitchen_dawn()
    for o in ("dawn_sun",):
        bpy.data.objects[o].data.energy = 0.0
    bpy.data.objects["window"].data.materials[0] = emissive("night_glass", "#1B2A4A", 1.0)
    cinematic._world(_sc(), top=(0.02, 0.025, 0.05), bottom=(0.005, 0.006, 0.012), strength=0.5)
    bpy.data.objects["pendant_light"].data.energy = 400


# ------------------------------------------------------------------ extra props
def helicopter(pos, rot_z=0):
    root = bpy.data.objects.new("helicopter", None); _sc().collection.objects.link(root); root.location = pos; root.rotation_euler = (0, 0, R(rot_z))
    body = mat("heli_body", hexc("#D23A2C")); dark = mat("heli_dark", hexc("#222222")); glass = mat("heli_glass", hexc("#9CC7E8"))
    part("uv_sphere", "heli_cabin", (0, 0, 1.0), (1.3, 0.8, 0.75), body, root)
    part("uv_sphere", "heli_glass", (-0.7, 0, 1.15), (0.6, 0.62, 0.5), glass, root)
    part("cylinder", "heli_tail", (2.0, 0, 1.2), (0.12, 0.12, 1.5), body, root, rot=(0, R(90), 0), vertices=16)
    part("cube", "heli_fin", (3.4, 0, 1.5), (0.25, 0.04, 0.45), body, root)
    part("cylinder", "heli_mast", (0, 0, 1.85), (0.08, 0.08, 0.15), dark, root, vertices=12)
    for a in (0, 90):
        part("cube", f"heli_rotor{a}", (0, 0, 2.0), (2.8, 0.09, 0.015), dark, root, rot=(0, 0, R(a + 20)))
    for y in (-0.6, 0.6):
        part("cube", f"heli_skid{y}", (0, y, 0.1), (1.3, 0.05, 0.05), dark, root, bevel=0.02)
    return root


def pipe(pos, length=8, radius=0.35, color="#4A4F55", rot_z=0):
    return part("cylinder", "pipe", pos, (radius, radius, length/2), mat("pipe", hexc(color)), None, rot=(0, R(90), R(rot_z)), vertices=40)


def paper(pos, lines, rot=(-90, 0, 0), size=(0.6, 0.8)):
    """A sheet of paper with text lines; rot defaults to lying flat facing up."""
    root = bpy.data.objects.new("paper", None); _sc().collection.objects.link(root)
    root.location = pos; root.rotation_euler = tuple(R(a) for a in rot)
    part("cube", "paper_sheet", (0, 0, 0), (size[0]/2, 0.002, size[1]/2), mat("paper", hexc("#F4F1E8")), root, bevel=0.002)
    z = size[1]/2 - 0.1
    for body, tsize, color in lines:
        t = text(body, (0, 0, 0), tsize, color); t.parent = root; t.location = (0, -0.004, z); t.rotation_euler = (R(90), 0, 0)
        z -= tsize * 1.7
    return root


def rocking_chair(pos, rot_z=0):
    root = bpy.data.objects.new("chair", None); _sc().collection.objects.link(root); root.location = pos; root.rotation_euler = (0, 0, R(rot_z))
    wood = mat("chair_wood", hexc("#6E4A2E"))
    part("cube", "chair_seat", (0, 0, 0.5), (0.3, 0.3, 0.04), wood, root, bevel=0.02)
    part("cube", "chair_back", (0, 0.28, 0.95), (0.3, 0.03, 0.45), wood, root, bevel=0.02)
    for x in (-0.28, 0.28):
        part("cube", f"rocker{x}", (x, 0, 0.06), (0.03, 0.42, 0.04), wood, root, bevel=0.02)
        part("cube", f"chair_leg{x}", (x, 0, 0.28), (0.03, 0.03, 0.22), wood, root)
    return root


# ------------------------------------------------------------------ What If Lab sets / props
def set_space(stars=350, seed=11):
    cinematic._world(_sc(), top=(0.004, 0.006, 0.02), bottom=(0.0, 0.0, 0.004), strength=1.0)
    rnd = random.Random(seed); m = emissive("star", "#FFFFFF", 6.0)
    for i in range(stars):
        th, ph = rnd.uniform(0, 6.283), rnd.uniform(-1.2, 1.2); r = 60
        x, y, z = r * math.cos(ph) * math.cos(th), r * math.cos(ph) * math.sin(th) + 20, r * math.sin(ph)
        part("uv_sphere", f"star{i}", (x, y, z), (rnd.uniform(0.04, 0.12),) * 3, m, None, segments=6, ring_count=4)
    # soft fill from the camera side so planets lit from behind still read
    cinematic._light('AREA', "space_fill", (3, -6, 3), (R(70), 0, R(25)), 900, (0.55, 0.7, 1.0), size=6)


def set_beach(time="day"):
    if time == "dark":
        _sky("#0A0F1E", "#02040A", 0.4); sun_e = 0.0
    else:
        _sky("#3E86C8", "#BFE0F2", 0.8); sun_e = 3.5
    _sea("#0F5A80")
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, -2, 0.02)); sand = bpy.context.object; sand.scale = (60, 14, 1)
    m = bpy.data.materials.new("beach_sand"); m["custom"] = True; m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (*hexc("#D8C08A"), 1); b.inputs["Roughness"].default_value = 1.0
    m.diffuse_color = (*hexc("#D8C08A"), 1); sand.data.materials.append(m)
    cinematic._light('SUN', "sun", (0, 0, 10), (R(50), 0, R(160)), sun_e, (1.0, 0.95, 0.85), size=R(1.5))
    cinematic._light('AREA', "fill", (-3, -8, 3), (R(70), 0, R(-20)), 150 if sun_e else 20, (0.8, 0.9, 1.0), size=4)


def planet(pos, radius, color, name="planet", land=None, glow=None):
    m = mat(name + "_m", hexc(color))
    p = part("uv_sphere", name, pos, (radius,) * 3, m, None, segments=64, ring_count=32)
    if land:      # a few continents as flattened bumps
        rnd = random.Random(5)
        for i in range(7):
            th, ph = rnd.uniform(0, 6.283), rnd.uniform(-0.9, 0.9)
            x = pos[0] + radius * 0.93 * math.cos(ph) * math.cos(th); y = pos[1] + radius * 0.93 * math.cos(ph) * math.sin(th); z = pos[2] + radius * 0.93 * math.sin(ph)
            part("uv_sphere", f"{name}_land{i}", (x, y, z), (radius * 0.35, radius * 0.25, radius * 0.18), mat(name + "_land", hexc(land)), None)
    if glow:
        p.data.materials[0] = emissive(name + "_glow", glow, 25.0)
        L = cinematic._light('POINT', name + "_light", pos, (0, 0, 0), 8000 * radius, hexc(glow), size=radius)
    return p


def beam(a, b, color="#FFE27A", width=0.06):
    ax, ay, az = a; bx, by, bz = b
    dx, dy, dz = bx - ax, by - ay, bz - az; L = math.sqrt(dx*dx + dy*dy + dz*dz)
    o = part("cylinder", "beam", ((ax+bx)/2, (ay+by)/2, (az+bz)/2), (width, width, L/2), emissive("beam_m", color, 8.0), None, vertices=16)
    o.rotation_euler = (0, math.atan2(math.hypot(dx, dy), dz), math.atan2(dy, dx))
    return o


# ------------------------------------------------------------------ Blocky Life Stories: original toy-block characters
BLOCKY_SKIN = {"light": "#F6D2B0", "tan": "#E2AE80", "brown": "#B07850", "dark": "#7A4E30"}


def blocky(cast):
    """Rounded toy-block person. Same part names as chars.character so expression() works."""
    name = cast["name"]; lk = {"skin": "tan", "shirt": "#3D7CC9", "pants": "#2E3A4F", "hair": "#2A1F1A", **cast.get("look", {})}
    root = bpy.data.objects.new(name, None); bpy.context.collection.objects.link(root)
    sk = mat(f"{name}_skin", hexc(BLOCKY_SKIN.get(lk["skin"], lk["skin"]) if lk["skin"] in BLOCKY_SKIN else lk["skin"]))
    sh, pa = mat(f"{name}_shirt", hexc(lk["shirt"])), mat(f"{name}_pants", hexc(lk["pants"]))
    ink, white = mat("ink", hexc(chars.INK)), mat("eye_white", (1, 1, 1))
    for s_ in (-1, 1):
        part("cube", f"{name}_leg{s_}", (s_ * 0.14, 0, 0.36), (0.12, 0.13, 0.36), pa, root, bevel=0.05)
        part("cube", f"{name}_shoe{s_}", (s_ * 0.14, -0.03, 0.05), (0.13, 0.17, 0.06), ink, root, bevel=0.04)
    part("cube", f"{name}_torso", (0, 0, 1.05), (0.3, 0.17, 0.34), sh, root, bevel=0.07)
    for s_ in (-1, 1):
        piv = bpy.data.objects.new(f"{name}_armpivot{s_}", None); bpy.context.collection.objects.link(piv)
        piv.parent = root; piv.location = (s_ * 0.4, 0, 1.33); piv.rotation_euler = (0, -s_ * 0.06, 0)
        part("cube", f"{name}_arm{s_}", (0, 0, -0.3), (0.1, 0.11, 0.3), sh, piv, bevel=0.05)
        part("cube", f"{name}_hand{s_}", (0, 0, -0.64), (0.09, 0.09, 0.07), sk, piv, bevel=0.04)
    hz = 1.86
    part("cube", f"{name}_head", (0, 0, hz), (0.34, 0.3, 0.3), sk, root, bevel=0.12)
    if lk.get("hair"):
        part("cube", f"{name}_hair", (0, 0.03, hz + 0.27), (0.36, 0.32, 0.08), mat(f"{name}_hair", hexc(lk["hair"])), root, bevel=0.06)
    for s_ in (-1, 1):
        part("cube", f"{name}_eyew{s_}", (s_ * 0.13, -0.3, hz + 0.04), (0.075, 0.012, 0.09), white, root, bevel=0.03)
        part("cube", f"{name}_pupil{s_}", (s_ * 0.13, -0.315, hz + 0.03), (0.04, 0.01, 0.05), ink, root, bevel=0.02)
        part("cube", f"{name}_brow{s_}", (s_ * 0.13, -0.31, hz + 0.17), (0.07, 0.01, 0.014), ink, root)
    part("cube", f"{name}_mouth", (0, -0.31, hz - 0.14), (0.07, 0.01, 0.012), ink, root)
    root["head_z"] = hz
    root.location = cast.get("pos", (0, 0, 0)); root.rotation_euler = (0, 0, R(cast.get("rot", 0)))
    s_ = cast.get("scale", 1.0); root.scale = (s_, s_, s_)
    for side, ang in cast.get("arms", {}).items():
        bpy.data.objects[f"{name}_armpivot{side}"].rotation_euler = (R(ang[1] if len(ang) > 1 else 0), R(ang[0]), 0)
    expression(name, cast.get("expr", "neutral"))
    return root


def blocky_dog(pos, rot_z=0, color="#C8955A"):
    root = bpy.data.objects.new("dog", None); _sc().collection.objects.link(root); root.location = pos; root.rotation_euler = (0, 0, R(rot_z))
    m = mat("dog_fur", hexc(color)); ink = mat("ink", hexc(chars.INK))
    part("cube", "dog_body", (0, 0, 0.42), (0.18, 0.38, 0.16), m, root, bevel=0.06)
    part("cube", "dog_head", (0, -0.45, 0.62), (0.16, 0.16, 0.15), m, root, bevel=0.06)
    for s_ in (-1, 1):
        part("cube", f"dog_ear{s_}", (s_ * 0.13, -0.42, 0.8), (0.04, 0.05, 0.08), ink, root, bevel=0.02)
        part("cube", f"dog_eye{s_}", (s_ * 0.07, -0.62, 0.66), (0.025, 0.01, 0.03), ink, root)
        for f in (-1, 1):
            part("cube", f"dog_leg{s_}{f}", (s_ * 0.12, f * 0.26, 0.14), (0.05, 0.05, 0.14), m, root, bevel=0.02)
    part("cube", "dog_nose", (0, -0.62, 0.58), (0.035, 0.02, 0.025), ink, root)
    part("cube", "dog_tail", (0, 0.42, 0.62), (0.03, 0.12, 0.03), m, root, rot=(R(40), 0, 0))
    return root


def set_town(time="day"):
    if time == "evening":
        _sky("#F2A15C", "#3B2F55"); sun_rot, sun_col, sun_e = (R(78), 0, R(200)), (1.0, 0.7, 0.45), 3.0
    else:
        _sky("#5AA7E0", "#CFE8F7", 0.8); sun_rot, sun_col, sun_e = (R(45), R(10), R(150)), (1.0, 0.97, 0.9), 3.5
    box("grass", (0, 0, -0.05), (60, 60, 0.1), "#5FA845", bevel=0)
    box("road", (0, 3.2, 0.005), (60, 2.4, 0.02), "#4A4E55", bevel=0)
    for i in range(12):
        box(f"road_line{i}", (-15 + i * 2.8, 3.2, 0.02), (1.2, 0.12, 0.01), "#F2E6A0", bevel=0)
    box("sidewalk", (0, 1.6, 0.03), (60, 0.8, 0.06), "#C9C9C9", bevel=0)
    rnd = random.Random(21)
    cols = ["#E8A3A3", "#A3C8E8", "#F2D492", "#B6E0A3", "#D6B3E8"]
    for i in range(7):
        x = -9 + i * 3.0; c = cols[i % len(cols)]
        box(f"house{i}", (x, 6.2, 1.1), (2.4, 2.2, 2.2), c, bevel=0.08)
        box(f"roof{i}", (x, 6.2, 2.45), (2.7, 2.5, 0.5), "#8A4A3A", bevel=0.1)
        box(f"door{i}", (x + 0.4, 5.08, 0.6), (0.5, 0.04, 1.1), "#6A4A30", bevel=0.02)
        box(f"win{i}", (x - 0.55, 5.08, 1.3), (0.55, 0.04, 0.5), "#BFE3F7", bevel=0.01)
    for i in range(6):
        x = -8 + i * 3.2 + rnd.uniform(-0.4, 0.4)
        box(f"trunk{i}", (x, 1.0, 0.6), (0.2, 0.2, 1.2), "#7A5232", bevel=0.03)
        box(f"leaves{i}", (x, 1.0, 1.55), (0.9, 0.9, 0.9), "#3E8A3A", bevel=0.15)
    cinematic._light('SUN', "sun", (0, 0, 10), sun_rot, sun_e, sun_col, size=R(2))
    cinematic._light('AREA', "fill", (-3, -8, 3), (R(70), 0, R(-20)), 260, (0.85, 0.9, 1.0), size=5)


SETS = {"bedroom_night": set_bedroom_night, "kitchen_dawn": set_kitchen_dawn, "kitchen_night": set_kitchen_night,
        "underwater": set_underwater, "studio": set_studio, "end_card": set_end_card,
        "offshore_deck": set_offshore_deck, "pool": set_pool, "porch_sunset": set_porch_sunset,
        "space": set_space, "beach": set_beach, "town": set_town}


# ------------------------------------------------------------------ spec -> scene
def build_shot(scene):
    s = dict(scene)
    SETS[s.get("set", "studio")](**s.get("set_args", {}))
    for c in s.get("cast", []):
        blocky(c) if c.get("style") == "blocky" else person(c)
    for d in ([s["diver"]] if "diver" in s else []) + s.get("divers", []):
        nm = d.get("name", "Eli"); r, hz = diver(name=nm, base=d.get("as", nm))
        r.location = d.get("pos", (0, 0, 0)); r.rotation_euler = tuple(R(a) for a in d.get("rot", (0, 0, 0)))
        for side, ang in d.get("arms", {}).items():
            bpy.data.objects[f"{nm}_armpivot{side}"].rotation_euler = (R(ang[1] if len(ang) > 1 else 0), R(ang[0]), 0)
        expression(nm, d.get("expr", "neutral"))
        if d.get("lamp", True): cinematic._helmet_lamp_beam(nm)
    for p in s.get("props", []):
        kind = p["type"]
        if kind == "box":
            box(p.get("name", "prop"), p["pos"], p["size"], p["color"], bevel=p.get("bevel", 0.02), rot=p.get("rot", (0, 0, 0)))
        elif kind == "sphere":
            part("uv_sphere", p.get("name", "ball"), p["pos"], p["size"], mat(p.get("name", "ball") + "_m", hexc(p["color"])), None)
        elif kind == "cylinder":
            part("cylinder", p.get("name", "cyl"), p["pos"], p["size"], mat(p.get("name", "cyl") + "_m", hexc(p["color"])), None,
                 rot=tuple(R(a) for a in p.get("rot", (0, 0, 0))), vertices=32)
        elif kind == "text":
            text(p["text"], p["pos"], p["size"], p["color"], bold=p.get("bold", True), rot=p.get("rot", (90, 0, 0)), emit=p.get("emit"))
        elif kind == "phone":
            phone(p["pos"], p.get("rot", (0, 0, 0)), p["lines"], scale=p.get("scale", 1.0))
        elif kind == "helicopter":
            helicopter(p["pos"], p.get("rot", 0))
        elif kind == "pipe":
            pipe(p["pos"], p.get("length", 8), p.get("radius", 0.35), p.get("color", "#4A4F55"), p.get("rot", 0))
        elif kind == "paper":
            paper(p["pos"], p["lines"], tuple(p.get("rot", (-90, 0, 0))), tuple(p.get("size", (0.6, 0.8))))
        elif kind == "chair":
            rocking_chair(p["pos"], p.get("rot", 0))
        elif kind == "bubble_stream":
            rnd = random.Random(7); m = mat("bubble", hexc("#9FD3F0")); x, y, z = p["pos"]
            for i in range(p.get("count", 14)):
                r = rnd.uniform(0.012, 0.035)
                part("uv_sphere", f"stream{i}", (x + rnd.uniform(-0.04, 0.04), y + rnd.uniform(-0.04, 0.04), z + i * p.get("spacing", 0.09)), (r,)*3, m, None, segments=10, ring_count=6)
        elif kind == "planet":
            planet(p["pos"], p["radius"], p.get("color", "#2F6FB5"), p.get("name", "planet"), p.get("land"), p.get("glow"))
        elif kind == "beam":
            beam(p["a"], p["b"], p.get("color", "#FFE27A"), p.get("width", 0.06))
        elif kind == "dog":
            blocky_dog(p["pos"], p.get("rot", 0), p.get("color", "#C8955A"))
        elif kind == "light":
            cinematic._light(p.get("light", "AREA"), p.get("name", "extra"), p["pos"], tuple(R(a) for a in p.get("rot", (0, 0, 0))),
                             p.get("energy", 200), hexc(p.get("color", "#FFFFFF")), size=p.get("size", 1))
    if s.get("bubbles"):
        bubbles(s["bubbles"], seed=s.get("seed", 1))
    if "camera" in s:
        c = s["camera"]; camera(c["pos"], c["target"], lens=c.get("lens", 35), fstop=c.get("fstop"))
