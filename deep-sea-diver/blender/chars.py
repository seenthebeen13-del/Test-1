"""Procedural cartoon characters for the deep sea diver series (Blender 4.0, Workbench)."""
import bpy, math

def hexc(h):
    h = h.lstrip('#'); c = [int(h[i:i+2], 16)/255 for i in (0, 2, 4)]
    return tuple(((x+0.055)/1.055)**2.4 if x > 0.04045 else x/12.92 for x in c)

def mat(name, rgb):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.diffuse_color = (*rgb, 1.0); return m

def part(prim, name, loc, scale, m, parent, rot=(0, 0, 0), bevel=None, **kw):
    getattr(bpy.ops.mesh, f"primitive_{prim}_add")(location=(0, 0, 0), **kw)
    o = bpy.context.object; o.name = name
    o.data.materials.append(m)
    if prim in ("uv_sphere", "cylinder"): bpy.ops.object.shade_smooth()
    o.parent = parent; o.location = loc; o.scale = scale; o.rotation_euler = rot
    if bevel:
        b = o.modifiers.new("bevel", 'BEVEL'); b.width = bevel; b.segments = 6; b.limit_method = 'NONE'
    return o

SKIN = {"light": "#F2C9A0", "tan": "#D9A274", "brown": "#A9714B", "dark": "#6E4429"}
INK = "#1B1B1B"

def character(name, x=0.0, height=1.0, skin="tan", shirt="#4A7FB5", pants="#2E3A4F",
              hair=None, hair_style=None, beard=None, cap=None, girth=1.0, brow_tilt=0.08, mouth="flat"):
    root = bpy.data.objects.new(name, None); bpy.context.collection.objects.link(root)
    h, g = height, girth
    sk, sh, pa = mat(f"{name}_skin", hexc(SKIN[skin])), mat(f"{name}_shirt", hexc(shirt)), mat(f"{name}_pants", hexc(pants))
    white, ink = mat("eye_white", (1, 1, 1)), mat("ink", hexc(INK))
    shadow = mat("shadow", hexc("#B8C4CF"))
    part("cylinder", f"{name}_shadow", (0, 0, 0.002), (0.42*g, 0.28, 0.001), shadow, root, vertices=32)
    leg_h = 0.36*h
    for s in (-1, 1):
        part("cylinder", f"{name}_leg{s}", (s*0.12*g, 0, leg_h), (0.1*g, 0.1*g, leg_h), pa, root, vertices=24)
        part("uv_sphere", f"{name}_shoe{s}", (s*0.13*g, -0.06, 0.05), (0.12*g, 0.19, 0.07), ink, root)
    hip_z = 2*leg_h
    part("cube", f"{name}_hips", (0, 0, hip_z + 0.06), (0.25*g, 0.17*g, 0.1), pa, root, bevel=0.08)
    torso_h = 0.36*h
    tz = hip_z + 0.12 + torso_h
    part("cube", f"{name}_torso", (0, 0, tz), (0.27*g, 0.18*g, torso_h), sh, root, bevel=0.14)
    arm_len = 2*torso_h - 0.14
    for s in (-1, 1):
        part("uv_sphere", f"{name}_shoulder{s}", (s*0.27*g, 0, tz+torso_h-0.1), (0.1, 0.1, 0.1), sh, root)
        # pivot at the shoulder so arms can be posed/animated by rotating the pivot
        piv = bpy.data.objects.new(f"{name}_armpivot{s}", None); bpy.context.collection.objects.link(piv)
        piv.parent = root; piv.location = (s*(0.31*g+0.02), 0, tz+torso_h-0.08); piv.rotation_euler = (0, -s*0.08, 0)
        part("cylinder", f"{name}_arm{s}", (0, 0, -arm_len/2), (0.075, 0.075, arm_len/2), sh, piv, vertices=24)
        part("uv_sphere", f"{name}_hand{s}", (0, 0, -arm_len), (0.075, 0.075, 0.08), sk, piv)
    hz = tz + torso_h + 0.36
    part("uv_sphere", f"{name}_head", (0, 0, hz), (0.34, 0.31, 0.36), sk, root, segments=48, ring_count=24)
    for s in (-1, 1):
        part("uv_sphere", f"{name}_ear{s}", (s*0.33, 0.02, hz), (0.05, 0.04, 0.08), sk, root)
        part("uv_sphere", f"{name}_eyew{s}", (s*0.12, -0.27, hz+0.04), (0.06, 0.03, 0.075), white, root)
        part("uv_sphere", f"{name}_pupil{s}", (s*0.115, -0.3, hz+0.03), (0.032, 0.015, 0.04), ink, root)
        part("cube", f"{name}_brow{s}", (s*0.12, -0.29, hz+0.16), (0.07, 0.01, 0.014), ink, root, rot=(0, s*brow_tilt, 0))
    # nose + soft cheeks: small touches that make the faces read as characters, not mannequins
    part("uv_sphere", f"{name}_nose", (0, -0.335, hz-0.045), (0.042, 0.035, 0.05), sk, root, segments=24, ring_count=12)
    for s_ in (-1, 1):
        part("uv_sphere", f"{name}_cheek{s_}", (s_*0.19, -0.27, hz-0.08), (0.06, 0.02, 0.035), mat(f"{name}_blush", tuple(min(1, c*1.25) for c in hexc(SKIN[skin]))), root)
    if mouth == "smile":
        import bmesh
        m = part("torus", f"{name}_mouth", (0, -0.3, hz-0.1), (0.075, 0.02, 0.055), ink, root, rot=(math.radians(90), 0, 0),
                 major_radius=1, minor_radius=0.2)
        bm = bmesh.new(); bm.from_mesh(m.data)
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.y > 0.05], context='VERTS')
        bm.to_mesh(m.data); bm.free()
    else:
        part("cube", f"{name}_mouth", (0, -0.3, hz-0.14), (0.065, 0.01, 0.011), ink, root)
    if hair:
        hm = mat(f"{name}_hair", hexc(hair))
        if hair_style in ("short", "bun", "puffs", "swoop", "curly"):
            part("uv_sphere", f"{name}_hair", (0, 0.09, hz+0.13), (0.355, 0.32, 0.28), hm, root)   # sits back so the hairline clears the brows
        if hair_style == "swoop":
            part("uv_sphere", f"{name}_quiff", (-0.05, -0.13, hz+0.33), (0.25, 0.16, 0.11), hm, root, rot=(0.35, 0, 0.25))
        if hair_style == "bun":
            part("uv_sphere", f"{name}_bun", (0, 0.2, hz+0.36), (0.14, 0.14, 0.14), hm, root)
        if hair_style == "puffs":
            for s in (-1, 1): part("uv_sphere", f"{name}_puff{s}", (s*0.32, 0.05, hz+0.26), (0.14, 0.14, 0.14), hm, root)
        if hair_style == "curly":
            for i in range(10):
                a = i/10*math.pi*2
                part("uv_sphere", f"{name}_curl{i}", (0.24*math.cos(a), 0.05+0.13*math.sin(a), hz+0.24), (0.12, 0.12, 0.11), hm, root)
    if beard:
        part("uv_sphere", f"{name}_beard", (0, -0.13, hz-0.2), (0.27, 0.19, 0.16), mat(f"{name}_beard", hexc(beard)), root)
    if cap:
        cm = mat(f"{name}_cap", hexc(cap))
        part("uv_sphere", f"{name}_cap", (0, 0.02, hz+0.18), (0.355, 0.33, 0.21), cm, root)
        part("cylinder", f"{name}_brim", (0, -0.3, hz+0.13), (0.22, 0.15, 0.015), cm, root, vertices=32)
    root.location = (x, 0, 0)
    root["head_z"] = hz
    return root

CAST = {
 "Eli":    dict(height=1.0,  skin="brown", shirt="#3D7CC9", pants="#2E3A4F", hair="#1E1A17", hair_style="short"),
 "Hank":   dict(height=0.96, skin="dark",  shirt="#C9602F", pants="#3B3B3B", beard="#D4D4D4", cap="#2F4F3A", girth=1.18, brow_tilt=-0.18),
 "Trent":  dict(height=1.06, skin="light", shirt="#ECECEC", pants="#20304A", hair="#D8A64A", hair_style="swoop", mouth="smile"),
 "Denise": dict(height=0.93, skin="brown", shirt="#7A4FA0", pants="#3A2F45", hair="#2A1F1A", hair_style="bun"),
 "Maya":   dict(height=0.62, skin="brown", shirt="#F2B233", pants="#3F6E8C", hair="#1E1A17", hair_style="puffs", mouth="smile"),
 "Jonah":  dict(height=0.98, skin="tan",   shirt="#3FA37A", pants="#2E3A4F", hair="#3A2A20", hair_style="curly"),
 "Kid":    dict(height=0.95, skin="light", shirt="#E05A5A", pants="#4A4A4A", cap="#E05A5A"),
}

def workbench(scene):
    scene.render.engine = 'BLENDER_WORKBENCH'
    s = scene.display.shading
    s.light = 'FLAT'; s.color_type = 'MATERIAL'
    s.show_object_outline = True; s.object_outline_color = (0.07, 0.07, 0.07)
    scene.display.render_aa = '16'
    scene.view_settings.view_transform = 'Standard'
