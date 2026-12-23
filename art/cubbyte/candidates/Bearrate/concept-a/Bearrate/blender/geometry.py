"""Bearrate as plain vertices, faces, weights and atlas charts. Needs only numpy.

A body is a set of closed solids. Each solid belongs to one solved segment (head, torso, forearm ...) and keeps its
corners in that segment's own frame, so the A-pose, the concept pose and every other pose are rigid moves of the same solid.
Frames: z up the limb (a limb hangs along -z), -y front, +x the bear's left. Units: older body about 1.8 tall.
"""
import json
from functools import lru_cache
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
FIT = json.loads((HERE / "fit/fit.json").read_text())
TRACE = json.loads((HERE / "fit/trace.json").read_text())
NAMES = ["Older", "Younger"]
SIZE = [1., .86]
LIMBS = ["UpArm", "Fore", "Palm", "Knuck", "Digits", "Thigh", "Shin", "Foot"]
NEAR = ["L", "R"]                                           # the arm that hangs toward the viewer
A = lambda *v: np.array(v, float)
unit = lambda v: np.asarray(v, float) / np.linalg.norm(v)

CAM = FIT["camera"]; EYE = np.array(CAM["position"]); VIEW = np.array(CAM["view"]); CENTRE = np.array(CAM["centre"])


def project(points):
    local = (np.asarray(points, float) - EYE) @ VIEW.T
    return CENTRE + CAM["focal"] * local[..., :2] / local[..., 2:]


def hull(j, segs, skip="t"):
    """Convex outline, counter-clockwise in pixels, of the traced corners of these segments."""
    pts = sorted({tuple(v[:2]) for seg in segs for n, v in TRACE["poses"].get("OY"[j] + "." + seg, {}).get("points", {}).items() if n[0] not in skip})
    def half(pts):
        out = []
        for q in pts:
            while len(out) > 1 and (out[-1][0] - out[-2][0]) * (q[1] - out[-2][1]) <= (out[-1][1] - out[-2][1]) * (q[0] - out[-2][0]):
                out.pop()
            out.append(q)
        return out[:-1]
    return np.array(half(pts) + half(pts[::-1]))


def tuck(point, outline, reach):
    """Slide a corner that sticks out of the outline back in the view plane, by at most `reach` pixels."""
    out = outside(project(point), outline); out *= min(1, reach / max(np.linalg.norm(out), 1e-9))
    return point + out @ VIEW[:2] * ((point - EYE) @ VIEW[2]) / CAM["focal"]


LEG = ("Thigh.", "Shin.", "Foot.")
HAND = ("Fore.", "Palm.", "Knuck.", "Digits.")


def outside(q, outline):
    """How far, as a vector, a pixel lies outside a convex outline."""
    out = A(0, 0)
    for a, b in zip(outline, np.roll(outline, -1, 0)):
        n = unit(A(-(b - a)[1], (b - a)[0])); d = -(q + out - a) @ n
        if d > 0:
            out = out + n * d
    return out


def rotation(w):
    t = np.linalg.norm(w)
    if t < 1e-9:
        return np.eye(3)
    x, y, z = np.asarray(w) / t; K = A(0, -z, y, z, 0, -x, -y, x, 0).reshape(3, 3)
    return np.eye(3) + np.sin(t) * K + (1 - np.cos(t)) * K @ K


def repose(r, o, points, traced, outline):
    """Turn and shift a finished shape so its seen corners meet the trace and no unseen corner leaves the outline.
    The shape itself stays clean, which is what the other views need."""
    names = list(points); local = np.array([points[n] for n in names]); mid = local.mean(0)
    pose = lambda x: (rotation(x[:3]) @ r, r @ mid + o + x[3:] - rotation(x[:3]) @ r @ mid)

    def residual(x):
        rr, oo = pose(x); q = project(local @ rr.T + oo); out = [x[:3] * 25, VIEW[2] @ x[3:] * A(400)]
        for n, at in zip(names, q):
            out.append((at - traced[n][:2]) * (traced[n][2] if len(traced[n]) > 2 else 1) if n in traced else .8 * outside(at, outline))
        return np.concatenate(out)
    x = np.zeros(6)
    for _ in range(25):
        e = residual(x); J = np.array([(residual(x + d) - e) / 1e-4 for d in np.eye(6) * 1e-4]).T
        x = x - .7 * np.linalg.solve(J.T @ J + np.eye(6) * 1e-3, J.T @ e)
    return pose(x)


def corners_of(j, seg):
    """Solved rotation, origin and corners in the segment frame, before any adjustment."""
    key = "OY"[j] + "." + seg
    pose, part = FIT["poses"][key], TRACE["parts"]["OY"[j] + "." + seg.split(".")[0]]
    basis, origin = np.array(pose["basis"]), np.array(pose["origin"])
    turn = basis / np.linalg.norm(basis, axis=0)
    if np.linalg.det(turn) < 0:
        turn = turn * [-1, 1, 1]
    points = {}
    for name, v in FIT["parts"][pose["part"]].items():
        if part.get("symmetric") and abs(part["vertices"][name][0]) > 1e-6:
            points[name + "+"], points[name + "-"] = basis @ v + origin, basis @ (np.array(v) * [-1, 1, 1]) + origin
        else:
            points[name] = basis @ v + origin
    return turn, origin, {n: turn.T @ (p - origin) for n, p in points.items()}


def shrinkwrap(r, o, points, names, j):
    """Move the free end of the raised hand onto the outline of the fist, in the view plane only."""
    out = dict(points)
    for n in names:
        v = tuck(r @ points[n] + o, np.array(FIST[j], float), 24)
        if n in SEEN[j]:
            v = v + (A(*SEEN[j][n]) - project(v)) @ VIEW[:2] * ((v - EYE) @ VIEW[2]) / CAM["focal"]
        out[n] = r.T @ (v - o)
    return out


@lru_cache(None)
def solved(j, seg):
    """Rotation, origin and corners of a segment in the concept pose, in its own frame at final size."""
    key = "OY"[j] + "." + seg
    if key not in FIT["poses"]:
        return hidden_arm(j, seg)
    turn, origin, out = corners_of(j, seg)
    traced = TRACE["poses"][key]["points"]
    if seg == "Knuck." + NEAR[j]:                           # no seen corner of its own: lay the shared knuckle row into the open hand
        world = {}
        for n in ("Palm", "Digits"):
            r, o, p = solved(j, f"{n}.{NEAR[j]}"); world |= {c: r @ v + o for c, v in p.items()}
        goal = np.array([world[c + "1"] * .6 + world[c + "r"] * .4 for c in "abc"]); have = np.array([out[c + "k"] for c in "abc"])
        U, _, Vt = np.linalg.svd((have - have.mean(0)).T @ (goal - goal.mean(0)))
        turn = Vt.T @ np.diag([1, 1, np.sign(np.linalg.det(Vt.T @ U.T))]) @ U.T
        return turn, goal.mean(0) - turn @ have.mean(0), out
    limb = seg[:4] in ("Fore", "Palm")
    outline = hull(j, [seg] if seg[0] == "F" else [n + seg[-1] for n in HAND]) if limb else None
    if limb and seg[-1] != NEAR[j]:                         # same block as the near arm, mirrored
        near = solved(j, seg[:-1] + NEAR[j])[2]
        out = {n: near[n] * [-1, 1, 1] for n in out}
        if seg[0] == "P":                                   # the raised palm is turned so the fingers fold over its inner face
            r, o = np.array(FISTS[j][0]), np.array(FISTS[j][1]); return r, o, shrinkwrap(r, o, out, [c + "1" for c in "abcdef"], j)
        turn, origin = repose(turn, origin, out, traced, outline)
        inner = {n: out[n + "2"] - out[n + "3"] for n in {c[0] for c in CUFFED[j]}}
        cuffed = {n: turn @ out[n] + origin for n in CUFFED[j]}
        out |= {n: turn.T @ (v + (A(*CUFFED[j][n]) - project(v)) @ VIEW[:2] * ((v - EYE) @ VIEW[2]) / CAM["focal"] - origin) for n, v in cuffed.items()}
        out |= {n + "2": out[n + "3"] + v for n, v in inner.items()}    # the arm inside the cuff goes along
    # Slide each clearly seen corner across the view plane onto its trace. The error before this step is in fit.json.
    limit = 5 if seg[:4] in ("Fore", "Palm", "Knuc", "Digi") else 14
    moves = {}
    for name, (u, v, *w) in traced.items():
        if (w[0] if w else 1) < .6:
            continue
        at = turn @ out[name] + origin
        gap = A(u, v) - project(at); gap *= min(1, limit / max(np.linalg.norm(gap), 1e-9))
        moves[name] = turn.T @ (gap @ VIEW[:2] * ((at - EYE) @ VIEW[2]) / CAM["focal"])
    for name, move in moves.items():
        out[name] = out[name] + move
        twin = name[:-1] + {"+": "-", "-": "+"}.get(name[-1], "?")
        if twin in out and twin not in moves:               # the unseen side follows the seen side
            out[twin] = out[twin] + move * [-1, 1, 1]
    if seg.startswith("Foot"):                              # claw tips and toe edge stand on the floor under their traced pixels
        eye = turn.T @ (EYE - origin)
        for n in ("c1", "c2", "c3", "G1", "G4"):
            if n in moves:
                out[n] = eye + (out[n] - eye) * eye[2] / (eye[2] - out[n][2])
    reach = 0
    if limb:
        reach = 24
    elif seg[:4] in ("Thig", "Shin", "Foot"):
        reach, outline = 16, hull(j, [seg] if seg[-1] != NEAR[j] or seg[0] == "F" else [n + seg[-1] for n in LEG], "")
    elif seg == "Head":
        reach, outline = 24, hull(j, ["Head"], "E")
    if key == "O.Head":                                     # far brow corner, seen only as the notch above the nose
        at = turn @ out["CR-"] + origin
        out["CR-"] = turn.T @ (at + (A(229, 351) - project(at)) @ VIEW[:2] * ((at - EYE) @ VIEW[2]) / CAM["focal"] - origin)
    for n in out:
        if reach and n not in traced and n[0] not in "EN":
            out[n] = turn.T @ (tuck(turn @ out[n] + origin, outline, reach) - origin)
    return turn, origin, out


def hidden_arm(j, seg):
    """The raised upper arm: the hanging one mirrored, spanned from the shoulder joint to the solved elbow."""
    side = seg[-1]; g = 1 if side == "L" else -1; k = SIZE[j]
    _, _, near = solved(j, "UpArm." + NEAR[j])
    (body, base, _), (fore, elbow, _) = solved(j, "Torso"), solved(j, "Fore." + side)
    shoulder = base + body @ (A(*JOINT["UpArm"][1]) * [g, 1, 1] * k)
    # the shoulder rides up and in with a raised arm. Keep the segment length and let the hidden end give way
    r = turn(elbow - shoulder, body @ A(*LIFT[j]))
    joint = r @ ((A(*JOINT["Fore"][1]) * [g, 1, 1] - A(0, 0, SLIDE[j])) * k)
    shape = {n: v * [-1, 1, 1] * [1 if n[0] in "abc" else INNER, 1, 1] for n, v in near.items()}
    r, o = repose(r, elbow - joint, shape, {}, np.array(RAISED[j], float))
    w, shift = SETTLE[j]; mid = np.mean(list(shape.values()), 0); r2 = rotation(w) @ r
    return r2, r @ mid + o + A(*shift) - r2 @ mid, shape


# last turn and shift of that arm, searched so its silhouette meets the concept without covering the chest
SETTLE = [((.175, .308, -.301), (.017, .003, 0)), ((-.104, .081, .069), (.047, .033, .021))]
NEARER = .09                                                # how far the hanging forearm and hand come toward the concept camera
INNER = .6                                                  # flat inner side of the upper arms, so they do not cover the chest
# what the concept shows of the raised upper arm, between cuff and chest
RAISED = [[(200, 520), (262, 428), (287, 440), (287, 642), (243, 682), (185, 707)], [(1000, 516), (1030, 520), (1086, 640), (1000, 640)]]

# outline of each raised fist in concept pixels, and the outline corner that each palm corner takes
FIST = [[(95, 486), (162, 475), (202, 551), (169, 641), (131, 686), (74, 651), (48, 596)], [(1102, 353), (1167, 366), (1204, 424), (1169, 507), (1065, 462), (1058, 412)]]
SEEN = [dict(a1=(160, 477), b1=(95, 486), c1=(48, 596), d1=(74, 651), f1=(192, 528)), dict(a1=(1102, 353), b1=(1167, 366), c1=(1204, 424), f1=(1062, 414))]
# cuff corners of the raised arms that the solve left outside the concept, and where they go
CUFFED = [dict(a4=(192, 530), a3=(212, 550)), dict(c4=(1172, 508), c3=(1153, 556))]
# raised palm, rotation and origin in the scene. Rows of claws and knuckles give its axes, the outline of the fist its last turn (fit/fist.py)
FISTS = [([[.3688, -.5459, .7523], [-.7677, .2773, .5776], [-.524, -.7906, -.3168]], [-.819, -.464, .9344]),
         ([[.1629, .8448, -.5096], [.8275, .1643, .5369], [.5373, -.5091, -.6723]], [.9331, -.1742, 1.1842])]
THICK = [(.1, .07), (.09, .07)]                                          # how far the palm side of the finger tips lies behind the back of the hand. The younger folds them flat on the palm
PAD = [.09, .06]                                            # how far the heel of the palm stands out
BULK = [dict(UpArm=1.1, Fore=1.1, Shin=1.14), dict(Shin=1.12)]   # the illustration's mass, on top of the solved widths
SLIDE = [.06, .11]                                          # how far the thick deltoid is pushed into the chest
LIFT = [(0, -.5, 1), (0, -.87, .5)]                          # which way the front of the raised arm faces, in the torso frame


class Body:
    def __init__(s, j):
        s.j, s.k, s.name = j, SIZE[j], NAMES[j]
        s.v, s.w, s.seg, s.f, s.tag, s.chart = [], [], [], [], [], []
        segs = ["Head", "Torso"] + [f"{n}.{side}" for n in LIMBS for side in "LR"]
        s.pose, s.at = {}, {}
        for seg in segs:
            turn, origin, corners = solved(j, seg)
            if seg[-1] == NEAR[j] and seg.startswith(HAND):  # depth is free in one picture. The concept draws this forearm over the shoulder block
                s_ = 1 - NEARER / np.linalg.norm(EYE - origin); origin = EYE + (origin - EYE) * s_; corners = {n: v * s_ for n, v in corners.items()}
            m = np.mean(list(corners.values()), 0); w = BULK[j].get(seg.split(".")[0], 1)
            s.pose[seg], s.at[seg] = (turn, origin), {n: m * [1, 1, 0] + (v - m * [1, 1, 0]) * [w, w, 1] for n, v in corners.items()} if w != 1 else corners
        m = matrix(*s.pose["Torso"]) @ TAIL(j); s.pose["Tail"] = m[:3, :3], m[:3, 3]

    def solid(s, seg, points, faces, tag, weight, chart=None):
        """points: name -> local corner. faces: lists of names. weight: bone, or name -> bone or {bone: share}."""
        start, order = len(s.v), list(points)
        for n in order:
            s.v.append(np.array(points[n], float)); s.seg.append(seg)
            w = weight(n) if callable(weight) else weight
            s.w.append({w: 1.} if isinstance(w, str) else w)
        faces = [list(f) for f in faces]
        # wind outward: make neighbouring faces agree, then flip all if the volume is negative
        edge = {}
        for i, f in enumerate(faces):
            for a, b in zip(f, f[1:] + f[:1]):
                edge.setdefault(frozenset((a, b)), []).append(i)
        for e, used in edge.items():
            assert len(used) == 2, (s.name, seg, tag, sorted(e), len(used))
        done, queue = {0}, [0]
        while queue:
            i = queue.pop(); pairs = set(zip(faces[i], faces[i][1:] + faces[i][:1]))
            for a, b in list(pairs):
                for k in edge[frozenset((a, b))]:
                    if k not in done:
                        if (a, b) in set(zip(faces[k], faces[k][1:] + faces[k][:1])):
                            faces[k].reverse()
                        done.add(k); queue.append(k)
        assert len(done) == len(faces), (seg, tag, "is not one piece")
        volume = sum(np.dot(points[f[0]], np.cross(points[f[i]], points[f[i + 1]])) for f in faces for i in range(1, len(f) - 1))
        for f in faces:
            if volume < 0:
                f.reverse()
            s.f.append([start + order.index(n) for n in f]); s.tag.append(tag)
            s.chart.append(chart(f) if callable(chart) else chart)

    def triangles(s):
        out = []
        for i, f in enumerate(s.f):
            if len(f) == 4:                                 # split along the diagonal that bulges outward
                p = [s.v[k] for k in f]
                bend = np.dot(np.cross(p[1] - p[0], p[2] - p[0]), p[3] - p[0])
                cut = [(0, 1, 2), (0, 2, 3)] if bend <= 0 else [(1, 2, 3), (1, 3, 0)]
            else:
                m, p = len(f), [np.asarray(s.v[k], float) for k in f]; flat = unit(sum(np.cross(p[k] - p[0], p[(k + 1) % m] - p[0]) for k in range(1, m)))
                fans = [[(a, (a + k) % m, (a + k + 1) % m) for k in range(1, m - 1)] for a in range(m)]    # fan from the corner that leaves no triangle flipped
                cut = max(fans, key=lambda fan: round(min(np.cross(p[y] - p[x], p[z] - p[x]) @ flat for x, y, z in fan), 9))
            out += [(i, t) for t in cut]
        return out


def loft(rings, close=True):
    """Side faces between rings of equal length, plus end caps."""
    out = [[a[i], a[(i + 1) % len(a)], b[(i + 1) % len(b)], b[i]] for a, b in zip(rings, rings[1:]) for i in range(len(a))]
    return out + ([list(rings[0]), list(rings[-1])] if close else [])


def both(faces):
    """Mirror faces written for the + side. Corners without a sign lie on the midline."""
    return faces + [[n[:-1] + "-" if n[-1] == "+" else n[:-1] + "+" if n[-1] == "-" else n for n in f] for f in faces]


# ---------------------------------------------------------------- parts
def head(b):
    k, p = b.k, dict(b.at["Head"])
    for n, v in dict(PB=(0, .13, .24), BM=(0, .26, .04), BL=(0, .2, -.17), NK=(0, -.06, -.21)).items():
        p[n] = A(*v) * k
    skull = both([["P0", "BrM", "Br+"], ["P0", "Br+", "CrE+"], ["CrE+", "Br+", "EB+"], ["Br+", "CR+", "R2+", "EB+"], ["EB+", "R2+", "CB+", "BK+"],
                  ["P0", "CrE+", "PB"], ["CrE+", "EB+", "BK+", "PB"], ["PB", "BK+", "BM"], ["BK+", "CB+", "BM"], ["CB+", "JB+", "BL", "BM"],
                  ["R2+", "J1+", "JB+", "CB+"], ["BrM", "I+", "Br+"], ["Br+", "I+", "CR+"], ["CR+", "I+", "B+"], ["CR+", "B+", "R2+"], ["B+", "MC+", "J1+", "R2+"], ["MC+", "J0+", "J1+"],
                  ["BrM", "I+", "B+", "T+"], ["T+", "F+", "B+"], ["F+", "L+", "MC+", "B+"], ["L+", "Ct+", "MC+"], ["Ct+", "Cb+", "J0+", "MC+"],
                  ["Cb+", "J0+", "NK"], ["J0+", "J1+", "JB+", "NK"], ["JB+", "BL", "NK"]])
    skull += [["BrM", "T+", "T-"], ["T+", "T-", "F-", "F+"], ["F+", "F-", "L-", "L+"], ["L+", "L-", "Ct-", "Ct+"], ["Ct+", "Ct-", "Cb-", "Cb+"], ["Cb+", "Cb-", "NK"]]
    if b.j:                                                 # the mouth corner lies deeper on the same sight line, so the grin opens in profile too
        r, _ = b.pose["Head"]; p["MC-"] = p["MC-"] + .07 * k * (r.T @ VIEW[2]); p["MC+"] = p["MC-"] * [-1, 1, 1]
    if b.j:                                                 # the younger laughs: cut the mouth open and give it a hollow
        lips = ["MC+", "L+", "L-", "MC-", "Ct-", "Ct+"]
        skull = [f for f in skull if set(f) not in ({"L+", "Ct+", "MC+"}, {"L-", "Ct-", "MC-"}, {"L+", "L-", "Ct-", "Ct+"})]
        mid = np.mean([p[n] for n in lips], 0)
        deep = {"g" + n: (p[n] - mid) * [.8, .6, .72] + mid + A(0, .13, .0) * k for n in lips}
        p |= deep
        skull += [[a, c, "g" + c, "g" + a] for a, c in zip(lips, lips[1:] + lips[:1])] + [["g" + n for n in lips]]
    used = {n for f in skull for n in f}
    front, mouth = {"P0", "CrE", "Br", "BrM"}, {"L", "Ct", "MC"}

    def chart(f):
        if any(n[0] == "g" for n in f):
            return "gum"
        if {n.rstrip("+-") for n in f} <= {"L", "Ct", "MC"}:
            return "ink"                                    # the step under the upper lip is the mouth line itself
        base = {n.rstrip("+-") for n in f}; side = "L" if any(n[-1] == "+" for n in f) else "R"
        if base <= front:
            return "forehead"
        if base <= {"T", "F", "L", "Ct", "Cb"} and any(n[-1] == "+" for n in f) and any(n[-1] == "-" for n in f):
            return "snout"
        if base <= {"BrM", "I", "B", "T"} and ("T" in base):
            return "bridge"
        if base & {"PB", "BM", "BL", "NK"}:
            return "fur"
        if "I" in base:
            return "eye" + side
        return ("cheek" if base & {"MC", "F", "L", "Ct"} else "face") + side
    b.solid("Head", {n: p[n] for n in p if n in used}, skull, "head", "Head", chart)

    r, o = b.pose["Head"]
    depth = lambda n: (r @ p[n] + o - EYE) @ VIEW[2]

    def lift(px, d):
        """Head-frame point under a concept pixel at a given distance."""
        return r.T @ (EYE + d * (VIEW[2] + (A(*px) - CENTRE) / CAM["focal"] @ VIEW[:2]) - o)

    def tooth(a, c, tip, d, thick, sides=(1,)):
        """Three-sided tooth from two base pixels and a tip pixel, bulging toward the viewer. Mirrored when sides is (1, -1)."""
        a, c, tip = (lift(q, d) for q in (a, c, tip)); front = (a + c) / 2 + unit(lift((0, 0), 1) - lift((0, 0), 2)) * thick * k
        away = unit(lift((0, 0), 2) - lift((0, 0), 1)) * .02 * k
        for g in sides:                                     # the root goes a little deeper than the lip
            pts = {n: v * [g, 1, 1] for n, v in dict(a=a + away, c=c + away, tip=tip, f=front).items()}
            b.solid("Head", pts, [["a", "c", "tip"], ["a", "f", "tip"], ["c", "f", "tip"], ["a", "c", "f"]], "tooth", "Head", "tooth")
    if b.j == 0:                                            # tusk standing on the lower lip in front of the cheek
        at = p["MC+"] * .8 + p["L+"] * .2; d = (r @ at + o - EYE) @ VIEW[2]
        tooth((351, 424), (382, 421), (366, 383), d - .012, .035)
    else:
        between = lambda m, n, t: depth(m) * (1 - t) + depth(n) * t
        lower, upper = depth("Ct-") + .015, between("MC-", "L-", .7) + .015
        tooth((931, 449), (950, 446), (940, 468), upper, .02); tooth((983, 443), (999, 441), (990, 462), depth("L+") + .02, .015)
        tooth((957, 445), (965, 444), (961, 456), depth("L-") + .02, .01); tooth((969, 443), (977, 442), (973, 454), depth("L-") + .03, .01)
        tooth((931, 510), (944, 510), (939, 489), lower, .015); tooth((965, 509), (975, 509), (970, 489), depth("Ct+") + .015, .015)
        c, w, back = (p["Ct+"] + p["Ct-"]) / 2, abs(p["Ct+"][0] - p["Ct-"][0]) * .42, p["gCt+"][1]
        T = {}
        for s, g in (("+", 1), ("-", -1)):
            T |= {"f" + s: A(g * w, c[1] + .015 * k, c[2] + .002), "F" + s: A(g * w * 1.05, c[1] + .02 * k, c[2] + .05 * k), "b" + s: A(g * w, back + .02 * k, c[2]), "B" + s: A(g * w * 1.2, back + .02 * k, c[2] + .12 * k)}
        b.solid("Head", T, loft([["f+", "f-", "b-", "b+"], ["F+", "F-", "B-", "B+"]]), "tongue", "Head", "tongue")

    nose = {n: p[n] for n in p if n[0] == "U"}
    if b.j:                                                 # the younger's nose stands out of the short muzzle, on the same pixels
        toward = r.T @ (EYE - o); nose = {n: v + unit(toward - v) * (.05 if n[1] != "1" else .035) * k for n, v in nose.items()}
    for s in "+-":                                          # hidden root inside the muzzle
        nose["U4" + s] = nose["U3" + s] * [1, 0, 1] + [0, nose["U1" + s][1] + (.02 + .06 * b.j) * k, 0]
        nose["U1" + s] = nose["U1" + s] - [0, 0, .004 * k]
    b.solid("Head", nose, both([["U1+", "U2+", "U3+", "U4+"]]) + [["U1+", "U1-", "U2-", "U2+"], ["U2+", "U2-", "U3-", "U3+"], ["U3+", "U3-", "U4-", "U4+"], ["U4+", "U4-", "U1-", "U1+"]], "nose", "Head", "nose")

    for s, g in (("+", 1), ("-", -1)):                      # ears: thick rim, front plate, tapered back
        o = {n: p[n + s] for n in ("E6", "E1", "E2", "E3", "E4")}
        o["E5"] = p["EB" + s] + A(-.02 * g, .0, -.07) * k
        o["E6"] = o["E6"] + A(-.05 * g, 0, -.05) * k
        mid = np.mean([o[n] for n in ("E1", "E2", "E3", "E5")], 0)
        rim = list(o)
        plate = {"N" + n[1]: o[n] + .17 * (mid - o[n]) + A(0, -.028, 0) * k for n in rim}
        plate["N1"], plate["N2"] = (p[n + s] * [1, 0, 1] + [0, plate[n][1], 0] for n in ("N1", "N2"))
        back = {"Q" + n[1]: mid + .62 * (o[n] - mid) + A(0, .055, -.02) * k for n in rim}
        names = [n[1] for n in rim]
        b.solid("Head", o | plate | back, loft([[c + n for n in names] for c in "NEQ"]), "ear", "Head",
                lambda f, s=s: ("earL" if s == "+" else "earR") if all(n[0] == "N" for n in f) else "fur")


def torso(b):
    k, p = b.k, dict(b.at["Torso"])
    add = dict(w3=(.24, .10, .06), w4=(.11, .16, .06), c3=(.33, .19, .43), c4=(.15, .33, .46), n2=((.36, .35)[b.j], -.03, .56), n3=(.28, .23, .65), n4=(.13, .37, .7),
               h1=(.09, -.17, .6), h2=((.26, .21)[b.j], -.02, (.73, .7)[b.j]), h3=(.19, (.185, .17)[b.j], (.84, .87)[b.j]), h4=(.08, (.24, .21)[b.j], (.91, .95)[b.j]))
    p |= {n + s: A(v[0] * g, *v[1:]) * k for n, v in add.items() for s, g in (("+", 1), ("-", -1))}
    ring = lambda c: [c + "1+", c + "2+", c + "3+", c + "4+", c + "4-", c + "3-", c + "2-", c + "1-"]
    for n in ("w1", "w2"):                                  # tuck the waist under the belt
        for s in "+-":
            p[n + s] = p[n + s] * [(.84, .96)[b.j], (.84, .92)[b.j], 0] + [0, 0, .04 * k]
    rows = [ring(c) for c in "wcnh"]
    share = {"w": {"Pelvis": .5, "Spine": .5}, "c": "Chest", "n": "Chest", "h": "Chest"}
    b.solid("Torso", {n: p[n] for r in rows for n in r}, loft(rows), "body", lambda n: share[n[0]],
            lambda f: "chest" if {n[:-1] for n in f} <= {"w1", "c1", "n1"} or {n[:-1] for n in f} <= {"w1", "w2", "c1", "c2"} else "fur")
    belt = {n + s: p[n + s] for n in ("t1", "t2", "b1", "b2") for s in "+-"}
    for s, g in (("+", 1), ("-", -1)):
        belt["b2" + s] = p["t2" + s] + A((.034, .012)[b.j] * g, 0, -.185) * k
        for c, z in (("t", .1), ("b", -.09)):
            belt[c + "3" + s] = A(.29 * g, .11, z) * k; belt[c + "4" + s] = A(.12 * g, .2, z) * k
    b.solid("Torso", belt, loft([ring("t"), ring("b")]), "belt", "Pelvis", lambda f: "belt" if {n[0] for n in f} == set("tb") else "trim")
    q = {}
    for s, g in (("+", 1), ("-", -1)):
        q |= {"u1" + s: A(.085 * g, -.19, -.05) * k, "u2" + s: A(.27 * g, -.03, -.05) * k, "u3" + s: A(.26 * g, .1, -.05) * k, "u4" + s: A(.11 * g, .18, -.05) * k,
              "p1" + s: p["p1" + s], "p3" + s: A(.15 * g, -.02, -.16) * k, "p4" + s: A(.13 * g, .1, -.16) * k, "p5" + s: A(.07 * g, .16, -.16) * k}
    q["p2"], q["p6"] = p["p2"], A(0, .07, -.23) * k
    low = ["p1+", "p3+", "p4+", "p5+", "p5-", "p4-", "p3-", "p1-"]
    b.solid("Torso", q, loft([ring("u"), low], False) + [ring("u")] + both([["p1+", "p3+", "p2"], ["p3+", "p4+", "p6", "p2"], ["p4+", "p5+", "p6"]]) + [["p1+", "p1-", "p2"], ["p5+", "p5-", "p6"]], "body", "Pelvis", "fur")
    six = [f"{i}" for i in range(6)]; T = {}                # tail: a short stub on its own bone, pointed like the mane
    for c, z, y, w in (("a", .05, 0, .07), ("b", -.06, 0, .105), ("c", -.15, -.015, .08)):
        T |= {c + i: A(w * np.cos(int(i) * np.pi / 3), y + .9 * w * np.sin(int(i) * np.pi / 3), z) * k for i in six}
    T["tip"] = A(0, -.06, -.27) * k
    b.solid("Tail", T, loft([[c + i for i in six] for c in "abc"], False) + [["a" + i for i in six]] + [["tip", "c" + i, "c" + str((int(i) + 1) % 6)] for i in six], "tail", "Tail", "fur")
    # mane: broad flat blades that overlap like shingles down the nape. The two outer ones on each side end at solved tips
    def blade(tip, root, across, h, w, t):
        tip, root = A(*tip), A(*root); axis = unit(tip - root); wide = unit(A(*across) - axis * (A(*across) @ axis)); up = np.cross(wide, axis); up = up * np.sign(up[2] + 1e-9)
        pts = dict(tip=tip, a=root + wide * w, b=root + up * t, c=root - wide * w, d=root - up * t * .5, r=root - axis * h)
        ring_ = ("ab", "bc", "cd", "da")
        b.solid("Torso", pts, [["tip", x, y] for x, y in ring_] + [["r", x, y] for x, y in ring_], "spike", "Chest", "fur")
    for s, g in (("+", 1), ("-", -1)):
        blade(p["m1" + s], A(.12 * g, .14, .78 + .06 * b.j) * k, (.6 * g, .3, -1), .06 * k, .13 * k, .11 * k)
        blade(p["m2" + s], A(.17 * g, .2, .71 - .03 * b.j) * k, (.5 * g, .3, -1), .06 * k, .135 * k, .11 * k)
        blade(A(.17 * g, .42, .44) * k, A(.13 * g, .28, .63) * k, (1, 0, 0), .06 * k, .13 * k, .06 * k)
    for tip, root in (((0, .36, .95), (0, .16, .88)), ((0, .47, .66), (0, .27, .8)), ((0, .45, .36), (0, .3, .6))):
        blade(A(*tip) * k, A(*root) * k, (1, 0, 0), .05 * k, .15 * k, .07 * k)


def sink(points, names, out, scale, move, k):
    """A smaller copy of a ring pushed into the neighbouring solid, so joints stay closed when they bend."""
    mid = np.mean([points[n] for n in names], 0)
    new = {out + n: mid + (points[n] - mid) * [scale, scale, 1] + A(*move) * k for n in names}
    points |= new
    return list(new)


def digit(b, seg, bone, root, side, tip, base, tag, fat, floor=False):
    """A finger or toe with its claw. The claw is a leaf shape whose root sits inside the digit, so it can never come off the skin.
    base: a point inside the paw. root, side, tip: middle and half width of the visible claw base, and its point."""
    axis = unit(tip - root); long = np.linalg.norm(tip - root); side = side - axis * (side @ axis); r = np.linalg.norm(side); side = side / r; up = np.cross(axis, side)
    base = root - unit(root - base) * max(np.linalg.norm(root - base), 2.1 * r)      # shorter than this the joint folds through itself
    along = root - base; along = unit(along - side * (along @ side)); rise = np.cross(along, side); rise = rise * np.sign(rise @ up + 1e-9)
    ring = lambda name, at, w, h, up_=up: {f"{name}{i}": at + r * (w * np.cos(i * np.pi / 3) * side + h * np.sin(i * np.pi / 3) * up_) for i in range(6)}
    stand = (lambda pts: {n: v * [1, 1, 0] + [0, 0, max(v[2], 0)] for n, v in pts.items()}) if floor else lambda pts: pts
    bend = root - along * r * .55 - axis * r * .55           # the last joint: between the finger's direction and the claw's
    out = along - axis; out = out / max(np.linalg.norm(out), .35); bend = bend + out * r * .28     # the inside of the bend stays open, the knuckle stands out
    skin = ring("a", base, fat[0], fat[1], rise) | ring("b", bend, fat[0], fat[1] * .82, unit(rise + up)) | ring("c", root + axis * r * .15, 1.14, 1.14)
    b.solid(seg, stand(skin), loft([[f"{c}{i}" for i in range(6)] for c in "abc"]), tag, bone, "fur")
    horn = ring("a", root - axis * r * .5, .8, .8) | ring("b", root + axis * long * .28, .93, .93) | dict(tip=tip)
    b.solid(seg, stand(horn), loft([[f"{c}{i}" for i in range(6)] for c in "ab"], False) + [[f"a{i}" for i in range(6)]] + [["tip", f"b{i}", f"b{(i + 1) % 6}"] for i in range(6)], "toe" if floor else "claw", bone, "claw")


def fingers(b, side):
    """The curled fingers as one closed block in the finger frame: heel on the end of the palm, knuckles, tips, each with an inner side.
    Outer corners are the solved ones. The inner side lies THICK behind them, the same on both hands."""
    g = 1 if side == "L" else -1; near = NEAR[b.j]; h = 1 if near == "L" else -1
    M = {n: matrix(*b.pose[f"{n}.{near}"]) for n in ("Palm", "Knuck", "Digits")}
    at = lambda seg, row: np.array([(M[seg] @ np.append(b.at[f"{seg}.{near}"][c + row], 1))[:3] for c in "abc"])
    top, mid, tip = at("Palm", "1"), at("Knuck", "k"), at("Digits", "r")
    along = unit(tip.mean(0) - mid.mean(0)); across = unit(mid[2] - mid[0] + tip[2] - tip[0])
    back = unit(np.cross(along, across)); back = back * np.sign(back @ (EYE - top[1]))
    shape = hull(b.j, [n + near for n in HAND])
    heel = top - along * .01 * b.k - back * .004 * b.k
    under = lambda row, thick, narrow: np.array([tuck(v, shape, 20) for v in row.mean(0) + narrow * (row - row.mean(0)) - back * thick * b.k])
    rows = {"h": heel, "k": mid, "r": tip, "H": under(heel, THICK[b.j][0], .75), "K": under(mid, THICK[b.j][0], .85), "R": under(tip, THICK[b.j][1], .9)}
    inv = np.linalg.inv(M["Digits"]); out = {c + r: (inv @ np.append(v, 1))[:3] * [g * h, 1, 1] for r, row in rows.items() for c, v in zip("abc", row)}
    return out | {c + "r": b.at["Digits." + side][c + "r"] for c in "abc"}


def arm(b, side):
    k, g = b.k, 1 if side == "L" else -1
    near = side == NEAR[b.j]
    six = lambda r: [c + str(r) for c in "abcdef"]
    p = dict(b.at["UpArm." + side])
    for r in range(4):                                      # flat inner side: never seen, and it must not cover the chest
        for c in "def" if near else "":
            p[c + str(r)] = p[c + str(r)] * [INNER, 1, 1]
    top = sink(p, six(0), "x", .6, (-(.05 if near else .13) * g, 0, .03), k)
    glyph = lambda f: "glyph" if near and len(f) == 4 and {n[-1] for n in f} in ({"1", "2"}, {"0", "1"}) and {n[0] for n in f} in ({"a", "b"}, {"b", "c"}, {"a", "f"}) else "fur"
    b.solid("UpArm." + side, p, loft([top] + [six(r) for r in range(4)]), "limb", "UpperArm." + side, glyph)
    p = dict(b.at["Fore." + side])
    arm_ = {n: p[n] for r in (0, 1, 2) for n in six(r)}
    if not near:                                            # the raised elbow is hidden: close it just behind the last seen ring
        mid = np.mean([p[n] for n in six(1)], 0)
        arm_ |= {c + "0": mid + .8 * (p[c + "1"] - mid) + A(0, 0, .035) * k for c in "abcdef"}
    mid = np.mean([p[n] for n in six(2)], 0)                # the forearm ends inside the cuff
    arm_ |= {n: mid + ((.975 if near else .9) if b.j else 1) * (p[n] - mid) for n in six(2)}
    top, low = sink(arm_, six(0), "x", .55, (0, 0, .06), k), sink(arm_, six(2), "y", .85, (0, 0, -.06), k)
    b.solid("Fore." + side, arm_, loft([top] + [six(r) for r in range(3)] + [low]), "limb", "Forearm." + side, "fur")
    b.solid("Fore." + side, {n: p[n] for r in (3, 4) for n in six(r)}, loft([six(3), six(4)]), "cuff", "Forearm." + side, lambda f: "cuff" if {n[-1] for n in f} == set("34") else "trim")
    # hand: a palm block and one curled finger block that is sunk in it. Both stay closed and clean when the fist folds
    p, d = dict(b.at["Palm." + side]), b.at["Digits." + side]
    pts = {n: p[n] for r in (0, 1) for n in six(r)}
    mid = np.mean([pts[n] for n in six(0)], 0)
    for n in six(0):                                        # the wrist comes out of the cuff, not over it
        pts[n] = mid + (pts[n] - mid) * [.9, .9, .6] - A(0, 0, .015) * k
    top = sink(pts, six(0), "x", .8, (0, 0, .05), k)
    hand, knuckle, finger = "Hand." + side, "Knuckles." + side, "Fingers." + side
    b.solid("Palm." + side, pts, loft([top, six(0), six(1)] ), "paw", hand, lambda f: "pad" if len(f) == 4 and {n[0] for n in f} in ({"f", "e"}, {"e", "d"}) and {n[-1] for n in f} == {"1", "0"} else "fur")
    block = fingers(b, side)
    if not near:
        block = shrinkwrap(*b.pose["Digits." + side], block, ["ak", "bk", "ck"], b.j)
    T = np.linalg.inv(b.rest_rel("Palm." + side, "Digits." + side))    # the block starts on the palm's own end corners
    block |= {c + "h": (T @ np.append(pts[c + "1"], 1))[:3] for c in "abc"}
    if b.j and not near:                                    # close the side of the younger's fist: the inner edge reaches the palm's lower corner
        block["aH"] = (T @ np.append(pts["f1"], 1))[:3]
    for c in "abc":                                         # the block stops short of the finger tips, so three fingers show
        for row, start in (("r", "k"), ("R", "K")):
            block[c + row] = block[c + row] * .55 + block[c + start] * .45
    ring = lambda r: [c + r for c in "abc"] + [c + r.upper() for c in "cba"]
    b.solid("Digits." + side, block, loft([ring(r) for r in "hkr"]), "paw", lambda n: {"r": finger, "k": knuckle, "h": hand}[n[-1].lower()], lambda f: "pad" if all(n[-1].isupper() for n in f) else "fur")
    # heel of the palm: a pad that fills the hollow behind the curled claws
    mean = lambda *n: np.mean([pts[c] for c in n], 0)
    out = unit(mean("d0", "e0", "f0", "d1", "e1", "f1") - mean("a0", "b0", "c0", "a1", "b1", "c1"))
    heel, mid = {}, mean("d0", "f0", "d1", "f1")
    for n in ("d0", "f0", "d1", "f1"):
        heel["i" + n], heel["o" + n] = pts[n] - out * .03 * k, mid + .72 * (pts[n] - mid) + out * PAD[b.j] * k
    q = ["d0", "f0", "f1", "d1"]
    b.solid("Palm." + side, heel, loft([["i" + n for n in q], ["o" + n for n in q]]), "paw", hand, "pad")
    for i in (1, 2, 3):
        l, r, t = d[f"l{i}"], d[f"r{i}"], d[f"t{i}"]
        s = (0, .5, 1)[i - 1]; across = lambda row: block["a" + row] * (1 - s) + block["c" + row] * s
        base = across("k") * .6 + across("K") * .4; base = base + .24 * (block["bk"] * .6 + block["bK"] * .4 - base)      # outer fingers start inside the block
        digit(b, "Digits." + side, finger, (l + r) / 2, (r - l) / 2 * 1.08, t, base, "paw", (1.32, 1.25))


def leg(b, side):
    k, g = b.k, 1 if side == "L" else -1
    quad = lambda r: [c + str(r) for c in ("fo", "fi", "bi", "bo")]
    p = dict(b.at["Thigh." + side])
    top = sink(p, quad(0), "x", .7, (-.03 * g, 0, .03), k)
    b.solid("Thigh." + side, p, loft([top] + [quad(r) for r in range(3)]), "limb", "Thigh." + side, "fur")
    p = dict(b.at["Shin." + side])
    top, low = sink(p, quad(0), "x", .8, (0, .03, .08), k), sink(p, quad(1), "y", .8, (0, .01, -.05), k)
    b.solid("Shin." + side, p, loft([top, quad(0), quad(1), low]), "limb", "Shin." + side, "fur")
    p = dict(b.at["Foot." + side])
    tips = [p.pop(f"c{i}") for i in (1, 2, 3)]
    for n in ("G1", "G4", "Ho", "Hi"):
        p[n] = p[n] * [1, 1, 0]
    for a, c in (("Ho", "So"), ("Hi", "Si")):               # a plain heel, no step
        p[a] = p[c] * [1, 1, 0] + A(0, -.01, 0) * k
    front = {n: p[n] for n in ("R2", "R3", "G1", "G4")}     # the toe face the concept shows. The foot stops short of it, so three toes stand out
    inward = unit(((p["fo0"] + p["fi0"]) / 2 - (p["R2"] + p["R3"]) / 2) * [1, 1, 0])
    for n in ("R1", "R2", "R3", "R4", "G1", "G4"):
        p[n] = p[n] + inward * .085 * k - A(0, 0, 0 if n[0] == "G" else .012) * k
    b.solid("Foot." + side, p, [quad(0), ["fo0", "fi0", "R3", "R2"], ["fo0", "R2", "R1"], ["fi0", "R4", "R3"], ["fo0", "R1", "So", "bo0"], ["fi0", "R4", "Si", "bi0"], ["R1", "G1", "Ho", "So"], ["R4", "G4", "Hi", "Si"],
                                ["bo0", "So", "Si", "bi0"], ["So", "Ho", "Hi", "Si"], ["R1", "R2", "G1"], ["R3", "R4", "G4"], ["R2", "R3", "G4", "G1"], ["G1", "G4", "Hi", "Ho"]], "foot", "Foot." + side, "fur")
    for i, tip in enumerate(tips):                          # roots sit in the toe face, evenly spread between its corners
        t = (.17, .5, .83)[i]
        top_, low_ = front["R2"] * (1 - t) + front["R3"] * t, front["G1"] * (1 - t) + front["G4"] * t
        root = top_ * .52 + low_ * .48
        digit(b, "Foot." + side, "Foot." + side, root, unit(front["G4"] - front["G1"]) * .049 * k, tip * [1, 1, 0], root + inward * .15 * k + A(0, 0, .05) * k, "foot", (1.4, 1.5), True)


# ---------------------------------------------------------------- skeleton: where each segment rests in the A-pose
def turn(down, front):
    d = unit(down); u = np.asarray(front, float); u = unit(u - d * (u @ d))
    return np.stack([np.cross(u, d), -u, -d], 1)


def matrix(r, t):
    m = np.eye(4); m[:3, :3], m[:3, 3] = r, t
    return m


# child segment -> parent, joint in the parent's frame (left side, older size). Read from the near limbs of the solve.
JOINT = {"UpArm": ("Torso", (.275, -.02, .41)), "Fore": ("UpArm", (-.03, -.0, -.215)), "Palm": ("Fore", (-.02, -.0, -.395)),
         "Thigh": ("Torso", (.17, .0, -.09)), "Shin": ("Thigh", (0, .02, -.3)), "Foot": ("Shin", (0, .01, -.345))}
# rest directions for the left limb: down axis and front axis in the parent's frame
AIM = {"UpArm": ((.66, -.02, -.75), (0, -1, 0)), "Fore": ((-.06, -.1, -1), (0, -1, 0)), "Palm": ((0, -.08, -1), (0, -1, 0)),
       "Thigh": ((.16, 0, -1), (.12, -1, 0)), "Shin": ((-.13, 0, -1), (0, -1, 0)), "Foot": ((0, 0, -1), (0, -1, 0))}
TAIL = lambda j, r=np.eye(3): matrix(np.eye(3), A(0, .13, -.175) * SIZE[j]) @ matrix(r, np.zeros(3)) @ matrix(turn((0, 1, .05), (0, -.05, 1)), np.zeros(3))      # joint and direction in the torso frame
HEADREST = (0, -.13, .75)


def hand_shape(j, child, side, kind):
    """How a finger segment sits on its parent in the solved open hand or the solved fist, mirrored to either side."""
    parent = {"Knuck": "Palm", "Digits": "Knuck"}[child]; source = NEAR[j] if kind == "open" else "LR"[NEAR[j] == "L"]
    a, b = (matrix(*solved(j, f"{n}.{source}")[:2]) for n in (parent, child))
    m = np.linalg.inv(a) @ b
    if source != side:
        m = np.diag([-1., 1, 1, 1]) @ m @ np.diag([-1., 1, 1, 1])
    return m


def rests(j, aim=AIM, torso_z=None):
    k = SIZE[j]
    out = {"Torso": matrix(np.eye(3), A(0, 0, (torso_z or .735) * k))}
    out["Head"] = out["Torso"] @ matrix(np.eye(3), A(*HEADREST) * k)
    for name, (parent, at) in JOINT.items():
        for side, g in (("L", 1), ("R", -1)):
            up = out[parent if parent == "Torso" else f"{parent}.{side}"]
            d, f = aim[name]
            r = turn(A(*d) * [g, 1, 1], A(*f) * [g, 1, 1])
            out[f"{name}.{side}"] = up @ matrix(r, A(*at) * [g, 1, 1] * k)
    for side in "LR":
        for child, parent in (("Knuck", "Palm"), ("Digits", "Knuck")):
            out[f"{child}.{side}"] = out[f"{parent}.{side}"] @ hand_shape(j, child, side, "open")
    out["Tail"] = out["Torso"] @ TAIL(j)
    for side in "LR":                                       # soles on the floor, level
        m = out["Foot." + side]; m[:3, :3] = turn((0, 0, -1), A(.2 if side == "L" else -.2, -1, 0)); m[2, 3] = 0
    return out


BONES = [("Root", None, None), ("Pelvis", "Root", "Torso"), ("Spine", "Pelvis", "Torso"), ("Chest", "Spine", "Torso"), ("Neck", "Chest", "Torso"), ("Head", "Neck", "Head"), ("Tail", "Pelvis", "Tail")]
for _s in "LR":
    BONES += [(f"UpperArm.{_s}", "Chest", f"UpArm.{_s}"), (f"Forearm.{_s}", f"UpperArm.{_s}", f"Fore.{_s}"), (f"Hand.{_s}", f"Forearm.{_s}", f"Palm.{_s}"), (f"Knuckles.{_s}", f"Hand.{_s}", f"Knuck.{_s}"), (f"Fingers.{_s}", f"Knuckles.{_s}", f"Digits.{_s}"),
              (f"Thigh.{_s}", "Pelvis", f"Thigh.{_s}"), (f"Shin.{_s}", f"Thigh.{_s}", f"Shin.{_s}"), (f"Foot.{_s}", f"Shin.{_s}", f"Foot.{_s}")]


def build(j):
    b = Body(j)
    b.rest = rests(j)
    b.rest_rel = lambda a, c: np.linalg.inv(b.rest[a]) @ b.rest[c]
    head(b); torso(b)
    for side in "LR":
        arm(b, side); leg(b, side)
    return b


if __name__ == "__main__":
    for j in (0, 1):
        b = build(j)
        print(b.name, len(b.v), "corners", len(b.triangles()), "triangles")
