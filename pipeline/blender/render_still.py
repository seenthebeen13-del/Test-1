"""Render one shot of a Short spec to PNG.

  xvfb-run -a -s "-screen 0 1920x1080x24" blender -b --factory-startup -P render_still.py -- <spec.json> <shot_index> <out.png>
"""
import bpy, sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
bpy.ops.wm.read_factory_settings(use_empty=True)
import scenes_lib, cinematic  # noqa: E402

spec_path, idx, out = sys.argv[sys.argv.index("--")+1:][:3]
spec = json.load(open(spec_path))
shot = spec["shots"][int(idx) - 1]
sc = bpy.context.scene
w = bpy.data.worlds.new("w"); sc.world = w
k = spec.get("scale", 2)                      # 2 = render at 2160x3840 for crisp, jitter-free camera moves
sc.render.resolution_x, sc.render.resolution_y = shot.get("resolution", spec.get("resolution", [1080 * k, 1920 * k]))
scenes_lib.build_shot(shot["scene"])
cinematic.look(sc)
cinematic._try(sc.eevee, "use_motion_blur", False); cinematic._try(sc.render, "use_motion_blur", False)
sc.eevee.taa_render_samples = spec.get("samples", 24)
sc.render.filepath = out
bpy.ops.render.render(write_still=True)
print("RENDER_OK", idx)
