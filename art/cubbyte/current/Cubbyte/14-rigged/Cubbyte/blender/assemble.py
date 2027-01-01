"""Puts the heads made by make.py on the approved bodies of Cubbyte 13 and rounds the backs of the paws. Nothing else changes.

  blender -b CUBBYTE13.blend --python-exit-code 1 -P assemble.py -- HEADS OUT.blend OUT.glb      HEADS holds Older.npz, Older.png, Younger.npz, Younger.png
"""
from pathlib import Path
import runpy
import sys

import bmesh
import bpy
import numpy as np

heads, blend, glb = (Path(a).resolve() for a in sys.argv[sys.argv.index("--") + 1:][:3])
if (blend.parents[1] / "validation/locks/Shape.json").exists():
    sys.exit("The shape is approved and locked. Cubbyte.blend is the source now, and only pose.py may change it.")
REPO = next(p for p in Path(__file__).resolve().parents if (p / "project.godot").is_file())
OLD = ("Skull", "Muzzle", "Fang", "Nose", "Ear", "Tuft", "Mouth")

# How far the back of a paw rises, in widths of the paw: its two middle corners, its two outer ones, and how much wider it gets
ROW = dict(wrist=(.0, .0, 1.), knuckles=(.17, -.03, 1.), fingers=(.19, -.03, 1.08), claws=(.0, .0, 1.))


def round_paws(o, body):
    """One more row of corners across the fingers, and the back of the paw as a dome. Claws, thumb, palm and wrist stay."""
    for side in (".L", ".R"):
        part = o.vertex_groups[f"Part {body}Hand{side}"].index
        mesh = bmesh.new()
        mesh.from_mesh(o.data)
        weights = mesh.verts.layers.deform.verify()
        v = [v for v in mesh.verts if part in v[weights]]  # three rings of six from the wrist, then the tip. The first four of a ring lie on the back
        knuckles, claws = v[6:10], v[12:16]
        across = (knuckles[3].co - knuckles[0].co)
        wide = across.length
        across.normalize()
        along = (claws[1].co + claws[2].co - knuckles[1].co - knuckles[2].co).normalized()
        out = across.cross(along).normalized()
        if out.dot(knuckles[1].co - v[10].co) < 0:
            out.negate()
        fingers = [bmesh.utils.edge_split(mesh.edges.get((a, b)), a, .5)[1] for a, b in zip(knuckles, claws)]
        for a, b in zip(fingers, fingers[1:]):
            bmesh.utils.face_split(next(f for f in a.link_faces if b in f.verts), a, b)
        for name, row in (("knuckles", knuckles), ("fingers", fingers), ("claws", claws)):
            high, low, wider = ROW[name]
            middle = (row[0].co + row[3].co) / 2
            for i, w in enumerate(row):
                w.co += out * wide * (high if i in (1, 2) else low) + across * (w.co - middle).dot(across) * (wider - 1)
        bmesh.ops.triangulate(mesh, faces=[f for f in mesh.faces if len(f.verts) > 4])
        mesh.to_mesh(o.data)
        mesh.free()


for body in ("Older", "Younger"):
    if (bpy.data.filepath and Path(bpy.data.filepath).resolve() == blend):
        raise ValueError("Start from Cubbyte 13 and write another file")
    o = bpy.data.objects[body + "Body"]
    new = np.load(heads / f"{body}.npz")
    slots = {m.name: i for i, m in enumerate(o.data.materials)}
    gone = {g.index for g in o.vertex_groups if g.name.startswith(tuple(f"Part {body}{n}" for n in OLD))}
    mesh = bmesh.new()
    mesh.from_mesh(o.data)
    weights = mesh.verts.layers.deform.verify()
    bmesh.ops.delete(mesh, geom=[v for v in mesh.verts if gone & set(v[weights].keys())], context="VERTS")
    mesh.to_mesh(o.data)
    mesh.free()
    for g in [g for g in o.vertex_groups if g.index in gone]:
        o.vertex_groups.remove(g)
    groups = {}
    for name in sorted({str(p) for p in new["part"]}):
        groups[name] = o.vertex_groups.new(name=f"Part {body}{name}").index
    bone = o.vertex_groups["Head"].index
    mesh = bmesh.new()
    mesh.from_mesh(o.data)
    weights = mesh.verts.layers.deform.verify()
    atlas, art = mesh.loops.layers.uv["Atlas"], mesh.loops.layers.uv["Art"]
    made = {}
    for points, uv, pin, part, smooth, material in zip(*(new[k] for k in ("points", "uv", "pins", "part", "group", "material"))):
        corners = []
        for p in points:
            key = (str(smooth), *np.round(p, 5))
            if key not in made:
                made[key] = mesh.verts.new([float(c) for c in p])
                made[key][weights][bone] = 1
            made[key][weights][groups[str(part)]] = 1
            corners.append(made[key])
        face = mesh.faces.new(corners)
        face.smooth, face.material_index = True, slots[str(material)]
        for loop, a, b in zip(face.loops, uv, pin):
            loop[atlas].uv, loop[art].uv = (a[0], 1 - a[1]), (b[0], 1 - b[1])
    mesh.to_mesh(o.data)
    mesh.free()
    round_paws(o, body)
    o.data.update()
    for material in o.data.materials:
        for node in material.node_tree.nodes:
            if node.type == "TEX_IMAGE" and node.image:
                node.image.filepath = str(heads / f"{body}.png")
                node.image.reload()
    o.data.calc_loop_triangles()
    print(body, len(o.data.loop_triangles), "triangles")
if "--poses" in sys.argv:
    runpy.run_path(str(Path(__file__).with_name("pose.py")))
bpy.ops.wm.save_as_mainfile(filepath=str(blend), copy=False)
runpy.run_path(str(REPO / "scripts/character_paint.py"))["export"](str(glb))
