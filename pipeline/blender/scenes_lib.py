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


def _font(path):
    path = path if os.path.exists(path) else FONT_BOLD
    return bpy.data.fonts.get(os.path.basename(path)) or bpy.data.fonts.load(path)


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
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*hexc(color), 1)
    b.inputs["Emission Color"].default_value = (*hexc(color), 1); b.inputs["Emission Strength"].default_value = strength
    return m


def text(body, pos, size, color, bold=True, rot=(90, 0, 0), emit=None):
    bpy.ops.object.text_add(location=pos, rotation=tuple(R(a) for a in rot)); t = bpy.context.object
    t.data.body = body; t.data.align_x = 'CENTER'; t.data.align_y = 'CENTER'; t.data.size = size
    t.data.font = _font(FONT_BOLD if bold else FONT_REG)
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


SETS = {"bedroom_night": set_bedroom_night, "kitchen_dawn": set_kitchen_dawn,
        "underwater": set_underwater, "studio": set_studio, "end_card": set_end_card}


# ------------------------------------------------------------------ spec -> scene
def build_shot(scene):
    s = dict(scene)
    SETS[s.get("set", "studio")](**s.get("set_args", {}))
    for c in s.get("cast", []):
        person(c)
    if "diver" in s:
        r, hz = diver(); d = s["diver"]
        r.location = d.get("pos", (0, 0, 0)); r.rotation_euler = tuple(R(a) for a in d.get("rot", (0, 0, 0)))
        for side, ang in d.get("arms", {}).items():
            bpy.data.objects[f"Eli_armpivot{side}"].rotation_euler = (R(ang[1] if len(ang) > 1 else 0), R(ang[0]), 0)
        if d.get("lamp", True): cinematic._helmet_lamp_beam()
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
        elif kind == "light":
            cinematic._light(p.get("light", "AREA"), p.get("name", "extra"), p["pos"], tuple(R(a) for a in p.get("rot", (0, 0, 0))),
                             p.get("energy", 200), hexc(p.get("color", "#FFFFFF")), size=p.get("size", 1))
    if s.get("bubbles"):
        bubbles(s["bubbles"], seed=s.get("seed", 1))
    if "camera" in s:
        c = s["camera"]; camera(c["pos"], c["target"], lens=c.get("lens", 35), fstop=c.get("fstop"))
