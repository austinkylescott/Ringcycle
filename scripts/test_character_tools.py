"""Run with blender -b --factory-startup --python-exit-code 1 -P scripts/test_character_tools.py."""
from pathlib import Path
import runpy
import tempfile

import bpy
import numpy as np

HERE = Path(__file__).parent
views = runpy.run_path(str(HERE / "character_views.py"))
shade = runpy.run_path(str(HERE / "character_shade.py"))
lock = runpy.run_path(str(HERE / "character_lock.py"))


def cube(name, z, size):
    bpy.ops.mesh.primitive_cube_add(size=size, location=(0, 0, z))
    bpy.context.object.name = name
    return bpy.context.object


def refuses(text, action, *args, **options):
    try:
        action(*args, **options)
    except ValueError as exc:
        assert text in str(exc), exc
        return
    raise AssertionError(f"Expected an error with {text!r}")


for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
body, head, ear = cube("Body", 1, 2), cube("Head", 2.6, 1.6), cube("Ear", 3.6, .5)

with tempfile.TemporaryDirectory() as folder:
    folder = Path(folder)
    heads, everything = folder / "locks/Head.json", folder / "all.json"
    lock["lock"](heads, parts=["Head", "Ear"])
    lock["lock"](everything, parts=["all"])
    refuses("Already locked", lock["lock"], heads, parts=["Head"])
    refuses("No part named", lock["lock"], folder / "x.json", parts=["Tail"])
    lock["verify"](heads.parent)

    lock["snap"](folder / "before.npz")
    body.data.vertices[0].co.x -= .4
    lock["changes"](folder / "before.npz", folder / "changes.png")
    assert (folder / "changes.png").stat().st_size
    lock["verify"](heads)
    refuses("Body: moved", lock["verify"], everything)
    body.data.vertices[0].co.x += .4

    head.location.z += .3
    ear.location.z += .3
    lock["verify"](heads)  # the head may ride on a longer neck
    refuses("moved", lock["verify"], everything)
    head.location.z -= .3
    refuses("moved", lock["verify"], heads)
    ear.location.z -= .3

    # The target view compares a picture of the model with the model itself, then with a wider one
    pictures = folder / "target"
    with views["Stage"](None, "grey") as stage:
        for side, turn in views["SIDES"].items():
            stage.orbit(turn, 10 if side == "ThreeQuarter" else 0)
            shot = stage.shoot(300, 300)
            views["save"](pictures / f"{side}.png", shot[..., :3] * shot[..., 3:] + np.array((1, 0, 1), np.float32) * (1 - shot[..., 3:]))
    views["target"](folder / "same.png", pictures, look="grey", size=200)

    def red_and_blue(path):
        row = views["load"](path)[-200:, :, :3]
        return float((np.ptp(row, axis=-1) > .3).mean())
    same = red_and_blue(folder / "same.png")
    body.scale.x = 1.5
    views["target"](folder / "wide.png", pictures, look="grey", size=200)
    assert same < .01 < .04 < red_and_blue(folder / "wide.png")
    body.scale.x = 1
    views["target"](folder / "bare.png", pictures, look="grey", without=["Ear"], size=100)
    refuses("Missing in", views["target"], folder / "x.png", pictures, parts=["Head"])

shade["bake"](alone=["Ear"])


def tones(o, up):
    layer = o.data.color_attributes["Shade"].data
    return np.mean([layer[i].color[1] for f in o.data.polygons if round(f.normal.z) == up for i in f.loop_indices])


assert tones(ear, 1) > .99, "A free top face keeps its paint"
assert tones(head, -1) < .5 < tones(head, 1), "Undersides go dark"
assert max(c.color[i] for o in (body, head, ear) for c in o.data.color_attributes["Shade"].data for i in range(3)) <= 1, "Shade only darkens"
with views["Stage"](None, "texture") as stage:
    stage.orbit(0, 3)
    assert views["flat"](stage.shoot(64, 64)).std() > .05
count = len(bpy.data.materials), len(bpy.data.worlds), len(bpy.data.lights)
with views["Stage"](None, "texture"):
    pass
assert count == (len(bpy.data.materials), len(bpy.data.worlds), len(bpy.data.lights)), "Leaves nothing behind"
print("PASSED")
