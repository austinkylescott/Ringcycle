"""Mesh and motion checks on the saved .blend: blender -b blender/Bearrate.blend --python-exit-code 1 -P blender/check.py
Exit status 1 when a hard requirement fails. Contact between separate solid parts is reported, not failed."""
import sys
from collections import Counter, defaultdict
from pathlib import Path
import bpy, bmesh
from mathutils.bvhtree import BVHTree
sys.path.insert(0, str(Path(__file__).resolve().parent)); sys.dont_write_bytecode = True

LABELS = "Rest Concept Illustration Left Right Up Down Raise Reach Flex Stride Crouch Guard Overhead".split()
SMALL = {"claw", "toe", "nose", "ear", "tooth", "tongue", "spike", "tail"}     # these must never come loose
scene = bpy.context.scene; bad = []


def need(ok, text):
    print("pass" if ok else "FAIL", text)
    if not ok:
        bad.append(text)


def solids(mesh):
    """vertex -> solid number"""
    near = defaultdict(set); part = {}; count = 0
    for e in mesh.edges:
        a, b = e.vertices; near[a].add(b); near[b].add(a)
    for i in range(len(mesh.vertices)):
        if i in part:
            continue
        todo = [i]
        while todo:
            v = todo.pop()
            if v not in part:
                part[v] = count; todo.extend(near[v])
        count += 1
    return part, count


for name in ("Older", "Younger"):
    skin = bpy.data.objects[name + "Skin"]; rig = bpy.data.objects[name]; mesh = skin.data
    faces = [tuple(f.vertices) for f in mesh.polygons]; part, count = solids(mesh)
    bm = bmesh.new(); bm.from_mesh(mesh)
    need(all(e.is_manifold for e in bm.edges), f"{name}: every edge shared by two faces")
    need(min(f.calc_area() for f in bm.faces) > 1e-7, f"{name}: no degenerate triangle")
    order = skin["parts"].split(); tag = [order[d.value] for d in mesh.attributes["part"].data]
    kind = {part[f[0]]: tag[i] for i, f in enumerate(faces)}
    weight = defaultdict(Counter)
    for v in mesh.vertices:
        for g in v.groups:
            weight[part[v.index]][skin.vertex_groups[g.group].name] += g.weight
    owner = {c: w.most_common(1)[0][0] for c, w in weight.items()}; title = lambda c: f"{kind[c]}:{owner[c]}"
    claws = Counter(title(c) for c in range(count) if kind[c] in ("claw", "toe"))
    need(claws == {"claw:Fingers.L": 3, "claw:Fingers.R": 3, "toe:Foot.L": 3, "toe:Foot.R": 3}, f"{name}: three claws on every hand and foot")
    need(800 <= len(faces) <= 2000, f"{name}: {len(faces)} triangles in {count} closed solids, budget 800 to 2,000")
    need(len(rig.data.bones) == 23, f"{name}: 23 bones")
    volume = Counter()
    for f in faces:
        a, b, c = (mesh.vertices[v].co for v in f); volume[part[f[0]]] += a.dot(b.cross(c)) / 6
    need(min(volume.values()) > 0, f"{name}: every solid faces outward")
    need(max(abs(sum(g.weight for g in v.groups) - 1) for v in mesh.vertices) < 1e-4, f"{name}: skin weights sum to one")
    rest = None; loose, inner, touch, low = defaultdict(list), defaultdict(list), defaultdict(set), {}
    for frame in range(1, scene.frame_end + 1):
        scene.frame_set(frame); now = skin.evaluated_get(bpy.context.evaluated_depsgraph_get()); at = [v.co.copy() for v in now.data.vertices]
        tree = BVHTree.FromPolygons(at, faces, all_triangles=True); pairs = set()
        for a, b in tree.overlap(tree):
            if a < b and not set(faces[a]) & set(faces[b]):
                k, l = part[faces[a][0]], part[faces[b][0]]
                if k == l:
                    inner[k].append(frame)
                else:
                    pairs.add((min(k, l), max(k, l)))
        if rest is None:
            rest = pairs; need({c for p in pairs for c in p} == set(range(count)), f"{name}: every solid is seated in a neighbour at rest")
        seated = {c for p in pairs for c in p if p in rest}
        for c in range(count):
            if c not in seated:
                loose[c].append(frame)
        if (frame - 1) % 12 == 0:
            label = LABELS[(frame - 1) // 12]; low[label] = round(min((now.matrix_world @ v).z for v in at), 3)
            for p in pairs - rest:
                touch[label].add(tuple(sorted(map(title, p))))
    hard = {title(c): f[:3] for c, f in loose.items() if kind[c] in SMALL}
    need(not hard, f"{name}: claws, nose, ears, teeth, tongue and mane stay seated through all {scene.frame_end} frames {hard or ''}")
    need(not {c: f for c, f in loose.items() if kind[c] not in SMALL}, f"{name}: no body part comes loose from all its rest neighbours " + str({title(c): f"{len(f)} frames from {f[0]}" for c, f in loose.items() if kind[c] not in SMALL} or ""))
    need(max(abs(z) for z in low.values()) < .02, f"{name}: lowest point within .02 of the floor in every key pose {low}")
    print("note one skin crossing itself:", {title(c): f"{len(set(f))} frames, key poses {sorted({LABELS[(x - 1) // 12] for x in f if (x - 1) % 12 == 0})}" for c, f in inner.items()} or "none")
    print("note new contacts at key poses:", {k: sorted(v) for k, v in touch.items()})
print("CHECK", "FAILED " + str(bad) if bad else "PASSED")
if bad:
    raise SystemExit(1)
