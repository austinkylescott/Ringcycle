"""Bake both atlases from the official art and the touch pictures. Run on the open file or through build.py."""
from pathlib import Path
import hashlib
import json
import runpy
import tempfile

import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
REPO = next(p for p in HERE.parents if (p / "project.godot").is_file())
ART = HERE.parent / "references/Cubbyte-Official-Art-v2.png"
paint = runpy.run_path(str(REPO / "scripts/character_paint.py"))
views = paint["views"]
HOLES = [(560, 60)]


def once(work):
    """Remember the answer, also between runs. The background and the softened ink are the same for every bake of one picture."""
    known = {}

    def ask(picture, *more):
        key = hashlib.sha1(b"".join([picture.tobytes(), *(m.tobytes() if hasattr(m, "tobytes") else str(m).encode() for m in more)])).hexdigest()
        kept = Path(tempfile.gettempdir()) / f"cubbyte-{work.__name__}-{key}.npy"
        if key not in known:
            if not kept.is_file():
                np.save(kept, work(picture, *more))
            known[key] = np.load(kept)
        return known[key]
    return ask


for slow in ("background", "soften"):
    paint["bake"].__globals__[slow] = once(paint[slow])


def body(name):
    return [o.name for o in bpy.context.scene.objects if o.type == "MESH" and o.name.startswith(name)]


def surface(name):
    """Every triangle's corners in the atlas, in texels, on the body and in the art."""
    out = {}
    for o in (bpy.data.objects[n] for n in body(name)):
        spots = np.array([v.co for v in o.data.vertices])
        atlas, art = paint["triangles"](o)
        out[o.name] = atlas * paint["SIZE"], spots[[t.vertices for t in o.data.loop_triangles]], art * 1254
    return out


def paint_all(names=("Older", "Younger"), pins=False):
    drawn, tiles = runpy.run_path(str(HERE / "touch.py")), json.loads((HERE / "textures/tiles.json").read_text())
    with tempfile.TemporaryDirectory() as folder:
        for name in names:
            atlas, touch, plain = HERE / f"textures/{name}.png", HERE / f"textures/{name}Touch.png", str(Path(folder) / "plain.png")
            ring = [name + "Ring"]
            others = [n for n in body(name) if n not in ring]
            paint["bake"](plain, ART, objects=others, holes=HOLES, colours=10 ** 6)
            views["save"](touch, drawn["touch"](name, views["load"](plain)[..., :3], surface(name), tiles))
            paint["bake"](atlas, ART, touch=touch, objects=others, holes=HOLES)
            hole(atlas, tiles["Ring"], drawn["ring_mask"](*tiles["Ring"][2:]))
            eyes = None
            for o in (bpy.data.objects[n] for n in others):
                faces = list(o.get("eyes", []))
                paint["material"](name, atlas, [o.name])
                if faces:
                    eyes = eyes or bpy.data.materials.get(name + "Eyes") or bpy.data.materials[name].copy()
                    eyes.name = name + "Eyes"
                    o.data.materials.append(eyes)
                    for i in faces:
                        o.data.polygons[i].material_index = 1
            paint["material"](name + "Ring", atlas, ring, both_sides=True)
            if pins:
                paint["pins"](HERE.parent / f"validation/Pins-{name}.png", ART, objects=others, holes=HOLES)


def hole(atlas, tile, solid):
    """Cut the outline of the hanging ring out of its tile."""
    x, y, w, h = tile
    picture = views["load"](atlas).copy()
    picture[y:y + h, x:x + w, 3] = solid
    views["save"](atlas, picture)
    for image in bpy.data.images:
        if image.source == "FILE" and Path(bpy.path.abspath(image.filepath)).resolve() == atlas.resolve():
            image.reload()
