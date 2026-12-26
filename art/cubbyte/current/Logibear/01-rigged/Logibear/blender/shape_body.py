"""Everything below the head: a pear torso, two short legs, hollow gauntlets, two gems and the ring. Run in the live window.

The gems and the ring are their own objects, because the mirror must not double them.
"""
from math import cos, radians, sin
from pathlib import Path
import runpy

import bpy
from mathutils import Matrix, Vector

parts = runpy.run_path(str(Path(__file__).with_name("parts.py")))
Part, angles, write = parts["Part"], parts["angles"], parts["write"]

SIDE = [(0, -1), (.42, -1), (.86, -.56), (1, 0), (.86, .56), (.42, 1), (0, 1)]
# height, half width, half depth, shift to the back
TORSO = [(.27, .33, .27, .02), (.36, .53, .43, .0), (.56, .60, .50, -.005), (.80, .525, .45, .0), (1.02, .445, .36, .01), (1.20, .375, .29, .03)]
LEG = [(.46, .30, .17, .24), (.31, .325, .195, .24), (.17, .325, .125, .135)]
FOOT = [(.205, .128, .14, .01), (.12, .165, .185, .0), (0, .155, .183, .0)]
SHOULDER, AXIS = Vector((.415, .02, 1.115)), Vector((.766, 0, -.643))
# distance from the shoulder, radius. The wall turns inward at the mouth and ends deep inside.
GAUNTLET = [(0, .122), (.022, .148), (.07, .148), (.095, .115), (.24, .155), (.40, .245), (.57, .29), (.805, .238), (.82, .188), (.35, .10)]
DROPS = (-36, 0, 36)
GEMS = {"Amber": (-.175, .98, "Chest"), "Lavender": (.175, .60, "Pelvis")}
RING = dict(at=(0, .69, 1.045), wide=.85, tall=.955, thick=.068, corners=(6, 32, 58, 90, 122, 148, 174))


def gauntlet_frame():
    """Local z points back to the shoulder, local -y to the front."""
    z, y = -AXIS.normalized(), Vector((0, 1, 0))
    return Matrix.Translation(SHOULDER) @ Matrix((y.cross(z), y, z)).transposed().to_4x4()


def around(r, n=8, deep=None, start=180):
    """A ring that begins at the back, so the seam lies there. Zero degrees is the front."""
    return [(r * sin(a + radians(start)), -(deep or r) * cos(a + radians(start))) for a in angles(n)]


def torso():
    p = Part("Torso", "Chest", half=True)
    steps = [(.36, dict(Pelvis=1)), (.56, dict(Pelvis=.6, Spine=.4)), (.80, dict(Spine=.5, Chest=.5)), (9, dict(Chest=1))]
    p.weigh = lambda q: next(w for z, w in steps if q.z <= z + .01)
    p.tube([[(x * w, y * d + back, z) for x, y in SIDE] for z, w, d, back in TORSO[::-1]],
           island=lambda i: "front" if i < 3 else "back", ends=("hidden", "bottom"), axes=(0, 1))
    return p


def surface(x, z):
    """How far forward the belly is at this place."""
    (z0, *a), (z1, *b) = next((a, b) for a, b in zip(TORSO, TORSO[1:]) if a[0] <= z <= b[0])
    w, d, back = (p + (q - p) * (z - z0) / (z1 - z0) for p, q in zip(a, b))
    x = abs(x) / w
    return back - d * (1 - .44 * max(0, (x - .42) / .44) if x < .86 else .56 * (1 - x) / .14)


def leg():
    p = Part("Leg.L", "Thigh.L")
    p.weigh = lambda q: {"Thigh.L": 1} if q.z > .4 else {"Thigh.L": .5, "Shin.L": .5} if q.z > .2 else {"Shin.L": 1}
    p.tube([[(cx + x * 1.05, .02 + y, z) for x, y in around(r, deep=deep)] for z, cx, r, deep in LEG], ends=("hidden", "hidden"), axes=(0, 1))
    return p


def foot():
    p = Part("Foot.L", "Foot.L")
    p.tube([[(.325 + x * 1.06, back + y, z) for x, y in around(r, deep=deep)] for z, r, deep, back in FOOT], ends=("top", "sole"), axes=(0, 1))
    return p


def gauntlet():
    p = Part("Gauntlet.L", "UpperArm.L")
    made = [p.ring([(x, y, -t) for x, y in around(r)]) for t, r in GAUNTLET]
    q, down, outside = p.points, 0, made[:8]
    wide = [max((q[r[i]] - q[r[(i + 1) % 8]]).length for r in outside) for i in range(8)]
    for a, b in zip(outside, outside[1:]):
        down = p.loft(a, b, "side", down, wide)
    p.loft(made[7], made[8], "lip")
    p.loft(made[8], made[9], "inside")
    p.cap(made[0][::-1], "hidden", (0, 1))
    p.cap(made[9], "deep", (0, 1))
    p.move(gauntlet_frame())
    return p


def drops():
    """Three plump teardrops round the front, points up, sunk a little into the metal."""
    out = []
    for k, turn in enumerate(DROPS):
        p, a = Part(f"Drop{k}.L", "UpperArm.L"), radians(turn)
        def at(t, across, high):
            far = (.245 + (t - .40) * .045 / .17 if t < .57 else .29 - (t - .57) * .055 / .25) * .955 + high
            return (far * sin(a) + across * cos(a), -far * cos(a) + across * sin(a), -t)
        rings = [p.ring([at(t, w, -.014), at(t, w * .52, h), at(t, -w * .52, h), at(t, -w, -.014)]) for t, w, h in ((.545, .052, .046), (.640, .068, .062))]
        top, low = p.ring([at(.40, 0, -.006)])[0], p.ring([at(.72, 0, -.008)])[0]
        p.loft(rings[0], rings[1], "side")
        for tip, ring, sign in ((top, rings[0], 1), (low, rings[1], -1)):
            for i in range(4):
                j = (i + 1) % 4
                p.face([ring[i], ring[j], tip][::sign], "tip" if sign > 0 else "end", [((i - 2) * .04, 0), ((i - 1) * .04, 0), ((i - 1.5) * .04, .11 if sign > 0 else .07)][::sign])
        p.move(gauntlet_frame())
        out.append(p)
    return out


def stub():
    """A dark knob round the shoulder joint. It does not turn with the gauntlet, so it fills the narrow end wherever the gauntlet points."""
    p = Part("Stub.L", "Shoulder.L")
    frame = gauntlet_frame()
    knob = [[frame @ Vector((x, y, z)) for x, y in around(r)] for z, r in ((.03, .112), (-.06, .092))]
    root = [Vector((.12, .03 + y, 1.05 + x)) for x, y in around(.09)]
    p.tube([root, *knob], ends=("hidden", "hidden"), axes=(0, 1))
    return p


def gems():
    out = []
    for name, (x, z, bone) in GEMS.items():
        spots = [Vector((x + .12 * sin(a), surface(x + .12 * sin(a), z + .12 * cos(a)), z + .12 * cos(a))) for a in angles(8)]
        middle = sum(spots, Vector()) / 8
        normal = sum(((spots[i] - middle).cross(spots[(i + 1) % 8] - middle) for i in range(8)), Vector()).normalized()
        if normal.y > 0:
            normal.negate()
        under = [Vector((x + r * sin(a), surface(x + r * sin(a), z + r * cos(a)), z + r * cos(a))) for a in angles(24) for r in (0, .04, .08, .116)]
        middle += normal * max((s - middle).dot(normal) for s in under)  # so the belly's edges never break through
        up = (Vector((0, 0, 1)) - normal * normal.z).normalized()
        across = up.cross(normal)
        p = Part("Gem" + name, bone)
        made = [p.ring([middle + (across * sin(a) + up * cos(a)) * r + normal * h for a in angles(8)])
                for r, h in ((.126, -.07), (.114, .003), (.082, .003), (.046, .022))]
        plane = lambda i: ((p.points[i] - middle).dot(across), -(p.points[i] - middle).dot(up))
        for a, b in zip(made, made[1:]):
            for i in range(8):
                ids = [a[i], a[(i + 1) % 8], b[(i + 1) % 8], b[i]]
                p.face(ids, "face", [plane(v) for v in ids])
        p.face(made[-1], "face", [plane(v) for v in made[-1]])
        p.face(made[0][::-1], "hidden", [plane(v) for v in made[0][::-1]])
        out.append(p)
    return out


def ring():
    """Two halves, open at the top and the bottom."""
    out, t = [], RING["thick"]
    for side, sign in (("L", 1), ("R", -1)):
        p = Part("Ring" + side, "Ring")
        sections = []
        for a in map(radians, RING["corners"]):
            c = Vector((sign * RING["wide"] * sin(a), 0, RING["tall"] * cos(a)))
            out_ = Vector((sign * sin(a) / RING["wide"], 0, cos(a) / RING["tall"])).normalized() * t
            deep = Vector((0, t, 0))
            sections.append([Vector(RING["at"]) + c + q for q in (-out_ - deep, out_ - deep, out_ + deep, -out_ + deep)])
        p.tube(sections, axes=(1, 2))
        out.append(p)
    return out


def own(name):
    """An object of its own on the rig, without the mirror."""
    o = bpy.data.objects.get(name)
    if not o:
        o = bpy.data.objects.new(name, bpy.data.meshes.new(name))
        bpy.context.scene.collection.objects.link(o)
        o.parent = bpy.data.objects["Rig"]
        o.modifiers.new("Rig", "ARMATURE").object = o.parent
    return o


if __name__ == "__main__":
    write(bpy.data.objects["Body"], [torso(), leg(), foot(), gauntlet(), *drops(), stub()])
    write(own("Gems"), gems())
    write(own("RingMesh"), ring())
