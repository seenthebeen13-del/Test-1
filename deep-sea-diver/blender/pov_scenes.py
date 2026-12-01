"""Cinematic stills for the POV Shorts (one still per shot; motion is added in the edit).

  xvfb-run -a -s "-screen 0 1920x1080x24" blender -b --factory-startup -P pov_scenes.py -- <short> <shot#> <out.png>

Shot numbers match deep-sea-diver/shorts/<short>_shots.csv.
"""
import bpy, bmesh, sys, os, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
bpy.ops.wm.read_factory_settings(use_empty=True)
import chars, cinematic
from chars import mat, hexc, part
from props import diver, helmet, YELLOW

SHORT, SHOT, OUT = sys.argv[sys.argv.index("--")+1:][:3]
SHOT = int(SHOT)
FONT = bpy.data.fonts.load("/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf")
FONT_REG = bpy.data.fonts.load("/usr/share/fonts/opentype/inter/Inter-Regular.otf") if os.path.exists("/usr/share/fonts/opentype/inter/Inter-Regular.otf") else FONT
sc = bpy.context.scene
sc.render.resolution_x, sc.render.resolution_y = 1080, 1920
w = bpy.data.worlds.new("w"); sc.world = w
random.seed(SHOT)
R = math.radians

# ------------------------------------------------------------------ helpers
def camera(loc, target, lens=35, fstop=None):
    bpy.ops.object.camera_add(location=loc); cam = bpy.context.object; sc.camera = cam
    cam.data.lens = lens
    t = bpy.data.objects.new("cam_target", None); sc.collection.objects.link(t); t.location = target
    c = cam.constraints.new('TRACK_TO'); c.target = t; c.track_axis = 'TRACK_NEGATIVE_Z'; c.up_axis = 'UP_Y'
    if fstop:
        cam.data.dof.use_dof = True; cam.data.dof.focus_object = t; cam.data.dof.aperture_fstop = fstop
    return cam

def box(name, loc, size, color, bevel=0.02, rot=(0, 0, 0)):
    return part("cube", name, loc, (size[0]/2, size[1]/2, size[2]/2), mat(name + "_m", hexc(color)), None, rot=rot, bevel=bevel)

def text(body, loc, size, color, font=FONT, rot=(R(90), 0, 0), align='CENTER', emit=1.5):
    bpy.ops.object.text_add(location=loc, rotation=rot); t = bpy.context.object
    t.data.body = body; t.data.align_x = align; t.data.align_y = 'CENTER'; t.data.size = size; t.data.font = font
    m = mat(f"txt_{color}", hexc(color)); t.data.materials.append(m)
    return t

def emissive(name, color, strength):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*hexc(color), 1)
    b.inputs["Emission Color"].default_value = (*hexc(color), 1); b.inputs["Emission Strength"].default_value = strength
    return m

def person(name, loc, rot_z=0, **over):
    look = {**chars.CAST[name], **over}
    c = chars.character(name, **look); c.location = loc; c.rotation_euler = (0, 0, rot_z)
    for o in c.children_recursive:
        if o.name.endswith("_shadow"): o.hide_render = True
    return c

def pose_arm(name, side, y_deg, x_deg=0):
    bpy.data.objects[f"{name}_armpivot{side}"].rotation_euler = (R(x_deg), R(y_deg), 0)

def smile(name):
    c = bpy.data.objects[name]; hz = c["head_z"]
    bpy.data.objects[f"{name}_mouth"].hide_render = True
    m = part("torus", f"{name}_smile", (0, -0.3, hz-0.1), (0.075, 0.02, 0.05), mat("ink", hexc(chars.INK)), c,
             rot=(R(90), 0, 0), major_radius=1, minor_radius=0.2)
    bm = bmesh.new(); bm.from_mesh(m.data)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.y > 0.05], context='VERTS'); bm.to_mesh(m.data); bm.free()

def tear(name, side=1):
    c = bpy.data.objects[name]; hz = c["head_z"]
    part("uv_sphere", f"{name}_tear{side}", (side*0.12, -0.3, hz-0.05), (0.018, 0.012, 0.03), mat("tear", hexc("#BFE6FF")), c)

def phone(loc, rot, lines, glow="#2A6FDB", screen_bg="#0E1B2E", scale=1.0):
    """A phone with an emissive screen; lines = [(text, size, color), ...] top to bottom."""
    root = bpy.data.objects.new("phone", None); sc.collection.objects.link(root)
    root.location = loc; root.rotation_euler = rot; root.scale = (scale, scale, scale)
    part("cube", "phone_body", (0, 0, 0), (0.36, 0.03, 0.74), mat("phone_body", hexc("#151515")), root, bevel=0.05)
    scr = part("cube", "phone_screen", (0, -0.031, 0), (0.33, 0.002, 0.7), mat("phone_screen_m", hexc(screen_bg)), root, bevel=0.03)
    scr.data.materials[0] = emissive("phone_glow", screen_bg, 0.15)
    z = 0.5
    for body, size, color in lines:
        t = text(body, (0, -0.04, z), size, color, rot=(R(90), 0, 0))
        t.parent = root; t.location = (0, -0.04, z); t.rotation_euler = (R(90), 0, 0)
        t.data.materials[0] = emissive(f"ph_{body[:6]}", color, 0.9)
        z -= size * 1.6
    L = cinematic._light('AREA', "phone_light", (0, 0, 0), (0, 0, 0), 6, hexc(glow), size=0.4)
    L.parent = root; L.location = (0, -0.3, 0); L.rotation_euler = (R(-90), 0, 0)   # shines outward onto faces, not back onto the screen
    return root

# ------------------------------------------------------------------ sets
def bedroom_night():
    cinematic._world(sc, top=(0.01, 0.015, 0.035), bottom=(0.004, 0.005, 0.012), strength=0.6)
    box("floor", (0, 0, -0.05), (12, 12, 0.1), "#3A2E28", bevel=0)
    box("wall_back", (0, 3, 2), (12, 0.1, 4.2), "#2B3445", bevel=0)
    box("wall_left", (-3.5, 0, 2), (0.1, 12, 4.2), "#2B3445", bevel=0)
    win = box("window", (1.6, 2.94, 2.3), (1.4, 0.02, 1.5), "#0B1630", bevel=0)
    win.data.materials[0] = emissive("moon_glass", "#3D5A9E", 2.0)
    box("bed", (-1.2, 1.4, 0.3), (2.0, 2.6, 0.6), "#2E4A6B")
    box("blanket", (-1.2, 1.0, 0.65), (2.05, 1.8, 0.14), "#4C6E99")
    box("pillow", (-1.2, 2.4, 0.72), (1.2, 0.5, 0.22), "#D8D8D8", bevel=0.08)
    box("nightstand", (0.35, 2.2, 0.35), (0.7, 0.6, 0.7), "#5A4232")
    cinematic._light('AREA', "moonlight", (2.5, 1.5, 3.5), (R(50), 0, R(120)), 120, (0.5, 0.65, 1.0), size=2)

def kitchen_dawn():
    cinematic._world(sc, top=(0.35, 0.28, 0.2), bottom=(0.08, 0.06, 0.05))
    box("floor", (0, 0, -0.05), (12, 12, 0.1), "#7A6A58", bevel=0)
    box("wall_back", (0, 3, 2), (12, 0.1, 4.2), "#C9B79C", bevel=0)
    box("wall_right", (3.5, 0, 2), (0.1, 12, 4.2), "#BFAE93", bevel=0)
    win = box("window", (-1.6, 2.94, 2.2), (1.6, 0.02, 1.4), "#FFD9A0", bevel=0)
    win.data.materials[0] = emissive("dawn_glass", "#FFC680", 4.0)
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

def underwater_harbor(density=0.09):
    cinematic._world(sc, top=(0.04, 0.12, 0.09), bottom=(0.003, 0.01, 0.008))
    cinematic._water_volume(density, color=(0.16, 0.32, 0.2), aniso=0.6)
    cinematic._sand_floor(-1.9)
    for i in range(5):
        part("uv_sphere", f"silt{i}", (random.uniform(-2, 2), random.uniform(0, 3), -1.95), (random.uniform(0.5, 1.1), 0.5, 0.2), mat("rock", hexc("#1E1A14")), None)
    for x in (-1.6, 1.8):
        part("cylinder", f"piling{x}", (x, 2.6, 0.5), (0.22, 0.22, 3), mat("piling", hexc("#3A2C1E")), None, vertices=20)
    cinematic._light('SUN', "surface", (0, 0, 10), (R(10), 0, 0), 0.6, (0.6, 0.9, 0.7), size=R(2))
    cinematic._light('AREA', "key", (-2.5, -4, 3), (R(55), 0, R(-30)), 120, (0.7, 0.95, 0.85), size=3)

def bubbles(n, xr, zr, yr, size=(0.02, 0.07)):
    m = mat("bubble", hexc("#9FD3F0"))
    for i in range(n):
        r = random.uniform(*size)
        part("uv_sphere", f"b{i}", (random.uniform(*xr), random.uniform(*yr), random.uniform(*zr)), (r, r, r), m, None, segments=12, ring_count=8)

def end_card():
    cinematic._world(sc, top=(0.02, 0.1, 0.17), bottom=(0.002, 0.008, 0.02))
    for i, col in enumerate(["#1C4A73", "#25608F", "#2F77AA", YELLOW]):
        box(f"step{i}", (-1.1 + i*0.75, 0.6, -2.2 + (i+1)*0.22), (0.7, 0.5, (i+1)*0.44), col)
    text("EVERY LEVEL", (0, 0, 1.1), 0.5, YELLOW)
    text("STORIES", (0, 0, 0.55), 0.36, "#FFFFFF")
    text("Full story:", (0, 0, -0.2), 0.17, "#9FD3F0", font=FONT_REG)
    text("Every Level of Deep Sea Diver", (0, 0, -0.48), 0.2, "#FFFFFF")
    cinematic._light('SPOT', "card_spot", (0, -3, 4), (R(40), 0, 0), 1200, (1.0, 0.95, 0.85), size=0.3, spot=R(70))
    cinematic._light('AREA', "card_fill", (0, -5, 0), (R(90), 0, 0), 80, (0.6, 0.85, 1.0), size=6)
    camera((0, -6, 0.2), (0, 0, 0.2), lens=40)

# ------------------------------------------------------------------ Eli: first paycheck
def eli(shot):
    if shot == 1:      # phone buzzing on nightstand, 4:02 AM
        bedroom_night()
        phone((0.35, 2.15, 0.71), (R(-80), 0, R(8)), [("4:02", 0.16, "#FFFFFF"), ("DIRECT DEPOSIT", 0.045, "#9FD3F0"),
              ("$1,612.40", 0.085, "#7CFFB0"), ("received", 0.04, "#C8D2E0")], scale=0.6)
        camera((0.9, 1.45, 1.25), (0.35, 2.15, 0.72), lens=45, fstop=2.0)
    elif shot == 2:    # Eli's face lit by the phone
        bedroom_night()
        e = person("Eli", (-0.9, 1.2, 0.25), rot_z=R(-10))
        pose_arm("Eli", 1, -60, x_deg=-50)
        phone((-0.55, 0.62, 1.95), (R(-15), 0, R(-15)), [("$1,612.40", 0.08, "#7CFFB0")], scale=0.5)
        camera((-0.75, -0.6, 2.25), (-0.88, 1.2, 2.2), lens=55, fstop=2.2)
    elif shot == 3:    # calendar: RENT DUE tomorrow
        bedroom_night()
        phone((0, 0, 1.5), (0, 0, 0), [("DECEMBER", 0.06, "#C8D2E0"), ("TOMORROW", 0.05, "#FF6B6B"),
              ("RENT DUE", 0.11, "#FF4A3D"), ("$1,100", 0.09, "#FFFFFF")], scale=1.6)
        camera((0, -2.6, 1.5), (0, 0, 1.5), lens=50, fstop=4)
    elif shot == 4:    # flashback: Eli in black harbor water
        underwater_harbor()
        r, hz = diver(); r.location = (0, 0.5, -0.6); r.rotation_euler = (0, R(-6), R(8))
        pose_arm("Eli", 1, -40); pose_arm("Eli", -1, 50)
        cinematic._helmet_lamp_beam()
        bubbles(25, (-1, 1), (0, 3), (-0.5, 1))
        camera((0.6, -4.2, 1.0), (0, 0.5, 0.9), lens=35, fstop=2.8)
    elif shot == 5:    # inspection camera sinking into silt
        underwater_harbor(0.07)
        cam_body = box("insp_camera", (0.1, 0.6, -1.55), (0.36, 0.26, 0.24), "#2A2A2A", bevel=0.03, rot=(R(10), R(25), R(-15)))
        part("cylinder", "insp_lens", (0.02, 0.45, -1.5), (0.09, 0.09, 0.08), mat("lens", hexc("#FFF3B0")), None, rot=(R(80), 0, R(-15)), vertices=24)
        for i in range(10):    # silt cloud
            part("uv_sphere", f"cloud{i}", (random.uniform(-0.5, 0.6), random.uniform(0.3, 0.9), -1.8 + random.uniform(0, 0.3)),
                 (random.uniform(0.15, 0.35),)*3, mat("silt_cloud", hexc("#4A4636")), None)
        part("uv_sphere", "glove", (-0.65, 0.4, -1.1), (0.16, 0.13, 0.12), mat("glove", hexc("#1A1A1A")), None)
        part("cylinder", "sleeve", (-1.0, 0.35, -0.95), (0.1, 0.1, 0.4), mat("Eli_shirt", hexc("#2F5D7C")), None, rot=(0, R(70), 0), vertices=20)
        bubbles(12, (-0.8, 0.6), (-1.4, 0), (0, 0.8))
        camera((0.2, -1.6, -0.9), (0, 0.6, -1.5), lens=40, fstop=2.0)
    elif shot in (6, 7):   # calculator
        bedroom_night()
        lines = [("1,612", 0.09, "#C8D2E0"), ("- 1,100", 0.09, "#FF8A80"), ("", 0.04, "#FFFFFF")]
        lines.append(("= 512", 0.15, "#7CFFB0") if shot == 7 else ("= ?", 0.15, "#FFFFFF"))
        phone((0, 0, 1.5), (0, 0, 0), lines, scale=1.6)
        camera((0, -2.6, 1.5), (0, 0, 1.5), lens=50, fstop=4)
    elif shot == 8:    # Denise home at dawn in uniform
        kitchen_dawn()
        d = person("Denise", (-1.4, 1.2, 0), rot_z=R(25), shirt="#3F8F8A")
        box("bag", (-1.85, 1.1, 0.9), (0.3, 0.15, 0.35), "#5A3E2B")
        camera((0.8, -3.2, 1.6), (-1.2, 1.0, 1.5), lens=40, fstop=2.8)
    elif shot == 9:    # cereal box on table
        kitchen_dawn()
        e = person("Eli", (0.9, 1.25, 0), rot_z=R(-20))
        pose_arm("Eli", -1, 0, x_deg=-70)
        cb = box("cereal", (0.2, 0.35, 1.08), (0.32, 0.12, 0.5), "#E8A13A")
        t = text("CRUNCH", (0.2, 0.28, 1.15), 0.06, "#B5241C"); t.rotation_euler = (R(90), 0, 0)
        camera((0.3, -2.3, 1.7), (0.45, 0.7, 1.45), lens=38, fstop=2.2)
    elif shot == 10:   # envelope marked RENT slides across
        kitchen_dawn()
        box("envelope", (0, 0.3, 0.8), (0.5, 0.32, 0.015), "#F4EFE4", bevel=0.005, rot=(0, 0, R(8)))
        t = text("RENT", (0, 0.3, 0.812), 0.09, "#B5241C", rot=(0, 0, R(8)))
        part("uv_sphere", "hand", (0.32, 0.25, 0.83), (0.075, 0.075, 0.06), mat("Eli_skin", hexc(chars.SKIN["brown"])), None)
        box("cereal", (-0.5, 0.6, 1.03), (0.32, 0.12, 0.5), "#E8A13A")
        camera((0.4, -0.9, 1.6), (0, 0.35, 0.82), lens=45, fstop=2.0)
    elif shot in (11, 12):   # Denise holding the envelope; close-up
        kitchen_dawn()
        d = person("Denise", (0, 0.9, 0), rot_z=0, shirt="#3F8F8A")
        pose_arm("Denise", 1, 0, x_deg=-80); pose_arm("Denise", -1, 0, x_deg=-80)
        hz = d["head_z"]
        box("envelope", (0, 0.3, hz-0.75), (0.5, 0.015, 0.32), "#F4EFE4", bevel=0.005)
        text("RENT", (0, 0.29, hz-0.75), 0.09, "#B5241C")
        if shot == 12:
            smile("Denise"); tear("Denise", 1)
            camera((0.05, -1.0, hz+0.05), (0, 0.9, hz), lens=60, fstop=1.8)
        else:
            camera((0.6, -2.4, hz-0.1), (0, 0.9, hz-0.4), lens=40, fstop=2.4)
    elif shot == 13:   # Eli smiling, morning light
        kitchen_dawn()
        e = person("Eli", (0, 1.0, 0), rot_z=R(-8)); smile("Eli")
        hz = e["head_z"]
        camera((-0.3, -1.2, hz+0.05), (0, 1.0, hz), lens=55, fstop=1.8)
    elif shot == 14:
        end_card()

SCENES = {"eli_first_paycheck": eli}
SCENES[SHORT](SHOT)
cinematic.look(sc)
sc.eevee.use_motion_blur = False
sc.render.filepath = OUT
bpy.ops.render.render(write_still=True)
print("RENDER_OK", SHORT, SHOT)
