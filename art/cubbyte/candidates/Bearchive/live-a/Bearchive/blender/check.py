"""Check both bears' geometry and contacts through every frame. Does not save the file.
blender -b blender/Bearchive.blend --python-exit-code 1 -P blender/check.py"""
import bpy, bmesh
from mathutils.bvhtree import BVHTree

ARCHER = ("ArcherBody", "ArcherHand.L", "ArcherHand.R", "ArcherGear", "Bow")
HERBALIST = ("HerbalistBody", "HerbalistHand.L", "HerbalistHand.R", "Hood", "Cloak", "HerbalistGear", "Flask")
# What must never touch. A name alone is the whole object, otherwise only the named parts of it.
APART = [
    ("Bow", "ArcherBody"), ("Bow", "ArcherGear"), ("Bow", "ArcherHand.L"),
    ("ArcherHand.R", "ArcherBody Torso Leg Foot Head Muzzle Nose Ear"), ("ArcherHand.R", "ArcherGear"),
    ("ArcherHand.L", "ArcherBody Torso Leg Foot Head Muzzle Nose Ear"), ("ArcherHand.L", "ArcherGear"),
    ("ArcherGear", "ArcherBody Head Muzzle Nose Ear"),
    ("Flask", "HerbalistBody"), ("Flask", "Hood"), ("Flask", "Cloak"), ("Flask", "HerbalistGear"), ("Flask", "HerbalistHand.R"),
    ("HerbalistHand.L", "HerbalistBody Torso Leg Foot Head Muzzle Nose Ear"), ("HerbalistHand.L", "Hood"), ("HerbalistHand.L", "Cloak"), ("HerbalistHand.L", "HerbalistGear"),
    ("HerbalistHand.R", "HerbalistBody Torso Leg Foot Head Muzzle Nose Ear"), ("HerbalistHand.R", "Hood"), ("HerbalistHand.R", "Cloak"), ("HerbalistHand.R", "HerbalistGear"),
    ("Cloak Cape", "HerbalistBody Leg Foot"), ("HerbalistBody Muzzle", "Cloak"), ("HerbalistBody Muzzle", "Hood"), ("HerbalistGear Clasp", "HerbalistBody Head Muzzle"),
    ("HerbalistGear Satchel Leaf", "HerbalistBody Leg Foot"),
] + [(a, b) for a in ARCHER for b in HERBALIST]
scene = bpy.context.scene
failed = 0


def expect(ok, text):
    global failed
    failed += not ok
    print("pass" if ok else "FAIL", text)


class Shape:
    """One object in the current pose."""

    def __init__(self, name):
        self.o = bpy.data.objects[name]
        e = self.o.evaluated_get(bpy.context.evaluated_depsgraph_get())
        m = e.to_mesh()
        self.points = [e.matrix_world @ v.co for v in m.vertices]
        self.faces = [tuple(f.vertices) for f in m.polygons]
        bm = bmesh.new()
        bm.from_mesh(m)
        self.open = sum(len(x.link_faces) != 2 for x in bm.edges)
        self.tiny = sum(f.calc_area() < 1e-6 for f in bm.faces)
        self.volume = bm.calc_volume(signed=True)
        bm.free()
        e.to_mesh_clear()
        groups = {g.index: g.name[5:].split(".")[0] for g in self.o.vertex_groups if g.name.startswith("Part ")}
        self.part = [next(groups[g.group] for g in v.groups if g.group in groups) for v in self.o.data.vertices]
        self.trees = {}

    def tree(self, parts):
        if parts not in self.trees:
            self.trees[parts] = BVHTree.FromPolygons(self.points, [f for f in self.faces if not parts or self.part[f[0]] in parts])
        return self.trees[parts]

    def low(self, side=0):
        return min(p.z for p, v, k in zip(self.points, self.o.data.vertices, self.part) if not side or k.startswith("Foot") and v.co.x * side > 0)


total = {}
scene.frame_set(1)
for who, names in (("Archer", ARCHER), ("Herbalist", HERBALIST)):
    bones = bpy.data.objects[who].data.bones
    for n in names:
        s = Shape(n)
        s.o.data.calc_loop_triangles()
        k = len(s.o.data.loop_triangles)
        kind = "body and hands" if "Body" in n or "Hand" in n else "clothing and props"
        total[who, kind] = total.get((who, kind), 0) + k
        expect(not s.open and not s.tiny and s.volume > 0, f"{n}: closed, no zero-area faces, normals outward, {k} triangles")
        sums = []
        for v in s.o.data.vertices:
            w = [g.weight for g in v.groups if s.o.vertex_groups[g.group].name in bones]
            sums.append((sum(w), len(w)))
        expect(all(abs(a - 1) < .01 and k <= 4 for a, k in sums), f"{n}: every corner fully weighted, at most {max(k for _, k in sums)} bones")
for (who, kind), k in total.items():
    print(f"{who}, {kind}: {k} triangles")

keys = {m.frame: m.name for m in scene.timeline_markers}
hits, torn, low, feet = {}, 0, (9, None), {}
for frame in range(scene.frame_start, scene.frame_end + 1):
    scene.frame_set(frame)
    shapes = {n: Shape(n) for n in ARCHER + HERBALIST}
    torn += any(s.open or s.tiny for s in shapes.values())
    low = min(low, (shapes["Bow"].low(), frame))
    for a, b in APART:
        (one, *p), (two, *q) = a.split(), b.split()
        k = len(shapes[one].tree(tuple(p)).overlap(shapes[two].tree(tuple(q))))
        if k:
            hits.setdefault(f"{a} x {b}", []).append((keys.get(frame, frame), k))
    if frame in keys:
        feet[keys[frame]] = [round(shapes[n].low(s), 3) for n in ("ArcherBody", "HerbalistBody") for s in (1, -1)]
expect(not torn, f"every part stays closed in all {scene.frame_end} frames")
expect(low[0] > 0, f"bow stays above the floor, lowest point {low[0]:.3f} at frame {low[1]}")
expect(all(abs(z) < .03 for f in feet.values() for z in f), "all four feet on the floor in every key pose")
print("Lowest point of each foot:", feet)
expect(not hits, f"none of {len(APART)} pairs that must stay apart touches in any frame")
for k, v in hits.items():
    print(" ", k, v)
print("CHECK", "FAILED" if failed else "PASSED")
if failed:
    raise SystemExit(1)
