"""Every key pose as a rigid matrix per segment, in world units with the body standing at its own centre. Needs only numpy.

The concept pose is the solve itself. The others walk the joint chain from the torso, then drop the lowest corner to the floor.
"""
import numpy as np
import geometry as G
from geometry import A, matrix, turn, unit

LABELS = "Rest Concept Illustration Left Right Up Down Raise Reach Flex Stride Crouch Guard Overhead".split()
STAND = [-.62, .62]                                         # where each rig sits in the scene
OPEN, FIST = "open", "fist"


def rot(x=0, y=0, z=0):
    x, y, z = np.radians([x, y, z])
    X = np.array([[1, 0, 0], [0, np.cos(x), -np.sin(x)], [0, np.sin(x), np.cos(x)]])
    Y = np.array([[np.cos(y), 0, np.sin(y)], [0, 1, 0], [-np.sin(y), 0, np.cos(y)]])
    Z = np.array([[np.cos(z), -np.sin(z), 0], [np.sin(z), np.cos(z), 0], [0, 0, 1]])
    return Z @ Y @ X


def about(point, r):
    return matrix(np.eye(3), point) @ matrix(r, np.zeros(3)) @ matrix(np.eye(3), -np.asarray(point, float))


def chain(j, height=.735, pelvis=(0, 0, 0), chest=(0, 0, 0), headturn=(0, 0, 0), hand=OPEN, **limb):
    """limb: name_side=(down, front) in the chest frame (arms) or pelvis frame (legs), hand: the solved open hand or the solved fist."""
    k = G.SIZE[j]; out = {"Torso": matrix(rot(*pelvis), A(0, 0, height * k))}
    out["Chest"] = out["Torso"] @ about(A(0, 0, .06) * k, rot(*chest))
    out["Head"] = out["Chest"] @ matrix(rot(*headturn), A(*G.HEADREST) * k)
    for name, (parent, at) in G.JOINT.items():
        for side, g in (("L", 1), ("R", -1)):
            frame = out["Torso" if name in ("Thigh", "Shin", "Foot") else "Chest"][:3, :3]
            up = out["Torso" if name == "Thigh" else "Chest" if name == "UpArm" else f"{parent}.{side}"]
            given = limb.get(f"{name}_{side}", limb.get(name))
            if given:
                r = frame @ turn(A(*given[0]) * [g, 1, 1], A(*given[1]) * [g, 1, 1])
            else:
                d, f = G.AIM[name]
                r = up[:3, :3] @ turn(A(*d) * [g, 1, 1], A(*f) * [g, 1, 1])
            if name == "Foot" and not given:                # soles stay level
                front = up[:3, :3] @ A(0, -1, 0); front[2] = 0
                r = turn((0, 0, -1), front if np.linalg.norm(front) > .2 else (.2 * g, -1, 0))
            out[f"{name}.{side}"] = matrix(r, (up @ np.append(A(*at) * [g, 1, 1] * k, 1))[:3])
            if name == "Palm":
                for child, parent_ in (("Knuck", "Palm"), ("Digits", "Knuck")):
                    out[f"{child}.{side}"] = out[f"{parent_}.{side}"] @ G.hand_shape(j, child, side, hand)
    return out


def ground(b, segs):
    low = min((segs[s] @ np.append(v, 1))[2] for s, v in zip(b.seg, b.v))
    lift = matrix(np.eye(3), A(0, 0, -low))
    return {n: lift @ m for n, m in segs.items()}


def concept(b):
    out = {n: matrix(r, o) for n, (r, o) in b.pose.items()}
    out["Chest"] = out["Torso"]
    return {n: matrix(np.eye(3), A(-STAND[b.j], 0, 0)) @ m for n, m in out.items()}


def illustration(b):
    """The concept stance pushed to the drawing: the older folds forward over his arms, the younger opens his chest and lifts his chin."""
    s, k = concept(b), b.k
    hip = s["Torso"] @ np.append(A(0, 0, .05) * k, 1); hip = hip[:3]
    upper = [n for n in s if n.split(".")[0] in ("Chest", "Head", "UpArm", "Fore", "Palm", "Knuck", "Digits")]
    side = s["Torso"][:3, 0]

    def tip(names, point, axis, degrees):
        import math
        a = unit(axis); c, q = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
        K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
        m = about(point, np.eye(3) + q * K + (1 - c) * K @ K)
        for n in names:
            s[n] = m @ s[n]

    def slide(names, *v):
        for n in names:
            s[n] = matrix(np.eye(3), A(*v) * k) @ s[n]
    limb = lambda g, *n: [f"{x}.{g}" for x in n]
    if b.j == 0:
        tip(upper, hip, side, 16)
        slide(["Head"], -.05, -.04, -.01)
        tip(["Head"], s["Head"][:3, 3], s["Head"][:3, 0], -19)
        slide(limb("R", "Fore", "Palm", "Knuck", "Digits"), -.04, 0, .06)
        slide(limb("L", "Fore", "Palm", "Knuck", "Digits"), .0, .02, .03)
        for g, back in (("L", -34), ("R", -20)):            # the hands do not lean with the chest
            tip(limb(g, "Palm", "Knuck", "Digits"), s["Palm." + g][:3, 3], side, back)
    else:
        tip(upper, hip, side, -4)
        tip(["Head"], s["Head"][:3, 3], s["Head"][:3, 0], -1)
        slide(["Head"], .03, 0, 0)
        slide(limb("L", "Fore", "Palm", "Knuck", "Digits"), .03, 0, .04)
        tip(limb("R", "Palm", "Knuck", "Digits"), s["Palm.R"][:3, 3], side, -18)
    return s


def frames(b):
    """Label -> segment matrices."""
    j = b.j; out = {}
    rest = dict(G.rests(j)); rest["Chest"] = rest["Torso"]
    out["Rest"] = rest
    out["Concept"], out["Illustration"] = concept(b), ground(b, illustration(b))
    out["Left"], out["Right"] = chain(j, headturn=(0, 0, 48)), chain(j, headturn=(0, 0, -48))
    out["Up"], out["Down"] = chain(j, headturn=(-22, 0, 0)), chain(j, headturn=(20, 0, 0))
    up = ((.3, -.15, 1), (0, -1, -.1))
    out["Raise"] = chain(j, UpArm=((1, -.2, .12), (0, -1, 0)), Fore=((.42, -.2, 1), (-1, -.3, 0)), Palm=((.3, -.3, 1), (-1, -.3, 0)), hand=FIST)
    out["Reach"] = chain(j, UpArm=((.2, -1, -.12), (-.2, 0, 1)), Fore=((.02, -1, .02), (-.2, 0, 1)), hand=OPEN)
    out["Flex"] = chain(j, chest=(6, 0, 0), headturn=(-4, 0, 0), UpArm=((.85, -.3, -.55), (0, -.6, .8)), Fore=((-.28, -1, -.2), (0, .1, -1)), Palm=((-.4, -1, .0), (0, 0, -1)), hand=FIST)
    out["Stride"] = chain(j, chest=(4, 0, 6), Thigh_L=((.12, -.62, -1), (.1, -1, .5)), Shin_L=((.0, -.05, -1), (.1, -1, 0)), Thigh_R=((.12, .42, -1), (.1, -1, -.35)), Shin_R=((0, .7, -1), (.1, -1, -.5)),
                          UpArm_L=((.5, .45, -1), (0, -1, -.3)), UpArm_R=((.45, -.55, -1), (0, -1, .4)), Fore_R=((.1, -.9, -.7), (0, -.6, 1)))
    low = dict(Thigh=((.75, -.85, -.4), (.3, -.3, 1)), Shin=((.0, .28, -1), (.35, -1, -.2)))
    out["Crouch"] = chain(j, chest=(24, 0, 0), headturn=(-20, 0, 0), UpArm=((.4, -.75, -.8), (0, -1, .5)), Fore=((-.12, -1, -.62), (-.3, -.6, 1)), hand=OPEN, **low)
    out["Guard"] = chain(j, chest=(10, 0, 0), headturn=(-8, 0, 0), UpArm=((.62, -.6, -.72), (-.2, -.8, .6)), Fore=((.02, -.8, .62), (-1, -.3, .3)), Palm=((.0, -.72, .78), (-1, -.3, .3)), hand=FIST,
                         Thigh=((.4, -.55, -.85), (.25, -.8, .5)), Shin=((.0, .22, -1), (.3, -1, -.1)))
    out["Overhead"] = chain(j, chest=(-4, 0, 0), UpArm=((.85, -.2, .75), (-.1, -1, -.2)), Fore=((.3, -.2, 1), (-1, -.3, 0)), Palm=((.2, -.4, 1), (-1, -.3, 0)), hand=FIST)
    sway = dict(Left=(0, 0, 25), Right=(0, 0, -25), Up=(18, 0, 0), Stride=(0, 0, -20), Crouch=(-12, 0, 0), Raise=(12, 0, 0), Overhead=(18, 0, 0))
    for n in out:
        if n not in ("Rest", "Concept"):
            out[n]["Tail"] = out[n]["Torso"] @ G.TAIL(j, rot(*sway.get(n, (0, 0, 0))))
    return {n: (ground(b, m) if n not in ("Rest", "Concept", "Illustration") else m) for n, m in out.items()}
