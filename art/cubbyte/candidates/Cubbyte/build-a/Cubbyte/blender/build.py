"""Both Cubbyte bodies, pinned to the official art. Run: blender -b --factory-startup --python-exit-code 1 -P build.py
History once the shape is locked: from then on Cubbyte.blend is the source.

A head is a dome laid out from the front: an outline, a few points inside it and the depth of a rounded box. The muzzle is a second,
smaller dome with a real hollow for the mouth. Everything else is made of rings."""
from math import asin, pi, cos, sin
from pathlib import Path
import json
import runpy
import sys

import bmesh
import bpy
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt

HERE = Path(__file__).resolve().parent
REPO = next(p for p in HERE.parents if (p / "project.godot").is_file())
r = runpy.run_path(str(REPO / "scripts/character_rings.py"))
ring, part, halves, patch = (r[k] for k in ("ring", "part", "halves", "patch"))
UP = (0, 0, 1)
SIZES = dict(Face=(100, 74), Skull=(28, 34), Muzzle=(62, 46), EyeStrip=(128, 24), EyeStripR=(128, 24), Ear=(28, 28), EarBack=(12, 12), Cheek=(14, 14),
             Tuft=(16, 18), Chest=(48, 44), Back=(28, 36), Collar=(52, 12), Ring=(22, 26), UpperArm=(30, 20), Forearm=(32, 22), Hand=(34, 28),
             Palm=(20, 24), Thumb=(12, 12), Claw=(12, 16), Thigh=(36, 26), Shin=(28, 18), Foot=(44, 28), FootSide=(12, 24), Toe=(12, 16),
             Tail=(16, 12), Nose=(16, 12))


def pack(sizes, wide=256, high=128):
    """Each tile, tallest first, goes to the highest free spot."""
    floor, out = [0] * wide, {}
    for name, (w, h) in sorted(sizes.items(), key=lambda s: (-s[1][1], -s[1][0], s[0])):
        y, x = min((max(floor[x:x + w]), x) for x in range(wide - w + 1))
        if y + h > high:
            raise ValueError(f"No room for {name}: {y + h - high} rows short")
        out[name] = (x, y, w, h)
        floor[x:x + w] = [y + h] * w
    for side in ("", "R"):  # four frames side by side, a strip per eye: the game moves the eye material's UVs by 32 texels
        x, y, w, h = out["EyeStrip" + side]
        for i, frame in enumerate(("Eyes", "EyesAngry", "EyesHalf", "EyesClosed")):
            out[frame + side] = (x + i * 32, y, 32, h)
    return out


TILES = pack(SIZES)


def mesh(name, corners, faces, atlas, art):
    """An object from faces wound outward, with one atlas and one art position (pixels) per face corner."""
    data = bpy.data.meshes.new(name)
    data.from_pydata([tuple(c) for c in corners], [], faces)
    a, b = data.uv_layers.new(name="Atlas"), data.uv_layers.new(name="Art")
    for f, sa, sb in zip(data.polygons, atlas, art):
        f.use_smooth = True
        for i, p, q in zip(f.loop_indices, sa, sb):
            a.data[i].uv, b.data[i].uv = (p[0] / 256, 1 - p[1] / 128), (q[0] / 1254, 1 - q[1] / 1254)
    data.uv_layers.active = a
    a.active_render = True
    o = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(o)
    o.vertex_groups.new(name="Part " + name).add(range(len(corners)), 1, "REPLACE")
    return o


def share(x, z, outline, centre):
    """How far a point lies from the centre (0) to the outline (1)."""
    d = Vector((x, z - centre))
    if d.length < 1e-6:
        return 0
    for (ax, az), (bx, bz) in zip(outline, outline[1:] + outline[:1]):
        a, e = Vector((ax, az - centre)), Vector((bx - ax, bz - az))
        det = d.x * -e.y + e.x * d.y
        if abs(det) < 1e-12:
            continue
        t, u = (a.x * -e.y + e.x * a.y) / det, (d.x * a.y - d.y * a.x) / det
        if t > 0 and -1e-6 <= u <= 1 + 1e-6:
            return min(1 / t, 1)
    raise ValueError(f"({x}, {z}) sees no outline")


def bulge(s, power):
    return (1 - min(s, 1) ** power) ** (1 / power)


def flatten(x, z, outline, centre, tile):
    """The dome laid flat, the steep sides given a little more room than seen from the front."""
    s = share(x, z, outline, centre)
    k = (.45 * s + .55 * asin(min(s, 1)) * 2 / pi) / s if s else 1
    wide, low, high = max(p[0] for p in outline), min(p[1] for p in outline), max(p[1] for p in outline)
    tx, ty, tw, th = tile
    return tx + .5 + (x * k / wide + 1) / 2 * (tw - 1), ty + .5 + (high - centre - (z - centre) * k) / (high - low) * (th - 1)


def flatten_head(x, z, outline, centre, tile, reach):
    """The same for the skull. The cheek fur beyond its outline gets less room."""
    s = share(x, z, outline, centre)
    k = (.45 * s + .55 * asin(min(s, 1)) * 2 / pi) / s if s else 1
    wide, low, high = max(p[0] for p in outline), min(p[1] for p in outline), max(p[1] for p in outline)
    squeeze = lambda a: min(a, wide) + max(a - wide, 0) * .45
    across = squeeze(abs(x * k)) / squeeze(reach) * (1 if x > 0 else -1)
    tx, ty, tw, th = tile
    return tx + .5 + (across + 1) / 2 * (tw - 1), ty + .5 + (high - centre - (z - centre) * k) / (high - low) * (th - 1)


def net(points, edges, faces=()):
    """Triangles over points in the front view, seen from the front."""
    verts, _, tris, *_ = delaunay_2d_cdt([Vector(p) for p in points], edges, list(faces), 0, 1e-5)
    if len(verts) != len(points):
        raise ValueError("Points lie on top of each other or edges cross, such as an eye panel that leaves the outline")
    return [t if (Vector(points[t[1]]) - Vector(points[t[0]])).cross(Vector(points[t[2]]) - Vector(points[t[0]])) > 0 else t[::-1] for t in tris]


def inside(p, loop):
    out = False
    for (ax, ay), (bx, by) in zip(loop, loop[1:] + loop[:1]):
        if (ay > p[1]) != (by > p[1]) and p[0] < (bx - ax) * (p[1] - ay) / (by - ay) + ax:
            out = not out
    return out


def skull(n, s, art):
    """Front half from the points of the left side, mirrored. The back half is a plain dome on the same rim."""
    base, half, zc, yc = s["outline"], s["fur"], s["centre"], s["rim"]
    whole = base + [(-x, z) for x, z in base[-2:0:-1]]  # the round skull, and `half` with the points of the cheek fur
    reach = max(x for x, _ in half)

    def cut(points, extra):
        """Triangles over one half, without those that bridge a notch in the fur."""
        around = [(i, i + 1) for i in range(len(half) - 1)] + extra
        return [t for t in net(points, around) if inside(sum((Vector(points[i]) for i in t), Vector((0, 0))) / 3, half)]
    pts = half + s["inside"] + s["eye"]
    e = len(half) + len(s["inside"])
    k = len(s["eye"])
    tips = [i for i in range(1, len(half) - 1) if half[i][0] > max(half[i - 1][0], half[i + 1][0])]
    cheek = len(half) + s["inside"].index(max(s["inside"]))
    # Each tip is tied to the cheek, in front and behind. Otherwise both sides share one flat triangle there
    tris = cut(pts, [(e + i, e + (i + 1) % k) for i in range(k)] + [(i, cheek) for i in tips])
    corners, index, faces, atlas, pins, eyes = [], {}, [], [], [], []

    def deep(x, z, back=False):
        """The rim is shared by both halves. The tips of the fur sweep back a little."""
        if (abs(x), z) in half:
            return yc + max(abs(x) - max(p[0] for p in base), 0) * .55
        f = share(x, z, whole, zc)
        return yc + s["back"] * bulge(f, 1.9) if back else yc - s["front"] * bulge(f, s["power"])

    def place(x, z, y):
        key = (round(x, 5), round(z, 5), round(y, 5))
        if key not in index:
            index[key] = len(corners)
            corners.append((x, y, z))
        return index[key]
    elow, ehigh = [min(p[i] for p in s["eye"]) for i in (0, 1)], [max(p[i] for p in s["eye"]) for i in (0, 1)]
    for side in (1, -1):
        ex, ez, ew, eh = TILES["Eyes" if side > 0 else "EyesR"]
        for t in tris:
            mid = sum((Vector(pts[i]) for i in t), Vector((0, 0))) / 3
            t = t if side > 0 else t[::-1]
            spots = [pts[i] for i in t]
            faces.append([place(x * side, z, deep(x, z)) for x, z in spots])
            if inside(mid, s["eye"]):
                eyes.append(len(faces) - 1)
                atlas.append([(ex + .5 + (x - elow[0]) / (ehigh[0] - elow[0]) * (ew - 1), ez + .5 + (ehigh[1] - z) / (ehigh[1] - elow[1]) * (eh - 1)) for x, z in spots])
            else:
                atlas.append([flatten_head(x * side, z, whole, zc, TILES["Face"], reach) for x, z in spots])
            pins.append([art(x, z) for x, z in spots])
    # Back: the same rim over a few points. Both halves share one tile
    sx, sy, sw, sh = TILES["Skull"]
    low, high, wide = half[0][1], half[-1][1], reach
    behind = half + s["behind"]
    rear = cut(behind, [(i, len(half) + s["behind"].index(max(s["behind"]))) for i in tips])
    def tile(x, z):
        return sx + .5 + x / wide * (sw - 1), sy + .5 + (high - z) / (high - low) * (sh - 1)
    (px, py), (qx, qy) = s["clean"]
    for side in (1, -1):
        for t in rear:
            q = [behind[i] for i in (t[::-1] if side > 0 else t)]
            faces.append([place(p[0] * side, p[1], deep(*p, True)) for p in q])
            atlas.append([tile(*p) for p in q])
            pins.append([(px + p[0] / wide * (qx - px), py + (high - p[1]) / (high - low) * (qy - py)) for p in q])
    o = mesh(n + "Skull", corners, faces, atlas, pins)
    o["eyes"] = eyes
    return o


def front_of(s, x, z):
    """How far forward the muzzle reaches at a place seen from the front."""
    half = s["outline"]
    f = share(x, z, half + [(-a, b) for a, b in half[-2:0:-1]], s["centre"])
    return s["root"] - s["out"] * bulge(f, s["power"]) + (half[-1][1] - z) / (half[-1][1] - half[0][1]) * s["slope"] * (1 - f ** 3)


def muzzle(n, s, art):
    half, zc = s["outline"], s["centre"]
    whole = half + [(-x, z) for x, z in half[-2:0:-1]]
    pts = whole + s["inside"] + s["mouth"] + [(x, z) for x, z, _ in s["hollow"]]
    m, h = len(whole) + len(s["inside"]), len(whole) + len(s["inside"]) + len(s["mouth"])
    k = len(s["mouth"])
    faces = net(pts, [(i, (i + 1) % len(whole)) for i in range(len(whole))] + [(m + i, m + (i + 1) % k) for i in range(k)])
    corners = [(x, front_of(s, x, z) + (s["hollow"][i - h][2] if i >= h else 0), z) for i, (x, z) in enumerate(pts)]
    # Under the jaw: the lowest corners come forward, and a fan runs from them back into the neck
    faces, low, around = [list(f) for f in faces], s["jaw"], len(whole)
    under = [i for i in range(around) if whole[i][1] < low[1] + .03]
    for i in under:
        x, y, z = corners[i]
        corners[i] = (x, y - low[2] * min(max(low[1] - z, 0) / (low[1] - half[0][1]), 1), z)
    pts, neck = pts + [half[0]], len(corners)
    corners.append((0, low[0], low[1] + .01))
    faces += [[neck, i, (i + 1) % around][::-1] for i in under if (i + 1) % around in under]
    atlas = [[flatten(*pts[i], whole, zc, TILES["Muzzle"]) for i in f] for f in faces]
    return mesh(n + "Muzzle", corners, faces, atlas, [[art(*pts[i]) for i in f] for f in faces])


def runs(points):
    p = [Vector(q) for q in points]
    return [p[min(i + 1, len(p) - 1)] - p[max(i - 1, 0)] for i in range(len(p))]


def limb(name, spec, patches, close=(False, False), corners=6, mirror=True, front=(0, -1, 0), round_=(0, 0)):
    """spec: centre, half width, half depth for each ring. round_ pushes the lids out along the limb."""
    ways = runs([s[0] for s in spec])
    made = part(name, [ring(c, w, d, a, front, corners) for (c, w, d), a in zip(spec, ways)], patches, close, mirror)
    for o in made:
        side = -1 if o.name.endswith(".R") else 1
        at = len(spec) * corners
        for lid, way, far in zip(close, (-ways[0].normalized(), ways[-1].normalized()), round_):
            if lid:
                o.data.vertices[at].co += Vector((way.x * side, way.y, way.z)) * far
                at += 1
    return made


def cone(name, rows, pins, tile, corners=4, mirror=True):
    """A spike. rows: centre, half width, half depth, the direction corner 0 faces. The last row is only the tip."""
    *rows, tip = rows
    centres = [Vector(q[0]) for q in rows] + [Vector(tip)]
    ways = runs(centres)
    rings = [ring(c, w, d, a, f, corners) for (c, w, d, f), a in zip(rows, ways)] + [[Vector(tip)] * corners]
    made = part(name, rings, halves([pins[:2]] * len(rows) + [[pins[2], pins[2]]], tile), (False, False), mirror)
    for o in made:
        b = bmesh.new()
        b.from_mesh(o.data)
        bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-6)
        b.to_mesh(o.data)
        b.free()
    return made


def ears(n, s):
    centre, rim, hole, thick, way = Vector(s["centre"]), s["rim"], s["hole"], s["thick"], Vector(s["way"]).normalized()
    side = way.cross(Vector(UP)).normalized()
    turned = Vector(UP) * .924 + side * .383
    (cx, cy), q = s["art"], s["scale"]

    def e(k):  # from the top down the clean outer side of the drawn ear
        return [(cx + s["to"] * k * q * a, cy - k * q * b) for a, b in ((0, 1), (.5, .87), (.87, .5), (.98, .17))]
    rows = [(-thick, rim * .84), (0, rim), (thick * .55, hole)]
    rings = [ring(centre + way * d, w, w, way, turned, 8) for d, w in rows]
    back, front = rings[:2], rings[1:]
    a, = [x for x in part(n + "EarBack.L", back, halves([s["clean"]] * 2, TILES["EarBack"]), (True, False), True) if x.name.endswith(".L")]
    for o in (a, bpy.data.objects[n + "EarBack.R"]):
        sgn = 1 if o.name.endswith(".L") else -1
        o.data.vertices[16].co -= Vector((way.x * sgn, way.y, way.z)) * thick * .35
    part(n + "Ear.L", front, halves([e(1), e(.6)], TILES["Ear"]), (False, True), True)


def torso(n, s):
    rings = [ring((0, y, z), w, d, corners=8) for z, y, w, d in s["body"]]
    x, y, w, h = TILES["Chest"]
    f, b, half = s["fur"], TILES["Back"], w // 2
    front = [[f[0], f[1]]] * len(rings)
    back = [[f[0], f[1]]] * len(rings)
    o, = part(n + "Torso", rings, [patch(0, .25, front, (x + half, y, half, h)), patch(.75, 1, front, (x, y, half, h)),
                                   patch(.5, .25, back, b), patch(.5, .75, back, b)], (False, True))
    o.data.vertices[-1].co.z -= s["bottom"]
    c = TILES["Collar"]
    rings = [[p + Vector((0, 0, p.y * s["lean"])) for p in ring((0, y, z), w, d, corners=8)] for z, y, w, d in s["collar"]]
    part(n + "Collar", rings, halves(s["strap"], c), (False, False))
    (cx, cy, cz), wide, tall, tilt = s["ring"]
    corners = [(cx + a * wide / 2, cy - b * tilt, cz + b * tall / 2) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    tx, ty, tw, th = TILES["Ring"]
    x0, y0, x1, y1 = s["ring_art"]
    spots = [(0, 1), (1, 1), (1, 0), (0, 0)]
    mesh(n + "Ring", corners, [[0, 1, 2, 3]], [[(tx + .5 + a * (tw - 1), ty + .5 + b * (th - 1)) for a, b in spots]], [[(x0 + a * (x1 - x0), y0 + b * (y1 - y0)) for a, b in spots]])


def arms(n, s):
    limb(n + "UpperArm.L", s["upper"], halves(s["upper_pins"], TILES["UpperArm"]), (True, False), round_=(s["round"], 0))
    limb(n + "Forearm.L", s["fore"], halves(s["fore_pins"], TILES["Forearm"]))
    f = s["turn"]  # the way the thumb side of the hand faces
    palm = [[s["clean"][0], s["clean"][1]]] * len(s["hand"])
    limb(n + "Hand.L", s["hand"], [patch(0, .5, s["hand_pins"], TILES["Hand"]), patch(1, .5, palm, TILES["Palm"])], (False, True), front=f, round_=(0, s["knuckle"]))
    limb(n + "Thumb.L", [(c, w, w) for c, w in s["thumb"]], halves([s["clean"]] * len(s["thumb"]), TILES["Thumb"]), (False, True), corners=4, round_=(0, .01))
    for i, (base, bend, tip) in enumerate(s["claws"]):
        nail(f"{n}Claw{i}.L", base, bend, tip, s["thick"], s["dorsal"], s["claw_pins"], TILES["Claw"])
    base, tip = s["thumbnail"]
    cone(n + "ClawThumb.L", [(base, s["thick"] * .50, s["thick"] * .50, (0, 1, -.3)), tip], s["claw_pins"], TILES["Toe"], 3)


def nail(name, base, bend, tip, thick, ridge, pins, tile, mirror=True, root=1.0, belly=.80):
    """Three sides and a bend: fat at the root, curved to a point, its ridge towards `ridge`."""
    cone(name, [(base, thick * root, thick * root, ridge), (bend, thick * belly, thick * belly, ridge), tip], pins, tile, 3, mirror)


def legs(n, s):
    limb(n + "Thigh.L", s["thigh"], halves(s["thigh_pins"], TILES["Thigh"]), (True, False), round_=(.02, 0))
    limb(n + "Shin.L", s["shin"], halves(s["shin_pins"], TILES["Shin"]))
    shape = [(0, 1), (.72, .84), (1, .40), (.88, 0), (-.88, 0), (-1, .40), (-.72, .84)]
    rows = [[Vector((c + a * w, y, b * h)) for a, b in shape] for c, y, w, h in s["foot"]]
    x, y, w, h = TILES["Foot"]
    outer, inner = [[q[1], q[0]] for q in s["foot_pins"]], [[q[1], q[2]] for q in s["foot_pins"]]
    plain = [[s["clean"][0], s["clean"][1]]] * len(rows)
    a, b = 2 / 7, 5 / 7
    part(n + "Foot.L", rows, [patch(0, a, outer, (x + w // 2, y, w // 2, h)), patch(b, 1, [q[::-1] for q in inner], (x, y, w // 2, h)),
                              patch(a, .5, plain, TILES["FootSide"]), patch(b, .5, plain, TILES["FootSide"])], (True, True), True)
    for o in (bpy.data.objects[n + "Foot.L"], bpy.data.objects[n + "Foot.R"]):
        at = len(rows) * 7
        o.data.vertices[at].co.y += .03
        o.data.vertices[at + 1].co.y -= .012
    for i, (base, bend, tip) in enumerate(s["toes"]):
        nail(f"{n}Toe{i}.L", base, bend, tip, s["thick"], (0, -.35, -1), s["toe_pins"], TILES["Toe"], root=.62, belly=.98)


def body(n, s):
    skull(n, s["skull"], s["skull"]["art"])
    muzzle(n, s["muzzle"], s["skull"]["art"])
    (x, z), (a, b), w = s["muzzle"]["fang"]
    cone(n + "Fang", [((x, front_of(s["muzzle"], x, z) + w * .5 - .006, z), w, w, (0, 1, 0)), (a, front_of(s["muzzle"], a, b) - .010, b)], s["arms"]["claw_pins"], TILES["Toe"], 3, False)
    q = s["nose"]
    limb(n + "Nose", [((0, front_of(s["muzzle"], 0, z) - y, z), w, h) for y, z, w, h in q["rows"]], halves(q["pins"], TILES["Nose"]), (False, True), 6, False, UP, (0, q["round"]))
    ears(n, s["ears"])
    for i, (rows, pins) in enumerate(s["tuft"]):
        cone(f"{n}Tuft{i}", rows, pins, TILES["Cheek" if n == "Younger" and i == 2 else "Tuft"], 4, False)
    torso(n, s["torso"])
    arms(n, s["arms"])
    legs(n, s["legs"])
    limb(n + "Tail", s["tail"], halves([s["legs"]["clean"]] * len(s["tail"]), TILES["Tail"]), (False, True), 6, False, UP, (0, .03))


def older():
    pins = lambda x, z: (505 - abs(x) / .505 * 345, 535 - (z - .985) / .58 * 370)
    clean = [(150, 760), (230, 790)]
    return dict(
        skull=dict(outline=[(0, .980), (.205, .988), (.345, 1.055), (.390, 1.18), (.372, 1.345), (.28, 1.478), (.14, 1.547), (0, 1.565)], centre=1.27, rim=.02,
                   fur=[(0, .980), (.205, .988), (.325, 1.030), (.425, 1.092), (.508, 1.158), (.452, 1.190), (.492, 1.240), (.388, 1.285), (.360, 1.370), (.28, 1.478), (.14, 1.547), (0, 1.565)],
                   behind=[(0, 1.07), (0, 1.25), (0, 1.44), (.215, 1.25)],
                   front=.31, back=.25, power=2.5, eye=[(.076, 1.252), (.175, 1.251), (.286, 1.252), (.286, 1.440), (.135, 1.440), (.076, 1.350)],
                   inside=[(.12, 1.12), (.315, 1.165), (0, 1.262), (0, 1.40), (.10, 1.505), (0, 1.505)], clean=[(300, 270), (250, 330)], art=pins),
        muzzle=dict(outline=[(0, .926), (.170, .940), (.275, 1.006), (.305, 1.11), (.265, 1.225), (.145, 1.284), (0, 1.294)], centre=1.105, root=-.05, out=.385, slope=.025, power=2.4,
                    inside=[(0, 1.215), (.13, 1.19), (-.13, 1.19), (.165, 1.10)],
                    mouth=[(-.168, 1.165), (-.085, 1.112), (0, 1.095), (.105, 1.108), (.055, 1.03), (-.02, .997), (-.10, 1.02), (-.15, 1.085)],
                    hollow=[(-.06, 1.075, .045), (.02, 1.065, .045), (-.045, 1.03, .020)],
                    jaw=(.04, .985, .13), fang=((-.103, 1.120), (-.114, 1.030), .034)),
        nose=dict(rows=[(-.03, 1.236, .070, .040), (.008, 1.230, .084, .052), (.034, 1.226, .056, .034)], pins=[[(540, 382), (508, 395)], [(545, 390), (520, 425)], [(545, 390), (520, 425)]], round=.008),
        ears=dict(centre=(.285, .03, 1.555), rim=.158, hole=.088, thick=.085, way=(.22, -1, .10), art=(252, 187), scale=88, to=-1, clean=[(215, 120), (200, 160)]),
        tuft=[([((-.03, -.03, 1.51), .125, .080, UP), ((.03, -.03, 1.62), .088, .050, UP), (.175, -.05, 1.755)], [(400, 140), (430, 150), (490, 100)]),
              ([((.075, -.045, 1.55), .085, .050, UP), (.235, -.06, 1.725)], [(400, 140), (430, 150), (490, 100)]),
              ([((.07, -.02, 1.50), .09, .065, UP), ((.13, -.03, 1.585), .055, .04, UP), (.265, -.05, 1.655)], [(440, 150), (480, 155), (540, 130)])],
        torso=dict(body=[(1.03, .02, .09, .08), (.885, .0, .212, .170), (.745, -.01, .272, .225), (.575, -.03, .300, .262), (.42, -.0, .240, .215)], bottom=.05,
                   fur=[(335, 720), (375, 745)], collar=[(.985, .0, .180, .170), (.878, -.005, .246, .216)], lean=.40, strap=[[(330, 530), (420, 545)], [(330, 555), (420, 570)]],
                   ring=((0, -.246, .762), .165, .195, -.02), ring_art=(268, 520, 364, 638)),
        arms=dict(upper=[((.195, .01, .885), .118, .122), ((.290, .005, .80), .138, .142), ((.385, 0, .685), .115, .12)], round=.035,
                  upper_pins=[[(490, 590), (550, 610)], [(480, 605), (570, 630)], [(490, 625), (580, 650)]],
                  fore=[((.355, 0, .72), .105, .11), ((.435, -.01, .60), .137, .142), ((.485, -.02, .505), .090, .098)],
                  fore_pins=[[(480, 660), (580, 680)], [(460, 680), (585, 715)], [(500, 710), (585, 750)]],
                  turn=(-.55, -.83, 0), dorsal=(.8, -.5, .2),
                  hand=[((.475, -.02, .52), .102, .112), ((.530, -.035, .425), .152, .182), ((.565, -.05, .315), .125, .168)], knuckle=.035,
                  hand_pins=[[(60, 500), (120, 470), (185, 485)], [(45, 540), (110, 500), (190, 520)], [(40, 575), (90, 540), (185, 530)]],
                  thumb=[((.45, -.125, .455), .068), ((.425, -.215, .365), .055)], thumbnail=((.427, -.205, .385), (.385, -.295, .260)),
                  claws=[((.525, -.160, .330), (.541, -.198, .238), (.512, -.208, .178)), ((.605, -.062, .320), (.634, -.085, .224), (.604, -.095, .160)),
                         ((.648, .042, .342), (.688, .034, .250), (.665, .03, .188))], thick=.066,
                  claw_pins=[(80, 585), (112, 590), (118, 630)], clean=clean),
        legs=dict(thigh=[((.13, .01, .47), .13, .15), ((.19, -.02, .345), .178, .192), ((.205, 0, .19), .135, .145)],
                  thigh_pins=[[(170, 715), (250, 740)], [(150, 740), (262, 770)], [(170, 790), (250, 800)]],
                  shin=[((.205, .005, .24), .128, .135), ((.21, .015, .09), .132, .14)], shin_pins=[[(225, 845), (275, 850)], [(210, 885), (300, 890)]],
                  foot=[(.212, .15, .135, .165), (.220, -.07, .188, .235), (.23, -.265, .178, .165)],
                  foot_pins=[[(145, 928), (210, 918), (285, 935)], [(118, 952), (203, 944), (298, 972)], [(100, 980), (180, 975), (295, 1010)]],
                  toes=[((.136, -.235, .098), (.118, -.318, .094), (.112, -.430, .010)), ((.232, -.250, .108), (.233, -.338, .102), (.236, -.460, .010)),
                        ((.318, -.225, .098), (.344, -.305, .094), (.356, -.415, .010))], thick=.062,
                  toe_pins=[(145, 1010), (185, 1020), (150, 1100)], clean=clean),
        tail=[((0, .15, .475), .065, .065), ((0, .255, .500), .120, .115), ((0, .355, .530), .080, .078)])


def younger():
    pins = lambda x, z: (872 + abs(x) / .400 * 228, 650 - (z - .80) / .45 * 265)
    clean = [(995, 850), (1035, 890)]
    return dict(
        skull=dict(fur=[(0, .792), (.155, .800), (.255, .830), (.335, .876), (.392, .922), (.348, .948), (.388, .988), (.305, 1.022), (.287, 1.095), (.212, 1.19), (.11, 1.24), (0, 1.255)],
                   behind=[(0, .865), (0, 1.01), (0, 1.16), (.170, 1.01)], outline=[(0, .792), (.155, .800), (.270, .858), (.305, .965), (.290, 1.085), (.21, 1.19), (.11, 1.24), (0, 1.255)], centre=1.025, rim=.015,
                   front=.245, back=.22, power=2.4, eye=[(.054, .996), (.140, .995), (.232, .996), (.232, 1.115), (.198, 1.166), (.094, 1.166), (.054, 1.090)],
                   inside=[(.10, .91), (.245, .930), (0, 1.010), (0, 1.125), (.08, 1.208), (0, 1.210)], clean=[(1030, 480), (1060, 540)], art=pins),
        muzzle=dict(outline=[(0, .752), (.130, .764), (.212, .818), (.234, .900), (.200, .986), (.11, 1.032), (0, 1.040)], centre=.895, root=-.03, out=.295, slope=.012, power=2.4,
                    inside=[(0, .975), (.10, .965), (-.10, .965)],
                    mouth=[(-.105, .938), (-.05, .908), (0, .917), (.05, .908), (.112, .941), (.085, .876), (.02, .831), (-.03, .834), (-.08, .879)],
                    hollow=[(-.04, .893, .034), (.04, .893, .034), (0, .864, .016)],
                    jaw=(.03, .797, .10), fang=((.066, .915), (.068, .872), .022)),
        nose=dict(rows=[(-.022, .996, .050, .029), (.004, .992, .061, .038), (.024, .989, .040, .025)], pins=[[(822, 484), (838, 495)], [(822, 490), (835, 505)], [(822, 490), (835, 505)]], round=.006),
        ears=dict(centre=(.222, .02, 1.245), rim=.122, hole=.066, thick=.065, way=(.22, -1, .10), art=(1098, 445), scale=68, to=1, clean=[(1100, 385), (1150, 410)]),
        tuft=[([((.015, -.060, 1.195), .120, .060, UP), ((.050, -.055, 1.290), .098, .040, UP), (.215, -.06, 1.392)], [(920, 350), (960, 350), (1000, 325)]),
              ([((.030, -.055, 1.270), .085, .036, UP), (.120, -.06, 1.418)], [(920, 350), (960, 350), (1000, 325)]),
              ([((.085, -.02, 1.200), .070, .045, UP), ((.120, -.03, 1.262), .042, .028, UP), (.205, -.045, 1.318)], [(1070, 400), (1090, 400), (1100, 385)])],
        torso=dict(body=[(.845, .015, .06, .055), (.735, .0, .140, .118), (.625, -.005, .172, .150), (.495, -.018, .198, .178), (.38, .0, .152, .142)], bottom=.035,
                   fur=[(900, 860), (950, 875)], collar=[(.803, .0, .122, .116), (.722, -.003, .163, .146)], lean=.40, strap=[[(900, 670), (970, 675)], [(900, 690), (970, 700)]],
                   ring=((0, -.170, .640), .118, .142, -.016), ring_art=(886, 664, 962, 760)),
        arms=dict(upper=[((.13, .005, .74), .066, .07), ((.205, .0, .675), .080, .084), ((.29, 0, .58), .072, .076)], round=.022,
                  upper_pins=[[(1020, 700), (1020, 740)], [(1050, 690), (1050, 745)], [(1080, 690), (1080, 750)]],
                  fore=[((.265, 0, .608), .066, .070), ((.327, -.006, .515), .086, .090), ((.366, -.014, .44), .058, .064)],
                  fore_pins=[[(822, 650), (822, 700)], [(795, 640), (795, 705)], [(775, 645), (775, 700)]],
                  turn=(-.55, -.83, 0), dorsal=(.8, -.5, .2),
                  hand=[((.358, -.014, .452), .066, .074), ((.398, -.025, .378), .110, .134), ((.425, -.036, .295), .092, .123)], knuckle=.026,
                  hand_pins=[[(1100, 670), (1140, 648), (1195, 660)], [(1095, 690), (1140, 660), (1205, 670)], [(1100, 700), (1145, 668), (1200, 672)]],
                  thumb=[((.342, -.09, .405), .048), ((.322, -.155, .335), .039)], thumbnail=((.323, -.148, .348), (.294, -.215, .256)),
                  claws=[((.395, -.119, .299), (.407, -.149, .234), (.386, -.156, .192)), ((.455, -.046, .292), (.478, -.064, .220), (.455, -.071, .176)),
                         ((.486, .030, .309), (.516, .024, .240), (.499, .021, .197))], thick=.049,
                  claw_pins=[(660, 665), (685, 670), (672, 700)], clean=clean),
        legs=dict(thigh=[((.092, .005, .42), .090, .105), ((.133, -.012, .315), .127, .138), ((.14, 0, .175), .092, .100)],
                  thigh_pins=[[(975, 845), (1025, 850)], [(960, 865), (1045, 880)], [(965, 895), (1040, 905)]],
                  shin=[((.14, .003, .22), .082, .088), ((.143, .01, .08), .088, .095)], shin_pins=[[(900, 975), (955, 965)], [(890, 990), (965, 985)]],
                  foot=[(.146, .11, .098, .125), (.152, -.05, .138, .178), (.158, -.20, .130, .126)],
                  foot_pins=[[(990, 1012), (930, 995), (875, 1000)], [(1005, 1032), (938, 1016), (866, 1022)], [(1018, 1055), (945, 1042), (865, 1048)]],
                  toes=[((.091, -.180, .074), (.078, -.242, .071), (.073, -.330, .008)), ((.160, -.190, .082), (.161, -.256, .077), (.162, -.350, .008)),
                        ((.224, -.172, .074), (.241, -.234, .071), (.250, -.318, .008))], thick=.046,
                  toe_pins=[(930, 1080), (965, 1085), (950, 1135)], clean=clean),
        tail=[((0, .095, .42), .048, .048), ((0, .175, .440), .090, .087), ((0, .252, .465), .060, .058)])


HEAD = ("Skull", "Muzzle", "Fang", "Nose", "Ear", "Cheek", "Tuft")
GROW = dict(Older=dict(head=(1.09, (0, .04, .96)), hand=(1.16, (.48, -.02, .50))), Younger=dict(head=(1.0, (0, .02, .78)), hand=(1.12, (.36, -.014, .44))))


def grow(o, kind, by):
    """The head and the paws a little larger, after the paint, which works in the sizes above."""
    k, about = by["head"] if kind.startswith(HEAD) else by["hand"] if kind.startswith(("Hand", "Claw", "Thumb")) else (1, (0, 0, 0))
    about = Vector((about[0] * (-1 if o.name.endswith(".R") else 1), *about[1:]))
    for v in o.data.vertices:
        v.co = about + (v.co - about) * k


def make(names=("Older", "Younger"), pins=False):
    """Build, paint and place the bodies in an empty file."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for name in names:
        body(name, dict(Older=older, Younger=younger)[name]())
        print(name, sum(len(f.vertices) - 2 for o in bpy.data.objects if o.name.startswith(name) for f in o.data.polygons), "triangles")
    kept, text = HERE / "textures/tiles.json", json.dumps(TILES, indent=1) + "\n"
    if not kept.is_file() or kept.read_text() != text:
        kept.write_text(text)
    paint = runpy.run_path(str(HERE / "paint.py"))
    paint["paint_all"](names, pins)
    for name in names:
        for o in bpy.data.objects:
            if o.name.startswith(name):
                grow(o, o.name[len(name):], GROW[name])
                o.location.x = dict(Older=-.62, Younger=.58)[name]
    return paint["paint"]


if __name__ == "__main__":
    if (HERE.parent / "validation/locks/Shape.json").exists():
        raise SystemExit("The shape is approved and locked. The .blend is the source now, and this would overwrite it")
    paint = make(pins="pins" in sys.argv)
    paint["export"](HERE.parent / "godot/Cubbyte.glb")
    bpy.ops.wm.save_as_mainfile(filepath=str(HERE / "Cubbyte.blend"))
