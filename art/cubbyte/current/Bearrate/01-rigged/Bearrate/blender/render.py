"""All validation renders from the saved .blend. Groups are independent and may run at the same time:
blender -b blender/Bearrate.blend -P blender/render.py -- match|views|proof|poses|close|spin [more groups]
spin needs imageio-ffmpeg on PYTHONPATH."""
import os, sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent)); sys.dont_write_bytecode = True
from studio import *

V = ROOT / "validation"
groups = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
VIEWS = [("Front", 0, 0), ("Rear", 180, 0), ("Left", -90, 0), ("Right", 90, 0), ("ThreeQuarter", 40, 9), ("ThreeQuarterRight", -40, 9), ("BackQuarter", 140, 9), ("Top", 0, 89.9), ("Elevated", 30, 45), ("Underside", 30, -50)]
if "match" in groups:
    gpu(64); light("concept"); concept(V / "comparisons/Concept.png"); concept(V / "comparisons/Illustration.png", 2)
    scene.cycles.samples = 24
    for kind in ("clay", "wire", "normal"):
        override(kind); concept(V / f"comparisons/pass/{kind.title()}.png")
    clear(); albedo(V / "comparisons/pass/Albedo.png")
if "views" in groups:
    gpu(32); light("inspect")
    for name, a, e in VIEWS:
        ortho(V / f"a-pose/{name}.png", a=a, e=e, size=960, span=3.25, target=(0, 0, .8), spread=.8)
if "proof" in groups:
    gpu(24); light("inspect")
    for kind, path in (("clay", "Clay"), ("wire", "wireframe/Front"), ("checker", "uv-checker/Front")):
        override(kind); ortho(V / f"{path}.png", a=20, size=1200, span=3.25, spread=.8)
        back = path.replace("Front", "Back") if "/" in path else path + "-Back"
        ortho(V / f"{back}.png", a=155, size=960, span=3.25, spread=.8)
    clear()
if "poses" in groups:
    gpu(28); light("inspect")
    for i, name in enumerate(LABELS):
        if i:
            ortho(V / f"articulation/{name}.png", i, a=0 if i in (1, 2, 3, 4, 5, 6) else 25, e=5, size=840, span=3.5, target=(0, 0, .95), spread=.84)
    for i, a, name in ((7, 180, "RaiseRear"), (10, 90, "StrideSide"), (11, 90, "CrouchSide"), (12, -50, "GuardSide")):
        ortho(V / f"articulation/{name}.png", i, a=a, e=5, size=840, span=3.5, target=(0, 0, .95), spread=.84)
    for n, expression in enumerate(("Base", "Blink", "Angry", "Hurt")):
        for r in rigs:
            r["expression"] = n; r.update_tag()
        scene.frame_set(2); ortho(V / f"articulation/Face{expression}.png", size=640, span=2.0, target=(0, 0, 1.4))
if "close" in groups:
    gpu(32); light("inspect")

    def joint(j, bone):
        def at():
            p = rigs[j].pose.bones[bone]; return tuple(rigs[j].matrix_world @ p.tail)
        return at
    for j, body in enumerate(("Older", "Younger")):
        k = (1, .86)[j]; near, far = ("LR", "RL")[j]
        for n, a, e in (("Front", 0, 0), ("Left", -90, 0), ("Right", 90, 0), ("ObliqueL", -45, 8), ("ObliqueR", 45, 8), ("Rear", 180, 0), ("Above", 20, 50), ("Below", 20, -45)):
            ortho(V / f"close/{body}-Head{n}.png", a=a, e=e, size=480, span=1.35 * k, only=j, target=(0, 0, 1.52 * k))
        s = -1 if near == "L" else 1
        for n, frame, side, a, e in (("OpenBack", 0, near, 90 * s, 8), ("OpenFront", 0, near, 0, 0), ("OpenPalm", 0, near, -100 * s, -12), ("FistFront", 7, far, 0, 0), ("FistSide", 7, far, -70 * s, 0), ("FistBack", 7, far, 180, 5)):
            ortho(V / f"close/{body}-Hand{n}.png", frame, a=a, e=e, size=480, span=.72 * k, only=j, target=joint(j, f"Hand.{side}"))
        for n, a, e in (("Front", 0, 8), ("Side", -90, 4), ("Quarter", -40, 30), ("Sole", 0, -80), ("Heel", 160, 12)):
            ortho(V / f"close/{body}-Foot{n}.png", a=a, e=e, size=480, span=.75 * k, only=j, target=joint(j, "Foot.R"))
if "spin" in groups:
    sys.path += os.environ.get("PYTHONPATH", "").split(os.pathsep)      # Blender ignores the variable by itself
    import imageio_ffmpeg
    import numpy as np
    gpu(14); light("inspect"); (V / "turntable").mkdir(parents=True, exist_ok=True); TURN, W, H = 120, 1120, 720       # one turn in the concept pose, one at rest, 5 seconds each
    out = imageio_ffmpeg.write_frames(str(V / "turntable/Spin.mp4"), (W, H), fps=24, quality=6); out.send(None)
    r = scene.render; r.use_border = r.use_crop_to_border = True; r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = 0, 1, .5 - H / W / 2, .5 + H / W / 2
    r.film_transparent = False; shot = Path(tempfile.gettempdir()) / f"bearrate-spin-{os.getpid()}.png"
    for i in range(2 * TURN):
        ortho(shot, 1 - i // TURN, a=360 / TURN * i, e=10, size=W, span=3.62, target=(0, 0, .88), spread=.95)
        image = bpy.data.images.load(str(shot)); p = np.empty(len(image.pixels), np.float32); image.pixels.foreach_get(p); have = len(p) // 4 // W
        out.send((p.reshape(have, W, 4)[::-1][:H, :, :3] * 255).round().astype(np.uint8).tobytes()); bpy.data.images.remove(image)
    out.close(); shot.unlink()
