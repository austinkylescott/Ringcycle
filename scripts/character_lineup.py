"""Put a character beside real Digimon World models: does it belong?

  blender -b --factory-startup --python-exit-code 1 -P scripts/character_lineup.py -- OUT.png FORM.glb LEOM OGRE MONZ [--only Older]

Everyone stands at the same height in the game's light. Rows: three-quarter, front, back, about 100 pixels high as in a
match (enlarged), texture. Prints triangles, texture, colours and how much is smooth-shaded.
The first name may also be a .blend. --only shows one body of a pair: a mesh or a rig whose name starts with it.
Names are files in the library's out/output folder, see docs/agents/digimon-library.md. The library is private and outside
the repository: C:/Code/Digimon World models/library, or the folder in the environment variable DIGIMON_LIBRARY.
"""
import argparse
from math import pi
import os
from pathlib import Path
import runpy
import sys

import bpy
from mathutils import Matrix, Vector
import numpy as np

views = runpy.run_path(str(Path(__file__).with_name("character_views.py")))
LIBRARY = Path(os.environ.get("DIGIMON_LIBRARY", "C:/Code/Digimon World models/library"))
SIZE, SMALL = 400, 110


def bring(path, only=None, seconds=0.0):
    """Still copies of the meshes, standing on the floor at height 1, facing the front."""
    path = Path(path)
    if path.suffix == ".blend":
        bpy.ops.wm.open_mainfile(filepath=str(path.resolve()))
    else:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=str(path.resolve()))
    scene = bpy.context.scene
    scene.frame_set(round(seconds * scene.render.fps / scene.render.fps_base) + (0 if path.suffix == ".blend" else 1))
    deps = bpy.context.evaluated_depsgraph_get()

    def wanted(o):
        if only is None:
            return True
        rigs = [m.object for m in o.modifiers if m.type == "ARMATURE" and m.object]
        while o:
            rigs.append(o)
            o = o.parent
        return any(r.name.startswith(only) for r in rigs)
    shown = [o for o in scene.objects if o.type == "MESH" and not o.hide_render and "Icosphere" not in o.name and wanted(o)]
    if not shown:
        raise ValueError(f"No mesh{' of ' + only if only else ''} in {path}")
    turn = Matrix.Rotation(pi, 4, "X") if path.parent.name == "output" else Matrix()  # the converter leaves them upside down
    pieces, images = [], []
    for o in shown:
        e = o.evaluated_get(deps)
        mesh = bpy.data.meshes.new_from_object(e, preserve_all_data_layers=True, depsgraph=deps)
        mesh.transform(turn @ e.matrix_world)
        if (turn @ e.matrix_world).determinant() < 0:
            mesh.flip_normals()
        copy = bpy.data.objects.new("Lineup", mesh)
        pieces.append(copy)
        images += [views["atlas"](m) for m in mesh.materials]
    corners = [v.co for p in pieces for v in p.data.vertices]
    low, high = (Vector(f(c[i] for c in corners) for i in range(3)) for f in (min, max))
    scale = Matrix.Scale(1 / (high.z - low.z), 4) @ Matrix.Translation((-(low.x + high.x) / 2, -(low.y + high.y) / 2, -low.z))
    for p in pieces:
        p.data.transform(scale)
    for o in list(scene.objects):
        o.hide_render = True
    for p in pieces:
        scene.collection.objects.link(p)
    return list({i.name: i for i in images if i}.values()), pieces


def numbers(pieces, images):
    smooth = total = 0
    for p in pieces:
        mesh = p.data
        mesh.calc_loop_triangles()
        normals = [tuple(n.vector) for n in mesh.corner_normals]
        for t in mesh.loop_triangles:
            a, b, c = (Vector(normals[i]) for i in t.loops)
            total += 1
            smooth += max((a - b).length, (a - c).length) > .05
    colours = set()
    for i in images:
        px = np.empty(len(i.pixels), np.float32)
        i.pixels.foreach_get(px)
        px = px.reshape(-1, 4)
        colours |= {tuple(c) for c in np.unique(np.round(px[px[:, 3] > 0][:, :3] * 255).astype(int), axis=0)}
    return total, ", ".join(f"{i.size[0]}x{i.size[1]}" for i in images), len(colours), smooth / max(total, 1)


def column(path, only, seconds):
    images, pieces = bring(path, only, seconds)
    stats = numbers(pieces, images)
    cells = []
    with views["Stage"]([p.name for p in pieces], "texture") as stage:
        reach = max(Vector((v.co.x, v.co.y)).length for p in pieces for v in p.data.vertices)
        span = max(1.12, 2.1 * reach)
        stage.centre = Vector((0, 0, .5))
        for turn in (35, 0, 180):
            stage.orbit(turn, 7, span)
            cells.append(views["flat"](stage.shoot(SIZE, SIZE)))
        stage.orbit(35, 35, span)
        small = views["flat"](stage.shoot(SMALL, SMALL))
        cells.append(views["fit"](small, SIZE, SIZE))
    sheet = np.full((SIZE * 2 // 3, SIZE, 3), views["BACK"], np.float32)
    for i, image in enumerate(images[:2]):
        px = np.empty(len(image.pixels), np.float32)
        image.pixels.foreach_get(px)
        px = px.reshape(image.size[1], image.size[0], 4)[::-1]
        half = SIZE // 3
        sheet[i * half:(i + 1) * half] = views["fit"](px[..., :3] * px[..., 3:], SIZE, half)
    return np.vstack([*cells, sheet]), stats


def lineup(out, model, others, only=None, seconds=0.0):
    paths = [Path(model)]
    for name in others:
        path = LIBRARY / "out/output" / f"{name.upper()}.gltf"
        if not path.is_file():
            raise ValueError(f"No {path}. See docs/agents/digimon-library.md for the library and its names")
        paths.append(path)
    columns = []
    for i, path in enumerate(paths):
        picture, (triangles, texture, colours, smooth) = column(path, only if i == 0 else None, seconds if i == 0 else 0)
        columns.append(picture)
        print(f"{path.stem}: {triangles} triangles, texture {texture or 'none'}, {colours} colours, {smooth:.0%} smooth-shaded")
    views["save"](out, np.hstack(columns))


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("out", type=lambda p: Path(p).resolve())
    parser.add_argument("model", type=lambda p: Path(p).resolve())
    parser.add_argument("others", nargs="+")
    parser.add_argument("--only")
    parser.add_argument("--seconds", type=float, default=0)
    lineup(**vars(parser.parse_args(argv)))


if __name__ == "__main__" and "--" in sys.argv:
    main(sys.argv[sys.argv.index("--") + 1:])
