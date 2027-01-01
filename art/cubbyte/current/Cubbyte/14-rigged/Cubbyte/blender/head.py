"""The shapes of the two heads of Cubbyte 14, in numbers. Plain Python with numpy and scipy, outside Blender, so a variant takes a second.

One skin from the nose to the back of the head: loops of corners round the muzzle, each given for the character's left half, top to bottom, and mirrored.
  rim    the widest outline, with the two points of the cheek fur as part of the jaw line
  brow   above the eyes, over the cheeks, under the jaw
  root   where the cream begins. Between brow and root lies the eye panel
Inside the root the muzzle is a round dome, cut open along the mouth. Lengths are Blender units in the space of the rig: the face looks along -Y, its left is +X.
"""
import numpy as np
from scipy.spatial import Delaunay

OLDER = dict(
    rim=[(0, .03, 1.690), (.15, .03, 1.678), (.285, .03, 1.615), (.395, .03, 1.500), (.440, .02, 1.345), (.522, .090, 1.247), (.462, .045, 1.203), (.516, .100, 1.174),
         (.430, .03, 1.070), (.27, 0, .995), (0, -.03, .965)],
    brow=[(0, -.285, 1.510), (.05, -.290, 1.500), (.190, -.285, 1.500), (.335, -.165, 1.468), (.385, -.105, 1.275), (.418, -.085, 1.150), (.335, -.095, 1.050), (.17, -.13, .985), (0, -.15, .962)],
    crown=[(0, -.175, 1.625), (.17, -.17, 1.610), (.325, -.09, 1.525)],
    root=[(0, -.345, 1.305), (.045, -.340, 1.297), (.165, -.325, 1.278), (.264, -.258, 1.258), (.308, -.200, 1.130), (.248, -.205, 1.024), (.150, -.215, .975), (0, -.24, .960)],
    eye=(1, 3, 1, 3), back=[(0, .20, 1.60), (.20, .20, 1.55), (.33, .19, 1.38), (.34, .17, 1.20), (.22, .14, 1.06), (0, .10, 1.02)], pole=(0, .285, 1.32),
    muzzle=dict(apex=(0, -.525, 1.170), power=2.15, loops=[(.85, 14), (.50, 8)], drop=0),
    ear=dict(centre=(.385, .03, 1.576), radius=.195, hole=.100, thick=.100, way=(.25, -1, .08)),
    hair=[[((-.165, .00, 1.655), .020, .06), ((.075, -.01, 1.665), None, None), (.085, -.02, 1.866)], [((-.02, .01, 1.66), .02, .05), ((.190, .0, 1.640), None, None), (.199, -.047, 1.819)]],
    nose=dict(at=(0, 1.222), wide=.090, tall=.066, out=.034))
YOUNGER = dict(
    rim=[(0, .02, 1.318), (.11, .02, 1.308), (.205, .02, 1.262), (.285, .02, 1.175), (.325, .02, 1.065), (.392, .070, .984), (.335, .040, .948), (.374, .060, .915),
         (.300, .03, .848), (.175, 0, .800), (0, -.02, .785)],
    brow=[(0, -.205, 1.185), (.045, -.208, 1.180), (.145, -.195, 1.185), (.258, -.125, 1.158), (.290, -.090, 1.020), (.303, -.070, .930), (.240, -.065, .850), (.12, -.08, .800), (0, -.09, .783)],
    crown=[(0, -.13, 1.262), (.12, -.13, 1.255), (.245, -.075, 1.205)],
    root=[(0, -.270, 1.050), (.042, -.265, 1.046), (.122, -.225, 1.022), (.205, -.145, 1.000), (.203, -.130, .915), (.176, -.110, .840), (.105, -.110, .789), (0, -.12, .777)],
    eye=(1, 3, 1, 3), back=[(0, .155, 1.25), (.15, .155, 1.21), (.245, .15, 1.08), (.25, .135, .95), (.16, .11, .855), (0, .08, .83)], pole=(0, .225, 1.04),
    muzzle=dict(apex=(0, -.382, .932), power=2.3, loops=[(.86, 14), (.50, 8)], drop=0),
    ear=dict(centre=(.289, .07, 1.236), radius=.140, hole=.074, thick=.078, way=(.25, -1, .08)),
    hair=[[((-.095, -.02, 1.285), .020, .05), ((.13, -.02, 1.285), None, None), (.167, -.085, 1.418)], [((.04, .0, 1.28), .02, .04), ((.185, .0, 1.262), None, None), (.169, -.068, 1.366)]],
    nose=dict(at=(0, .996), wide=.064, tall=.042, out=.026))
SPEC = {"Older": OLDER, "Younger": YOUNGER}

# Mouths as drawn, in the crops of likeness/landmarks.py: the opening, clockwise from the corner on the near side
MOUTH = {
    "Older": [(695, 975), (775, 1052), (885, 1112), (1020, 1150), (1180, 1172), (1100, 1290), (960, 1332), (835, 1290), (745, 1170)],
    "Younger": [(637, 850), (500, 888), (352, 850), (372, 965), (420, 1065), (475, 1097), (550, 1068), (608, 970)]}


def strip(a, b):
    """Triangles between two open rows of corners, the shorter diagonal first."""
    i, j, out = 0, 0, []
    while i < len(a) - 1 or j < len(b) - 1:
        if j == len(b) - 1 or i < len(a) - 1 and np.linalg.norm(a[i + 1] - b[j]) <= np.linalg.norm(a[i] - b[j + 1]):
            out.append((a[i], a[i + 1], b[j]))
            i += 1
        else:
            out.append((a[i], b[j + 1], b[j]))
            j += 1
    return out


def cross(a, b, c):
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def net(points, edges):
    """Delaunay triangles that keep the given edges, by flipping the ones that cross them."""
    p = np.asarray(points, float)
    tris = [tuple(t) for t in Delaunay(p).simplices]
    tris = [t if cross(*p[list(t)]) > 0 else t[::-1] for t in tris]
    for u, v in edges:
        for _ in range(200):
            if any(u in t and v in t for t in tris):
                break
            done = False
            for t in tris:
                for k in range(3):
                    a, b, c = t[k], t[(k + 1) % 3], t[(k + 2) % 3]
                    if {a, b} & {u, v} or cross(p[u], p[v], p[a]) * cross(p[u], p[v], p[b]) >= 0 or cross(p[a], p[b], p[u]) * cross(p[a], p[b], p[v]) >= 0:
                        continue
                    other = next((s for s in tris if s != t and a in s and b in s), None)
                    if other is None:
                        continue
                    d = next(i for i in other if i not in (a, b))
                    if cross(p[c], p[d], p[b]) * cross(p[c], p[d], p[a]) < 0:  # the four corners bulge outward, so the edge can turn
                        tris = [s for s in tris if s not in (t, other)]
                        tris += [s if cross(*p[list(s)]) > 0 else s[::-1] for s in ((c, d, a), (c, d, b))]
                        done = True
                        break
                if done:
                    break
            if not done:
                raise ValueError(f"Edge {points[u]} to {points[v]} cannot be kept")
    return tris


def share(x, z, outline, centre):
    """How far a point of the front view lies from the centre (0) to the outline (1)."""
    d = np.array((x, z)) - centre
    if np.hypot(*d) < 1e-9:
        return 0.
    for a, b in zip(outline, np.roll(outline, -1, 0)):
        a, e = a - centre, b - a
        det = -d[0] * e[1] + e[0] * d[1]
        if abs(det) < 1e-12:
            continue
        t, u = (-a[0] * e[1] + e[0] * a[1]) / det, (d[0] * a[1] - d[1] * a[0]) / det
        if t > 0 and -1e-6 <= u <= 1 + 1e-6:
            return 1 / t
    return 1.


class Muzzle:
    """A dome over the loop `root`. front(x, z) is how far forward it reaches."""
    def __init__(self, root, apex, power, drop=0, **_):
        self.root, self.apex, self.power, self.drop = root, np.array(apex, float), power, drop
        self.flat, self.centre = root[:, [0, 2]], self.apex[[0, 2]]
        around = np.arctan2(*(self.flat - self.centre).T)
        order = np.argsort(around)
        self.turn, self.deep = around[order], root[order, 1]

    def front(self, x, z):
        f = min(share(x, z, self.flat, self.centre), 1)
        base = np.interp(np.arctan2(x - self.centre[0], z - self.centre[1]), self.turn, self.deep, period=2 * np.pi)
        return base + (self.apex[1] - base) * (1 - f ** self.power) ** (1 / self.power)

    def at(self, turn, f):
        """The place at a share f of the way out, `turn` radians from the top towards the character's left."""
        way = np.array((np.sin(turn), np.cos(turn)))
        out = self.centre + way * f / max(share(*(self.centre + way), self.flat, self.centre), 1e-9)
        return np.array((out[0], self.front(*out), out[1]))


def mirrored(half):
    half = np.asarray(half, float)
    return np.r_[half, half[-2:0:-1] * (-1, 1, 1)]


def through(camera, body, pixels, surface, start=-.3):
    """Where lines of sight of the art camera meet a surface y = surface(x, z)."""
    from scipy.optimize import least_squares
    import landmarks
    (x0, y0), k = landmarks.CROP[body]
    out = []
    for px, py in pixels:
        want = np.array((x0 + px / k, y0 + py / k))
        r = least_squares(lambda q: camera.project([(q[0], surface(*q), q[1])])[0, :2] - want, (0., surface.__self__.centre[1]))
        out.append((r.x[0], surface(*r.x), r.x[1]))
    return np.array(out)


def build(body, spec, mouth=None, hollow=.05, mouth_points=None):
    """Triangles of the head as dicts of part, points and a smoothing group. mouth: the loop of the opening on the muzzle, or None for a painted one."""
    out = []
    add = lambda part, tri, group=None: out.append((part, np.array(tri, float), group or part))
    rim, brow, root, back = (np.array(spec[k], float) for k in ("rim", "brow", "root", "back"))
    pole = np.array(spec["pole"], float)
    inside = np.array((0, 0, (rim[0, 2] + rim[-1, 2]) / 2))
    a0, a1, b0, b1 = spec["eye"]
    if "crown" in spec:  # an extra row that rounds the forehead. It ends on the corner of the brow loop beside the eye
        n, c = spec["eye"][1] + 1, [*np.array(spec["crown"], float)]
        side = [*c, brow[n]]
        half = [("Skull", t) for t in strip(rim[:n + 1], side) + strip(side, brow[:n + 1])[:] + strip(rim[n:], brow[n:])]
        half = [(k, t) for k, t in half if np.linalg.norm(np.cross(t[1] - t[0], t[2] - t[0])) > 1e-9]
    else:
        half = [("Skull", t) for t in strip(rim, brow)]
    for (i, j), (k, l), part in (((0, a0), (0, b0), "Skull"), ((a0, a1), (b0, b1), "SkullEye"), ((a1, len(brow) - 1), (b1, len(root) - 1), "Skull")):
        half += [(part, t) for t in strip(brow[i:j + 1], root[k:l + 1])]
    half += [("SkullBack", t) for t in strip(rim, back)] + [("SkullBack", (back[i], back[i + 1], pole)) for i in range(len(back) - 1)]
    for part, t in half:
        for flip in (1, -1):
            tri = np.array(t) * (flip, 1, 1)
            n = np.cross(tri[1] - tri[0], tri[2] - tri[0])
            add(part, tri if n @ (tri.mean(0) - inside) > 0 else tri[::-1], "skin")
    m = Muzzle(mirrored(root), **spec["muzzle"])
    points = [*m.root]
    loop = [] if mouth is None else [np.array(p) for p in mouth]
    flat = np.array([p[[0, 2]] for p in loop]) if loop else None
    for f, count in spec["muzzle"]["loops"]:
        for i in range(count):
            p = m.at(2 * np.pi * i / count, f)
            if flat is not None and (share(p[0], p[2], flat, flat.mean(0)) < 1.32):
                continue
            points.append(p)
    points.append(m.apex.copy())
    n0 = len(points)
    points += loop
    edges = [(i, (i + 1) % len(m.root)) for i in range(len(m.root))] + [(n0 + i, n0 + (i + 1) % len(loop)) for i in range(len(loop))]
    deep = []
    if loop:
        mid = flat.mean(0)
        for dx in (-.28, .28):  # two corners inside, pushed back
            span = flat[:, 0].max() - flat[:, 0].min()
            x, z = mid + (dx * span, .01 if dx else 0)
            deep.append(len(points))
            points.append(np.array((x, m.front(x, z) + hollow, z)))
    p2 = [(p[0], p[2]) for p in points]
    for t in net(p2, edges):
        centre = np.mean([p2[i] for i in t], 0)
        if share(*centre, m.flat, m.centre) > 1:
            continue
        hole = loop and share(*centre, flat, flat.mean(0)) < 1
        tri = np.array([points[i] for i in t])
        add("Mouth" if hole else "Muzzle", tri if np.cross(tri[1] - tri[0], tri[2] - tri[0])[1] < 0 else tri[::-1], "hole" if hole else "skin")
    nose(add, spec["nose"], m)
    ears(add, spec["ear"])
    hair(add, spec["hair"])
    return out, m


def nose(add, s, m):
    """A rounded wedge: wide on top, narrow below. Six corners on the muzzle and a ridge of two."""
    (x, z), w, h, far = s["at"], s["wide"], s["tall"], s["out"]
    ring = [(0, h * .92), (w * .74, h * .72), (w, .05 * h), (w * .48, -h * .78), (-w * .48, -h * .78), (-w, .05 * h), (-w * .74, h * .72)]
    base = [np.array((x + a, m.front(x + a, z + b) - .004, z + b)) for a, b in ring]
    tops = [np.array((a, m.front(a, z + h * .12) - far, z + h * .12)) for a in (w * .48, -w * .48)]
    tris = [(0, 1, 7), (1, 2, 7), (2, 3, 7), (3, 4, 7), (4, 8, 7), (4, 5, 8), (5, 6, 8), (6, 0, 8), (0, 7, 8)]
    p = base + tops
    for t in tris:
        tri = np.array([p[i] for i in t])
        add("Nose", tri if np.cross(tri[1] - tri[0], tri[2] - tri[0])[1] < 0 else tri[::-1])


def ears(add, s, sides=10):
    centre, way = np.array(s["centre"], float), np.array(s["way"], float)
    way /= np.linalg.norm(way)
    side = np.cross(way, (0, 0, 1))
    side /= np.linalg.norm(side)
    up = np.cross(side, way)
    ring = lambda r, d: [centre + way * d + (up * np.cos(a) + side * np.sin(a)) * r for a in np.arange(sides) * 2 * np.pi / sides]
    rim, hole = ring(s["radius"], 0), ring(s["hole"], s["thick"] * .45)
    mid, rear = centre + way * s["thick"] * .30, centre - way * s["thick"] * 1.4
    for i in range(sides):
        j = (i + 1) % sides
        for part, tri in (("Ear", (rim[i], rim[j], hole[i])), ("Ear", (rim[j], hole[j], hole[i])), ("EarHole", (hole[i], hole[j], mid)), ("EarBack", (rim[i], rim[j], rear))):
            tri = np.array(tri)
            n = np.cross(tri[1] - tri[0], tri[2] - tri[0])
            tri = tri if n @ (way if part != "EarBack" else -way) > 0 else tri[::-1]
            add(part + ".L", tri, "ear.L" + ("b" if part == "EarBack" else ""))
            add(part + ".R", tri[::-1] * (-1, 1, 1), "ear.R" + ("b" if part == "EarBack" else ""))


def hair(add, tufts):
    """Each tuft: two ends of its foot and its tip. Front, back, and a belly in the middle so that it is not flat."""
    for i, ((a, deep, belly), (b, _, _), tip) in enumerate(tufts):
        a, b, tip = (np.array(v, float) for v in (a, b, tip))
        for way in (-1, 1):
            mid = (a + b) / 2 * .62 + tip * .38 + (0, way * belly, 0)
            low = (a + b) / 2 + (0, way * belly * 1.3, -.03)
            for tri in ((a, low, mid), (low, b, mid), (a, mid, tip), (mid, b, tip)):
                tri = np.array(tri)
                add(f"Tuft{i}", tri if np.cross(tri[1] - tri[0], tri[2] - tri[0])[1] * way > 0 else tri[::-1])


def fang(add, m, top, tip, half):
    """A small solid spike in front of the opening."""
    top, tip = np.array(top, float), np.array(tip, float)
    a, b = top + (-half, .0, 0), top + (half, .0, 0)
    ridge = top + (0, -half * .9, 0)
    for tri in ((a, ridge, tip), (ridge, b, tip), (b, a, tip)):
        add("Fang", tri)


def arrays(tris):
    """What render.py reads. Corners that share a place and a smoothing group share a normal, weighted by angle."""
    points = np.array([t for _, t, _ in tris])
    flat = np.cross(points[:, 1] - points[:, 0], points[:, 2] - points[:, 0])
    flat /= np.maximum(np.linalg.norm(flat, axis=1, keepdims=True), 1e-12)
    total = {}
    keys = [[(g, *np.round(p, 5)) for p in t] for _, t, g in tris]
    for i, t in enumerate(points):
        for k in range(3):
            a, b = t[(k + 1) % 3] - t[k], t[(k + 2) % 3] - t[k]
            angle = np.arccos(np.clip(a @ b / max(np.linalg.norm(a) * np.linalg.norm(b), 1e-12), -1, 1))
            total[keys[i][k]] = total.get(keys[i][k], 0) + flat[i] * angle
    normals = np.array([[total[k] / max(np.linalg.norm(total[k]), 1e-12) for k in ks] for ks in keys])
    return dict(points=points, normals=normals, uv=np.zeros((len(tris), 3, 2)), part=np.array([p for p, _, _ in tris]), group=np.array([g for _, _, g in tris]), material=np.array(["grey"] * len(tris)))
