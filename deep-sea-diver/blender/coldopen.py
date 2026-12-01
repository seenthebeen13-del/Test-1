"""Cold open (shots 1-4) for 'Your Life at Every Level of Deep Sea Diver'.

Usage (one shot per run):
  xvfb-run -a blender -b --factory-startup -P coldopen.py -- <shot 1-4> <out_dir> [frame]
Renders a PNG sequence at 1080x1920, 24 fps, in the Workbench flat style.
If [frame] is given, renders only that frame (for quick composition checks).
"""
import bpy, bmesh, sys, os, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
bpy.ops.wm.read_factory_settings(use_empty=True)
import chars
from chars import mat, hexc, part

args = sys.argv[sys.argv.index("--")+1:]
SHOT, OUT = int(args[0]), args[1]
ONE = int(args[2]) if len(args) > 2 else None
FPS = 24
DUR = {1: 2.2, 2: 3.0, 3: 3.4, 4: 2.5}
FONT = "/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf"

sc = bpy.context.scene
sc.render.resolution_x, sc.render.resolution_y = 1080, 1920
sc.render.fps = FPS
sc.frame_start, sc.frame_end = 1, round(DUR[SHOT]*FPS)
chars.workbench(sc)
world = bpy.data.worlds.new("water"); sc.world = world
world.color = hexc("#0B2340")
random.seed(SHOT)

YELLOW, BRASS, SUIT = "#F2B705", "#9C7A2E", "#2F5D7C"

def key(o, path, frame, value, idx=-1):
    setattr(o, path, value) if idx < 0 else getattr(o, path).__setitem__(idx, value)
    o.keyframe_insert(path, frame=frame, index=idx)

def camera(loc, target, lens=35):
    bpy.ops.object.camera_add(location=loc); cam = bpy.context.object; sc.camera = cam
    cam.data.lens = lens
    t = bpy.data.objects.new("cam_target", None); sc.collection.objects.link(t); t.location = target
    c = cam.constraints.new('TRACK_TO'); c.target = t; c.track_axis = 'TRACK_NEGATIVE_Z'; c.up_axis = 'UP_Y'
    return cam, t

def shake(obj, strength, scale=2.0):
    obj.keyframe_insert("location", frame=1)
    for i in range(3):
        fc = obj.animation_data.action.fcurves.find("location", index=i)
        n = fc.modifiers.new('NOISE'); n.strength = strength; n.scale = scale; n.phase = random.uniform(0, 100)

def bubbles(n, xr, zr, yr, rise, size=(0.03, 0.09), start=1, end=None):
    m = mat("bubble", hexc("#9FD3F0"))
    end = end or sc.frame_end
    for i in range(n):
        r = random.uniform(*size)
        x, y, z = random.uniform(*xr), random.uniform(*yr), random.uniform(*zr)
        b = part("uv_sphere", f"bubble{i}", (x, y, z), (r, r, r), m, None, segments=12, ring_count=8)
        f0 = random.randint(start, max(start, end-6))
        key(b, "location", f0, (x, y, z))
        key(b, "location", end+1, (x+random.uniform(-0.15, 0.15), y, z+rise*(end+1-f0)/FPS))
        for fc in b.animation_data.action.fcurves:
            for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'
        b.hide_render = True; b.keyframe_insert("hide_render", frame=1)
        b.hide_render = False; b.keyframe_insert("hide_render", frame=f0)

def marine_snow(n, xr, zr, yr):
    m = mat("snow", hexc("#3E6A8F"))
    for i in range(n):
        r = random.uniform(0.012, 0.03)
        o = part("uv_sphere", f"snow{i}", (random.uniform(*xr), random.uniform(*yr), random.uniform(*zr)), (r, r, r), m, None, segments=8, ring_count=6)
        key(o, "location", 1, o.location[:])
        key(o, "location", sc.frame_end, (o.location.x+0.1, o.location.y, o.location.z-0.15))

def helmet(root, hz):
    """Commercial dive helmet with an open faceplate so the face reads."""
    y = mat("helmet", hexc(YELLOW)); br = mat("brass", hexc(BRASS))
    h = part("uv_sphere", "helmet_shell", (0, 0.04, hz+0.02), (0.47, 0.45, 0.5), y, root, segments=48, ring_count=24)
    bm = bmesh.new(); bm.from_mesh(h.data)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.y < -0.45 and abs(v.co.z) < 0.62 and abs(v.co.x) < 0.7], context='VERTS')
    bm.to_mesh(h.data); bm.free()
    part("torus", "faceplate_rim", (0, -0.36, hz+0.02), (0.33, 0.33, 0.33), br, root, rot=(math.radians(90), 0, 0),
         major_radius=1, minor_radius=0.12)
    part("cylinder", "neck_ring", (0, 0.02, hz-0.44), (0.4, 0.38, 0.06), br, root, vertices=32)
    lamp = part("cylinder", "lamp", (0.4, -0.1, hz+0.3), (0.07, 0.07, 0.11), mat("lamp", hexc("#2B2B2B")), root,
                rot=(math.radians(90), 0, 0), vertices=16)
    part("cylinder", "lamp_lens", (0.4, -0.215, hz+0.3), (0.06, 0.06, 0.01), mat("lens", hexc("#FFF3B0")), root,
         rot=(math.radians(90), 0, 0), vertices=16)
    return h

def diver(x=0, z=0):
    r = chars.character("Eli", **{**chars.CAST["Eli"], "shirt": SUIT, "pants": SUIT})
    r.location = (x, 0, z)
    for o in r.children_recursive:
        if o.name.startswith("Eli_hand"): o.data.materials[0] = mat("glove", hexc("#1A1A1A"))
        if o.name.startswith("Eli_shadow"): o.hide_render = True
    hz = r["head_z"]
    helmet(r, hz)
    # harness straps in yellow
    for s in (-1, 1):
        part("cube", f"strap{s}", (s*0.13, -0.19, hz-0.9), (0.04, 0.01, 0.3), mat("strap", hexc(YELLOW)), r)
    part("cube", "bailout", (0, 0.25, hz-0.85), (0.16, 0.12, 0.3), mat("tank", hexc("#C83B2E")), r, bevel=0.08)
    return r, hz

def line_piece(name, base, length, parent=None):
    """Umbilical segment with its origin at the bottom end so it can be swung/retracted."""
    o = part("cylinder", name, base, (0.035, 0.035, 1), mat("umbilical", hexc("#E0E0E0")), parent, vertices=12)
    for v in o.data.vertices: v.co.z += 1
    o.scale.z = length/2
    return o

# ---------------------------------------------------------------- shots
if SHOT == 1:   # Ninety feet down. Line snapped.
    E = sc.frame_end
    r, hz = diver(z=0.2)
    top = (0, 0.05, 0.2+hz+0.5)
    lower = line_piece("line_low", top, 1.2)
    upper = line_piece("line_up", (0, 0.05, top[2]+1.2), 8)
    snap = 30
    # tension: tiny vibration before the snap
    for f in range(1, snap, 2):
        key(lower, "rotation_euler", f, (0, 0.03*(-1)**f, 0))
    key(lower, "rotation_euler", snap, (0, 0, 0))
    key(lower, "rotation_euler", snap+10, (math.radians(70), 0, math.radians(30)))
    key(upper, "location", snap, upper.location[:])
    key(upper, "location", snap+6, (0, 0.05, top[2]+6))
    # diver jolts and drifts
    key(r, "location", 1, (0, 0, 0.25)); key(r, "location", snap, (0, 0, 0.3))
    key(r, "location", snap+4, (0.1, 0, 0.05)); key(r, "location", E, (0.15, 0, -0.05))
    key(r, "rotation_euler", snap, (0, 0, 0)); key(r, "rotation_euler", snap+5, (0, math.radians(-8), math.radians(10)))
    up = bpy.data.objects["Eli_armpivot1"]
    key(up, "rotation_euler", 1, (0, math.radians(-135), 0))       # right arm up, hauling on the line
    key(up, "rotation_euler", snap, (0, math.radians(-125), 0))
    key(up, "rotation_euler", snap+5, (0, math.radians(-60), 0))   # line gives, arm flies out
    key(up, "rotation_euler", E, (0, math.radians(-95), 0))
    lo = bpy.data.objects["Eli_armpivot-1"]
    key(lo, "rotation_euler", 1, (0, math.radians(30), 0))
    key(lo, "rotation_euler", snap, (0, math.radians(30), 0))
    key(lo, "rotation_euler", snap+6, (0, math.radians(115), 0))   # flailing for balance
    key(lo, "rotation_euler", E, (0, math.radians(80), 0))
    bubbles(30, (-0.3, 0.3), (top[2]+1.0, top[2]+1.4), (-0.1, 0.2), 3.5, start=snap, end=E)
    bubbles(8, (-1.5, 1.5), (-1, 3), (0.5, 2), 1.0)
    marine_snow(70, (-3, 3), (-2, 5), (1, 6))
    rock = mat("rock", hexc("#081A2E"))
    for i in range(6):
        part("uv_sphere", f"rock{i}", (random.uniform(-3, 3), random.uniform(3, 6), -1.9), (random.uniform(0.6, 1.4), 0.6, random.uniform(0.3, 0.7)), rock, None)
    cam, _ = camera((0.8, -6.0, 1.6), (0, 0, 1.7))
    key(cam, "location", 1, (0.8, -6.0, 1.6)); key(cam, "location", E, (0.6, -5.0, 1.6))
    shake(cam, 0.0)
    fc = cam.animation_data.action.fcurves
    for c in fc:
        n = c.modifiers.new('NOISE'); n.strength = 0.06; n.scale = 1.5; n.frame_start = snap; n.use_restricted_range = True
        n.frame_end = E; n.blend_in = 2

elif SHOT == 2:  # Air dropping. This is when divers quit.
    E = sc.frame_end
    br, face, ink = mat("brass", hexc(BRASS)), mat("gauge_face", hexc("#F4F1E8")), mat("ink", hexc(chars.INK))
    red = mat("redzone", hexc("#C8201E"))
    part("cylinder", "bezel", (0, 0.05, 0), (1.05, 1.05, 0.12), br, None, rot=(math.radians(90), 0, 0), vertices=64)
    part("cylinder", "face", (0, -0.08, 0), (0.92, 0.92, 0.02), face, None, rot=(math.radians(90), 0, 0), vertices=64)
    # red zone arc (needle angle measured clockwise from 12 o'clock)
    me = bpy.data.meshes.new("redzone"); bmz = bmesh.new()
    a0, a1, rin, rout = -130, -85, 0.62, 0.86
    vs = []
    for i in range(13):
        a = math.radians(a0 + (a1-a0)*i/12)
        vs.append((bmz.verts.new((rin*math.sin(a), 0, rin*math.cos(a))), bmz.verts.new((rout*math.sin(a), 0, rout*math.cos(a)))))
    for i in range(12): bmz.faces.new((vs[i][0], vs[i][1], vs[i+1][1], vs[i+1][0]))
    bmz.to_mesh(me); bmz.free()
    rz = bpy.data.objects.new("redzone", me); sc.collection.objects.link(rz); rz.location = (0, -0.11, 0)
    me.materials.append(red)
    for i in range(11):
        a = math.radians(-130 + 26*i)
        part("cube", f"tick{i}", (0.78*math.sin(a), -0.11, 0.78*math.cos(a)), (0.012, 0.005, 0.07), ink, None, rot=(0, a, 0))
    bpy.ops.object.text_add(location=(0, -0.11, -0.42), rotation=(math.radians(90), 0, 0)); t = bpy.context.object
    t.data.body = "AIR"; t.data.align_x = 'CENTER'; t.data.size = 0.22; t.data.font = bpy.data.fonts.load(FONT)
    t.data.materials.append(ink)
    piv = bpy.data.objects.new("needle_pivot", None); sc.collection.objects.link(piv); piv.location = (0, -0.13, 0)
    part("cube", "needle", (0, 0, 0.33), (0.022, 0.006, 0.36), red, piv)
    part("cylinder", "hub", (0, -0.14, 0), (0.07, 0.07, 0.02), ink, None, rot=(math.radians(90), 0, 0), vertices=24)
    key(piv, "rotation_euler", 1, (0, math.radians(15), 0))
    key(piv, "rotation_euler", 40, (0, math.radians(-70), 0))
    key(piv, "rotation_euler", E, (0, math.radians(-112), 0))
    for f in range(44, E, 8):   # red zone pulses once the needle is in it
        key(red, "diffuse_color", f, (*hexc("#C8201E"), 1)); key(red, "diffuse_color", f+4, (*hexc("#FF4A3D"), 1))
    part("cylinder", "hose", (0.2, 0.3, -1.6), (0.12, 0.12, 0.9), mat("hose", hexc("#1A1A1A")), None, rot=(0, math.radians(-12), 0), vertices=16)
    bubbles(16, (-1.4, 1.4), (-2.6, 0), (-0.6, 0.6), 2.2, size=(0.03, 0.07))
    marine_snow(40, (-2, 2), (-3, 3), (1, 4))
    cam, _ = camera((0, -4.8, 0), (0, 0, 0), lens=40)
    key(cam, "location", 1, (0, -5.0, 0)); key(cam, "location", E, (0, -4.3, 0))
    for c in cam.animation_data.action.fcurves:
        n = c.modifiers.new('NOISE'); n.strength = 0.03; n.scale = 1.2

elif SHOT == 3:  # Here's how a car wash kid got here.
    E = sc.frame_end
    r, hz = diver(z=0)
    wide = 30
    for s in (-1, 1):
        w = bpy.data.objects[f"Eli_eyew{s}"]; p = bpy.data.objects[f"Eli_pupil{s}"]; b = bpy.data.objects[f"Eli_brow{s}"]
        key(w, "scale", 1, w.scale[:]); key(w, "scale", wide, (0.075, 0.03, 0.095))
        key(p, "scale", 1, p.scale[:]); key(p, "scale", wide, (0.02, 0.015, 0.025))
        key(b, "location", 1, b.location[:]); key(b, "location", wide, (b.location.x, b.location.y, b.location.z+0.06))
        key(b, "rotation_euler", wide, (0, s*-0.25, 0))
    mo = bpy.data.objects["Eli_mouth"]
    om = part("uv_sphere", "Eli_mouth_open", mo.location[:], (0.001, 0.001, 0.001), mat("ink", hexc(chars.INK)), r, segments=24, ring_count=12)
    key(mo, "scale", wide-4, mo.scale[:]); key(mo, "scale", wide, (0.001, 0.001, 0.001))
    key(om, "scale", wide-4, (0.001, 0.001, 0.001)); key(om, "scale", wide, (0.055, 0.012, 0.07))
    for f in range(1, E, 3):    # the helmet shudders
        key(r, "rotation_euler", f, (0, math.radians(random.uniform(-4, 4)), math.radians(random.uniform(-3, 3))))
    bubbles(60, (-1.0, 1.0), (hz-2.2, hz-0.6), (-0.9, -0.2), 4.0, size=(0.03, 0.1))
    marine_snow(30, (-2, 2), (hz-2, hz+2), (1, 4))
    cam, _ = camera((0, -2.4, hz+0.05), (0, 0, hz), lens=50)
    key(cam, "location", 1, (0, -2.6, hz+0.05)); key(cam, "location", E, (0, -2.0, hz+0.05))
    for c in cam.animation_data.action.fcurves:
        n = c.modifiers.new('NOISE'); n.strength = 0.05; n.scale = 0.8

elif SHOT == 4:  # Title card
    E = sc.frame_end
    world.color = hexc("#0E2A47")
    font = bpy.data.fonts.load(FONT)
    def text(body, z, size, color):
        bpy.ops.object.text_add(location=(0, 0, z), rotation=(math.radians(90), 0, 0)); t = bpy.context.object
        t.data.body = body; t.data.align_x = 'CENTER'; t.data.align_y = 'CENTER'; t.data.size = size; t.data.font = font
        t.data.extrude = 0.02; t.data.materials.append(mat(f"txt_{color}", hexc(color)))
        return t
    t1 = text("YOUR LIFE AT EVERY LEVEL OF", 0.25, 0.2, "#FFFFFF")
    t2 = text("DEEP SEA", -0.2, 0.55, YELLOW)
    t3 = text("DIVER", -0.75, 0.55, YELLOW)
    for i, t in enumerate((t1, t2, t3)):
        f0 = 1 + i*4
        key(t, "scale", 1, (0, 0, 0)); key(t, "scale", f0, (0, 0, 0))
        key(t, "scale", f0+5, (1.12, 1.12, 1.12)); key(t, "scale", f0+8, (1, 1, 1))
    hr = bpy.data.objects.new("helmet_icon", None); sc.collection.objects.link(hr)
    helmet(hr, 0); hr.scale = (0.9, 0.9, 0.9)
    key(hr, "location", 1, (0, 0.3, 1.9)); key(hr, "location", E, (0, 0.3, 1.75))
    key(hr, "rotation_euler", 1, (0, 0, math.radians(-12))); key(hr, "rotation_euler", E, (0, 0, math.radians(12)))
    bubbles(25, (-1.6, 1.6), (-3.2, -1.2), (0.4, 1.0), 1.8, size=(0.03, 0.08))
    camera((0, -6.5, 0.4), (0, 0, 0.4), lens=40)

os.makedirs(OUT, exist_ok=True)
sc.render.filepath = os.path.join(OUT, f"s{SHOT}_")
if ONE:
    sc.frame_set(ONE); sc.render.filepath = os.path.join(OUT, f"check_s{SHOT}_{ONE:03d}.png")
    bpy.ops.render.render(write_still=True)
else:
    bpy.ops.render.render(animation=True)
print("RENDER_OK", SHOT)
