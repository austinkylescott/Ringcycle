"""Run with blender -b --factory-startup --python-exit-code 1 -P scripts/test_character_tools.py."""
import json
from pathlib import Path
import runpy
import struct
import tempfile

import bpy
from mathutils import Vector
import numpy as np

HERE = Path(__file__).parent
views, rings, paint, lock = (runpy.run_path(str(HERE / f"character_{name}.py")) for name in ("views", "rings", "paint", "lock"))
ring, part, halves = rings["ring"], rings["part"], rings["halves"]


def cube(name, z, size):
    bpy.ops.mesh.primitive_cube_add(size=size, location=(0, 0, z))
    bpy.context.object.name = name
    return bpy.context.object


def empty():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)


def refuses(text, action, *args, **options):
    try:
        action(*args, **options)
    except ValueError as exc:
        assert text in str(exc), exc
        return
    raise AssertionError(f"Expected an error with {text!r}")


def test_locks(folder):
    empty()
    body, head, ear = cube("Body", 1, 2), cube("Head", 2.6, 1.6), cube("Ear", 3.6, .5)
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


def outward(o):
    """Every face of a closed convex part looks away from its middle."""
    middle = sum((v.co for v in o.data.vertices), Vector()) / len(o.data.vertices)
    return all(f.normal.dot(f.center - middle) > 0 for f in o.data.polygons)


PINS = [[(20, 20), (60, 20)], [(20, 80), (60, 80)]]
DRAWING = dict(art_size=(100, 100), size=(32, 16))


def test_rings():
    empty()
    for along in ((0, 0, -1), (0, 0, 1), (1, 0, 0)):
        for reverse in (False, True):
            loops = [ring(Vector(along) * d, .3, .2, along) for d in (0, 1)]
            left, right = part("Arm.L", loops[::-1] if reverse else loops, halves(PINS, (0, 0, 8, 8)), mirror=True, **DRAWING)
            assert outward(left) and outward(right), along
            assert {f.use_smooth for f in left.data.polygons} == {True}
    # A dish such as an ear: the last ring lies behind the rim, and its inside still faces the opening
    dish = [ring((0, y, 0), r, r, (0, -1, 0), (0, 0, 1)) for y, r in ((0, .5), (-.3, 1), (-.1, .4))]
    ear, = part("Ear", dish, halves([PINS[0], PINS[0], PINS[1]], (0, 0, 8, 8)), **DRAWING)
    assert ear.data.polygons[6].normal.y < 0, "The dish is seen from the front"
    refuses("leaves the", part, "Big", dish, halves([PINS[0]] * 3, (30, 0, 8, 8)), **DRAWING)
    refuses("rows of pins", part, "Few", dish, halves(PINS, (0, 0, 8, 8)), **DRAWING)
    refuses("must not point along", ring, (0, 0, 0), 1, 1, (0, -1, 0))
    spike = rings["claw"]("Claw", (0, 0, 0), (0, 0, -1), .1, [(20, 20), (30, 20), (25, 60)], (0, 0, 4, 4), **DRAWING)[0]
    assert len(spike.data.vertices) == 5


def drawing(path):
    """A red shape with a black line, a green dot and a black area, on white."""
    art = np.ones((100, 100, 3), np.float32)
    art[10:90, 10:90] = (.9, .1, .1)
    art[48:50, 10:90] = 0
    art[26:36, 26:36] = (.1, .8, .2)
    art[60:90, 60:90] = 0
    views["save"](path, art)


def test_paint(folder):
    empty()
    art, atlas, touch = folder / "art.png", folder / "atlas.png", folder / "touch.png"
    drawing(art)
    post = [ring((0, 0, z), .3, .3) for z in (1, 0)]
    corners = [[(12, 12), (88, 12)], [(12, 88), (88, 88)]]
    part("Body", post, halves(corners, (0, 0, 16, 16)), **DRAWING)
    paint["bake"](atlas, art, size=(32, 16), colours=8)
    texels = views["load"](atlas)
    seen = texels[:16, :16, :3]
    assert texels.shape[:2] == (16, 32)
    assert ((seen[..., 1] > .5) & (seen[..., 0] < .5)).any(), "A small green eye keeps its green"
    assert seen[8, 2, 0] > .3, "A thin ink line becomes a dark red"
    assert seen[14, 14].max() < .05, "A black area stays black"
    assert seen.min(-1).max() < .3, "No white from the background"

    over = np.zeros((16, 32, 4), np.float32)
    over[0, 0] = (0, 0, 1, 1)
    views["save"](touch, over)
    paint["bake"](atlas, art, touch=touch, size=(32, 16))
    assert views["load"](atlas)[0, 0, 2] > .9, "The touch picture wins"

    # A flat sheet of fur that reaches past the drawing gets a see-through edge. The body does not
    sheet, = part("Mane", post, halves([[(50, 20), (99, 20)], [(50, 40), (99, 40)]], (16, 0, 16, 16)), **DRAWING)
    paint["bake"](atlas, art, size=(32, 16), cut=["Mane"])
    alpha = views["load"](atlas)[..., 3]
    assert alpha[:, :16].min() == 1 and alpha[8, 31] == 0 and alpha[8, 17] == 1

    paint["pins"](folder / "pins.png", art)
    assert (np.ptp(views["load"](folder / "pins.png")[..., :3], axis=-1) > .5).any()

    paint["material"]("Body", atlas)
    paint["material"]("Fur", atlas, ["Mane"], both_sides=True)
    with views["Stage"](None, "texture") as stage:
        stage.orbit(0, 3)
        assert views["flat"](stage.shoot(64, 64)).std() > .05
    paint["export"](folder / "Form.glb")
    assert all("Art" in o.data.uv_layers for o in (bpy.data.objects["Body"], sheet)), "The open file keeps its pins"
    data = (folder / "Form.glb").read_bytes()
    model = json.loads(data[20:20 + struct.unpack("<I", data[12:16])[0]])
    names = {a for m in model["meshes"] for p in m["primitives"] for a in p["attributes"]}
    assert "TEXCOORD_0" in names and not names & {"TEXCOORD_1", "COLOR_0"}, names
    assert len(model["images"]) == 1
    assert {m["name"]: m.get("alphaMode", "OPAQUE") for m in model["materials"]} == {"Body": "OPAQUE", "Fur": "MASK"}


def test_nothing_left():
    count = len(bpy.data.materials), len(bpy.data.worlds), len(bpy.data.lights)
    with views["Stage"](None, "texture"):
        pass
    assert count == (len(bpy.data.materials), len(bpy.data.worlds), len(bpy.data.lights)), "Leaves nothing behind"


with tempfile.TemporaryDirectory() as tmp:
    test_locks(Path(tmp))
    test_rings()
    test_paint(Path(tmp))
    test_nothing_left()
print("PASSED")
