"""Keep approved work approved: lock it, and see what an edit changed.

Runs inside Blender. In the live window, through execute_blender_code:
  import runpy; lock = runpy.run_path(r"REPO/scripts/character_lock.py")
  lock["lock"](r"PACKAGE/validation/locks/Head.json", parts=["Head", "Muzzle", "Nose", "Ear"])
  lock["verify"](r"PACKAGE/validation/locks")             # raises an error that names what moved
  lock["snap"](r"TEMP/before.npz")                        # before an edit
  lock["changes"](r"TEMP/before.npz", r"TEMP/changes.png") # after it: before, after, changed pixels in red
On a saved file:
  blender -b FILE --python-exit-code 1 -P scripts/character_lock.py -- lock PACKAGE/validation/locks/Head.json --parts Head Muzzle
  blender -b FILE --python-exit-code 1 -P scripts/character_lock.py -- verify PACKAGE/validation/locks

--parts   lock these shapes. "all" locks every part, and where the parts sit against each other
--poses   lock the bones at these timeline markers
--paint   lock the atlases, the UVs and the baked shade
A locked group may move as a whole, so a finished head can ride on a longer neck. Reopen a lock only with the user's approval: --replace.
"""
import argparse
import hashlib
import json
from pathlib import Path
import runpy
import sys

import bpy
from mathutils import Vector, kdtree
import numpy as np

views = runpy.run_path(str(Path(__file__).with_name("character_views.py")))
NEAR = .0015  # share of the character's height that counts as unmoved


def meshes():
    return [o for o in bpy.context.scene.objects if o.type == "MESH" and not o.hide_render]


def shapes(parts):
    """Corners and face centres of each part, with the rigs at rest."""
    rigs = [(o.data, o.data.pose_position) for o in bpy.context.scene.objects if o.type == "ARMATURE"]
    for rig, _ in rigs:
        rig.pose_position = "REST"
    bpy.context.view_layer.update()
    out = {}
    try:
        deps = bpy.context.evaluated_depsgraph_get()
        for o in meshes():
            e = o.evaluated_get(deps)
            mesh = e.to_mesh()
            for f, part in zip(mesh.polygons, views["parts_of"](o, mesh)):
                corners, centres = out.setdefault(part, (set(), []))
                corners |= {tuple(round(x, 6) for x in e.matrix_world @ mesh.vertices[i].co) for i in f.vertices}
                centres.append(tuple(round(x, 6) for x in e.matrix_world @ f.center))
            e.to_mesh_clear()
    finally:
        for rig, was in rigs:
            rig.pose_position = was
        bpy.context.view_layer.update()
    wanted = sorted(out) if list(parts) == ["all"] else parts
    unknown = [p for p in wanted if p not in out]
    if unknown:
        raise ValueError(f"No part named {unknown}. There are {sorted(out)}")
    return {p: dict(corners=sorted(out[p][0]), centres=sorted(out[p][1])) for p in wanted}


def bones(poses):
    scene = bpy.context.scene
    frames = {m.name: m.frame for m in scene.timeline_markers}
    unknown = [p for p in poses if p not in frames]
    if unknown:
        raise ValueError(f"No marker named {unknown}")
    was, out = scene.frame_current, {}
    for pose in poses:
        scene.frame_set(frames[pose])
        out[pose] = {f"{o.name}/{b.name}": [round(x, 5) for row in b.matrix for x in row]
                     for o in scene.objects if o.type == "ARMATURE" for b in o.pose.bones}
    scene.frame_set(was)
    return out


def paints():
    out = {}
    for o in meshes():
        for layer in o.data.uv_layers:
            uv = np.empty(len(layer.data) * 2, np.float32)
            layer.data.foreach_get("uv", uv)
            out[f"UVs of {o.name}"] = hashlib.md5(np.round(uv, 4).tobytes()).hexdigest()
        shade = o.data.color_attributes.get(views["SHADE"])
        if shade:
            tone = np.empty(len(shade.data) * 4, np.float32)
            shade.data.foreach_get("color", tone)
            out[f"shade of {o.name}"] = hashlib.md5(np.round(tone, 3).tobytes()).hexdigest()
        for m in o.data.materials:
            image = views["atlas"](m)
            if image:
                pixels = np.empty(len(image.pixels), np.float32)
                image.pixels.foreach_get(pixels)
                out[f"atlas {image.name}"] = hashlib.md5(np.round(pixels * 255).astype(np.uint8).tobytes()).hexdigest()
    return out


def lock(path, parts=(), poses=(), paint=False, replace=False):
    path = Path(path)
    if path.exists() and not replace:
        raise ValueError(f"Already locked: {path}. Replace it only when the user approves the new version")
    if not (parts or poses or paint):
        raise ValueError("Name parts, poses or paint to lock")
    record = dict(parts=shapes(parts) if parts else {}, poses=bones(poses), paint=paints() if paint else {})
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(record), encoding="utf8")
    print("Locked", ", ".join([*record["parts"], *record["poses"], *record["paint"]]))


def farthest(old, new):
    """The largest gap between two point clouds, looked at from both."""
    worst = 0
    for a, b in ((old, new), (new, old)):
        near = kdtree.KDTree(len(b))
        for i, p in enumerate(b):
            near.insert(p, i)
        near.balance()
        worst = max(worst, max(near.find(p)[2] for p in a))
    return worst


def moved(old, new):
    problems = []
    was, now = ([Vector(p) for part in side.values() for p in part["corners"]] for side in (old, new))
    height = max(p.z for p in was) - min(p.z for p in was)
    shift = sum(now, Vector()) / len(now) - sum(was, Vector()) / len(was) if len(now) == len(was) else Vector()
    # One edited part must not make its still neighbours look moved
    steps = [sum(map(Vector, new[p]["corners"]), Vector()) / len(new[p]["corners"]) - sum(map(Vector, old[p]["corners"]), Vector()) / len(old[p]["corners"])
             for p in old if len(new[p]["corners"]) == len(old[p]["corners"])]
    if len(steps) > 2:
        shift = Vector([float(np.median([s[i] for s in steps])) for i in range(3)])
    for part in old:
        if len(old[part]["corners"]) != len(new[part]["corners"]) or len(old[part]["centres"]) != len(new[part]["centres"]):
            problems.append(f"{part}: corners {len(old[part]['corners'])} to {len(new[part]['corners'])}, faces {len(old[part]['centres'])} to {len(new[part]['centres'])}")
            continue
        gap = max(farthest([Vector(p) + shift for p in old[part][k]], [Vector(p) for p in new[part][k]]) for k in ("corners", "centres"))
        if gap > NEAR * height:
            problems.append(f"{part}: moved by up to {gap:.4f}")
    if shift.length > NEAR * height:
        print(f"The group sits {shift.length:.3f} away from where it was locked, which is allowed")
    return problems


def verify(path):
    path = Path(path)
    files = sorted(path.glob("*.json")) if path.is_dir() else [path]
    if not files:
        raise ValueError(f"No locks in {path}")
    problems = []
    for file in files:
        old = json.loads(file.read_text(encoding="utf8"))
        found = []
        if old["parts"]:
            found += moved(old["parts"], shapes(list(old["parts"])))
        for pose, was in old["poses"].items():
            now = bones([pose])[pose]
            for bone, m in was.items():
                if bone not in now or max(abs(a - b) for a, b in zip(m, now[bone])) > .004:
                    found.append(f"pose {pose}: {bone}")
        if old["paint"]:
            now = paints()
            found += [k for k, v in old["paint"].items() if now.get(k) != v]
        problems += [f"{file.stem}: {f}" for f in found]
    if problems:
        raise ValueError("Changed after approval:\n  " + "\n  ".join(problems))
    print("Unchanged:", ", ".join(f.stem for f in files))


def shoot(centre=None, span=None, head=None, look="grey", frame=None, size=420):
    """Fixed sides of the body, then of the head."""
    with views["Stage"](None, look, frame) as stage:
        centre, span = Vector(centre) if centre is not None else stage.centre, span or stage.span
        if head is None:
            rig = next((o for o in stage.home.objects if o.type == "ARMATURE" and "Head" in o.pose.bones), None)
            bone = rig.pose.bones["Head"] if rig else None
            head = rig.matrix_world @ ((bone.head + bone.tail) / 2) if rig else centre
        rows = []
        for middle, wide in ((centre, span), (Vector(head), span * .55)):
            row = []
            for turn, rise in ((0, 3), (40, 10), (90, 3), (180, 3), (-40, 10)):
                stage.centre = middle
                stage.orbit(turn, rise, wide)
                row.append(views["flat"](stage.shoot(size, size)))
            rows.append(np.hstack(row))
        return np.vstack(rows), tuple(centre), span, tuple(head)


def snap(path, look="grey", frame=None):
    frame = bpy.context.scene.frame_current if frame is None else frame
    picture, centre, span, head = shoot(look=look, frame=frame)
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(path, picture=picture, centre=centre, span=span, head=head, look=look, frame=frame)
    print("Kept", path)


def changes(path, out):
    with np.load(path) as old:
        before = old["picture"]
        after = shoot(old["centre"], float(old["span"]), old["head"], str(old["look"]), int(old["frame"]))[0]
    differ = np.abs(after - before).max(-1) > .03
    marked = np.where(differ[..., None], np.array((1, .15, .1), np.float32), after * .45)
    views["save"](out, np.vstack([before, after, marked]))
    print(f"{100 * differ.mean():.2f}% of the picture changed. Rows: before, after, changed in red, each for body and head")


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    new = commands.add_parser("lock")
    new.add_argument("path")
    new.add_argument("--parts", nargs="+", default=[])
    new.add_argument("--poses", nargs="+", default=[])
    new.add_argument("--paint", action="store_true")
    new.add_argument("--replace", action="store_true")
    commands.add_parser("verify").add_argument("path")
    keep = commands.add_parser("snap")
    keep.add_argument("path")
    keep.add_argument("--look", choices=("grey", "texture"), default="grey")
    keep.add_argument("--frame", type=int)
    show = commands.add_parser("changes")
    show.add_argument("path")
    show.add_argument("out")
    args = vars(parser.parse_args(argv))
    globals()[args.pop("command")](**args)


if __name__ == "__main__" and "--" in sys.argv:
    main(sys.argv[sys.argv.index("--") + 1:])
