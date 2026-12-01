import bpy, sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
bpy.ops.wm.read_factory_settings(use_empty=True)
import chars
out = sys.argv[sys.argv.index("--")+1]
sc = bpy.context.scene
names = list(chars.CAST)
for i, n in enumerate(names):
    chars.character(n, (i-(len(names)-1)/2)*1.25, **chars.CAST[n])
bpy.ops.mesh.primitive_plane_add(size=60); bpy.context.object.data.materials.append(chars.mat("floor", chars.hexc("#DCE6EE")))
bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 6, 0), rotation=(math.radians(90), 0, 0))
bpy.context.object.data.materials.append(chars.mat("wall", chars.hexc("#EEF3F7")))
bpy.ops.object.camera_add(location=(0, -12, 1.5), rotation=(math.radians(88), 0, 0)); sc.camera = bpy.context.object
sc.camera.data.lens = 40
sc.render.resolution_x, sc.render.resolution_y = 1920, 1080
chars.workbench(sc)
# name labels
for i, n in enumerate(names):
    bpy.ops.object.text_add(location=((i-(len(names)-1)/2)*1.25, -1.0, 0.02)); t = bpy.context.object
    t.data.body = n; t.data.align_x = 'CENTER'; t.data.size = 0.2; t.rotation_euler = (math.radians(30), 0, 0)
    t.data.materials.append(chars.mat("ink", chars.hexc(chars.INK)))
sc.render.filepath = out
bpy.ops.render.render(write_still=True); print("RENDER_OK")
