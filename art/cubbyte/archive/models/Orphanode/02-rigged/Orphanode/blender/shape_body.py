"""Build the body, hands, cloak and clasp from corners read off the approved body sheet, and fit 01's rig to them.
Ran in the live window, the .blend is the source afterwards.

Corners are (out, down, deep): out in sheet pixels from the middle toward the character's left, down on the front view, deep on the side view.
"""
import bpy, bmesh
from math import cos, pi, radians, sin
from mathutils import Matrix, Vector

K, DEEP, TOP = .002622, .00265, 1.717


def B(out, down, deep):
    return Vector((out * K, (deep - 820) * DEEP, TOP - (down - 44) * K))


class Solid:
    def __init__(self):
        self.verts, self.faces, self.parts, self.weights, self.zones = [], [], [], [], []

    def add(self, part, points, faces, bone, zone=0, zones=None):
        """bone is a name, or a list with one {bone: weight} per point."""
        n = len(self.verts)
        self.verts += [Vector(p) for p in points]
        self.faces += [[n + i for i in f] for f in faces]
        self.parts += [part] * len(points)
        self.weights += [{bone: 1}] * len(points) if isinstance(bone, str) else list(bone)
        self.zones += zones or [zone] * len(faces)

    def twin(self, start=0):
        """Mirror everything from vertex `start` on, .L becomes .R."""
        n, m = len(self.verts), len(self.verts) - start
        flip = lambda s: s[:-2] + ".R" if s.endswith(".L") else s
        for i in range(start, n):
            v = self.verts[i]
            self.verts.append(Vector((-v.x, v.y, v.z)))
            self.parts.append(flip(self.parts[i]))
            self.weights.append({flip(b): w for b, w in self.weights[i].items()})
        for f, z in list(zip(self.faces, self.zones)):
            if min(f) >= start:
                self.faces.append([i + m for i in reversed(f)])
                self.zones.append(z)

    def write(self, name):
        rig = bpy.data.objects["Rig"]
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(self.verts, [], self.faces)
        b = bmesh.new(); b.from_mesh(mesh)
        z = b.faces.layers.int.new("Zone")
        for f, k in zip(list(b.faces), self.zones):
            f[z] = k
        bmesh.ops.recalc_face_normals(b, faces=b.faces)
        open_edges = sum(len(e.link_faces) != 2 for e in b.edges)
        b.to_mesh(mesh); b.free()
        o = bpy.data.objects.get(name)
        if o:
            old, o.data = o.data, mesh
            o.vertex_groups.clear()
            if not old.users:
                bpy.data.meshes.remove(old)
        else:
            o = bpy.data.objects.new(name, mesh)
            bpy.context.scene.collection.objects.link(o)
        o.parent, o.parent_type = rig, "OBJECT"
        o.matrix_parent_inverse, o.matrix_basis = Matrix(), Matrix()
        if not any(m.type == "ARMATURE" for m in o.modifiers):
            o.modifiers.new("Armature", "ARMATURE").object = rig
        for i, w in enumerate(self.weights):
            for bone, k in w.items():
                (o.vertex_groups.get(bone) or o.vertex_groups.new(name=bone)).add([i], k, "REPLACE")
        for part in dict.fromkeys(self.parts):
            o.vertex_groups.new(name="Part " + part).add([i for i, p in enumerate(self.parts) if p == part], 1, "REPLACE")
        print(name, "tris", sum(len(p.vertices) - 2 for p in mesh.polygons), "open edges", open_edges)
        return o


def loft(rings, caps=(True, True)):
    n = len(rings[0])
    faces = [[r * n + i, r * n + (i + 1) % n, (r + 1) * n + (i + 1) % n, (r + 1) * n + i] for r in range(len(rings) - 1) for i in range(n)]
    if caps[0]:
        faces.append(list(range(n))[::-1])
    if caps[1]:
        faces.append([(len(rings) - 1) * n + i for i in range(n)])
    return [p for r in rings for p in r], faces


def frame(axis, side):
    a = Vector(axis).normalized()
    s = (Vector(side) - a * Vector(side).dot(a)).normalized()
    return a, s, a.cross(s)


KEEL = (-.5, .8), (.5, .8), (1, -.05), (0, -.95), (-1, -.05)  # a ridge along the palm side


def claw(solid, part, root, tip, wide, high, up, bone, sink=.12, full=.3, flat=False, keel=False):
    """A four-sided spike with a bend: narrow on top, wide below. flat puts the wide side on the floor."""
    a, u, s = frame(tip - root, up)
    base = root - a * (tip - root).length * sink
    shape = [(-.55, .6), (.55, .6), (1, -.75), (-1, -.75)] if flat else [(-.5, .65), (.5, .65), (.95, -.65), (-.95, -.65)]
    if keel:
        shape = KEEL
    low = [base + s * x * wide * K * .72 + u * y * high * K * .8 for x, y in shape]
    n = len(shape)
    mid = [root + a * (tip - root).length * full + s * x * wide * K + u * y * high * K for x, y in shape]
    faces = loft([low, mid], (True, False))[1] + [[n + i, n + (i + 1) % n, 2 * n] for i in range(n)]
    solid.add(part, low + mid + [tip], faces, bone)


# --- joints, on the character's left -------------------------------------------------
JOINT = dict(
    shoulder=B(70, 332, 848), elbow=B(118, 372, 852), wrist=B(156, 408, 860), knuckle=B(180, 456, 868), fingers=B(204, 516, 874),
    hip=B(38, 470, 822), knee=B(50, 540, 806), ankle=B(57, 610, 820), toe=B(76, 676, 762))
FAN = Vector((.63 * K, .78 * DEEP, 0)).normalized()  # the digits spread from inside-front to outside-back


def slab(at, wide, thick, shift=0):
    """Six corners across the hand: two broad faces with a ridge line at each end."""
    a, f, n = frame(JOINT["knuckle"] - JOINT["wrist"], FAN)
    c = at + f * shift * K
    return [c + (f * x * wide + n * y * thick) * K for x, y in ((-1, 0), (-.55, -1), (.55, -1), (1, 0), (.55, 1), (-.55, 1))]


WRIST = 33, 27


def body():
    s = Solid()
    rows = [(320, 24, 800, 852), (352, 33, 790, 862), (396, 53, 779, 869), (438, 57, 773, 871), (472, 47, 784, 866), (496, 24, 806, 850)]
    rings = []
    for y, w, front, back in rows:
        d = back - front
        half = [(.5 * w, y, front), (.9 * w, y, front + .3 * d), (w, y, front + .62 * d), (.62 * w, y, back)]
        rings.append([B(*p) for p in half] + [B(-x, h, z) for x, h, z in reversed(half)])
    p, f = loft(rings)
    use = [{"Chest": 1}, {"Chest": 1}, {"Chest": .5, "Spine": .5}, {"Spine": 1}, {"Pelvis": 1}, {"Pelvis": 1}]
    s.add("Torso", p, f, [w for w in use for _ in range(8)])
    start = len(s.verts)

    def leg_ring(y, mid, half, front, back):
        d = back - front
        return [B(*q) for q in [(mid - .5 * half, y, front), (mid + .5 * half, y, front), (mid + half, y, front + .5 * d),
                                (mid + .5 * half, y, back), (mid - .5 * half, y, back), (mid - half, y, front + .5 * d)]]
    s.add("Leg.L", *loft([leg_ring(458, 32, 24, 796, 852), leg_ring(501, 44, 30, 784, 845), leg_ring(537, 50, 39, 763, 837), leg_ring(567, 52, 26, 780, 835)]), "Thigh.L")
    s.add("Leg.L", *loft([leg_ring(536, 50, 22, 780, 830), leg_ring(557, 51, 26, 779, 834), leg_ring(604, 57, 23.5, 797, 845), leg_ring(628, 60, 19, 802, 840)]), "Shin.L")
    top = [(45, 605, 797), (69, 605, 797), (81.5, 605, 821), (69, 605, 846), (45, 605, 846), (32.5, 605, 821)]
    mid = [(46, 637, 754), (110, 641, 784), (125, 650, 806), (112, 649, 861), (21, 649, 864), (20, 649, 790)]
    low = [(48, 698, 746), (112, 698, 778), (126, 698, 808), (112, 698, 861), (21, 698, 864), (20, 698, 792)]
    s.add("Foot.L", *loft([[B(*q) for q in r] for r in (top, mid, low)]), "Foot.L")
    for root, tip in (((40, 672, 752), (46, 698, 699)), ((74, 672, 768), (92, 698, 717)), ((106, 673, 786), (138, 698, 744))):
        claw(s, "FootClaws.L", B(*root), B(*tip), 18, 24, (0, 0, 1), "Foot.L", full=.3, flat=True)
    j = JOINT
    reach = lambda a, b, by: b + (b - a).normalized() * by * K
    s.add("Arm.L", *loft([slab(reach(j["elbow"], j["shoulder"], 8), 18, 18), slab(j["elbow"], 23, 22), slab(reach(j["shoulder"], j["elbow"], 9), 16, 15)]), "UpperArm.L")
    line = lambda t: j["elbow"].lerp(j["wrist"], t)
    s.add("Arm.L", *loft([slab(line(-.2), 14, 14), slab(line(.2), 24.5, 22.5), slab(j["wrist"], *WRIST), slab(line(1.3), 24, 18)]), "Forearm.L")
    s.twin(start)
    return s.write("Body")


def open_hand():
    s = Solid()
    j = JOINT
    axis = j["knuckle"] - j["wrist"]
    a, f, n = frame(axis, FAN)

    s.add("Palm.L", *loft([slab(j["wrist"] - a * 3 * K, WRIST[0] - 1, WRIST[1] - 1), slab(j["wrist"] + a * 26 * K, 55, 35), slab(j["knuckle"], 60, 33), slab(j["knuckle"] + a * 13 * K, 48, 21)]), "Hand.L")
    # the thumb leaves the front edge of the palm near the wrist, and leans toward the palm side
    base = j["wrist"] + (a * 24 - f * 24 - n * 4) * K
    joint = base + (-f * 60 - a * 2 - n * 12) * K
    point = joint + (-f * 46 + a * 24 - n * 22) * K
    d, up, across = frame(joint - base, n)
    s.add("Digits.L", *loft([[at + (across * x + up * y) * w * K for x, y in KEEL] for at, w in ((base, 30), (joint, 22))]), "Hand.L")
    claw(s, "Claws.L", joint, point, 22, 21, n, "Hand.L", .16, .2, keel=True)
    for root, end, tip, w in (((152, 456, 838), (156, 508, 838), (160, 568, 842), 20), ((184, 458, 868), (197, 509, 875), (202, 578, 880), 23), ((210, 444, 896), (227, 491, 914), (232, 550, 922), 20)):
        root, end, tip = B(*root), B(*end), B(*tip)
        d, up, across = frame(tip - root, n)  # the same corners as the claw, so it grows out of its digit
        s.add("Digits.L", *loft([[at + (across * x + up * y) * w * k * K for x, y in KEEL] for at, k in ((root - d * 14 * K, 1.42), (end, 1.0))]), "Fingers.L")
        claw(s, "Claws.L", end, tip, w * 1.02, w * 1.02, n, "Fingers.L", .16, .16, keel=True)
    return s.write("Hand.L")


def grip_frame():
    """Pole axis p, u across the pole toward the claw tips, v out of the palm, and the middle of the grip. Right hand at rest."""
    m = lambda v: Vector((-v.x, v.y, v.z))
    wrist, knuckle = m(JOINT["wrist"]), m(JOINT["knuckle"])
    a, p, b = frame(knuckle - wrist, (-1, 0, 1))
    # the forearm comes from behind the pole and carries on into the palm
    u, v = -.5 * a - .866 * b, .866 * a - .5 * b
    return p, u, v, wrist + a * 34 * K + (u * 8 + v * 20) * K


def fist(radius):
    """One block around the pole. Three claws close over its front and end at its far edge."""
    s = Solid()
    p, u, v, c = grip_frame()
    r = radius / K
    section = [(0, 0), (-r - 9, r + 17), (-r - 30, r + 11), (-r - 38, -14), (-r - 18, -r - 21), (r + 6, -r - 20), (r + 13, -8)]
    rings = []
    for along, k in ((-46, .74), (-29, 1), (29, 1), (46, .74)):
        middle = Vector((-14, -6))
        rings.append([c + (p * along + u * (middle.x + (x - middle.x) * k if (x, y) != (0, 0) else 0) + v * (middle.y + (y - middle.y) * k if (x, y) != (0, 0) else 0)) * K for x, y in section])
    s.add("Fist.R", *loft(rings), "Hand.R")
    m = lambda q: Vector((-q.x, q.y, q.z))
    w, a = JOINT["wrist"], (JOINT["knuckle"] - JOINT["wrist"]).normalized()
    s.add("Fist.R", *loft([[m(q) for q in ring] for ring in (slab(w - a * 3 * K, WRIST[0] - 1, WRIST[1] - 1), slab(w + a * 24 * K, 44, 32))]), "Hand.R")
    for along in (28, 0, -28):
        root = c + (p * along + u * (-r - 13) + v * (r + 11)) * K
        tip = c + (p * (along - 7) + u * (r + 1) + v * (r + 5)) * K
        knuckle = c + (p * along + u * (-r - 29) + v * (r + 3)) * K  # the finger bends over the edge of the fist
        s.add("Fist.R", *loft([[at + (p * x * 13.5 + v * y * 12) * K for x, y in ((-.7, 1), (.7, 1), (1, -1), (-1, -1))] for at in (knuckle, root + u * 3 * K)]), "Fingers.R")
        claw(s, "Claws.R", root, tip, 16, 14, v, "Fingers.R", .1, .34)
    # the thumb comes round the other side of the pole and closes over it above the fingers
    spots = [c + (p * x + u * y + v * z) * K for x, y, z in ((30, r + 4, -10), (48, r + 17, r - 4), (56, r + 4, r + 15), (64, -r - 22, r + 13))]
    turns = (v, (v - u).normalized(), -u)
    s.add("Fist.R", *loft([[at + (p * x * w + p.cross(t) * y * w * .85) * K for x, y in ((-.7, 1), (.7, 1), (1, -1), (-1, -1))]
                           for at, t, w in zip(spots, turns, (17, 16, 15.5))]), "Hand.R")
    claw(s, "Claws.R", spots[2], spots[3], 14, 12, v, "Hand.R", .1, .34)
    return s.write("Hand.R")


def collar():
    s = Solid()
    low = [(12, 345, 784), (56, 338, 792), (104, 331, 836), (114, 336, 868), (98, 335, 918), (42, 346, 946), (0, 353, 951)]
    top = [(10, 302, 792), (44, 297, 802), (72, 294, 840), (78, 294, 868), (60, 294, 904), (28, 294, 922), (0, 294, 925)]
    under = [(x * .55, 334, 838 + (z - 838) * .5) for x, y, z in low]
    ring = lambda half: [B(*q) for q in half] + [B(-x, y, z) for x, y, z in reversed(half[:-1])]
    p, f = loft([ring(top), ring(low), ring(under)])
    n = 13
    zones = [0] * n + [1] * n + [1, 1]
    use = []
    for r in range(3):
        half = [{"Chest": 1}, {"Chest": 1}] + ([{"Chest": .45, "UpperArm.L": .55}, {"Chest": .4, "UpperArm.L": .6}, {"Chest": .7, "UpperArm.L": .3}] if r == 1 else [{"Chest": 1}] * 3) + [{"Chest": 1}] * 2
        use += half + [{b.replace(".L", ".R"): w for b, w in h.items()} for h in reversed(half[:-1])]
    s.add("Collar", p, f, use, zones=zones)
    return s.write("Collar")


def cape():
    """One thin sheet with five torn teeth of uneven length. Its folds are pleats in the mesh."""
    s = Solid()
    # out, how far the pleat stands off, where the hem ends, how far the tip swings back
    columns = [(-137, 0, 557, 0), (-110, 5, 520, 0), (-88, 0, 575, 24), (-47, -7, 488, 0), (0, 3, 604, -36), (44, -7, 482, 0), (84, 0, 560, 24), (107, 5, 527, 0), (138, 0, 566, 0)]
    outer, inner, use = [], [], []
    for out, pleat, hem, back in columns:
        t = abs(out) / 138
        bulge = lambda y: 944 + (y - 345) * .21 - t * t * (58 + (y - 345) * .2) + pleat * (y - 345) / 150
        for level, y in enumerate((322, 435, hem)):
            wide = (.68, .84, 1 if hem > 500 else .95)[level]
            deep = bulge(y) + back * (level == 2) if level else 905 - t * t * 40
            outer.append(B(out * wide, y, deep)); inner.append(B(out * wide * .985, y - (1 if level == 2 else 0), deep - 5))
            low = (0, .45, 1)[level]
            mid, sidew = 1 - min(1, t * 1.25), min(1, t * 1.25)
            end = ".L" if out > 0 else ".R"
            w = {}
            if level == 0:
                w["Chest"] = 1
            else:
                for bone, k in (("CapeLow", low * mid), ("CapeTop", (1 - low) * mid), ("CapeLow" + end, low * sidew), ("CapeTop" + end, (1 - low) * sidew)):
                    if k > .001:
                        w[bone] = k
            use.append(w)
    n, m = len(columns), 3
    faces, zones = [], []
    at = lambda c, l, side: side * n * m + c * m + l
    for c in range(n - 1):
        for l in range(m - 1):
            faces.append([at(c, l, 0), at(c + 1, l, 0), at(c + 1, l + 1, 0), at(c, l + 1, 0)]); zones.append(0)
            faces.append([at(c, l, 1), at(c, l + 1, 1), at(c + 1, l + 1, 1), at(c + 1, l, 1)]); zones.append(1)
        for l in (0, m - 1):
            faces.append([at(c, l, 0), at(c, l, 1), at(c + 1, l, 1), at(c + 1, l, 0)]); zones.append(1)
    for c in (0, n - 1):
        for l in range(m - 1):
            faces.append([at(c, l, 0), at(c, l + 1, 0), at(c, l + 1, 1), at(c, l, 1)]); zones.append(1)
    s.add("Cape", outer + inner, faces, use + use, zones=zones)
    return s.write("Cape")


def clasp():
    """Two linked rings lying on the collar. Each leans the other way, so one crosses in front above and behind below."""
    s = Solid()
    for sign in (1, -1):
        c, yaw, lean = B(14.5 * sign, 335, 779), radians(10 * sign), radians(19 * sign)
        x, y = Vector((cos(yaw), sin(yaw), 0)), Vector((-sin(yaw), cos(yaw), 0))
        up = Vector((0, 0, cos(lean))) - y * sin(lean)
        y = up.cross(x)
        rings = []
        for i in range(8):
            a = 2 * pi * (i + .5) / 8
            d = x * cos(a) + up * sin(a)
            rings.append([c + d * 24 * K + y * 2 * K, c + d * 18.5 * K - y * 4 * K, c + d * 14 * K + y * 2 * K])
        points = [p for r in rings for p in r]
        faces = [[i * 3 + k, i * 3 + (k + 1) % 3, ((i + 1) % 8) * 3 + (k + 1) % 3, ((i + 1) % 8) * 3 + k] for i in range(8) for k in range(3)]
        s.add("Clasp", points, faces, "Chest")
    return s.write("Clasp")


def fit_rig():
    """Move 01's joints into the new shape. Names and hierarchy stay."""
    rig = bpy.data.objects["Rig"]
    bpy.context.view_layer.objects.active = rig
    for o in bpy.context.selected_objects:
        o.select_set(False)
    rig.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    e, j = rig.data.edit_bones, JOINT
    mid = lambda y, d: B(0, y, d)
    line = {"Pelvis": (mid(470, 822), mid(440, 822)), "Spine": (mid(440, 822), mid(400, 824)), "Chest": (mid(400, 824), mid(322, 832)),
            "Neck": (mid(322, 832), mid(296, 838)), "Head": (mid(296, 838), mid(60, 838))}
    for a, b, name in (("shoulder", "elbow", "UpperArm"), ("elbow", "wrist", "Forearm"), ("wrist", "knuckle", "Hand"), ("knuckle", "fingers", "Fingers"),
                       ("hip", "knee", "Thigh"), ("knee", "ankle", "Shin"), ("ankle", "toe", "Foot")):
        line[name + ".L"] = j[a], j[b]
    for name, out in (("", 0), (".L", 1)):
        t = [B(out * 80, 330, 925), B(out * 100, 430, 950 - out * 14), B(out * 125, 555, 978 - out * 40)]
        line["CapeTop" + name], line["CapeLow" + name] = (t[0], t[1]), (t[1], t[2])
    for name, (h, t) in list(line.items()):
        if name.endswith(".L"):
            line[name[:-2] + ".R"] = tuple(Vector((-q.x, q.y, q.z)) for q in (h, t))
    p, u, v, c = grip_frame()
    line["Grip.R"] = c, c + p * .2
    for name, (h, t) in line.items():
        e[name].use_connect = False
        e[name].head, e[name].tail = h, t
    # Grip.R: its z axis points out of the palm, so the prop keeps its facing
    e["Grip.R"].align_roll(v)
    bpy.ops.object.mode_set(mode="OBJECT")
    bpy.context.view_layer.update()
