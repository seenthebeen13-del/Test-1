"""Look-dev preview of one scene function: small, few samples, CPU. Same code path as the real render.

    /opt/sv/bin/python -m factory.preview space.black_hole '{"size": "small"}' /path/out.png \
        [--res 360x640] [--spp 16] [--channel what-if-lab] [--seed 1] [--threads 2] [--frames N --move push_in]

With --frames > 1 it renders that many frames (native camera move) into <out>_frames/.
"""
import json, os, shutil, sys, tempfile

from factory import config as C
from factory import blender_job as BJ


def main():
    a = sys.argv[1:]
    scene, params, out = a[0], json.loads(a[1]) if len(a) > 1 else {}, a[2] if len(a) > 2 else "/tmp/preview.png"
    opt = lambda k, d: a[a.index(k) + 1] if k in a else d
    w, h = (int(x) for x in opt("--res", "360x640").split("x"))
    cfg = C.load(opt("--channel", "what-if-lab"))
    prof = dict(cfg["render"]["profiles"]["draft"])
    prof.update(samples=int(opt("--spp", 16)), oversize=1.0, adaptive_threshold=0.05)
    frames = int(opt("--frames", 1))
    tmp = tempfile.mkdtemp(prefix="pv_")
    job = {"scene": scene, "params": params, "style": C.video_style(cfg, opt("--video", "preview")),
           "seed": int(opt("--seed", 1)), "profile": prof, "width": w, "height": h, "fps": 60, "frames": frames,
           "move": {"type": opt("--move", "push_in"), "amount": 1.0} if frames > 1 else None,
           "out": tmp, "threads": int(opt("--threads", 2)), "quality": "draft",
           "save_blend": "--blend" in a}
    rep = BJ.run(job)
    if frames <= 1:
        shutil.copy(os.path.join(tmp, "still.png"), out)
    else:
        dst = os.path.splitext(out)[0] + "_frames"
        shutil.rmtree(dst, ignore_errors=True)
        shutil.copytree(os.path.join(tmp, "frames"), dst)
    if "--blend" in a:
        shutil.copy(os.path.join(tmp, "scene.blend"), os.path.splitext(out)[0] + ".blend")
    print(f"PREVIEW {out}  {rep['seconds_total']}s  {rep['res']}  build {rep['seconds_build']}s")


if __name__ == "__main__":
    main()
