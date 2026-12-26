"""Check Orphanode's geometry through every frame. Does not save the file.
blender -b blender/Orphanode.blend --python-exit-code 1 -P blender/check.py"""
import bpy, bmesh
from mathutils.bvhtree import BVHTree

MESHES = ("Body", "Head", "Hand.L", "Hand.R", "Hood", "Collar", "Cape", "Clasp", "Scythe")
scene = bpy.context.scene
rig = bpy.data.objects["Rig"]
failed = 0


def expect(ok, text):
    global failed
    failed += not ok
    print("pass" if ok else "FAIL", text)


def solid(o):
    """Open edges, tiny faces and loops, in the current pose."""
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get())
    bm = bmesh.new()
    bm.from_mesh(e.to_mesh())
    e.to_mesh_clear()
    r = sum(len(x.link_faces) != 2 for x in bm.edges), sum(f.calc_area() < 1e-6 for f in bm.faces), bm.calc_volume(signed=True)
    bm.free()
    return r


def tree(name, keep=None):
    o = bpy.data.objects[name]
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get())
    m = e.to_mesh()
    points = [e.matrix_world @ v.co for v in m.vertices]
    faces = [tuple(f.vertices) for f in m.polygons if not keep or keep(o, f)]
    e.to_mesh_clear()
    return BVHTree.FromPolygons(points, faces), points


def part(*names):
    def keep(o, f):
        groups = {g.index: g.name for g in o.vertex_groups}
        return any(all(any(groups[g.group].startswith("Part " + n) for g in o.data.vertices[i].groups) for i in f.vertices) for n in names)
    return keep


total = 0
for n in MESHES:
    o = bpy.data.objects[n]
    scene.frame_set(1)
    edges, tiny, volume = solid(o)
    o.data.calc_loop_triangles()
    total += len(o.data.loop_triangles)
    expect(not edges and not tiny and volume > 0, f"{n}: closed, no zero-area faces, normals outward, {len(o.data.loop_triangles)} triangles")
    if n != "Scythe":
        sums = []
        for v in o.data.vertices:
            w = [g.weight for g in v.groups if o.vertex_groups[g.group].name in rig.data.bones]
            sums.append((round(sum(w), 3), len(w)))
        expect(all(0 < a and k <= 4 for a, k in sums), f"{n}: every corner weighted, at most {max(k for _, k in sums)} bones")
print("Triangles", total)

keys = {m.frame: m.name for m in scene.timeline_markers}
low, hits = {}, {}
torn, under = 0, 9
PAIRS = [("Scythe", None, "Hood", None), ("Scythe", None, "Head", None), ("Scythe", None, "Body", part("Torso", "Leg", "Foot")), ("Scythe", None, "Hand.L", None),
         ("Scythe", None, "Cape", None), ("Scythe", None, "Collar", None), ("Hand.L", None, "Hood", None), ("Hand.L", None, "Head", None), ("Hand.L", None, "Body", part("Leg", "Foot", "Torso")),
         ("Hand.R", None, "Head", None), ("Hand.R", None, "Body", part("Leg", "Foot", "Torso")), ("Hand.R", None, "Hood", None),
         ("Cape", None, "Hand.L", None), ("Cape", None, "Hand.R", None), ("Cape", None, "Body", part("Leg", "Foot", "Torso")), ("Hood", None, "Body", part("Arm", "Torso")), ("Head", None, "Clasp", None), ("Hood", None, "Clasp", None)]
for frame in range(scene.frame_start, scene.frame_end + 1):
    scene.frame_set(frame)
    torn += sum(any(solid(bpy.data.objects[n])[:2]) for n in MESHES)
    trees = {}
    for a, _, b, keep in PAIRS:
        t = trees.setdefault(a, tree(a))
        k = len(t[0].overlap(tree(b, keep)[0]))
        if k:
            hits.setdefault(f"{a} x {b}" + (" " + str(PAIRS.index((a, _, b, keep))) if b == "Body" else ""), []).append((keys.get(frame, frame), k))
    under = min(under, min(p.z for p in trees["Scythe"][1]))
    if frame in keys:
        low[keys[frame]] = round(min(p.z for p in trees["Scythe"][1]), 3), round(min(p.z for p in tree("Body")[1]), 3)
expect(not torn, f"every part stays closed in all {scene.frame_end} frames")
expect(under > -.01, f"the scythe stays above the floor in every frame, lowest {under:.3f}")
print("Lowest point, scythe and feet:", low)
print("Parts that cross, key poses by name:")
for k, v in hits.items():
    print(" ", k, [x for x in v if isinstance(x[0], str)], "and", sum(not isinstance(x[0], str) for x in v), "frames between")
print("CHECK", "FAILED" if failed else "PASSED")
if failed:
    raise SystemExit(1)
