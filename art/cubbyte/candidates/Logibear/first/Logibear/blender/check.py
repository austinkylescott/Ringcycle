"""Check Logibear's geometry through every frame. Does not save the file.
blender -b blender/Logibear.blend --python-exit-code 1 -P blender/check.py"""
import bmesh
import bpy
from mathutils.bvhtree import BVHTree

scene = bpy.context.scene
rig = bpy.data.objects["Rig"]
MESHES = [o.name for o in scene.objects if o.type == "MESH" and not o.hide_render]
failed = 0


def expect(ok, text):
    global failed
    failed += not ok
    print("pass" if ok else "FAIL", text)


def posed(name):
    """Corners, and faces by part, in the current pose."""
    o = bpy.data.objects[name]
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get())
    m = e.to_mesh()
    names = {g.index: g.name for g in o.vertex_groups}
    points = [e.matrix_world @ v.co for v in m.vertices]
    owner = [next(names[g.group][5:] for g in v.groups if names[g.group].startswith("Part ")) for v in m.vertices]
    parts = {}
    for f in m.polygons:
        c = f.center
        part = owner[f.vertices[0]]
        if part.endswith(".L"):  # the mirror keeps the left name in the unapplied file
            part = part[:-2] + (".L" if sum(rest[o.name][i].x for i in f.vertices) > 0 else ".R")
        if part.startswith("Gauntlet") and all(down_arm(o, i) < .25 for i in f.vertices):
            part = part.replace("Gauntlet", "Collar")
        parts.setdefault(part, []).append(tuple(f.vertices))
    b = bmesh.new()
    b.from_mesh(m)
    solid = sum(len(x.link_faces) != 2 for x in b.edges), sum(f.calc_area() < 1e-6 for f in b.faces), b.calc_volume(signed=True)
    b.free()
    m.calc_loop_triangles()
    triangles = len(m.loop_triangles)
    e.to_mesh_clear()
    return points, parts, solid, triangles


rest = {}


def down_arm(o, i):
    """Metres from the shoulder along the gauntlet. Its collar sits in the shoulder at rest, the rest of it must stay clear."""
    bone, p = rig.data.bones["UpperArm.L"], rest[o.name][i].copy()
    p.x = abs(p.x)
    return (p - bone.head_local).dot(bone.vector.normalized())


pose = rig.data.pose_position
rig.data.pose_position = "REST"
bpy.context.view_layer.update()
for name in MESHES:
    e = bpy.data.objects[name].evaluated_get(bpy.context.evaluated_depsgraph_get())
    rest[name] = [v.co.copy() for v in e.to_mesh().vertices]
    e.to_mesh_clear()
rig.data.pose_position = "POSE"
bpy.context.view_layer.update()

total = 0
scene.frame_set(1)
for name in MESHES:
    o = bpy.data.objects[name]
    _, parts, (edges, tiny, volume), triangles = posed(name)
    total += triangles
    expect(not edges and not tiny and volume > 0, f"{name}: closed, no zero-area faces, normals outward, {triangles} triangles")
    sums = []
    for v in o.data.vertices:
        w = [g.weight for g in v.groups if o.vertex_groups[g.group].name in rig.data.bones]
        sums.append((sum(w), len(w)))
    expect(all(abs(a - 1) < .01 and k <= 4 for a, k in sums), f"{name}: every corner weighted, at most {max(k for _, k in sums)} bones")
print("Triangles", total)

ARMS = ["Gauntlet", "Drop0", "Drop1", "Drop2"]
SEATED = 13  # up to this frame the collar may still lift out of the shoulder
CORE = ["Torso", "Head", "Muzzle", "Nose", "Ear.L", "Ear.R", "Leg.L", "Leg.R", "Foot.L", "Foot.R"]
keys = {m.frame: m.name for m in scene.timeline_markers}
torn, low, hits, size, loose = 0, (9, 0), {}, {}, {}
for frame in range(scene.frame_start, scene.frame_end + 1):
    scene.frame_set(frame)
    trees = {}
    for name in MESHES:
        points, parts, (edges, tiny, _), _ = posed(name)
        torn += bool(edges or tiny)
        low = min(low, (min(p.z for p in points), frame))
        for part, faces in parts.items():
            trees[part] = BVHTree.FromPolygons(points, faces)
            if part.startswith("Gauntlet"):
                ids = sorted({i for f in faces for i in f})
                far = [(points[a] - points[b]).length for a in ids[::7] for b in ids[::5]]
                was = size.setdefault(part, far)
                bent = max(abs(a - b) for a, b in zip(was, far))
                expect(bent < 1e-4, f"{part} bends by {bent:.4f} in frame {frame}") if bent >= 1e-4 else None
    arms = {s: [a + s for a in ARMS] for s in (".L", ".R")}
    rings = ["RingL", "RingR"]
    pairs = [(a, c) for s in arms for a in arms[s] for c in CORE + ["GemAmber", "GemLavender"]] + [(a, b) for a in arms[".L"] for b in arms[".R"]]
    pairs += [(r, c) for r in rings for c in CORE + arms[".L"] + arms[".R"] + ["Stub.L", "Stub.R"]] + [("Foot.L", "Foot.R"), ("Leg.L", "Leg.R")]
    if frame >= SEATED:
        pairs += [("Collar" + s, "Torso") for s in arms]
    for s in arms:
        for a, b in ((f"Stub{s}", "Torso"), (f"Stub{s}", f"Collar{s}")):
            if not trees[a].overlap(trees[b]):
                loose.setdefault(f"{a} and {b}", []).append(keys.get(frame, frame))
    for a, b in pairs:
        n = len(trees[a].overlap(trees[b]))
        if n:
            hits.setdefault(f"{a} x {b}", []).append(keys.get(frame, frame))
expect(not torn, f"every part stays closed in all {scene.frame_end} frames")
expect(low[0] > -.005, f"nothing goes through the floor, lowest {low[0]:.3f} in frame {low[1]}")
expect(not loose, f"each stub sits in the body and in its gauntlet in every frame {loose or ''}")
expect(not hits, "gauntlets, body and ring stay clear of each other in every frame")
for k, v in hits.items():
    print("  check", k, v)
print("CHECK", "FAILED" if failed else "PASSED")
if failed:
    raise SystemExit(1)
