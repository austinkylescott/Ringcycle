"""Lay out the UVs and paint Bearchive's four 128 x 128 atlases: a body and a gear atlas for each bear.

Runs inside Blender on the open Bearchive.blend:
  exec(compile(open(r"PACKAGE/blender/paint.py").read(), "paint", "exec"))
Face, muzzle and belly are unrolled and painted in place. Every other face takes a patch of a small tile, in one of three tones by the way it faces.
The colours follow the official illustration."""
import bpy
import numpy as np
from pathlib import Path
from mathutils import Vector

HERE = Path(bpy.data.filepath).parent
SIZE = 128
C = {k: tuple(int(v[i:i + 2], 16) for i in (0, 2, 4)) for k, v in dict(
    ink="0b0d0a", white="ffffff", sclera="e8efe2", tooth="ffffff", line="3a2a1c", gum="5c161b", tongue="f36a60", nose="121212", gloss="8c8c8c",
    claw="fbfbf8", clawdark="c3c6c8", ear="10160d",
    leather="a5602a", leatherdark="7a421a", leatherlight="c47a3a", stitch="e0a868", wood="c07a30", wooddark="8e5320", grip="5e3416",
    steel="b4b8be", steeldark="70757d", steellight="e6e9ec", hole="2a1a10", string="efe6cf", feather="f2efe6", featherdark="b9b4a8",
    leaf="5fa516", leafdark="3c7610", leaflight="8fcf2a", glass="cfe4e6", glassdark="8fb0b4", liquid="4fd01a", liquiddark="2c9a10", liquidlight="b4f54a", cork="b8793c", corkdark="8a5626",
).items()}
BEARS = dict(
    Archer=dict(D=88, light="52a932", mid="3f8f2a", dark="2a6a1f", bone="f7ddb0", bonedark="d9b581", iris="8fe01e", irisdark="3f9a10", irislight="d2ff5a"),
    Herbalist=dict(D=100, light="b0ee6c", mid="97dc55", dark="70b840", bone="fbe6c2", bonedark="dfc08d", iris="7fdc1c", irisdark="3c9410", irislight="ccff5c",
                   clothlight="c4d61c", cloth="a6bc12", clothdark="76880e", inside="39450a"))
KEY = dict(K="ink", F="light", I="iris", D="irisdark", L="irislight", P="ink", W="white", w="sclera", T="tooth", G="gum", R="tongue", N="line")

# The left eye seen from the front, inner corner on the left. `at` is its first column from the middle and its first row.
STERN = """
..................KKKKK...
..............KKKKKKKKKK..
...........KKKKKKKKKKKKKK.
........KKKKKKKKKKKKKKKKKK
......KKKKKKKKKWWKKKKKKKKK
....KKKKKKKKKKWWWWDKKKKKKK
..KKKKKKKKKKKKWWWWIwKKKKKK
.KKKKKKKKKDKKKKWWDIwwKKKKK
KKKKKKKKKKIDKKKKKDIwwKKKK.
.KKKKKKKKKLIDKKKDILwwKKKK.
...KKKKKKKLLIDDDILwwKKKK..
.....KKKKKKLLLILLwwKKKK...
........KKKKKLLLwwKKKK....
...........KKKKKKKKK......
"""
KIND = """
........KKKKKK........
......KKKKKKKKKK......
.....KKKKKKKKKKKKK....
....KKKKKKWWKKKKKKK...
...KKKKKKWWWWKKKKKKK..
...KKKKKKWWWWKKKKKKK..
..KKKKKKKKWWKKDKKKKKK.
..KKKKKDKKKKKKIDKKKKK.
.KKKKKKIDKKKKDIIKKKKKK
.KKKKKKLIDKKKDILKKKKKK
KKKKKKKLLIDDDILLKKKKKK
KKKKKKKKLLIIILLKKKKKKK
KKKKKKKKKLLLLLKKKKKKK.
.KKKKKKKKKKKKKKKKKK...
....KKKKKKKKKKKK......
"""
# The open smile, left half from the middle outward
SMILE = """
......................KK..
....................KKKK..
..................KKKK....
K..............KKKKK......
K..........KKKKKKK........
KKK...KKKKKKKTTKK.........
KKKKKKKKGGGGTTK...........
GGGGGGGGGGGGTK............
GGGGGGGGGGGKK.............
RRRRRRGGGGKK..............
RRRRRRRGGKK...............
RRRRRRRKKK................
KKKKKKKK..................
"""
# Bared teeth, and a cry, left halves from the middle outward
SNARL = """
K......................
K......................
K....KKKKKKKKKK........
KKKKKKTTKTTKTTKKK......
TTKTTKTTKTTKTTKTTKK....
TTKTTKTTKTTKTTKTTTKK...
KKKKKKKKKKKKKKKKTTKK...
GGGGGGGGGGGGGGGKKTK....
TKTTKTTKTTKTTKTTKKK....
TKTTKTTKTTKTTKTTK......
KKKKKKKKKKKKKKKK.......
"""
CRY = """
K................
K................
K................
KKKKKKKKK........
GGGGGGTTKK.......
GGGGGGGTGKK......
GGGGGGGGGGKK.....
GRRRRGGGGGGK.....
RRRRRRRGGGGK.....
RRRRRRRRGGKK.....
KKKKKKKKKKK......
"""


def shut(eye, line):
    """The black patch with the lids closed, drawn as a line in the colour of the fur."""
    rows = [["." if c == "." else "K" for c in r] for r in eye.strip("\n").split("\n")]
    for x, y in line:
        rows[y][x] = rows[y + 1][x] = "F"
    return "\n".join(map("".join, rows))


def lowered(eye, lid):
    """The upper lid pulled down to the row `lid(column)`."""
    rows = eye.strip("\n").split("\n")
    return "\n".join("".join("K" if c != "." and y < lid(x) else c for x, c in enumerate(r)) for y, r in enumerate(rows))


def squint(x, y):
    """Lids pressed together, pointing at the nose."""
    return [(x + abs(d) * 2 + k, y + d) for d in range(-3, 4) for k in (0, 1)]


FACES = {
    "Archer": {"": STERN, "Blink": shut(STERN, [(9, 9), (10, 10), (11, 10), (12, 11), (13, 11), (14, 11), (15, 11), (16, 11), (17, 10), (18, 9), (19, 8)]),
               "Angry": lowered(STERN, lambda x: 8.6 - .12 * x), "Hurt": shut(STERN, squint(10, 8))},
    "Herbalist": {"": (KIND, SMILE), "Blink": (shut(KIND, [(6, 9), (7, 10), (8, 11), (9, 11), (10, 11), (11, 11), (12, 11), (13, 11), (14, 10), (15, 9)]), SMILE),
                  "Angry": (lowered(KIND, lambda x: 11 - .38 * x), SNARL), "Hurt": (shut(KIND, squint(6, 8)), CRY)}}
EYE_AT = dict(Archer=(1, 24), Herbalist=(3, 19))

rng = np.random.default_rng(7)


def rgb(who, key):
    v = BEARS[who].get(key)
    return np.array([int(v[i:i + 2], 16) for i in (0, 2, 4)] if isinstance(v, str) else C[key], float)


def grain(h, w, soft=.04, fine=.015):
    """Blocky tone changes, as in a small hand-made texture."""
    blocks = np.kron(rng.uniform(-1, 1, (h // 3 + 1, w // 4 + 1)), np.ones((3, 4)))[:h, :w]
    return 1 + soft * blocks + fine * rng.uniform(-1, 1, (h, w))


def fill(img, box, colour, soft=.04, fine=.015, fall=0.):
    """`fall` darkens the tile from top to bottom."""
    x, y, w, h = box
    shade = np.linspace(1 + fall / 2, 1 - fall / 2, h)[:, None]
    img[y:y + h, x:x + w] = np.clip(colour * (grain(h, w, soft, fine) * shade)[..., None], 0, 255)


def grid(text):
    return text.strip("\n").split("\n")


def stamp(img, who, col, row, rows, step=1):
    for r, line in enumerate(rows):
        for c, k in enumerate(line):
            if k in KEY:
                img[row + r, col + c * step] = rgb(who, KEY[k])


def inside(box, poly):
    x, y = np.meshgrid(np.arange(box[2]) + .5, np.arange(box[3]) + .5)
    hit = np.zeros(x.shape, bool)
    q = np.array(poly, float)
    for (ax, ay), (bx, by) in zip(q, np.roll(q, 1, 0)):
        if ay != by:
            hit ^= ((ay > y) != (by > y)) & (x < (bx - ax) * (y - ay) / (by - ay) + ax)
    return hit


def shape(img, box, poly, colour):
    img[box[1]:box[1] + box[3], box[0]:box[0] + box[2]][inside(box, poly)] = colour


def path(img, box, points, colour):
    for (ax, ay), (bx, by) in zip(points, points[1:]):
        n = int(max(abs(bx - ax), abs(by - ay))) + 1
        for t in np.linspace(0, 1, n):
            img[box[1] + int(round(ay + (by - ay) * t)), box[0] + int(round(ax + (bx - ax) * t))] = colour


# ---- where things lie, in texels: x, y, width, height
FACE, MUZZLE, BELLY, BELLY_D = (0, 0, 100, 61), (0, 61, 100, 35), (0, 97, 55, 30), 50
BT = dict(light=(55, 96, 24, 32), mid=(79, 96, 25, 32), dark=(104, 96, 24, 32), ear=(100, 0, 28, 16), nose=(100, 16, 28, 14),
          claw=(100, 30, 14, 10), toe=(100, 40, 14, 10), clawdark=(114, 30, 14, 20), bone=(100, 50, 28, 22), bonedark=(100, 72, 28, 24))
GT = dict(
    Archer=dict(strap=(0, 0, 60, 10), strapdark=(0, 10, 60, 10), pouch=(0, 20, 24, 24), pouchdark=(24, 20, 24, 24), buckle=(60, 0, 20, 20), ring=(80, 0, 20, 20),
                steel=(100, 0, 28, 12), steeldark=(100, 12, 28, 8), quiver=(48, 20, 14, 44), quiverdark=(62, 20, 14, 44), rim=(76, 20, 16, 16), hole=(92, 20, 8, 8),
                arrow=(100, 20, 6, 30), feather=(106, 20, 12, 14), string=(118, 20, 6, 60), sleeve=(76, 36, 20, 14), wood=(0, 44, 24, 14), wooddark=(24, 44, 24, 14), grip=(0, 58, 24, 14)),
    Herbalist=dict(clothlight=(0, 0, 40, 40), cloth=(40, 0, 40, 40), clothdark=(80, 0, 40, 40), inside=(0, 40, 24, 24), strap=(24, 40, 60, 10), strapdark=(24, 50, 60, 10),
                   clasp=(84, 40, 20, 20), ring=(104, 40, 20, 20), satchel=(0, 64, 40, 28), pouch=(40, 64, 24, 24), pouchdark=(64, 64, 24, 24), hole=(88, 64, 8, 8),
                   steel=(96, 64, 20, 8), leaf=(100, 74, 14, 20), leafdark=(114, 74, 14, 20), liquid=(0, 92, 16, 14), shine=(16, 92, 16, 14), glass=(32, 92, 16, 14), neck=(48, 92, 12, 8),
                   cork=(60, 92, 12, 10), base=(72, 92, 16, 10)))


class Bear:
    """The unrolled charts of one body. A ring's front corner and side corner share a height, so the side is laid out beside the front."""

    def __init__(self, who):
        self.who, self.D = who, BEARS[who]["D"]
        self.o = bpy.data.objects[who + "Body"]
        self.rings = {part: self.corners(part) for part in ("Torso", "Head")}
        z = sorted(self.rings["Head"])
        side = [Vector((self.rings["Head"][k].y, k)) for k in z]
        self.height = {k: k for k in z[:3]}          # above the brow, heights follow the slope of the forehead
        for k in range(3, len(z)):
            self.height[z[k]] = self.height[z[k - 1]] + (side[k] - side[k - 1]).length
        self.top = self.height[z[-1]]
        self.squeeze = min(1, (FACE[3] - .8) / (self.top - z[0]) / self.D)
        m = [v.co for v in self.o.data.vertices if self.within(v, "Part Muzzle")]
        self.tip, self.muzzle_top = min(p.y for p in m), max(p.z for p in m)
        self.torso_top = max(self.rings["Torso"])

    def within(self, v, name):
        g = self.o.vertex_groups[name].index
        return any(q.group == g for q in v.groups)

    def corners(self, part):
        rings = {}
        for v in self.o.data.vertices:
            if self.within(v, "Part " + part) and v.co.y < -.05 and v.co.x > 1e-4:
                z = round(v.co.z, 3)
                if z not in rings or v.co.x < rings[z].x:
                    rings[z] = v.co.copy()
        return rings

    def across(self, p, part):
        s = 0 if abs(p.x) < 1e-4 else 1 if p.x > 0 else -1
        if p.y < -.05:
            return p.x
        k = self.rings[part][round(p.z, 3)]
        return s * (k.x + ((abs(p.x) - k.x) ** 2 + (p.y - k.y) ** 2) ** .5)

    def face(self, x, z):
        return 50 + x * self.D, .3 + (self.top - z) * self.D * self.squeeze

    def face_uv(self, p):
        u, v = self.face(self.across(p, "Head"), self.height[round(p.z, 3)])
        return FACE[0] + min(max(u, .4), FACE[2] - .4), FACE[1] + v

    def muzzle(self, u, z):
        return 50 + u * self.D, .5 + (self.muzzle_top - z) * self.D

    def muzzle_uv(self, p):
        s = 0 if abs(p.x) < 1e-4 else 1 if p.x > 0 else -1
        u, v = self.muzzle(p.x + s * (p.y - self.tip) * .95, p.z)
        return MUZZLE[0] + u, MUZZLE[1] + v

    def belly(self, x, z):
        """Lying on its side, and one half for both: the belly is the same left and right."""
        return .5 + (self.torso_top - z) * BELLY_D, .5 + abs(x) * BELLY_D

    def belly_uv(self, p):
        u, v = self.belly(self.across(p, "Torso"), p.z)
        return BELLY[0] + u, BELLY[1] + v


def patch(me, f, box, seed, density):
    """Square texels on the plane of the face, anywhere in the tile."""
    n = f.normal
    up = Vector((0, 0, 1)) if abs(n.z) < .9 else Vector((0, 1, 0))
    right = up.cross(n).normalized()
    up = n.cross(right)
    q = np.array([[me.vertices[i].co @ right, -(me.vertices[i].co @ up)] for i in f.vertices]) * density
    q -= q.min(0)
    room = np.array([box[2] - 1, box[3] - 1], float)
    q *= min(1, *(room / np.maximum(q.max(0), 1e-6)))
    free = room - q.max(0)
    return q + np.array(box[:2]) + .5 + np.random.default_rng(seed).uniform(0, 1, 2) * free


def fit(me, f, box, up=(0, 0, 1), turn=0):
    """The face stretched over the whole tile, its own up direction upward."""
    n = f.normal
    up = Vector(up)
    right = up.cross(n).normalized()
    up = n.cross(right)
    q = np.array([[me.vertices[i].co @ right, -(me.vertices[i].co @ up)] for i in f.vertices])
    q = (q - q.min(0)) / np.maximum(q.max(0) - q.min(0), 1e-6)
    return q * (box[2] - 1, box[3] - 1) + np.array(box[:2]) + .5


def along(me, f, box, axis, length=None):
    """The face's length along `axis` lies along the tile's width, its other direction fills the height."""
    axis = Vector(axis)
    axis = (axis - f.normal * axis.dot(f.normal)).normalized()
    side = f.normal.cross(axis)
    q = np.array([[me.vertices[i].co @ axis, me.vertices[i].co @ side] for i in f.vertices])
    q = q - q.min(0)
    q[:, 1] /= max(q[:, 1].max(), 1e-6)
    q[:, 0] = q[:, 0] / max(q[:, 0].max(), 1e-6) if length is None else np.minimum(q[:, 0] * length, box[2] - 1) / (box[2] - 1)
    return q * (box[2] - 1, box[3] - 1) + np.array(box[:2]) + .5


def part_of(o, f):
    names = {g.index: g.name for g in o.vertex_groups}
    sets = [{names[g.group] for g in o.data.vertices[i].groups if names[g.group].startswith("Part ")} for i in f.vertices]
    return sorted(set.intersection(*sets))[0][5:].split(".")[0]


def tone(n, names=("light", "mid", "dark")):
    t = n.z * .9 - n.y * .35
    return names[0] if t > .42 else names[1] if t > -.12 else names[2]


def body_uv(bear, o, f, part):
    me = o.data
    P = [me.vertices[i].co for i in f.vertices]
    n = f.normal
    front = all(p.y < .06 for p in P) and n.y < -.1
    if part == "Head" and front:
        return [bear.face_uv(p) for p in P]
    if part == "Muzzle":
        if n.z < -.75 or n.z > .75:
            return patch(me, f, BT["bonedark" if n.z < 0 else "bone"], f.index, bear.D * .6)
        return [bear.muzzle_uv(p) for p in P]
    if part == "Nose":
        return fit(me, f, BT["nose"]) if n.y < -.6 and f.center.x > 0 else patch(me, f, (102, 24, 20, 5), f.index, 50)
    if part == "Torso" and front and abs(n.z) < .95:
        return [bear.belly_uv(p) for p in P]
    if part == "Ear" and len(P) > 4 and n.y < -.5:
        return patch(me, f, BT["ear"], f.index, 60)
    if part == "FootClaws" and len(P) == 3 and n.z > -.35:
        tip = max(P, key=lambda p: min((p - q).length for q in P if q is not p))
        low, high = sorted((p.z, k) for k, p in enumerate(P) if p is not tip)
        if high[0] - low[0] > .02:                    # a side: its lower edge lies on the dark line
            x, y, w, h = BT["toe"]
            return [(x + w - .5, y + h - .2) if p is tip else (x + .3, y + (h - .2 if k == low[1] else .3)) for k, p in enumerate(P)]
    if o.name == "HerbalistHand.L":                   # carried palm up, fingers to the front
        n = Vector((0, -(n.x - n.z) * .7071, -(n.x + n.z) * .7071))
    if "Claws" in part:
        return patch(me, f, BT["claw" if n.z > -.35 else "clawdark"], f.index, 60)
    if o.name == "HerbalistBody" and part == "Forearm" and f.center.x > 0:
        n = Vector((n.x, n.y, abs(n.z)))
    return patch(me, f, BT[tone(n)], f.index, 58)


def ends(f, me, part_axis):
    return abs(f.normal @ Vector(part_axis).normalized()) > .9


def gear_uv(who, o, f, part, first):
    me = o.data
    t, n, k = GT[who], f.normal, f.index - first
    if o.name == "Bow":
        if part == "String":
            return along(me, f, t["string"], (0, 0, 1)) if len(f.vertices) > 3 else patch(me, f, t["string"], 0, 40)
        seg = k // 4 if k < 44 else 0
        tile = {0: "steel", 1: "sleeve", 2: "wood", 3: "sleeve", 4: "grip", 5: "grip"}[min(seg, 10 - seg)]
        if tile == "wood" and k % 4 == 2:
            tile = "wooddark"
        ring = [me.vertices[i].co for i in f.vertices]
        return along(me, f, t[tile], ring[1] - ring[2] if len(ring) == 4 and k < 44 else (1, 0, 0))
    if part in ("Strap", "Belt"):
        outer = k % (4 if who == "Archer" else 3) == 0  # the herbalist's strap has no inner side
        axis = Vector((0, 0, 1)).cross(n) if part == "Belt" else Vector((-.70, 0, .71)).cross(n) if who == "Archer" else Vector((-.62, 0, .78)).cross(n)
        return along(me, f, t["strap" if outer else "strapdark"], axis if axis.length > .1 else (0, 1, 0), 60)
    if part in ("Ring", "Clasp") or part == "Buckle" and who == "Herbalist":
        return fit(me, f, t["clasp" if part == "Clasp" else "ring"]) if len(f.vertices) > 4 else patch(me, f, t["steel"], f.index, 40)
    if part == "Buckle":
        return fit(me, f, t["buckle"]) if n.y < -.9 else patch(me, f, t["steeldark"], f.index, 40)
    if part == "Quiver":
        return fit(me, f, t["quiver" if tone(n) != "dark" else "quiverdark"], (.33, .04, .56)) if len(f.vertices) == 4 else patch(me, f, t["pouchdark"], 0, 40)
    if part == "Rim":
        return patch(me, f, t["hole"], 0, 30) if len(f.vertices) > 4 or k // 6 == 2 else fit(me, f, t["rim"] if k // 6 == 0 else t["steel"], (.33, .04, .56))
    if part == "Arrow":
        return patch(me, f, t["arrow"], f.index, 50)
    if part == "Feather":
        return fit(me, f, t["feather"], (.33, .04, .56)) if abs(n @ Vector((.33, .04, .56)).normalized()) < .8 else patch(me, f, (108, 21, 8, 4), 0, 40)
    if part == "Pouch":
        return patch(me, f, t["pouch" if n.z > -.3 else "pouchdark"], f.index, 60)
    if part == "Hood":
        P = [me.vertices[i].co for i in f.vertices]
        lining = all(p.y < .02 for p in P) and any(abs(p.y) < .01 for p in P)
        return patch(me, f, t["inside"], f.index, 50) if lining else patch(me, f, t[tone(n, ("clothlight", "cloth", "clothdark"))], f.index, 70)
    if part == "Mantle":
        return patch(me, f, t[tone(n, ("clothlight", "cloth", "clothdark"))], f.index, 70)
    if part == "Cape":
        return patch(me, f, t["cloth" if n.y > .1 else "clothdark"], f.index, 70)
    if part == "Satchel":
        out = Vector((-.55, -.83, 0)).normalized()
        if n.z > .8:
            return patch(me, f, t["hole"], 0, 20)
        if n @ out > .8:                              # both front rings share one picture of the bag
            side = Vector((0, 0, 1)).cross(out)
            V = [me.vertices[i].co for i in f.vertices]
            mid = [v.co for v in me.vertices if any(o.vertex_groups[g.group].name == "Part Satchel" for g in v.groups)]
            u0, u1 = min(p @ side for p in mid), max(p @ side for p in mid)
            z0, z1 = min(p.z for p in mid), max(p.z for p in mid)
            x, y, w, h = t["satchel"]
            return [(x + .5 + (p @ side - u0) / (u1 - u0) * (w - 1), y + .5 + (z1 - p.z) / (z1 - z0) * (h - 1)) for p in V]
        return patch(me, f, t["pouch" if n.z > -.3 else "pouchdark"], f.index, 60)
    if part == "Leaf":
        piece = range(first + k // 10 * 10, first + k // 10 * 10 + 10)
        V = [me.vertices[i].co for i in sorted({i for j in piece for i in me.polygons[j].vertices})]
        base, side, tip = (V[0] + V[1]) / 2, (V[1] - V[0]).normalized(), V[3]
        up = tip - base
        x, y, w, h = t["leaf" if k // 10 % 2 else "leafdark"]
        return [(x + w / 2 + (me.vertices[i].co - base) @ side / .08 * (w / 2 - 1), y + h - .6 - (me.vertices[i].co - base) @ up / up.length_squared * (h - 1.2)) for i in f.vertices]
    if part == "Flask":
        axis = Vector((-.7071, 0, -.7071))
        if len(f.vertices) > 4:
            return patch(me, f, t["base"], 0, 50)
        ring, side = k // 6, k % 6
        return fit(me, f, t[("shine" if side in (0, 4) else "liquid", "glass", "neck")[ring]], axis)
    if part == "Cork":
        return patch(me, f, t["cork"], f.index, 50)
    raise KeyError(part)


def material(name):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_backface_culling = True
    if not m.node_tree or "Atlas" not in m.node_tree.nodes:
        m.use_nodes = True
        t = m.node_tree.nodes.new("ShaderNodeTexImage")
        t.name, t.interpolation = "Atlas", "Closest"
        s = next(x for x in m.node_tree.nodes if x.type == "BSDF_PRINCIPLED")
        s.inputs["Roughness"].default_value = 1
        s.inputs["Specular IOR Level"].default_value = 0
        m.node_tree.links.new(t.outputs["Color"], s.inputs["Base Color"])
    m.node_tree.nodes.active = m.node_tree.nodes["Atlas"]
    return m


def unwrap(o, who, bear):
    me = o.data
    layer = me.uv_layers.get("UV") or me.uv_layers.new(name="UV")
    body = "Body" in o.name or "Hand" in o.name
    me.materials.clear()
    me.materials.append(material(who + ("Body" if body else "Gear")))
    first = {}
    for f in me.polygons:
        part = part_of(o, f)
        first.setdefault(part, f.index)
        f.use_smooth, f.material_index = False, 0
        uv = body_uv(bear, o, f, part) if body else gear_uv(who, o, f, part, first[part])
        for k, i in enumerate(f.loop_indices):
            layer.data[i].uv = (uv[k][0] / SIZE, 1 - uv[k][1] / SIZE)


def paint_body(bear, face):
    global rng
    rng = np.random.default_rng(7)                   # the same fur under every expression
    who, look = bear.who, FACES[bear.who][face]
    img = np.zeros((SIZE, SIZE, 3))
    c = lambda k: rgb(who, k)
    for k in ("light", "mid", "dark"):
        fill(img, BT[k], c(k), fall=.10)
    fill(img, BT["ear"], c("ear"), 0, 0)
    fill(img, BT["nose"], c("nose"), 0, 0)
    img[18:21, 104:112] = c("gloss")
    fill(img, BT["claw"], c("claw"), .01, 0, .05)
    fill(img, BT["clawdark"], c("clawdark"), .01, 0)
    x, y, w, h = BT["toe"]
    fill(img, BT["toe"], c("claw"), .01, 0, .12)
    img[y:y + h, x:x + 3] = c("clawdark")
    img[y + h - 1, x:x + w] = c("ink")
    fill(img, BT["bone"], c("bone"), .02, .01)
    fill(img, BT["bonedark"], c("bonedark"), .02, .01)
    fill(img, FACE, c("mid"), fall=.16)
    fill(img, MUZZLE, c("bone"), .02, .01, .10)
    fill(img, BELLY, c("mid"))
    lines = dict(Archer=[(.0, 1.27), (.10, 1.24), (.18, 1.10), (.215, .92), (.215, .74), (.16, .58), (.06, .46), (0, .44)],
                 Herbalist=[(.0, 1.10), (.10, 1.05), (.19, .92), (.235, .76), (.225, .60), (.15, .46), (.05, .36), (0, .35)])[who]
    pts = [bear.belly(x, z) for x, z in lines] + [(bear.belly(0, lines[-1][1])[0], -1), (bear.belly(0, lines[0][1])[0], -1)]
    cream = np.zeros((SIZE, SIZE, 3))
    fill(cream, BELLY, c("bone"), .025, .01)
    hit = inside(BELLY, pts)
    img[BELLY[1]:BELLY[1] + BELLY[3], BELLY[0]:BELLY[0] + BELLY[2]][hit] = cream[BELLY[1]:BELLY[1] + BELLY[3], BELLY[0]:BELLY[0] + BELLY[2]][hit]
    x0, z0, a, b = dict(Archer=(0, 1.545, .30, .165), Herbalist=(0, 1.30, .26, .14))[who]
    round_ = [bear.face(x0 + a * np.cos(t), z0 + b * np.sin(t)) for t in np.linspace(0, 2 * np.pi, 40)]
    hit = inside(FACE, round_)
    cream = np.zeros((SIZE, SIZE, 3))
    fill(cream, FACE, c("bone"), .02, .01, .10)
    img[:FACE[3], :FACE[2]][hit] = cream[:FACE[3], :FACE[2]][hit]
    eye, col, row = grid(look if who == "Archer" else look[0]), *EYE_AT[who]
    stamp(img, who, 50 + col, row, eye)
    stamp(img, who, 49 - col, row, eye, -1)
    if who == "Archer":
        for poly in ([(-7, 24), (-7, 14), (-1, 7), (8, 2), (5, 12), (0, 18)], [(4, 25), (5, 16), (12, 9), (20, 5), (16, 15), (10, 20)]):
            shape(img, FACE, [(50 + x, y) for x, y in poly], c("white"))
        mouth(img, bear, face)
    else:
        bolt = [(12, 7), (1, 7), (-7, 21.5), (-1, 21), (-6, 35), (9, 17), (3, 17.5)]
        for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):      # the dark edge it has in the illustration
            shape(img, FACE, [(50 + x + dx, y + dy) for x, y in bolt], c("ink"))
        shape(img, FACE, [(50 + x, y) for x, y in bolt], c("white"))
        rows, r0 = grid(look[1]), MUZZLE[1] + 8
        stamp(img, who, 50, r0, rows)
        stamp(img, who, 49, r0, rows, -1)
    return img


def mouth(img, bear, face):
    """The archer's closed mouth, corners down, and the one tusk on its left. Angry opens it, Hurt grits the teeth."""
    ink, tooth = rgb("Archer", "ink"), rgb("Archer", "tooth")
    if face in ("Angry", "Hurt"):
        low = 28 if face == "Angry" else 27
        path(img, MUZZLE, [(50, 9), (50, 19)], ink)
        path(img, MUZZLE, [(49, 9), (49, 19)], ink)
        both = lambda pts: [(50 + x, y) for x, y in pts] + [(50 - x, y) for x, y in reversed(pts)]
        shape(img, MUZZLE, both([(0, 18), (12, 18.5), (26, 20), (34, 23), (31, 28), (18, low + 1), (0, low + 1)]), ink)
        shape(img, MUZZLE, both([(0, 19.2), (12, 19.7), (25, 21), (32, 23.6), (29, 27), (17, low), (0, low)]), rgb("Archer", "gum") if face == "Angry" else tooth)
        for x in range(-28, 29, 4):
            if face == "Hurt":
                path(img, MUZZLE, [(50 + x, 20), (50 + x, low - 1)], ink)
                continue
            top = 19.5 + abs(x) * .06
            shape(img, MUZZLE, [(50 + x - 2, top), (50 + x + 2, top), (50 + x, top + (5 if abs(x) in (12, 16) else 3))], tooth)
        if face == "Hurt":
            path(img, MUZZLE, [(24, 24), (76, 24)], ink)
        shape(img, MUZZLE, [(50 + 21.5, 26.5), (50 + 26, 13), (50 + 30.5, 26.5)], ink)
        shape(img, MUZZLE, [(50 + 23, 26), (50 + 26, 15.5), (50 + 29, 26)], tooth)
        return
    for s in (1, -1):
        m = lambda u, r: (49.5 + s * (u + .5), r)
        path(img, MUZZLE, [m(0, 9), m(0, 19)], ink)
        path(img, MUZZLE, [m(0, 19), m(5, 20), m(9, 22), m(23, 22), m(33, 24), m(36, 26)], ink)
        if s > 0:
            shape(img, MUZZLE, [(50 + 23, 23), (50 + 28.5, 11.5), (50 + 34.5, 24.5)], ink)
            shape(img, MUZZLE, [(50 + 24.8, 22.3), (50 + 28.6, 14), (50 + 32.4, 23.4)], rgb("Archer", "tooth"))


def rivets(img, box, spots):
    x, y = box[:2]
    for u, v in spots:
        img[y + v:y + v + 2, x + u:x + u + 2] = C["steellight"]
        img[y + v + 1, x + u + 1] = C["steeldark"]


def disc_art(img, box, frame, middle):
    x, y, w, h = box
    v, u = np.mgrid[0:h, 0:w] + .5
    a, b = np.abs(u - w / 2), np.abs(v - h / 2)
    r = np.maximum(np.maximum(a, b), (a + b) * .707)
    a = img[y:y + h, x:x + w]
    a[:] = C["steel"]
    a[(v - u) > 4] = C["steeldark"]
    a[(u + v) < w * .75] = C["steellight"]
    a[r < w * frame + 1] = C["ink"]
    a[r < w * frame] = middle


def paint_gear(who):
    global rng
    rng = np.random.default_rng(11)
    img = np.zeros((SIZE, SIZE, 3))
    t = GT[who]
    c = lambda k: rgb(who, k)
    for k, col in dict(strap="leather", strapdark="leatherdark", pouch="leather", pouchdark="leatherdark", hole="hole", steel="steel").items():
        fill(img, t[k], c(col), .05, .02)
    x, y, w, h = t["strap"]
    img[y, x:x + w] = c("leatherdark")
    img[y + h - 1, x:x + w] = c("leatherdark")
    img[y + 2, x + 1:x + w:4] = img[y + 2, x + 2:x + w:4] = c("stitch")
    img[y + h - 3, x + 1:x + w:4] = img[y + h - 3, x + 2:x + w:4] = c("stitch")
    disc_art(img, t["ring"], .27, c("leather"))
    if who == "Archer":
        fill(img, t["steeldark"], c("steeldark"), .03, .01)
        x, y, w, h = t["buckle"]
        fill(img, t["buckle"], c("steel"), .02, .01, .2)
        img[y, x:x + w] = img[y:y + h, x] = c("steellight")
        img[y + h - 1, x:x + w] = img[y:y + h, x + w - 1] = c("steeldark")
        img[y + 4:y + h - 4, x + 4:x + w - 4] = c("ink")
        img[y + 5:y + h - 5, x + 5:x + w - 5] = c("leather")
        img[y + 9:y + 11, x + 2:x + 12] = c("steellight")
        img[y + 11, x + 4:x + 12] = c("ink")
        for k, col in (("quiver", "leather"), ("quiverdark", "leatherdark")):
            fill(img, t[k], c(col), .05, .03, .15)
            x, y, w, h = t[k]
            img[y:y + h, x] = img[y:y + h, x + 7] = c("leatherdark") * .8
            img[y + h - 8:y + h - 6, x:x + w] = c("steel")
        fill(img, t["rim"], c("steel"), .02, .01, .2)
        x, y, w, h = t["rim"]
        img[y, x:x + w] = c("steellight")
        img[y + h - 1, x:x + w] = c("steeldark")
        rivets(img, t["rim"], [(7, 7)])
        fill(img, t["arrow"], c("wood"))
        fill(img, t["feather"], c("feather"), 0, 0)
        x, y, w, h = t["feather"]
        for k in range(2, h, 3):
            img[y + k, x:x + w] = c("featherdark")
        img[y:y + h, x + w // 2 - 1:x + w // 2 + 1] = c("wood")
        fill(img, t["string"], c("string"), 0, 0)
        fill(img, t["sleeve"], c("steel"), .03, .01, .3)
        x, y, w, h = t["sleeve"]
        img[y:y + h, [x, x + w - 1]] = c("steeldark")
        rivets(img, t["sleeve"], [(4, 6), (14, 6)])
        for k in ("wood", "wooddark", "grip"):
            fill(img, t[k], c(k), .03, .02, .15)
            x, y, w, h = t[k]
            for r in (3, 8, 11):
                img[y + r, x + r:x + w - 2] = c(k) * .78
        x, y, w, h = t["grip"]
        img[y:y + h, x + 2:x + w:4] = c("grip") * .65
        return img
    for k in ("clothlight", "cloth", "clothdark", "inside"):
        fill(img, t[k], c(k), .035, .012, .12)
    disc_art(img, t["clasp"], .30, c("leafdark"))
    x, y, w, h = t["clasp"]
    for k in range(-4, 5):
        for a in (k, -k):
            img[y + 10 + k, x + 10 + a - 1:x + 10 + a + 1] = c("leaflight")
    x, y, w, h = t["satchel"]
    fill(img, t["satchel"], c("leather"), .05, .02, .2)
    flap = [(0, 0), (w, 0), (w, 8), (w - 6, 15), (6, 15), (0, 8)]
    shape(img, t["satchel"], [(a, b + 1.6) for a, b in flap], c("ink"))
    shape(img, t["satchel"], flap, c("leatherlight"))
    for a in range(7, w - 7, 4):
        img[y + 13, x + a:x + a + 2] = c("stitch")
    img[y, x:x + w] = c("leatherdark")
    for k in ("leaf", "leafdark"):
        fill(img, t[k], c(k), .03, .02, -.35)
        x, y, w, h = t[k]
        img[y:y + h, x + w // 2 - 1:x + w // 2 + 1] = c("leaflight") if k == "leaf" else c("leaf")
        for d in range(1, w // 2):                   # veins rising from the rib
            for q in range(5, h, 6):
                if q - d // 2 >= 0:
                    img[y + q - d // 2, [x + w // 2 - 1 - d, x + w // 2 + d]] = c(k) * .72
    for k in ("liquid", "shine"):
        fill(img, t[k], c("liquid"), .02, .01, .5)
        x, y, w, h = t[k]
        img[y:y + 2, x:x + w] = c("liquidlight")
        img[y:y + h, x] = c("liquiddark")
    x, y, w, h = t["shine"]
    img[y + 3:y + 9, x + 4:x + 7] = c("white")
    img[y + 10:y + 12, x + 4:x + 6] = c("liquidlight")
    fill(img, t["glass"], c("glass"), .02, .01, .1)
    x, y, w, h = t["glass"]
    img[y + h - 4:y + h, x:x + w] = c("liquidlight")
    img[y + 2:y + h - 5, x + 3:x + 5] = c("white")
    img[y:y + h, x] = c("glassdark")
    fill(img, t["neck"], c("glassdark"), .02, .01, .2)
    x, y, w, h = t["neck"]
    img[y:y + 2, x:x + w] = c("white")
    fill(img, t["cork"], c("cork"), .08, .05, .2)
    fill(img, t["base"], c("liquiddark"), .03, .01)
    return img


def save(img, name):
    path = HERE / "textures" / f"{name}.png"
    path.parent.mkdir(exist_ok=True)
    image = bpy.data.images.get(name + ".png") or bpy.data.images.new(name + ".png", SIZE, SIZE)
    out = np.ones((SIZE, SIZE, 4), np.float32)
    out[..., :3] = np.clip(img / 255, 0, 1)
    if image.source != "GENERATED":
        image.source = "GENERATED"
    image.pixels.foreach_set(out[::-1].ravel())
    image.filepath_raw, image.file_format = str(path), "PNG"
    image.save()
    image.source = "FILE"
    image.filepath = f"//textures/{name}.png"
    image.reload()
    return image


def expressions(who, images):
    """The property "expression" on each rig, 0 to 3, picks that bear's face."""
    rig = bpy.data.objects[who]
    if "expression" not in rig:
        rig["expression"] = 0
        rig.id_properties_ui("expression").update(min=0, max=3, description="Base, Blink, Angry, Hurt")
    tree = bpy.data.materials[who + "Body"].node_tree
    atlas = tree.nodes["Atlas"]
    atlas.image = images[""]
    last = atlas.outputs["Color"]
    target = next(x for x in tree.nodes if x.type == "BSDF_PRINCIPLED").inputs["Base Color"]
    for i, face in enumerate(list(images)[1:], 1):
        picture, mix = tree.nodes.get(face), tree.nodes.get("Use " + face)
        if not mix:
            picture, mix = tree.nodes.new("ShaderNodeTexImage"), tree.nodes.new("ShaderNodeMix")
            picture.name, mix.name, picture.interpolation, mix.data_type = face, "Use " + face, "Closest", "RGBA"
            driver = mix.inputs["Factor"].driver_add("default_value").driver
            driver.type = "SCRIPTED"
            variable = driver.variables.new()
            variable.name = "face"
            variable.targets[0].id, variable.targets[0].data_path = rig, '["expression"]'
            driver.expression = f"face == {i}"
        picture.image = images[face]
        a, b = [s for s in mix.inputs if s.type == "RGBA"][:2]
        tree.links.new(last, a)
        tree.links.new(picture.outputs["Color"], b)
        last = next(s for s in mix.outputs if s.type == "RGBA")
    tree.links.new(last, target)
    tree.nodes.active = atlas


OBJECTS = dict(Archer=("ArcherBody", "ArcherHand.L", "ArcherHand.R", "ArcherGear", "Bow"),
               Herbalist=("HerbalistBody", "HerbalistHand.L", "HerbalistHand.R", "Hood", "Cloak", "HerbalistGear", "Flask"))


def run():
    for who, names in OBJECTS.items():
        for n in names:
            o = bpy.data.objects[n]
            if "Mirror" in o.modifiers:              # the tusk, the slashes and the bolt are not symmetrical
                with bpy.context.temp_override(object=o, active_object=o, selected_objects=[o]):
                    bpy.ops.object.modifier_apply(modifier="Mirror")
        bear = Bear(who)
        for n in names:
            unwrap(bpy.data.objects[n], who, bear)
        expressions(who, {face: save(paint_body(bear, face), who + "Body" + face) for face in FACES[who]})
        bpy.data.materials[who + "Gear"].node_tree.nodes["Atlas"].image = save(paint_gear(who), who + "Gear")


run()
