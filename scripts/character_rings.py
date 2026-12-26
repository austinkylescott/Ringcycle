"""Build a character part from rings, already pinned to the official art.

Runs inside Blender:
  import runpy; r = runpy.run_path(r"REPO/scripts/character_rings.py")
  arm = [r["ring"]((.4, 0, 1.3), .16, .16), r["ring"]((.6, 0, .9), .12, .12, along=(.2, 0, -.4))]
  r["part"]("Arm.L", arm, r["halves"]([[(455, 470), (655, 470)], [(470, 610), (680, 620)]], tile=(0, 0, 38, 50)), mirror=True)

A ring is one closed loop of corners. Corner 0 faces the front (-Y), and the corners run towards the character's left (+X).
A part joins its rings with smooth-shaded faces and gets two UV maps:
  Atlas  where the part sits in the small texture, from a tile (x, y, width, height) in texels from the top left
  Art    which spot of the official art each corner shows, in pixels of the art from the top left
Pin one row of art points per ring, spread evenly over the corners that the patch covers.
character_paint.py then paints the atlas from the pins. Move corners and pins by hand in Blender as you like.
"""
from math import cos, pi, sin

import bmesh
import bpy
from mathutils import Vector

SIZE = (256, 128)  # the atlas
ART = (1254, 1254)  # the official art


def ring(centre, wide, deep, along=(0, 0, -1), front=(0, -1, 0), corners=6):
    """One loop around a limb that runs in the direction `along`. `wide` is sideways, `deep` is front to back."""
    along = Vector(along).normalized()
    front = Vector(front) - along * Vector(front).dot(along)
    if front.length < 1e-3:
        raise ValueError("front must not point along the limb. For a head or foot that runs forward, use front=(0, 0, 1)")
    front.normalize()
    side = along.cross(front)
    if side.x < 0:
        side.negate()
    return [Vector(centre) + front * deep * cos(2 * pi * k / corners) + side * wide * sin(2 * pi * k / corners) for k in range(corners)]


def halves(rows, tile):
    """Both halves of the part show the same art. Each row runs from corner 0 to the corner opposite."""
    return [(0, .5, rows, tile), (1, .5, rows, tile)]


def patch(first, last, rows, tile):
    """Art for the faces between two shares of the way round, such as 0 to .5 for the character's left half."""
    return (first, last, rows, tile)


def between(points, share):
    at = min(max(share, 0), 1) * (len(points) - 1)
    i = min(int(at), len(points) - 2) if len(points) > 1 else 0
    a = Vector(points[i])
    return a.lerp(Vector(points[min(i + 1, len(points) - 1)]), at - i)


def part(name, rings, patches, close=(True, True), mirror=False, art_size=ART, size=SIZE):
    """Join the rings. `close` caps the first and the last ring, leave a cap out where it hides inside a neighbour."""
    count, last = len(rings[0]), len(rings) - 1
    if any(len(r) != count for r in rings) or last < 1:
        raise ValueError("Give two or more rings with the same number of corners")
    for first, end, rows, tile in patches:
        if len(rows) != len(rings):
            raise ValueError(f"{name}: {len(rows)} rows of pins for {len(rings)} rings")
        if tile[0] < 0 or tile[1] < 0 or tile[0] + tile[2] > size[0] or tile[1] + tile[3] > size[1]:
            raise ValueError(f"{name}: tile {tile} leaves the {size} atlas")

    def spot(k, middle, r):
        """Atlas and art position of corner k on ring r, for a face around `middle`."""
        for first, end, rows, (x, y, w, h) in patches:
            if min(first, end) <= middle <= max(first, end):
                across = min(max((k / count - first) / (end - first), 0), 1)
                atlas = Vector(((x + .5 + across * (w - 1)) / size[0], 1 - (y + .5 + r / last * (h - 1)) / size[1]))
                pin = between(rows[r], across)
                return atlas, Vector((pin.x / art_size[0], 1 - pin.y / art_size[1]))
        raise ValueError(f"{name}: no patch covers {middle:.2f} of the way round")

    corners = [tuple(c) for r in rings for c in r]
    faces, spots = [], []
    for r in range(last):
        for k in range(count):
            a, b = r * count + k, r * count + (k + 1) % count
            faces.append((a, b, b + count, a + count))
            spots.append([spot(i, (k + .5) / count, s) for i, s in ((k, r), (k + 1, r), (k + 1, r + 1), (k, r + 1))])
    for wanted, r in zip(close, (0, last)):
        if wanted:
            corners.append(tuple(sum(rings[r], Vector()) / count))
            for k in range(count):
                a, b = (spot(i, (k + .5) / count, r) for i in (k, k + 1))
                lid = [(r * count + k, a), (r * count + (k + 1) % count, b), (len(corners) - 1, tuple((p + q) / 2 for p, q in zip(a, b)))]
                lid = lid[::-1] if r == 0 else lid
                faces.append(tuple(i for i, _ in lid))
                spots.append([s for _, s in lid])
    # Every face winds the same way round, so the enclosed volume tells whether that is outward
    lids = [[Vector(corners[i]) for i in lid] for lid in (range(count)[::-1], range(last * count, last * count + count))]
    walls = [[Vector(corners[i]) for i in f] for f in faces[:last * count]] + lids
    inward = sum(f[0].dot(f[i].cross(f[i + 1])) for f in walls for i in range(1, len(f) - 1)) < 0
    made = []
    for side in (1, -1) if mirror else (1,):
        title = name if side > 0 else (name[:-2] + ".R" if name.endswith(".L") else name + ".R")
        order = [list(range(len(f)))[::-1] if inward != (side < 0) else list(range(len(f))) for f in faces]
        old = bpy.data.objects.get(title)
        if old:
            bpy.data.objects.remove(old)
        mesh = bpy.data.meshes.new(title)
        mesh.from_pydata([(c[0] * side, c[1], c[2]) for c in corners], [], [[f[i] for i in o] for f, o in zip(faces, order)])
        atlas, art = mesh.uv_layers.new(name="Atlas"), mesh.uv_layers.new(name="Art")
        for f, s, o in zip(mesh.polygons, spots, order):
            f.use_smooth = True
            for loop, i in zip(f.loop_indices, o):
                atlas.data[loop].uv, art.data[loop].uv = s[i]
        mesh.uv_layers.active = atlas
        atlas.active_render = True
        o = bpy.data.objects.new(title, mesh)
        bpy.context.scene.collection.objects.link(o)
        o.vertex_groups.new(name="Part " + title).add(range(len(mesh.vertices)), 1, "REPLACE")
        made.append(o)
    return made


def claw(name, base, tip, radius, pins, tile, mirror=False, **options):
    """A four-sided spike. Pins: the art at the root, left and right, then at the tip."""
    base, tip = Vector(base), Vector(tip)
    front = (0, 0, 1) if abs((tip - base).normalized().z) < .8 else (0, -1, 0)
    foot = ring(base, radius, radius, tip - base, front, corners=4)
    end = [tip.copy() for _ in range(4)]
    made = part(name, [foot, end], halves([pins[:2], [pins[2], pins[2]]], tile), (False, False), mirror, **options)
    for o in made:  # four corners at the tip become one
        b = bmesh.new()
        b.from_mesh(o.data)
        bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-6)
        b.to_mesh(o.data)
        b.free()
    return made
