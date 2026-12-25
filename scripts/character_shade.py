"""Bake soft shading into the colour attribute "Shade", the way PS1 models carried their light.

Runs inside Blender, after the shape is approved. Joints, undersides and overlaps go dark, top planes stay as painted.
The atlas holds each colour as it looks fully lit, and the shade only darkens it.

In the live window, through execute_blender_code:
  import runpy; shade = runpy.run_path(r"REPO/scripts/character_shade.py")
  shade["bake"](alone=["Scythe"])
On a saved file, which it saves again:
  blender -b FILE --python-exit-code 1 -P scripts/character_shade.py -- [--objects MESH ...] [--alone PROP ...]

--alone   props that can leave the hand. They neither cast shade on the body nor receive any from it
Export with export_vertex_color="ACTIVE", or the shade stays behind in Blender.
"""
import argparse
from math import cos, pi, sin, sqrt
import sys

import bpy
from mathutils.bvhtree import BVHTree

NAME = "Shade"
RAYS = 96
DARK = (.16, .165, .24)  # linear and slightly cool, so shadows do not look like dirt


def dome():
    """Directions over a half sphere, more of them near the pole."""
    for i in range(RAYS):
        r, a = sqrt((i + .5) / RAYS), i * pi * (3 - sqrt(5))
        yield r * cos(a), r * sin(a), sqrt(1 - r * r)


def tree(objects):
    deps = bpy.context.evaluated_depsgraph_get()
    points, faces = [], []
    for o in objects:
        e = o.evaluated_get(deps)
        mesh = e.to_mesh()
        start = len(points)
        points += [e.matrix_world @ v.co for v in mesh.vertices]
        faces += [[start + i for i in f.vertices] for f in mesh.polygons]
        e.to_mesh_clear()
    return BVHTree.FromPolygons(points, faces), max(p.z for p in points) - min(p.z for p in points)


def bake(objects=None, alone=(), strength=1.0, dark=DARK):
    """Strength 0 leaves the paint alone, 1 is the full range."""
    scene = bpy.context.scene
    chosen = [scene.objects[n] for n in objects] if objects else [o for o in scene.objects if o.type == "MESH" and not o.hide_render]
    unknown = [n for n in alone if n not in [o.name for o in chosen]]
    if unknown:
        raise ValueError(f"Not among the baked meshes: {unknown}")
    rigs = [(o.data, o.data.pose_position) for o in scene.objects if o.type == "ARMATURE"]
    for rig, _ in rigs:
        rig.pose_position = "REST"
    bpy.context.view_layer.update()
    try:
        body = [o for o in chosen if o.name not in alone]
        shared = tree(body) if body else None
        for o in chosen:
            solid, height = tree([o]) if o.name in alone else shared
            paint(o, solid, .4 * height, strength, dark)
    finally:
        for rig, was in rigs:
            rig.pose_position = was
        bpy.context.view_layer.update()
    print("Shaded", ", ".join(o.name for o in chosen))


def paint(o, solid, reach, strength, dark):
    mesh, place = o.data, o.matrix_world
    turn = place.to_3x3().inverted().transposed()
    rays = list(dome())
    old = mesh.color_attributes.get(NAME)
    if old:
        mesh.color_attributes.remove(old)
    layer = mesh.color_attributes.new(NAME, "FLOAT_COLOR", "CORNER")
    for f in mesh.polygons:
        n = (turn @ f.normal).normalized()
        side = n.orthogonal().normalized()
        up = n.cross(side)
        centre = place @ f.center
        for i in f.loop_indices:
            corner = (place @ mesh.vertices[mesh.loops[i].vertex_index].co).lerp(centre, .18) + n * reach * .008
            blocked = 0
            for x, y, z in rays:
                distance = solid.ray_cast(corner, side * x + up * y + n * z, reach)[3]
                if distance is not None:
                    blocked += 1 - distance / reach
            light = (1 - blocked / RAYS) ** 2 * (.68 + .32 * n.z)
            light = 1 - strength * (1 - min(1, light * 1.25))
            layer.data[i].color = (*(d + (1 - d) * light for d in dark), 1)
    mesh.color_attributes.active_color = layer
    mesh.color_attributes.render_color_index = mesh.color_attributes.find(NAME)


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--objects", nargs="+")
    parser.add_argument("--alone", nargs="+", default=[])
    parser.add_argument("--strength", type=float, default=1.0)
    bake(**vars(parser.parse_args(argv)))
    bpy.ops.wm.save_mainfile()


if __name__ == "__main__" and "--" in sys.argv:
    main(sys.argv[sys.argv.index("--") + 1:])
