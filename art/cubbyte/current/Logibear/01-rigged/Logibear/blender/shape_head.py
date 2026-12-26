"""The head: a low dome, a blunt muzzle, a small nose and two thick ring ears. Run in the live window."""
from math import cos, radians, sin
from pathlib import Path
import runpy

import bpy
from mathutils import Matrix, Vector

parts = runpy.run_path(str(Path(__file__).with_name("parts.py")))
Part, angles = parts["Part"], parts["angles"]

# Ten sides: a flat front and back, and two planes on each cheek
SIDE = [(0, -1), (.42, -1), (.86, -.56), (1, 0), (.86, .56), (.42, 1), (0, 1)]


SKULL = [(1.13, .34, .30, .0), (1.24, .405, .365, .0), (1.42, .365, .345, .0),
         (1.55, .27, .26, .01), (1.635, .15, .15, .015), (1.665, .05, .05, .02)]


def dome():
    p = Part("Head", "Head", half=True)
    p.tube([[(x * w, y * d + back, z) for x, y in SIDE] for z, w, d, back in SKULL[::-1]],
           island=lambda i: "front" if i < 3 else "back", ends=("crown", None), axes=(0, 1))
    p.cap(list(range(len(p.points) - 7, len(p.points))), "hidden", (0, 1))
    return p


def face(x, z):
    """How far forward the front of the skull is at this place."""
    below, above = next((a, b) for a, b in zip(SKULL, SKULL[1:]) if a[0] <= z <= b[0])
    t = (z - below[0]) / (above[0] - below[0])
    w, d, back = (below[i] + (above[i] - below[i]) * t for i in (1, 2, 3))
    side = max(0, (x / w - .42) / (.86 - .42))
    return back - d * (1 - .44 * side)


def muzzle():
    """Its root lies on the cheeks, so it grows out of them without a step."""
    p = Part("Muzzle", "Head", half=True)
    root = [(0, 1.178), (.140, 1.178), (.188, 1.241), (.188, 1.368), (.146, 1.418), (0, 1.418)]
    block = [(0, -1), (.8, -1), (1, -.72), (1, .55), (.72, 1), (0, 1)]
    p.tube([[(x, face(x, z) + .004, z) for x, z in root]] + [[(x * w, y, z + up * h) for x, up in block] for y, w, h, z in [(-.387, .175, .112, 1.303), (-.46, .118, .070, 1.298)]], ends=("hidden", "end"))
    return p


def nose():
    p = Part("Nose", "Head", half=True)
    wedge = [(0, 1), (.052, 1), (.022, -1), (0, -1)]
    p.tube([[(x * k, y + (.01 if up < 0 else 0), 1.3585 + up * h) for x, up in wedge] for y, k, h in [(-.41, 1, .0265), (-.478, .84, .0195)]], ends=("hidden", "end"))
    return p


def ear():
    """Front and back lie flat on the pattern, so the lines on them stay straight."""
    p = Part("Ear.L", "Head")
    ring = [(.078, -.055), (.178, -.08), (.215, -.05), (.215, .045), (.17, .075), (.078, .055)]
    made = [p.ring([(r * sin(a), y, r * cos(a)) for a in angles(8)]) for r, y in ring]
    for k, island in enumerate(("front", "front", "rim", "back", "back", "hole")):
        a, b = made[k], made[(k + 1) % 6]
        if island in ("rim", "hole"):
            p.loft(a, b, island)
            continue
        for i in range(8):
            ids = [a[i], a[(i + 1) % 8], b[(i + 1) % 8], b[i]]
            p.face(ids, island, [(p.points[v].x, -p.points[v].z) for v in ids])
    p.move(Matrix.Translation((.335, .06, 1.575)) @ Matrix.Rotation(radians(-10), 4, "Z"))
    return p


if __name__ == "__main__":
    parts["write"](bpy.data.objects["Body"], [dome(), muzzle(), nose(), ear()])
