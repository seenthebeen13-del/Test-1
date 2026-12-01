"""Shared props for the series: the commercial dive helmet and Eli in a dive suit."""
import bpy, bmesh, math
import chars
from chars import mat, hexc, part

YELLOW, BRASS, SUIT = "#F2B705", "#9C7A2E", "#2F5D7C"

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

def diver(x=0, z=0, name="Eli", base="Eli"):
    r = chars.character(name, **{**chars.CAST[base], "shirt": SUIT, "pants": SUIT})
    r.location = (x, 0, z)
    for o in r.children_recursive:
        if o.name.startswith(f"{name}_hand"): o.data.materials[0] = mat("glove", hexc("#1A1A1A"))
        if o.name.startswith(f"{name}_shadow"): o.hide_render = True
    hz = r["head_z"]
    helmet(r, hz)
    # harness straps in yellow
    for s in (-1, 1):
        part("cube", f"strap{s}", (s*0.13, -0.19, hz-0.9), (0.04, 0.01, 0.3), mat("strap", hexc(YELLOW)), r)
    part("cube", "bailout", (0, 0.25, hz-0.85), (0.16, 0.12, 0.3), mat("tank", hexc("#C83B2E")), r, bevel=0.08)
    return r, hz

