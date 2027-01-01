"""Writes one body of a .blend, at rest and in the space of its rig, to an .npz that render.py and measure.py read.

  blender -b FILE --python-exit-code 1 -P dump.py -- OUT.npz Older [Younger ...]      OUT gets the body's name added
"""
from pathlib import Path
import sys

import bpy
import numpy as np

out, *bodies = sys.argv[sys.argv.index("--") + 1:]
for rig in (o for o in bpy.data.objects if o.type == "ARMATURE"):
    rig.data.pose_position = "REST"
bpy.context.view_layer.update()
for body in bodies:
    meshes = [o for o in bpy.data.objects if o.type == "MESH" and o.name.startswith(body) and not o.hide_render]
    data = dict(points=[], normals=[], uv=[], part=[], material=[])
    textures = {}
    for o in meshes:
        mesh = o.data
        mesh.calc_loop_triangles()
        groups = {g.index: g.name[5 + len(body):] for g in o.vertex_groups if g.name.startswith("Part ")}
        held = [{groups[g.group] for g in v.groups if g.group in groups} for v in mesh.vertices]
        uv = mesh.uv_layers["Atlas"].data
        for t in mesh.loop_triangles:
            shared = set.intersection(*(held[i] for i in t.vertices))
            data["points"].append([mesh.vertices[i].co[:] for i in t.vertices])
            data["normals"].append([mesh.corner_normals[i].vector[:] for i in t.loops])
            data["uv"].append([(uv[i].uv.x, 1 - uv[i].uv.y) for i in t.loops])
            data["part"].append(sorted(shared)[0] if shared else o.name[len(body):])
            data["material"].append(mesh.materials[t.material_index].name)
    path = Path(out)
    np.savez(path.with_name(f"{path.stem}-{body}.npz"), **{k: np.array(v) for k, v in data.items()})
    print(body, len(data["part"]), "triangles")
