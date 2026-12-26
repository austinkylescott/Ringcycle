"""Bake both atlases from the official art and the touch pictures. Run on the open file or through build.py.
The two bears are drawn in slightly different reds. The younger one takes the red of the older."""
from pathlib import Path
import json
import runpy
import tempfile

import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
REPO = next(p for p in HERE.parents if (p / "project.godot").is_file())
ART = HERE.parent / "references/Bearrate-Official-Art-v2.png"
paint = runpy.run_path(str(REPO / "scripts/character_paint.py"))
views = paint["views"]
HOLES = [(225, 730), (330, 1000)]


def once(work):
    """Remember the answer. The background and the softened ink are the same for every bake of one picture."""
    known = {}

    def ask(picture, *more):
        key = hash((picture.tobytes(), *(m.tobytes() if hasattr(m, "tobytes") else str(m) for m in more)))
        if key not in known:
            known[key] = work(picture, *more)
        return known[key]
    return ask


for slow in ("background", "soften"):
    paint["bake"].__globals__[slow] = once(paint[slow])


def one_red(picture):
    """Fur of the younger bear, right of x 693, in the red of the older. Black, cream and tongue stay."""
    out = picture * 255
    x, y = np.meshgrid(np.arange(out.shape[1]), np.arange(out.shape[0]))
    r, g, b = np.moveaxis(out, -1, 0)
    low = (g + b) / 2
    red = np.clip((r - low * 1.25 - 20) / 60, 0, 1) * (x > 693) * ~((x > 925) & (x < 990) & (y > 405) & (y < 472))
    new = np.interp(low, (0, 36, 48, 92, 255), (0, 22, 27, 112, 255))
    bright = np.interp(new, (24, 30, 46, 112), (190, 206, 239, 253))
    share = np.where(low < 36, r / 251 * 190, bright)
    tint = np.interp(new, (24, 112), (.67, 1.02))
    fur = np.stack([share, new * tint, new * (2 - tint)], -1)
    return np.clip(out + (fur - out) * red[..., None], 0, 255) / 255


def body(name):
    return [o.name for o in bpy.context.scene.objects if o.type == "MESH" and o.name.startswith(name)]


def surface(name):
    """Every triangle's corners in the atlas, in texels, and on the body."""
    out = {}
    for o in (bpy.data.objects[n] for n in body(name)):
        spots = np.array([v.co for v in o.data.vertices]) + (0, 0, o.get("drop", 0))
        atlas, art = paint["triangles"](o)
        twice = {i for i in o.get("eyes", []) if o.data.polygons[i].center.x < 0}  # both eyes share a tile, the left one is drawn
        kept = [i for i, t in enumerate(o.data.loop_triangles) if t.polygon_index not in twice]
        out[o.name] = atlas[kept] * paint["SIZE"], spots[[o.data.loop_triangles[i].vertices for i in kept]], art[kept] * 1254
    return out


def paint_all():
    drawn, tiles = runpy.run_path(str(HERE / "touch.py")), json.loads((HERE / "textures/tiles.json").read_text())
    with tempfile.TemporaryDirectory() as folder:
        art = str(Path(folder) / "art.png")
        views["save"](art, one_red(views["flat"](views["load"](ART)).astype(float)).astype(np.float32))
        for name in ("Older", "Younger"):
            atlas, touch = HERE / f"textures/{name}.png", HERE / f"textures/{name}Touch.png"
            plain = str(Path(folder) / "plain.png")
            paint["bake"](plain, art, objects=body(name), holes=HOLES, colours=10 ** 6)
            views["save"](touch, drawn["touch"](name, views["load"](plain)[..., :3], surface(name), tiles[name]))
            paint["bake"](atlas, art, touch=touch, objects=body(name), holes=HOLES)
            eyes = None
            for o in (bpy.data.objects[n] for n in body(name)):
                faces = list(o.get("eyes", []))
                paint["material"](name, atlas, [o.name])
                if faces:
                    if not eyes:
                        eyes = bpy.data.materials[name].copy()
                        eyes.name = name + "Eyes"
                    o.data.materials.append(eyes)
                    for i in faces:
                        o.data.polygons[i].material_index = 1
            paint["pins"](HERE.parent / f"validation/Pins-{name}.png", ART, objects=body(name), holes=HOLES)
