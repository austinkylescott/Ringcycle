"""Small builder for closed parts made of rings. Used by shape_head.py and shape_body.py in the live window.

Every part is a closed shell in the left half or across the middle. The mirror modifier makes the right half.
Each face also gets its place on a flat pattern, in metres, on a named island. paint.py packs the islands.
"""
from math import cos, pi, sin

import bmesh
import bpy
from mathutils import Matrix, Vector


def angles(n, off=.5):
    return [2 * pi * (i + off) / n for i in range(n)]


class Part:
    def __init__(self, name, bone, half=False):
        self.name, self.bone, self.half = name, bone, half
        self.points, self.faces, self.flat = [], [], []
        self.weigh = lambda q: {self.bone: 1}  # bones for a corner, for parts that bend

    def ring(self, points):
        start = len(self.points)
        self.points += [Vector(p) for p in points]
        return list(range(start, len(self.points)))

    def face(self, ids, island, flat):
        self.faces.append(list(ids))
        self.flat.append((island, [tuple(p) for p in flat]))

    def loft(self, a, b, island="side", down=0, wide=None):
        """Faces between two rings, unrolled. A half ring stays open at the middle. Returns how far down it got."""
        n, p = len(a), self.points
        steps = n - 1 if self.half else n
        wide = wide or [max((p[a[i]] - p[a[(i + 1) % n]]).length, (p[b[i]] - p[b[(i + 1) % n]]).length) for i in range(steps)]
        tall = max(((p[a[i]] + p[a[(i + 1) % n]]) / 2 - (p[b[i]] + p[b[(i + 1) % n]]) / 2).length for i in range(steps))
        left = 0 if self.half else -sum(wide) / 2
        for i in range(steps):
            j, name = (i + 1) % n, island(i) if callable(island) else island
            self.face([a[i], a[j], b[j], b[i]], name, [(left, down), (left + wide[i], down), (left + wide[i], down + tall), (left, down + tall)])
            left += wide[i]
        return down + tall

    def cap(self, ring, island="cap", axes=(0, 2)):
        x, y = axes
        self.face(ring, island, [(self.points[i][x], -self.points[i][y]) for i in ring])

    def tube(self, rings, island="side", ends=("start", "end"), axes=(0, 2)):
        """First ring on top. The widest ring sets the width of the pattern, so texels stay in columns."""
        made = [self.ring(r) for r in rings]
        n, p, down = len(made[0]), self.points, 0
        steps = n - 1 if self.half else n
        wide = [max((p[r[i]] - p[r[(i + 1) % n]]).length for r in made) for i in range(steps)]
        for a, b in zip(made, made[1:]):
            down = self.loft(a, b, island, down, wide)
        if ends[0]:
            self.cap(made[0][::-1], ends[0], axes)
        if ends[1]:
            self.cap(made[-1], ends[1], axes)
        return made

    def move(self, matrix):
        self.points = [matrix @ p for p in self.points]


def write(o, parts):
    """Replace these parts of the mesh and leave every other part alone."""
    for g in ["Part " + p.name for p in parts] + [b for p in parts for q in p.points for b in p.weigh(q)]:
        for name in (g, g[:-2] + ".R") if g.endswith(".L") and not g.startswith("Part") else (g,):  # the mirror fills the right one
            if name not in o.vertex_groups:
                o.vertex_groups.new(name=name)
    index = {g.name: g.index for g in o.vertex_groups}
    islands = list(o.get("islands", []))
    b = bmesh.new()
    b.from_mesh(o.data)
    deform = b.verts.layers.deform.verify()
    pattern = b.loops.layers.uv.get("Pattern") or b.loops.layers.uv.new("Pattern")
    place = b.faces.layers.int.get("island") or b.faces.layers.int.new("island")
    old = {index["Part " + p.name] for p in parts}
    bmesh.ops.delete(b, geom=[v for v in b.verts if old & set(v[deform].keys())], context="VERTS")
    for p in parts:
        verts = []
        for q in p.points:
            v = b.verts.new((0 if p.half and abs(q.x) < 1e-5 else q.x, q.y, q.z))
            v[deform][index["Part " + p.name]] = 1
            for bone, weight in p.weigh(q).items():
                v[deform][index[bone]] = weight
            verts.append(v)
        made = []
        for ids, (island, flat) in zip(p.faces, p.flat):
            f = b.faces.new([verts[i] for i in ids])
            key = f"{p.name}/{island}"
            if key not in islands:
                islands.append(key)
            f[place] = islands.index(key)
            for loop, uv in zip(f.loops, flat):
                loop[pattern].uv = uv
            made.append(f)
        bmesh.ops.recalc_face_normals(b, faces=made)
        b.normal_update()
        volume = sum(f.calc_center_median().dot(f.normal) * f.calc_area() for f in made)  # the open middle lies at x = 0 and adds nothing
        if volume < 0:
            bmesh.ops.reverse_faces(b, faces=made)
    b.to_mesh(o.data)
    b.free()
    o["islands"] = islands
    o.data.update()
