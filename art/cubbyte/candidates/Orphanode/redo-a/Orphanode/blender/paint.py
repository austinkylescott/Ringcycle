"""Lay out the UVs and paint the atlas. Runs in the live window through paint_all().

Each texel asks what colour its spot on the resting model has, so seams never show in the drawing.
Features are drawn as outlines in the pixels of the approved head sheet: across from the middle, down.
"""
from pathlib import Path
import runpy

import bpy
from mathutils import Vector
import numpy as np

SIZE = 256
STEPS = (.125, .375, .625, .875)
FACE, FINE, PLAIN = 225, 215, 68  # texels per unit on the face, the bolt and elsewhere
K, TOP, MID = .001375, 1.717, 1060
FUR, BELLY, CLOTH, BLACK, PALE, STEEL = 0x9c, 0xbc, 0x51, 0x17, 0xf0, 0xa8


def part_names(o):
    groups = {g.index: g.name[5:] for g in o.vertex_groups if g.name.startswith("Part ")}
    held = [{groups[g.group] for g in v.groups if g.group in groups} for v in o.data.vertices]
    return [next(iter(sorted(set.intersection(*(held[i] for i in f.vertices)))), o.name) for f in o.data.polygons]


def dense(part, n, zone):
    """Texels per unit. Faces nobody sees get almost none."""
    if zone == 1 or (part in ("Head", "Muzzle", "Nose") and (n.y > .3 or abs(n.z) > .95 and part == "Head")):
        return 30
    if part in ("Muzzle", "Nose") or part == "Head" and n.y < -.3:
        return FACE
    if part == "Bolt" or part == "Hood" and one_sided(part, n, zone):
        return FINE
    return PLAIN


def one_sided(part, n, zone):
    """The snarl and the bolt are not mirrored. Everything else shares its texels with its twin."""
    return part == "Bolt" or part == "Muzzle" and n.y < .3 or part == "Hood" and zone == 0 and n.y < -.5 and n.z > .45


def islands(objects, dense, one_sided, limit=.6):
    """Groups of joined faces that look about the same way. Right-hand parts reuse the left ones."""
    out, twins = [], []
    for o in objects:
        mesh, names = o.data, part_names(o)
        zones = [d.value for d in mesh.attributes["Zone"].data] if "Zone" in mesh.attributes else [0] * len(names)
        edges = {}
        for f in mesh.polygons:
            for e in f.edge_keys:
                edges.setdefault(e, []).append(f.index)
        sided = [one_sided(names[f.index], f.normal, zones[f.index]) for f in mesh.polygons]
        twin = [f.center.x < -1e-4 and not sided[f.index] for f in mesh.polygons]
        done = set()
        for f in sorted(mesh.polygons, key=lambda f: -f.area):
            if f.index in done or twin[f.index]:
                continue
            seed, group, queue = f.normal.copy(), [], [f.index]
            done.add(f.index)
            while queue:
                i = queue.pop()
                group.append(i)
                for e in mesh.polygons[i].edge_keys:
                    for j in edges[e]:
                        g = mesh.polygons[j]
                        if j not in done and not twin[j] and sided[j] == sided[i] and names[j] == names[i] and zones[j] == zones[i] and g.normal.dot(seed) > (.75 if names[i] == "Head" else limit):
                            done.add(j); queue.append(j)
            normal = sum((mesh.polygons[i].normal * mesh.polygons[i].area for i in group), Vector()).normalized()
            out.append(dict(o=o, faces=group, normal=normal, dense=dense(names[f.index], normal, zones[f.index])))
        for f in mesh.polygons:
            if twin[f.index]:
                twins.append((o, f.index))
    return out, twins


def spot(q):
    return tuple(int(round(x * 500 + .013)) for x in q)


def layout(objects, dense=dense, one_sided=one_sided):
    pieces, twins = islands(objects, dense, one_sided)
    for p in pieces:
        n = p["normal"]
        u = Vector((0, 0, 1)).cross(n)
        u = u.normalized() if u.length > .15 else Vector((1, 0, 0))
        v = n.cross(u).normalized()
        mesh = p["o"].data
        p["at"] = {(i, c): (mesh.vertices[c].co.dot(u) * p["dense"], mesh.vertices[c].co.dot(v) * p["dense"]) for i in p["faces"] for c in mesh.polygons[i].vertices}
        xs, ys = zip(*p["at"].values())
        p["low"], p["size"] = (min(xs), min(ys)), (int(max(xs) - min(xs)) + 4, int(max(ys) - min(ys)) + 4)
    pieces.sort(key=lambda p: (-p["size"][1], -p["size"][0]))
    # Skyline packing: always the lowest place that fits
    sky = [0] * SIZE
    for p in pieces:
        w, h = p["size"]
        best = min(((max(sky[x:x + w]), x) for x in range(SIZE - w + 1)))
        p["place"] = best[1], best[0]
        sky[best[1]:best[1] + w] = [best[0] + h] * w
    used = max(sky)
    print("atlas rows used", used, "of", SIZE, "area", sum(p["size"][0] * p["size"][1] for p in pieces) / SIZE ** 2)
    if used > SIZE:
        raise ValueError("Atlas is full")
    spots = {}
    for p in pieces:
        mesh = p["o"].data
        layer = mesh.uv_layers.get("UV") or mesh.uv_layers.new(name="UV")
        for i in p["faces"]:
            for l in mesh.polygons[i].loop_indices:
                c = mesh.loops[l].vertex_index
                a, b = p["at"][i, c]
                uv = ((a - p["low"][0] + 2 + p["place"][0]) / SIZE, (b - p["low"][1] + 2 + p["place"][1]) / SIZE)
                layer.data[l].uv = uv
                spots[p["o"].name, spot(mesh.polygons[i].center), spot(mesh.vertices[c].co)] = uv
    for o, i in twins:
        mesh = o.data
        layer = mesh.uv_layers["UV"]
        flip = lambda q: spot((-q[0], q[1], q[2]))
        for l in mesh.polygons[i].loop_indices:
            layer.data[l].uv = spots[o.name, flip(mesh.polygons[i].center), flip(mesh.vertices[mesh.loops[l].vertex_index].co)]
    return pieces


def inside(points, x, y):
    hit = False
    for (ax, ay), (bx, by) in zip(points, points[1:] + points[:1]):
        if (ay > y) != (by > y) and x < (bx - ax) * (y - ay) / (by - ay) + ax:
            hit = not hit
    return hit


def near(points, x, y):
    best = 1e9
    for (ax, ay), (bx, by) in zip(points, points[1:]):
        dx, dy = bx - ax, by - ay
        t = max(0, min(1, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy)))
        best = min(best, ((ax + t * dx - x) ** 2 + (ay + t * dy - y) ** 2) ** .5)
    return best


shift = lambda pts: [(x - 396, y) for x, y in pts]
# Eye on the character's left. The other is its mirror
SOCKET = shift([(588, 309), (520, 361), (437, 425), (432, 435), (462, 437), (488, 443), (520, 443), (543, 428), (558, 402), (559, 364), (580, 334)])
OPEN = shift([(553, 360), (519, 381), (480, 411), (488, 425), (502, 433), (520, 432), (537, 421), (549, 402), (553, 382)])
PUPIL = shift([(532, 368), (499, 389), (500, 403), (507, 414), (520, 414), (528, 405), (532, 390)])
GLARE = shift([(553, 376), (519, 397), (488, 416), (490, 425), (502, 433), (520, 432), (537, 421), (549, 402)])  # Angry: the lid comes down
PIN = shift([(526, 390), (510, 401), (512, 412), (520, 414), (528, 407)])
BROW = shift([(588, 309), (520, 361), (437, 425)])
LASHES = shift([(437, 428), (470, 440), (505, 444), (535, 436), (558, 414)])  # Blink
WINCE = shift([(566, 352), (452, 416), (556, 440)])  # Hurt
SPARK = shift([(524, 398), (543, 398), (543, 418), (524, 418)])
FOLD = shift([(439, 382), (431, 393), (428, 406), (431, 418), (439, 427)])
MOUTH = shift([(494, 482), (505, 495), (516, 520), (521, 541), (518, 550), (446, 549), (420, 544), (443, 532), (463, 510), (485, 488)])
TUSK = shift([(494, 490), (485, 512), (482, 541), (511, 541), (504, 511)])
TOOTH = shift([(472, 518), (462, 530), (459, 541), (478, 541), (479, 529)])
LIPS = shift([(349, 570), (364, 561), (382, 554), (396, 550), (409, 544), (424, 540)])
BOLT = shift([(427, 131), (413, 228), (473, 211), (410, 323), (410, 334), (366, 334), (390, 265), (329, 282)])


def dab(tx, ty, size=7):
    """Large quiet blocks on the texel grid, like tones dabbed on by hand."""
    i, j = tx // size, ty // size
    return ((i * 5 + j * 3 + (i * j) % 3) % 5 - 2) * 1.2


MOOD = ""  # "", Blink, Angry or Hurt


def eye(a, y):
    """Both eyes, or nothing where the skull shows. The right one is the mirror of the left."""
    if MOOD in ("Blink", "Hurt"):
        lines = [(LASHES, 6), (BROW, 9)] if MOOD == "Blink" else [(WINCE, 7.5)]
        if any(near(line, a, y) < wide for line, wide in lines):
            return 0x14
        return 0x62 if inside(SOCKET, a, y) else None
    angry = MOOD == "Angry"
    if inside(GLARE if angry else OPEN, a, y):
        if not angry and inside(SPARK, a, y):
            return 0xff
        if inside(PIN if angry else PUPIL, a, y):
            return 0x16
        return 0xe4 if y > 419 else 0xd8 if y > 396 else 0xb4
    return 0x14 if inside(SOCKET, a, y) else None


def head_colour(part, zone, p, n):
    x, y, d = p.x / K, 81 + (TOP - p.z) / K, MID + p.y / K
    a = abs(x)
    if part == "Bolt":
        return PALE if n.y < -.6 else BLACK
    if part == "Hood":
        if zone == 1:
            return BLACK
        if one_sided(part, n, zone) and inside(BOLT, x, y):
            return PALE
        if zone == 2:
            return CLOTH - 6
        tone = CLOTH + (8 if n.z > .55 else 4 if n.z > .2 else 0 if n.z > -.25 else -20)
        if n.y < -.3 and n.z > 0 and d < 1010:  # front of the hood: lighter panels beside a darker middle, light along the edge
            tone += 8 if 104 < a < 178 and y > 206 else -4 if y < 286 else 2
        elif n.z > -.25:  # side and back: light behind the opening, darker in steps toward the back
            tone += 12 if d < 1125 else 7 if d < 1210 else 0 if d < 1300 else -5
            if n.y > .3:  # back: a lighter panel down the middle, darker toward the fold
                tone += (10 if a < 72 else 1 if a < 134 else -4) - (7 if y > 385 else 3 if y > 330 else 0)
        elif n.z <= -.25:
            tone += 9 if d < 1190 and y < 545 else 4 if abs(n.x) > .3 else 0
        return tone
    if part.startswith("Ear"):
        return BLACK if zone == 3 else FUR + (16 if n.z > .4 else 4 if n.z > -.3 else -14)
    if part == "Nose":
        return 0x46 if n.z > .6 else BLACK
    if part == "Muzzle":
        if MOOD == "Angry":  # the snarl opens on both sides
            x = a
        x /= .965 if x > 60 else 1  # keeps the corner of the mouth off the jowl's edge
        if MOOD == "Angry" and a < 34 and 538 < y < 551:
            return 0x1c
        if y > 505 or a > 40:
            if inside(TUSK, x, y) or inside(TOOTH, x, y):
                return PALE + 10 if y < 532 else 0xd4
            if inside(MOUTH, x, y):
                return 0x1c
        if MOOD != "Angry" and near(LIPS, x, y) < 2.6 + 2.6 * min(1, (x + 49) / 45) and n.y < .1:
            return 0x26
        if 494 < y < 521 and a < 5.2 * (521 - y) / 27:
            return 0x26
        if n.z > .45:
            return PALE + 14
        return PALE + (12 if y < 506 else -8 if y < 546 else -34) - (14 if a > 122 else 0) - (12 if 508 < y < 546 and a < 30 else 0)
    # skull
    if d > 1066 or y > 575:
        return BLACK
    if n.y > -.35 and a > 178:
        return 0x54
    drawn = eye(a, y)
    if drawn is not None:
        return drawn
    if near(FOLD, a, y) < 3.4:
        return 0x38
    brim = 364 - a * .3  # the hood's shadow, lower in the middle
    if y < brim:
        return 0x20
    if y < brim + 30 - a * .02:
        return 0x60
    side = 0x40 if a > 170 else 0x1c if a > 152 else 0  # the cheek turns away into the hood
    hollow = 0x10 if y < 462 and near(SOCKET, a, y) < 13 else 0
    return (0x8a if y < 432 else 0x8e if y < 478 else 0x78 if y < 510 else 0x5e) - max(side, hollow)


def body_dense(part, n, zone):
    """The scythe is modelled larger than it is worn, so its texels are spread wider."""
    if part in ("Pole", "Ferrule", "Rivets", "Blade"):
        return BODY * .775
    return BODY * .45 if zone == 1 or part == "Arm.L" and n.y > .9 else BODY


def body_one_sided(part, n, zone):
    return part in ("Cape", "Clasp", "Pole", "Ferrule", "Rivets") or part.endswith(".R") and part.split(".")[0] in ("Fist", "Claws")


BODY = 84
HEM = [(-137, 557), (-110, 520), (-88, 575), (-45, 488), (0, 604), (42, 482), (84, 560), (107, 527), (138, 566)]
RIDGE = [(-.05, .99), (.088, 1.05), (.333, 1.123), (.641, 1.088), (.962, .958), (1.174, .821), (1.302, .645)]
EDGE = [(-.05, .99), (.088, .87), (.323, .977), (.602, .969), (.93, .888), (1.156, .784), (1.302, .645)]
LIT = dict(Hood=100, Bolt=100, Ear=100, Pole=0x4a, Ferrule=0x8e, Rivets=0xdc, Blade=0xf2, Claws=0xf6, FootClaws=0xf6, Clasp=0xee, Collar=0x5e, Cape=0x5e, Torso=0xdc)
FURRY = 0xa6
sheet = lambda p: (p.x / .002622, 44 + (TOP - p.z) / .002622, 820 + p.y / .00265)


def body_colour(part, zone, p, n):
    """The atlas below the hood: each part in the colour of its brightest facet, plus what is drawn on it."""
    kind = part.split(".")[0]
    tone = LIT.get(kind, FURRY)
    if kind == "Ferrule":
        return tone if p.z < .83 or p.z > 1.1 else tone - 22
    if kind == "Blade":  # a worn edge and a broad gleam
        if p.z < np.interp(p.y, *zip(*RIDGE)):  # silver at the cutting edge, fading toward the ridge
            return tone * (1 - .23 * min(1, near(EDGE, p.y, p.z) / .1))
        return tone if .37 < p.y < .47 or .51 < p.y < .54 else tone * .9  # a gleam where the blade bends
    if kind in LIT and kind not in ("Cape", "Torso", "Collar"):
        return tone
    x, y, d = sheet(p)
    if kind == "Cape":
        if zone == 1:
            return tone - (0 if y < 400 else 7 if y < 480 else 14)
        tone -= 0 if y < 420 else 5 if y < 480 else 11
        return tone + (0x24 - tone) * max(0, min(1, (17 - near(HEM, x, y)) / 9))  # the dark hem fades out, so its edge shows no steps
    if kind == "Torso":
        return tone - (12 if y < 356 else 0 if y < 412 else 5 if y < 440 else 0)
    if kind == "Collar":
        return tone
    if kind == "Leg":  # soft steps down the limb
        return tone - (12 if y < 480 else 0 if y < 541 else 10 if y < 580 else 16)
    if kind == "Foot":
        return tone - (12 if y < 616 else 0 if y < 668 else 10)
    if kind == "Arm":
        return tone - (14 if y < 350 else 6 if y < 372 else 0)
    return tone


def facet(part, zone, n, p):
    """The tone of one whole facet. It goes into the vertex colours, so its edges stay sharp."""
    kind, up = part.split(".")[0], n.z
    if kind == "Pole":
        return 0x4a if n.y < -.5 else 0x3e if n.x < 0 else 0x30
    if kind == "Ferrule":
        return 0x8e if n.y < -.5 or up > .5 else 0x78
    if kind == "Rivets":
        return 0xdc if up > .1 else 0xa0
    if kind == "Blade":
        k = sum(p.y > e for e in (.1, .35, .6, .95, 1.15))  # the light sits on the bend; the cutting bevel runs darker
        return (0xa8, 0xd6, 0xf2, 0xd4, 0xb8, 0xe6)[k] if up > 0 else (0x92, 0xb6, 0xe4, 0xbc, 0x98, 0xc8)[k]
    if kind in ("Claws", "FootClaws"):
        if part[:5] == "Claws":
            return 0xf6 if up > -.1 or n.x * p.x > 0 and n.y < 0 else 0xec if up > -.6 else 0xde
        return 0xf6 if up > .35 else 0xec if n.y < -.3 or n.x < 0 else 0xce if up > -.6 else 0xc0
    if kind == "Clasp":
        return 0xee if up > .4 else 0xc6 if n.y < -.5 else 0x90 if up > -.4 else 0x66
    x, y, d = sheet(p)
    if kind == "Hood":  # the front keeps its paint; the sides and back fall into panels
        return 100 if n.y < -.2 or zone else 100 if n.y > .5 and abs(x) < 45 else 80 if n.y > .3 else 90
    if kind == "Bolt":
        return 100
    if kind == "Ear":
        return 100 if n.y < .3 else 88
    if kind == "Collar":
        if zone == 1:
            return 0x1e
        return 0x5e if abs(x) > 60 and d < 870 else 0x4c if abs(x) > 40 and d < 870 else 0x54 if abs(x) > 40 else 0x4a
    if kind == "Cape":
        panel = abs(x) < 30 or 63 < abs(x) < 92
        if zone == 1:
            return 0x46 if panel else 0x32
        return (0x5e if panel else 0x4e) - (0 if y < 420 else 4)
    if kind == "Torso":
        if n.y < -.85 or n.y < -.4 and abs(x) < 14:
            return 0xdc if y < 440 else 0xb4 if y < 473 else 0x8c
        if n.y < -.2:
            return 0xb2 if y < 440 else 0x98 if y < 473 else 0x7c
        return 0x86 if n.y < .4 else 0x6c
    if kind == "Foot":
        return 0xa6 if up > .6 else 0x9a if up > .2 else 0x62 if n.y < -.4 else 0x6a if n.x > 0 or n.y > .5 else 0x56
    tone = 0xa6 if up > .45 else 0x98 if up > .1 else 0x84 if up > -.25 else 0x6c if up > -.6 else 0x5e
    if kind == "Leg":
        tone = (0x9c if n.y < -.4 else 0x84 if abs(n.x) > .5 or n.y < .4 else 0x72) - (0 if y < 540 else 14)
        if up > .2:
            tone += 10
    if kind == "Arm":  # the short faces at the joints must not read as dark rings
        tone = 0x98 if abs(n.dot(Vector((.66 if p.x > 0 else -.66, .15, -.73)))) > .75 else max(tone, 0x7c)
    if kind in ("Palm", "Digits", "Fist", "Thumb"):  # the raised hand turns its rest-pose underside to the light
        tone = max(tone, 0x98 if n.x * p.x < 0 and up < -.3 else 0x8e if n.x * p.x < 0 else 0x78)
    return tone


def tint(o):
    """Multiply the baked shade by each facet's tone."""
    linear = lambda v: ((v / 255 + .055) / 1.055) ** 2.4
    names, layer, zones = part_names(o), o.data.color_attributes["Shade"], o.data.attributes.get("Zone")
    for f in o.data.polygons:
        zone = zones.data[f.index].value if zones else 0
        k = min(1, linear(facet(names[f.index], zone, f.normal, f.center)) / linear(LIT.get(names[f.index].split(".")[0], FURRY)))
        for l in f.loop_indices:
            layer.data[l].color = [c * k for c in layer.data[l].color[:3]] + [1]


def paint(pieces, colour, image):
    grey = np.zeros((SIZE, SIZE)); done = np.zeros((SIZE, SIZE), bool)
    for p in pieces:
        o, mesh = p["o"], p["o"].data
        if "names" not in p:
            p["names"] = part_names(o)
        zones = mesh.attributes.get("Zone")
        layer = mesh.uv_layers["UV"].data
        px, py = p["place"]; w, h = p["size"]
        best = {}
        for i in p["faces"]:
            f = mesh.polygons[i]
            loops = list(f.loop_indices)
            for a, b, c in ((loops[0], loops[j], loops[j + 1]) for j in range(1, len(loops) - 1)):
                uv = [layer[l].uv * SIZE for l in (a, b, c)]
                co = [mesh.vertices[mesh.loops[l].vertex_index].co for l in (a, b, c)]
                area = (uv[1] - uv[0]).cross(uv[2] - uv[0])
                if abs(area) < 1e-6:
                    continue
                lo = [int(min(q[k] for q in uv)) - 2 for k in (0, 1)]; hi = [int(max(q[k] for q in uv)) + 3 for k in (0, 1)]
                for ty in range(max(py, lo[1]), min(py + h, hi[1])):
                    for tx in range(max(px, lo[0]), min(px + w, hi[0])):
                        def share(du, dv):
                            q = Vector((tx + du, ty + dv))
                            s, t = (uv[1] - q).cross(uv[2] - q) / area, (uv[2] - q).cross(uv[0] - q) / area
                            return s, t, 1 - s - t
                        out = min(share(.5, .5))
                        if out > best.get((tx, ty), (-9e9,))[0]:
                            best[tx, ty] = out, [sum((c * k for c, k in zip(co, share(du, dv))), Vector()) for du in STEPS for dv in STEPS], i
        for (tx, ty), (_, spot, i) in best.items():
            # a mean of 16 spots, so slanted lines step softly
            grey[ty, tx] = sum(colour(p["names"][i], zones.data[i].value if zones else 0, q, mesh.polygons[i].normal) for q in spot) / len(spot)
            if 0x40 < grey[ty, tx] < 0xc0:
                grey[ty, tx] += dab(tx, ty)
            done[ty, tx] = True
    g = np.clip(grey, 0, 255) / 255
    rgba = np.stack([g, g * .998, np.clip(g * .985 + .004, 0, 1), np.ones_like(g)], -1).astype(np.float32)
    image.scale(SIZE, SIZE) if tuple(image.size) != (SIZE, SIZE) else None
    image.pixels.foreach_set(rgba.ravel()); image.update()
    image.save()


def lift(o, parts, keep=.4):
    """Hand correction after the bake: pale parts keep only some of their shade, so they stay the brightest thing on the face."""
    names, layer = part_names(o), o.data.color_attributes["Shade"]
    for f in o.data.polygons:
        if names[f.index] in parts and (f.normal.z > -.45 or names[f.index].split(".")[0] in ("Claws", "Arm", "Palm", "Digits", "Fist", "Hood")):
            for l in f.loop_indices:
                layer.data[l].color = [1 - (1 - c) * keep for c in layer.data[l].color[:3]] + [1]


# object, parts, how much of the baked shade they keep
LIFTS = [("Head", ("Muzzle", "Head"), .4), ("Hood", ("Bolt",), 0), ("Hand.L", ("Claws.L",), 0), ("Hand.R", ("Claws.R",), .2), ("Body", ("Arm.L", "Arm.R"), 0), ("Body", ("FootClaws.L", "FootClaws.R"), .55), ("Clasp", ("Clasp",), .5), ("Body", ("Torso",), .75),
         ("Cape", ("Cape",), .55), ("Hood", ("Hood",), .6), ("Hand.L", ("Palm.L",), .5), ("Hand.L", ("Digits.L",), .7), ("Hand.R", ("Fist.R", "Digits.R", "Thumb.R", "Palm.R"), .55)]


def paint_moods(pieces):
    """The same layout once more for each expression."""
    global MOOD
    for MOOD in ("Blink", "Angry", "Hurt"):
        name = f"Orphanode{MOOD}.png"
        image = bpy.data.images.get(name) or bpy.data.images.new(name, SIZE, SIZE)
        image.filepath_raw, image.file_format, image.use_fake_user = "//textures/" + name, "PNG", True
        paint(pieces, head_colour, image)
    MOOD = ""


def paint_all():
    """Everything, in the live window: python paint.py's namespace, then paint_all()."""
    low = [bpy.data.objects[n] for n in ("Body", "Hand.L", "Hand.R", "Collar", "Cape", "Clasp", "Scythe")]
    top = [bpy.data.objects[n] for n in ("Hood", "Head")]
    paint(layout(low, body_dense, body_one_sided), body_colour, bpy.data.images["OrphanodeBody.png"])
    pieces = layout(top)
    paint(pieces, head_colour, bpy.data.images["Orphanode.png"])
    paint_moods(pieces)
    repo = next(p for p in Path(bpy.data.filepath).parents if (p / "scripts/character_shade.py").is_file())
    runpy.run_path(str(repo / "scripts/character_shade.py"))["bake"](alone=["Scythe"], strength=.85, dark=(.17, .17, .175))
    for name, parts, keep in LIFTS:
        lift(bpy.data.objects[name], parts, keep)
    for o in low + top[:1]:
        tint(o)
