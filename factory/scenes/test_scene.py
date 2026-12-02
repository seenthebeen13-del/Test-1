"""Smoke-test scene for the render path (not used in videos)."""
from factory.scenes import base as B


def spheres(ctx, n=3):
    B.world_space(nebula=ctx.col("primary"), seed=1.0)
    B.plane("floor", (0, 0, 0), 20, B.pbr("floor", "#30343C", rough=0.4))
    for i in range(n):
        B.sphere(f"s{i}", (i - 1, 2, 0.5), 0.45, B.pbr(f"m{i}", ["#D94B4B", "#E8B08C", "#3DA5E0"][i % 3], rough=0.3, coat=0.5))
    B.three_point((0, 2, 0.5), 4.0, ctx.col("key"), ctx.col("rim"), ctx.col("fill"))
    cam, tgt = B.camera((0, -3, 1.2), (0, 2, 0.5), 35, fstop=2.8)
    return {"camera": cam, "target": tgt, "subject": (0, 2, 0.5), "move_scale": 2.0,
            "glare": {"kind": "Bloom", "strength": 0.4, "threshold": 1.0, "size": 0.5}}
