"""Looks at every frame of the clip "Poses" for parts that cut into each other and for feet that slide, float or sink.

  blender -b Cubbyte.blend --python-exit-code 1 -P motion_check.py [-- Older]

Parts that meet at rest, such as a hand and its forearm, are not compared. The head is also compared with the shoulders and the collar,
where it may rest a little: those lines say how deep.
"""
from math import pi
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import numpy as np

scene = bpy.context.scene
ARM = ("Hand", "Thumb", "Claw0", "Claw1", "Claw2", "ClawThumb")
HEAD = ("Skull", "SkullEye", "SkullBack", "Muzzle", "Nose", "Ear.L", "Ear.R", "EarBack.L", "EarBack.R", "EarHole.L", "EarHole.R", "Tuft0", "Tuft1", "Fang")
LEG = ("Thigh", "Shin", "Foot", "Toe0", "Toe1", "Toe2")
marks = sorted((m.frame, m.name) for m in scene.timeline_markers)
bad = []


def deep(points, one, two, tree):
    """How far the corners of one part reach into another, in mm. A corner is inside when the other part's faces surround it."""
    some = sorted({i for f in one for i in f})
    at = np.array([points[i] for i in some])
    full = np.zeros(len(at))
    for f in two:
        for k in range(1, len(f) - 1):
            a, b, c = (np.array(points[i]) - at for i in (f[0], f[k], f[k + 1]))
            x, y, z = (np.linalg.norm(v, axis=1) for v in (a, b, c))
            dot = lambda u, v: (u * v).sum(1)
            full += np.arctan2(dot(a, np.cross(b, c)), x * y * z + dot(a, b) * z + dot(b, c) * x + dot(c, a) * y)
    return max((tree.find_nearest(points[i])[3] * 1000 for i, n in zip(some, full) if abs(n) > pi), default=0)


def spans(frames):
    """Frames as runs, each with the marked pose before it."""
    out = []
    for f in frames:
        if out and out[-1][1] == f - 1:
            out[-1][1] = f
        else:
            out.append([f, f])
    return ", ".join(f"{a}-{b} after {[n for g, n in marks if g <= a][-1]}" for a, b in out)


for body in [b for b in ("Older", "Younger") if b in sys.argv] or ("Older", "Younger"):
    o = bpy.data.objects[body + "Body"]
    mesh = o.data
    names = {g.index: g.name[len(f"Part {body}"):] for g in o.vertex_groups if g.name.startswith("Part ")}
    of = [next((names[g.group] for g in v.groups if g.group in names), "") for v in mesh.vertices]
    faces = {}
    for p in mesh.polygons:
        faces.setdefault(of[p.vertices[0]], []).append(tuple(p.vertices))
    pick = lambda parts, side="": [f for p in parts for f in faces.get(p + side, [])]
    groups = {"head": pick(HEAD), "torso": pick(("Torso", "Tail")), "collar": pick(("Collar",)), "ring": pick(("Ring",))}
    for s in (".L", ".R"):
        groups |= {"paw" + s: pick(ARM, s), "forearm" + s: pick(("Forearm",), s), "upper arm" + s: pick(("UpperArm",), s), "leg" + s: pick(LEG, s), "foot" + s: pick(LEG[2:], s)}
    pairs = [(f"paw{s}", x) for s in (".L", ".R") for x in ("head", "torso", "collar", "ring", "leg.L", "leg.R", "upper arm.L", "upper arm.R")] + [("paw.L", "paw.R"), ("leg.L", "leg.R")]
    pairs += [(f"forearm{s}", x) for s in (".L", ".R") for x in ("head", "torso", "leg.L", "leg.R")] + [("head", "upper arm.L"), ("head", "upper arm.R"), ("head", "torso"), ("head", "collar")]
    hits, depth, rows = {p: [] for p in pairs}, {p: (0, 0) for p in pairs}, []
    soles = {s: sorted({i for f in groups["foot" + s] for i in f}) for s in (".L", ".R")}
    for frame in range(scene.frame_start, scene.frame_end + 1):
        scene.frame_set(frame)
        now = o.evaluated_get(bpy.context.evaluated_depsgraph_get())
        points = [now.matrix_world @ v.co for v in now.data.vertices]
        trees = {n: BVHTree.FromPolygons(points, f) for n, f in groups.items()}
        for pair in pairs:
            if trees[pair[0]].overlap(trees[pair[1]]):
                hits[pair].append(frame)
                a, b = pair
                depth[pair] = max(depth[pair], (max(deep(points, groups[a], groups[b], trees[b]), deep(points, groups[b], groups[a], trees[a])), frame))
        rows.append({s: np.array([points[i] for i in soles[s]]) for s in soles})
    rest = {p for p in pairs if scene.frame_start in hits[p]}
    for pair, frames in hits.items():
        if frames:
            soft = pair[0] == "head"
            print(f"{body}: {pair[0]} in {pair[1]}, {len(frames)} frames, deepest {depth[pair][0]:.0f} mm at {depth[pair][1]}: {spans(frames)}" + (" (also at rest)" if pair in rest else ""))
            if not soft and depth[pair][0] > 1:  # parts that only touch are fine
                bad.append(pair)
    low = np.array([[r[s][:, 2].min() for s in (".L", ".R")] for r in rows])
    print(f"{body}: lowest corner of a foot {low.min() * 1000:.1f} mm, at most {low.min(1).max() * 1000:.1f} mm off the ground")
    for i, s in enumerate((".L", ".R")):
        slide = []
        for f in range(1, len(rows)):
            a, b = rows[f - 1][s], rows[f][s]
            touching = (a[:, 2] < .004) & (b[:, 2] < .004)  # the same corner on the ground in both frames
            if touching.any():
                slide.append((np.linalg.norm((b - a)[touching, :2], axis=1).min(), f))
        far, at = max(slide)
        print(f"{body}: foot{s} on the ground slides at most {far * 1000:.1f} mm in a frame, at frame {at}")
print("Problems:", len(bad))
