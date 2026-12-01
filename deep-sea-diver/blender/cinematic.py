"""Cinematic look for any scene built with chars/props: EEVEE lighting, PBR materials,
underwater volume with light shafts, depth of field, bloom, motion blur, AgX grading,
and a 24 -> 30 fps remap that keeps every keyframe's timing.

Enable in coldopen.py with the environment variable LOOK=cinematic.
"""
import bpy, math

FPS_FROM, FPS_TO = 24, 30


def _try(obj, attr, value):
    """Set a render setting only if this Blender version has it (EEVEE was rebuilt in 4.2+)."""
    if hasattr(obj, attr):
        try:
            setattr(obj, attr, value)
        except (TypeError, AttributeError, ValueError):
            pass


def set_eevee(sc):
    """Pick the EEVEE engine id this Blender uses (BLENDER_EEVEE in 4.0/4.1 and 5.x, BLENDER_EEVEE_NEXT in 4.2-4.x)."""
    for eng in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):
        try:
            sc.render.engine = eng
            return eng
        except TypeError:
            continue


def _set(b, name, value):
    if name in b.inputs:
        b.inputs[name].default_value = value


def _principled(m):
    if m.get("custom"):          # hand-built node materials (sand, sea, pool water, glows) keep their own colours
        return
    m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    col = tuple(m.diffuse_color)
    _set(b, "Base Color", col)
    _set(b, "Roughness", 0.6)
    n = m.name.lower()
    if "helmet" in n or "hardhat" in n:
        _set(b, "Roughness", 0.28); _set(b, "Coat Weight", 0.6)
    elif "brass" in n or n == "gold":
        _set(b, "Metallic", 1.0); _set(b, "Roughness", 0.3)
    elif n.endswith("_skin"):
        _set(b, "Roughness", 0.5); _set(b, "Subsurface Weight", 0.15); _set(b, "Subsurface Scale", 0.03)
    elif "eye_white" in n:
        _set(b, "Roughness", 0.15)
    elif n == "ink":
        _set(b, "Roughness", 0.35)
    elif "bubble" in n:
        _set(b, "Base Color", (0.75, 0.92, 1.0, 1)); _set(b, "Roughness", 0.04); _set(b, "Alpha", 0.45)
        _set(b, "Emission Color", (0.6, 0.85, 1.0, 1)); _set(b, "Emission Strength", 0.25)
        _try(m, 'blend_method', 'BLEND'); _try(m, 'surface_render_method', 'BLENDED'); _try(m, 'shadow_method', 'NONE')
    elif "snow" in n:
        _set(b, "Emission Color", (0.55, 0.8, 0.95, 1)); _set(b, "Emission Strength", 0.6)
    elif "lens" in n:
        _set(b, "Emission Color", (1.0, 0.93, 0.7, 1)); _set(b, "Emission Strength", 40.0)
    elif "lamp" in n:
        _set(b, "Metallic", 0.6); _set(b, "Roughness", 0.35)
    elif "rock" in n:
        _set(b, "Base Color", (0.05, 0.06, 0.06, 1)); _set(b, "Roughness", 0.95)
    elif "tank" in n:
        _set(b, "Roughness", 0.3); _set(b, "Coat Weight", 0.5)
    elif "_shirt" in n or "_pants" in n or "strap" in n or "glove" in n:
        _set(b, "Roughness", 0.85); _set(b, "Sheen Weight", 0.3)
    elif "redzone" in n:
        _set(b, "Emission Color", col); _set(b, "Emission Strength", 1.5)
    elif n.startswith("txt_"):
        if col[0] > 0.5 and col[2] < 0.2:      # gold title text
            _set(b, "Metallic", 0.7); _set(b, "Roughness", 0.25)
            _set(b, "Emission Color", col); _set(b, "Emission Strength", 0.6)
        else:
            _set(b, "Emission Color", col); _set(b, "Emission Strength", 1.2)
    # carry any animated colour (e.g. the pulsing red zone) over to the node tree
    ad = m.animation_data
    if ad and ad.action:
        curves = [fc for fc in ad.action.fcurves if fc.data_path == "diffuse_color"]
        if curves:
            frames = sorted({kp.co[0] for fc in curves for kp in fc.keyframe_points})
            for f in frames:
                c = tuple(fc.evaluate(f) for fc in sorted(curves, key=lambda c: c.array_index))[:3] + (1.0,)
                for name in ("Base Color", "Emission Color"):
                    if name in b.inputs:
                        b.inputs[name].default_value = c
                        b.inputs[name].keyframe_insert("default_value", frame=f)
                if "Emission Strength" in b.inputs:
                    b.inputs["Emission Strength"].default_value = 1.5 + 4.0 * c[0]
                    b.inputs["Emission Strength"].keyframe_insert("default_value", frame=f)


def _world(sc, top, bottom, strength=1.0):
    w = sc.world; w.use_nodes = True
    nt = w.node_tree; nt.nodes.clear()
    tc = nt.nodes.new("ShaderNodeTexCoord"); sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB"); bg = nt.nodes.new("ShaderNodeBackground")
    out = nt.nodes.new("ShaderNodeOutputWorld")
    ramp.color_ramp.elements[0].position = 0.35; ramp.color_ramp.elements[0].color = (*bottom, 1)
    ramp.color_ramp.elements[1].position = 0.75; ramp.color_ramp.elements[1].color = (*top, 1)
    nt.links.new(tc.outputs["Generated"], sep.inputs[0]); nt.links.new(sep.outputs["Z"], ramp.inputs[0])
    nt.links.new(ramp.outputs[0], bg.inputs[0]); nt.links.new(bg.outputs[0], out.inputs["Surface"])
    bg.inputs[1].default_value = strength


def _water_volume(density, color=(0.12, 0.42, 0.55), aniso=0.55):
    bpy.ops.mesh.primitive_cube_add(size=120, location=(0, 0, 0)); v = bpy.context.object; v.name = "water_volume"
    m = bpy.data.materials.new("water_volume"); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    pv = nt.nodes.new("ShaderNodeVolumePrincipled"); out = nt.nodes.new("ShaderNodeOutputMaterial")
    pv.inputs["Color"].default_value = (*color, 1); pv.inputs["Density"].default_value = density
    pv.inputs["Anisotropy"].default_value = aniso
    pv.inputs["Absorption Color"].default_value = (0.05, 0.2, 0.3, 1)
    nt.links.new(pv.outputs[0], out.inputs["Volume"])
    v.data.materials.append(m)


def _light(kind, name, loc, rot, energy, color, size=None, spot=None, blend=0.4):
    bpy.ops.object.light_add(type=kind, location=loc, rotation=rot); L = bpy.context.object; L.name = name
    L.data.energy = energy; L.data.color = color
    if size is not None:
        if kind == 'AREA': L.data.size = size
        elif kind == 'SUN': L.data.angle = size
        else: L.data.shadow_soft_size = size
    if spot is not None:
        L.data.spot_size = spot; L.data.spot_blend = blend
    return L


def _sand_floor(z):
    bpy.ops.mesh.primitive_plane_add(size=50, location=(0, 0, z)); f = bpy.context.object; f.name = "sand"   # stays inside the fog
    m = bpy.data.materials.new("sand"); m.use_nodes = True; m["custom"] = True
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.12, 0.105, 0.075, 1); b.inputs["Roughness"].default_value = 1.0
    noise = nt.nodes.new("ShaderNodeTexNoise"); noise.inputs["Scale"].default_value = 6
    bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.4
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"]); nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
    f.data.materials.append(m)


def _helmet_lamp_beam(root_name="Eli"):
    root = bpy.data.objects.get(root_name)
    if not root or "head_z" not in root:
        return
    hz = root["head_z"]
    L = _light('SPOT', "helmet_beam", (0, 0, 0), (0, 0, 0), 400, (1.0, 0.92, 0.75), size=0.05, spot=math.radians(34), blend=0.6)
    L.parent = root; L.location = (0.4, -0.25, hz + 0.3); L.rotation_euler = (math.radians(-80), 0, math.radians(-8))


def look(sc):
    """Renderer settings, colour grading and PBR materials. No lights or environment."""
    set_eevee(sc)
    e = sc.eevee
    for k, v in dict(taa_render_samples=32, use_gtao=True, gtao_distance=0.6, use_bloom=True, bloom_threshold=0.85,
                     bloom_intensity=0.06, bloom_radius=5.5, use_soft_shadows=True, shadow_cube_size='1024',
                     shadow_cascade_size='2048', use_ssr=True, use_ssr_refraction=True, use_raytracing=True,
                     use_motion_blur=True, motion_blur_shutter=0.5, volumetric_start=0.1, volumetric_end=70,
                     volumetric_tile_size='8', volumetric_samples=48, use_volumetric_lights=True,
                     use_volumetric_shadows=True, use_shadows=True).items():
        _try(e, k, v)
    _try(sc.render, "use_motion_blur", True)      # 4.2+: motion blur lives on the render settings
    _try(sc.render, "motion_blur_shutter", 0.5)
    sc.view_settings.view_transform = 'AgX'
    for look_name in ("AgX - Medium High Contrast", "AgX - Punchy", "None"):
        try:
            sc.view_settings.look = look_name; break
        except TypeError:
            continue

    for m in list(bpy.data.materials):
        if m.name != "water_volume":
            _principled(m)


def apply(sc, shot, duration_s):
    # ---- time: 24 -> 30 fps with identical timing
    sc.render.fps = FPS_TO
    sc.render.frame_map_old, sc.render.frame_map_new = 4, 5
    sc.frame_start, sc.frame_end = 1, round(duration_s * FPS_TO)
    look(sc)

    # ---- camera depth of field (focus on the existing track-to target)
    cam = sc.camera; tgt = bpy.data.objects.get("cam_target")
    if cam and tgt and shot != 4:
        cam.data.dof.use_dof = True; cam.data.dof.focus_object = tgt
        cam.data.dof.aperture_fstop = 4.0 if shot == 3 else 2.8

    # ---- environment and lights per shot
    if shot in (1, 2, 3):
        _world(sc, top=(0.03, 0.22, 0.30), bottom=(0.003, 0.012, 0.03))
        _water_volume(0.07 if shot == 1 else 0.035)
        _light('SUN', "surface_sun", (0, 0, 10), (math.radians(12), math.radians(-8), 0), 4.0, (0.55, 0.85, 1.0), size=math.radians(2))
        _light('AREA', "key", (-3, -5, 4), (math.radians(55), 0, math.radians(-30)), 350, (0.75, 0.9, 1.0), size=3)
        _light('AREA', "rim", (2.5, 4, 3), (math.radians(-60), 0, math.radians(150)), 500, (0.3, 0.9, 1.0), size=2)
        if shot in (1, 3):
            _helmet_lamp_beam()
        if shot == 1:
            _sand_floor(-2.0)
    else:  # title card
        _world(sc, top=(0.02, 0.12, 0.2), bottom=(0.002, 0.008, 0.02))
        _water_volume(0.012)
        _light('SPOT', "title_spot", (0, -3, 5), (math.radians(35), 0, 0), 1500, (1.0, 0.95, 0.85), size=0.3, spot=math.radians(60))
        _light('AREA', "title_fill", (0, -6, 0.4), (math.radians(90), 0, 0), 120, (0.6, 0.85, 1.0), size=6)
