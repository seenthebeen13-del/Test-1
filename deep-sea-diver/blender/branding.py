"""Channel art for Every Level Stories (series-wide, not tied to one episode).

  xvfb-run -a blender -b --factory-startup -P branding.py -- avatar <out.png>   # 800x800 profile picture
  xvfb-run -a blender -b --factory-startup -P branding.py -- banner <out.png>   # 2560x1440 banner

Motif: a staircase of 'levels', with characters in different jobs climbing it.
The banner keeps text and characters inside YouTube's 1546x423 safe area.
Orthographic camera: 1 world unit = 100 px.
"""
import bpy, sys, os, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
bpy.ops.wm.read_factory_settings(use_empty=True)
import chars
from chars import mat, hexc, part

MODE, OUT = sys.argv[sys.argv.index("--")+1:][:2]
FONT = bpy.data.fonts.load("/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf")
NAVY, DEEP, YELLOW = "#0E2A47", "#0B2340", "#F2B705"
STEP_COLORS = ["#1C4A73", "#25608F", "#2F77AA", "#F2B705"]   # the top level is gold
sc = bpy.context.scene
chars.workbench(sc)
w = bpy.data.worlds.new("bg"); sc.world = w; w.color = hexc(NAVY)
random.seed(7)

def ortho_camera(width_units):
    bpy.ops.object.camera_add(location=(0, -20, 0), rotation=(math.radians(90), 0, 0))
    cam = bpy.context.object; sc.camera = cam
    cam.data.type = 'ORTHO'; cam.data.ortho_scale = width_units

def text(body, x, z, size, color, align='CENTER'):
    bpy.ops.object.text_add(location=(x, -1, z), rotation=(math.radians(90), 0, 0)); t = bpy.context.object
    t.data.body = body; t.data.align_x = align; t.data.align_y = 'CENTER'; t.data.size = size
    t.data.font = FONT; t.data.materials.append(mat(f"txt_{color}", hexc(color)))
    return t

def step(name, x, z_base, width, height, color, depth=0.6):
    part("cube", name, (x, 0.4, z_base + height/2), (width/2, depth/2, height/2), mat(f"step_{color}", hexc(color)), None)

def hat(kind, root, hz):
    if kind == "hardhat":
        m = mat("hardhat", hexc(YELLOW))
        part("uv_sphere", "hh_dome", (0, 0.02, hz+0.17), (0.37, 0.35, 0.25), m, root)
        part("cylinder", "hh_brim", (0, 0, hz+0.1), (0.44, 0.42, 0.02), m, root, vertices=32)
    elif kind == "chef":
        m = mat("chef", hexc("#FAFAFA"))
        part("cylinder", "chef_band", (0, 0, hz+0.3), (0.3, 0.28, 0.1), m, root, vertices=32)
        part("uv_sphere", "chef_puff", (0, 0, hz+0.58), (0.38, 0.35, 0.26), m, root)
    elif kind == "pilot":
        m = mat("pilot", hexc("#1F2C4A"))
        part("cylinder", "pilot_cap", (0, 0.02, hz+0.27), (0.34, 0.32, 0.1), m, root, vertices=32)
        part("cylinder", "pilot_top", (0, 0.02, hz+0.38), (0.4, 0.38, 0.04), m, root, vertices=32)
        part("cube", "pilot_band", (0, -0.31, hz+0.3), (0.16, 0.01, 0.03), mat("gold", hexc(YELLOW)), root)
        part("cylinder", "pilot_brim", (0, -0.3, hz+0.19), (0.22, 0.14, 0.015), mat("ink", hexc(chars.INK)), root, vertices=32)

def climber(name, x, z, scale, kind=None, arms_up=False, **look):
    c = chars.character(name, **look)
    hz = c["head_z"]
    if kind:
        for o in c.children_recursive:
            if o.name.endswith("_hair"): o.hide_render = True
        hat(kind, c, hz)
    for o in c.children_recursive:
        if o.name.endswith("_shadow"): o.hide_render = True
    if arms_up:
        bpy.data.objects[f"{name}_armpivot1"].rotation_euler = (0, math.radians(-150), 0)
        bpy.data.objects[f"{name}_armpivot-1"].rotation_euler = (0, math.radians(150), 0)
        bpy.data.objects[f"{name}_mouth"].hide_render = True
        part("torus", f"{name}_grin", (0, -0.3, hz-0.11), (0.08, 0.02, 0.06), mat("ink", hexc(chars.INK)), c,
             rot=(math.radians(90), 0, 0), major_radius=1, minor_radius=0.2)
    c.location = (x, 0, z); c.scale = (scale, scale, scale)
    return c

def star(x, z, r):
    import bmesh
    me = bpy.data.meshes.new("star"); bm = bmesh.new()
    pts = [bm.verts.new((r*(1 if i % 2 == 0 else 0.45)*math.sin(i*math.pi/5), 0, r*(1 if i % 2 == 0 else 0.45)*math.cos(i*math.pi/5))) for i in range(10)]
    bm.faces.new(pts); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new("star", me); sc.collection.objects.link(o); o.location = (x, -0.5, z)
    me.materials.append(mat("gold", hexc(YELLOW)))

def bubbles(n, xr, zr, rmin=0.04, rmax=0.12):
    m = mat("dot", hexc("#2B5A85"))
    for i in range(n):
        r = random.uniform(rmin, rmax)
        part("uv_sphere", f"b{i}", (random.uniform(*xr), 2, random.uniform(*zr)), (r, r, r), m, None, segments=12, ring_count=8)

LOOKS = [
    dict(height=1.0, skin="tan",   shirt="#E07A2E", pants="#2E3A4F", hair="#2A1F1A", hair_style="short"),   # hard hat
    dict(height=1.0, skin="light", shirt="#ECECEC", pants="#3B3B3B", hair="#8A5A2B", hair_style="short"),   # chef
    dict(height=1.0, skin="dark",  shirt="#DCE6F0", pants="#1F2C4A", hair="#1E1A17", hair_style="short"),   # pilot
    dict(height=1.0, skin="brown", shirt="#3D7CC9", pants="#2E3A4F", hair="#1E1A17", hair_style="puffs"),   # top level
]
HATS = ["hardhat", "chef", "pilot", None]

if MODE == "avatar":
    sc.render.resolution_x = sc.render.resolution_y = 800
    ortho_camera(8.0)
    part("cylinder", "disc", (0, 3, 0), (3.7, 3.7, 0.05), mat("disc", hexc(DEEP)), None, rot=(math.radians(90), 0, 0), vertices=96)
    base, sw, rise = -2.6, 1.45, 0.75
    for i in range(3):
        step(f"s{i}", -1.45 + i*sw, base, sw*0.94, (i+1)*rise, STEP_COLORS[1 + i])
    top = base + 3*rise
    climber("Top", 1.45, top, 1.05, arms_up=True, **LOOKS[3])
    star(1.45, top + 3.05, 0.42)

elif MODE == "banner":
    sc.render.resolution_x, sc.render.resolution_y = 2560, 1440
    ortho_camera(25.6)                      # safe area: x in [-7.73, 7.73], z in [-2.11, 2.11]
    bubbles(50, (-12.5, 12.5), (-7, 7))
    for i in range(10):                     # faint background staircase across the full width
        step(f"bg{i}", -12.8 + 1.28 + i*2.56, -7.2, 2.5, 1.0 + i*0.42, "#123A5E", depth=0.2)  # stays below the safe area
    text("EVERY LEVEL", -3.9, 0.75, 1.15, YELLOW)
    text("STORIES", -3.9, -0.45, 0.85, "#FFFFFF")
    text("Every job. Every level. Animated.", -3.9, -1.4, 0.4, "#9FD3F0")
    base, sw, rise = -2.05, 1.65, 0.42
    for i in range(4):
        step(f"s{i}", 1.6 + i*sw, base, sw*0.94, (i+1)*rise, STEP_COLORS[i])
        z = base + (i+1)*rise
        climber(f"C{i}", 1.6 + i*sw, z, 0.62 if i < 3 else 0.66, kind=HATS[i], arms_up=(i == 3), **LOOKS[i])
    star(1.6 + 3*sw, base + 4*rise + 2.15, 0.28)

sc.render.filepath = OUT
bpy.ops.render.render(write_still=True)
print("RENDER_OK", MODE)
