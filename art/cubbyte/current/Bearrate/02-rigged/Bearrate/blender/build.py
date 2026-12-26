"""Both Bearrate bodies from rings, pinned to the official art. Run: blender -b --factory-startup --python-exit-code 1 -P build.py
History once the shape is locked: from then on Bearrate.blend is the source."""
from pathlib import Path
import json
import runpy

import bmesh
import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
REPO = next(p for p in HERE.parents if (p / "project.godot").is_file())
r = runpy.run_path(str(REPO / "scripts/character_rings.py"))
ring, part, halves, patch, claw = (r[k] for k in ("ring", "part", "halves", "patch", "claw"))
UP = (0, 0, 1)
bpy.ops.wm.read_factory_settings(use_empty=True)
TILES = {}


SIZES = dict(Head=(128, 80), EyeStrip=(128, 20), Sign=(38, 34), Shoulder=(30, 26),
             Chest=(56, 44), Back=(28, 40), Nose=(12, 12), Ear=(16, 16), Rings=(44, 24), Strap=(24, 16), Hips=(20, 14), UpperArm=(30, 20),
             Forearm=(36, 26), Cuff=(40, 14), Hand=(30, 24), Palm=(22, 24), Thumb=(12, 12), Claw=(10, 12), Thigh=(36, 28), Shin=(24, 18),
             Foot=(40, 24), FootSide=(10, 24), Toe=(12, 12), Mane=(14, 12), Tail=(16, 10), Snout=(28, 22), Mouth=(12, 22), Jaw=(20, 22), Tooth=(6, 8))


def pack(sizes, wide=256, high=128):
    """Each tile, tallest first, goes to the highest free spot."""
    floor, out = [0] * wide, {}
    for name, (w, h) in sorted(sizes.items(), key=lambda s: (-s[1][1], -s[1][0], s[0])):
        y, x = min((max(floor[x:x + w]), x) for x in range(wide - w + 1))
        if y + h > high:
            raise ValueError(f"No room for {name}: {y + h - high} rows short")
        out[name] = (x, y, w, h)
        floor[x:x + w] = [y + h] * w
    print("Free rows, middle column:", high - sorted(floor)[wide // 2])
    x, y, w, h = out["EyeStrip"]  # four frames side by side: the game moves the eye material's UVs by 32 texels
    for i, frame in enumerate(("Eyes", "EyesAngry", "EyesHurt", "EyesClosed")):
        out[frame] = (x + i * 32, y, 32, h)
    return out


def Atlas(body):
    if not TILES:
        TILES.update(dict.fromkeys(("Older", "Younger"), pack(SIZES)))
    return lambda name: TILES[body][name]


def loop(y, points):
    """A closed ring from half an outline, chin to top. Corner 0 is the chin, then the character's left side."""
    left = [Vector((x, y, z)) for x, z in points]
    return left + [Vector((-p.x, p.y, p.z)) for p in left[-2:0:-1]]


def round_pins(points):
    """Both halves of a ring show the near side of the drawing. Points run from chin to top."""
    return points + points[-2::-1]


def runs(points):
    """The direction of a limb at each of its points."""
    p = [Vector(q) for q in points]
    return [p[min(i + 1, len(p) - 1)] - p[max(i - 1, 0)] for i in range(len(p))]


def limb(name, spec, patches, close=(False, False), corners=6, mirror=True):
    """spec: centre, half width, half depth for each ring."""
    ways = runs([s[0] for s in spec])
    return part(name, [ring(c, w, d, a, corners=corners) for (c, w, d), a in zip(spec, ways)], patches, close, mirror)


def retile(o, faces, tile, right, up):
    """Move some faces to their own tile, laid out as they look straight on. Mirrored for the character's right side."""
    mesh = o.data
    layer = mesh.uv_layers["Atlas"].data
    right, up = Vector(right).normalized(), Vector(up).normalized()
    for side in (1, -1):
        mine = [f for f in faces if f.center.x * side > 0]
        flat = {i: (Vector((mesh.vertices[v].co.x * side, *mesh.vertices[v].co.yz))) for f in mine for i, v in zip(f.loop_indices, f.vertices)}
        flat = {i: (c.dot(right), c.dot(up)) for i, c in flat.items()}
        low = [min(c[k] for c in flat.values()) for k in (0, 1)]
        high = [max(c[k] for c in flat.values()) for k in (0, 1)]
        x, y, w, h = tile
        for i, c in flat.items():
            u, v = ((c[k] - low[k]) / (high[k] - low[k]) for k in (0, 1))
            layer[i].uv = (x + .5 + u * (w - 1)) / 256, 1 - (y + .5 + (1 - v) * (h - 1)) / 128


def eyes(o, corners, rings, right, up, tile, count=10):
    """The faces between two corners and two rings, on both sides, get the eye material later."""
    wanted = {(r_, k) for r_ in rings for k in (corners, count - 1 - corners)}
    faces = [f for f in o.data.polygons if (f.index // count, f.index % count) in wanted and f.index < count * (len(o.data.vertices) // count)]
    retile(o, faces, tile, right, up)
    o["eyes"] = [f.index for f in faces]


def ear(centre, way, rim, hole, a):
    side = way.cross(Vector(UP)).normalized()
    turned = Vector(UP) * .924 + side * .383  # a flat side on top, not a point
    return [ring(centre + way * d, q, q, a, turned, 8) for d, q in ((-.085, rim * .80), (0, rim), (-.005, hole))]


def puff(n, way):
    """The first lid is the back of the ear: round it out. The second is the hollow."""
    for side in ("L", "R"):
        o = bpy.data.objects[f"{n}Ear.{side}"]
        w = Vector((way.x * (1 if side == "L" else -1), way.y, way.z))
        o.data.vertices[24].co -= w * .035
        o.data.vertices[25].co -= w * .035


def snout(o, tile, out):
    """The front of the muzzle, straight on in its own tile and rounded forward. The back of the head is rounded too."""
    o.data.vertices[len(o.data.vertices) - 2].co.y += .055
    o.data.vertices[len(o.data.vertices) - 1].co.y -= out
    faces = [f for f in o.data.polygons if len(o.data.vertices) - 1 in f.vertices]
    layer = o.data.uv_layers["Atlas"].data
    spots = {i: o.data.vertices[v].co for f in faces for i, v in zip(f.loop_indices, f.vertices)}
    (a, b), (c, d) = ((min(p[k] for p in spots.values()), max(p[k] for p in spots.values())) for k in (0, 2))
    x, y, w, h = tile
    for i, p in spots.items():
        layer[i].uv = (x + .5 + (p.x - a) / (b - a) * (w - 1)) / 256, 1 - (y + .5 + (d - p.z) / (d - c) * (h - 1)) / 128


def nail(name, base, tip, thick, ridge, pins, tile, mirror=True, slim=False):
    """A four-sided claw with its ridge towards `ridge`. Slim: only one face on the side away from it."""
    way = Vector(tip) - Vector(base)
    foot = ring(base, thick, thick * .92, way, ridge, 4)
    if slim:
        foot[2] = foot[1].copy()
    made = part(name, [foot, [Vector(tip)] * 4], halves([pins[:2], [pins[2], pins[2]]], tile), (False, False), mirror)
    for o in made:
        b = bmesh.new()
        b.from_mesh(o.data)
        bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-6)
        b.to_mesh(o.data)
        b.free()
    return made


def older():
    t, n = Atlas("Older"), "Older"
    # Head, back to front. Each ring from chin to top: chin, jaw, cheek, temple, brow, top
    head = [
        (.18, [(0, 1.42), (.16, 1.44), (.24, 1.55), (.22, 1.69), (.14, 1.79), (0, 1.82)]),
        (-.05, [(0, 1.33), (.26, 1.37), (.365, 1.52), (.32, 1.71), (.195, 1.84), (0, 1.875)]),
        (-.21, [(0, 1.31), (.25, 1.35), (.355, 1.50), (.30, 1.69), (.18, 1.82), (0, 1.855)]),
        (-.325, [(0, 1.31), (.20, 1.35), (.285, 1.48), (.235, 1.655), (.145, 1.775), (0, 1.80)]),
        # The muzzle is a stub on a wide face, with a step all round. A head that narrows into it looks like a wolf
        (-.36, [(0, 1.30), (.175, 1.335), (.222, 1.47), (.17, 1.60), (.095, 1.655), (0, 1.672)]),
        (-.475, [(0, 1.31), (.17, 1.345), (.212, 1.47), (.17, 1.585), (.10, 1.638), (0, 1.655)]),
        (-.545, [(0, 1.345), (.125, 1.365), (.16, 1.465), (.135, 1.56), (.08, 1.607), (0, 1.618)])]
    pins = [
        [(445, 445), (488, 425), (508, 378), (490, 320), (448, 280), (408, 262)],
        [(400, 462), (445, 435), (465, 375), (440, 300), (400, 255), (350, 232)],
        [(370, 462), (405, 440), (425, 380), (402, 305), (348, 262), (300, 258)],
        [(330, 458), (375, 435), (385, 390), (368, 342), (306, 318), (262, 300)],
        [(290, 455), (322, 440), (330, 395), (320, 352), (287, 338), (255, 326)],
        [(245, 448), (258, 432), (262, 392), (258, 362), (248, 342), (235, 331)],
        [(196, 434), (212, 428), (222, 392), (222, 366), (215, 352), (206, 345)]]
    o, = part(n + "Head", [loop(*h) for h in head], [patch(0, 1, [round_pins(p) for p in pins], t("Head"))], (True, True))
    eyes(o, 3, (2, 3), (.80, .55, -.12), (-.12, .25, 1), t("Eyes"))
    snout(o, t("Snout"), .038)
    for v in o.data.vertices:  # furthest forward at the nose, and back towards the chin
        if v.co.y < -.45:
            v.co.y += max(0, 1.60 - v.co.z) * .22
    part(n + "Nose", [ring((0, y, z), w, h, (0, -1, 0), UP) for y, z, w, h in ((-.495, 1.622, .088, .043), (-.578, 1.592, .098, .056))],
         halves([[(182, 336), (212, 348)], [(172, 344), (182, 372)]], t("Nose")), (False, True))
    nail(n + "Tooth", (.210, -.415, 1.436), (.232, -.435, 1.580), .046, (.8, -.6, 0), [(384, 985), (408, 985), (400, 1035)], t("Tooth"), mirror=False)
    a = (.16, -1, .12)
    c0, e = Vector((.265, -.035, 1.85)), lambda q: [(449 + q * s, 222 - q * c) for s, c in ((0, 1), (.5, .87), (.87, .5), (.98, .17))]
    way = Vector(a).normalized()
    part(n + "Ear.L", ear(c0, way, .148, .060, a),
         halves([e(56), e(60), e(22)], t("Ear")), (True, True), True)
    puff(n, way)
    # Torso and belt, top to bottom
    body = [(1.50, .04, .30, .20), (1.33, .03, .42, .29), (1.15, .0, .39, .30), (.98, -.01, .32, .26), (.80, -.01, .27, .235)]
    rings = [ring((0, y, z), w, d, corners=8) for z, y, w, d in body]
    near = [[(333, 540), (375, 520), (430, 495)], [(332, 572), (385, 540), (440, 515)],
            [(345, 615), (400, 595), (448, 610)], [(360, 670), (408, 655), (452, 650)], [(372, 716), (415, 708), (450, 700)]]
    far = [[(333, 540), (318, 545), (300, 532)], [(332, 572), (303, 560), (280, 540)],
           [(345, 615), (310, 610), (285, 600)], [(360, 670), (330, 665), (302, 655)], [(372, 716), (340, 710), (302, 700)]]
    back = [[(150, 795), (250, 840)], [(140, 805), (260, 850)], [(150, 820), (270, 860)], [(170, 835), (290, 865)], [(190, 845), (300, 868)]]
    x, y, w, h = t("Chest")
    b = t("Back")
    part(n + "Torso", rings, [patch(0, .25, near, (x + 28, y, 28, h)), patch(1, .75, far, (x + 28, y, -28, h)),
                              patch(.5, .25, back, b), patch(.5, .75, back, b)], (False, False))
    belt(n, t, (.90, .74), (.285, .25), (.30, .265), (.35, .205, -.283), (284, 710, 438, 815))
    limb(n + "Hips", [((0, -.0, .80), .27, .235), ((0, 0, .66), .275, .235), ((0, 0, .52), .13, .16)],
         halves([[(370, 828), (300, 830)], [(385, 850), (310, 860)], [(380, 875), (240, 870)]], t("Hips")), corners=6, mirror=False)
    # Arms
    shoulder = [((.40, .02, 1.545), .09, .10), ((.445, .02, 1.47), .205, .215), ((.51, .02, 1.315), .25, .27), ((.565, .02, 1.14), .19, .205)]
    sign = [[(520, 428), (560, 422), (600, 430)], [(488, 482), (560, 440), (645, 465)], [(452, 540), (550, 530), (655, 535)], [(470, 582), (560, 586), (638, 565)]]
    arms(n, shoulder, sign, t,
         [((.57, .02, 1.20), .17, .18), ((.65, .01, 1.0), .16, .17)],
         [[(480, 610), (655, 590)], [(490, 685), (670, 670)]],
         [((.64, .0, 1.05), .15, .16), ((.705, -.01, .895), .21, .22), ((.755, -.03, .74), .165, .175)],
         [[(545, 692), (672, 688)], [(528, 735), (672, 735)], [(515, 778), (632, 794)]],
         [((.75, -.03, .77), .182, .195), ((.785, -.05, .645), .205, .22)],
         [[(468, 788), (530, 782), (590, 795), (626, 830)], [(436, 848), (500, 842), (560, 858), (605, 893)]],
         [((.775, -.045, .69), .16, .185), ((.815, -.075, .545), .215, .285), ((.82, -.095, .43), .172, .252)],
         [[(430, 868), (500, 862), (572, 882)], [(388, 915), (480, 900), (588, 925)], [(372, 955), (470, 948), (570, 968)]],
         [(380, 985), (418, 985), (402, 1045)],
         [((.83, -.245, .465), (.79, -.335, .235)), ((.84, -.095, .44), (.80, -.165, .205)), ((.83, .055, .46), (.79, .010, .235))], .082,
         [((.735, -.23, .62), .092), ((.665, -.355, .485), .080)], ((.665, -.350, .515), (.635, -.415, .355)))
    # Legs
    legs(n, t, [((.17, .0, .72), .17, .17), ((.223, -.035, .52), .212, .218), ((.23, -.0, .31), .13, .135)],
         [[(170, 785), (290, 785)], [(125, 830), (325, 840)], [(125, 868), (320, 870)]],
         [((.23, .0, .36), .12, .125), ((.235, .02, .13), .135, .14)],
         [[(200, 890), (235, 890)], [(212, 945), (250, 945)]],
         [((.24, .165, .07), .12, .07), ((.24, .04, .115), .165, .115), ((.245, -.17, .085), .195, .085), ((.25, -.275, .045), .175, .045)],
         [[(235, 966), (268, 985), (300, 1030)], [(195, 966), (238, 990), (275, 1055)], [(125, 975), (175, 995), (215, 1055)], [(80, 1002), (130, 1008), (200, 1022)]],
         [(530, 1090), (580, 1090), (556, 1150)], .106, -.262, -.41, .062)
    spike = [(530, 288), (560, 325), (572, 292)]
    mane(n, t, spike, [((.0, .11, 1.75), (0, .37, 1.77), .18, .10), ((.0, .15, 1.59), (0, .42, 1.67), .24, .11),
                       ((.17, .10, 1.62), (.27, .36, 1.70), .17, .11), ((-.17, .10, 1.62), (-.27, .36, 1.70), .17, .11),
                       ((.16, .10, 1.50), (.30, .36, 1.55), .19, .11), ((-.16, .10, 1.50), (-.30, .36, 1.55), .19, .11)])
    tail(n, t, [((0, .17, .70), .075, .075), ((0, .27, .725), .115, .11), ((0, .375, .755), .045, .045)])


def younger():
    t, n = Atlas("Younger"), "Younger"
    # From the third-last ring on, chin and jaw follow the upper lip. The jaw is its own part
    head = [
        (.17, [(0, 1.25), (.14, 1.27), (.21, 1.36), (.20, 1.48), (.13, 1.58), (0, 1.61)]),
        (-.04, [(0, 1.17), (.22, 1.205), (.32, 1.335), (.29, 1.50), (.185, 1.635), (0, 1.675)]),
        (-.18, [(0, 1.17), (.215, 1.20), (.312, 1.315), (.272, 1.48), (.17, 1.615), (0, 1.655)]),
        (-.28, [(0, 1.19), (.185, 1.22), (.262, 1.315), (.212, 1.445), (.133, 1.555), (0, 1.58)]),
        (-.315, [(0, 1.335), (.145, 1.335), (.185, 1.355), (.145, 1.425), (.088, 1.478), (0, 1.494)]),
        (-.395, [(0, 1.318), (.14, 1.305), (.175, 1.35), (.15, 1.43), (.092, 1.480), (0, 1.494)]),
        (-.448, [(0, 1.322), (.105, 1.312), (.138, 1.355), (.12, 1.418), (.075, 1.458), (0, 1.468)])]
    pins = [
        [(825, 474), (800, 458), (788, 433), (806, 400), (848, 335), (870, 305)],
        [(860, 480), (828, 468), (812, 432), (825, 385), (852, 318), (900, 302)],
        [(880, 485), (855, 468), (842, 430), (838, 390), (866, 340), (915, 318)],
        [(905, 488), (890, 465), (878, 428), (880, 402), (904, 350), (932, 340)],
        [(985, 418), (925, 417), (906, 408), (908, 392), (925, 368), (942, 358)],
        [(985, 418), (958, 408), (945, 396), (942, 382), (950, 366), (962, 356)],
        [(985, 418), (985, 402), (985, 390), (980, 375), (980, 362), (985, 354)]]
    o, = part(n + "Head", [loop(*h) for h in head], [patch(0, 1, [round_pins(p) for p in pins], t("Head"))], (True, True))
    eyes(o, 3, (2, 3), (.80, .55, -.12), (-.12, .25, 1), t("Eyes"))
    snout(o, t("Snout"), .032)
    part(n + "Nose", [ring((0, y, z), w, h, (0, -1, 0), UP) for y, z, w, h in ((-.395, 1.462, .072, .034), (-.474, 1.437, .080, .045))],
         halves([[(1000, 345), (978, 354)], [(1006, 350), (1000, 372)]], t("Nose")), (False, True))
    # Jaw: corner 0 is the middle of the tongue, then lip, side, chin
    jaw = [(-.19, 1.255, 1.345, 1.21, 1.13, .19, .185), (-.32, 1.185, 1.265, 1.115, 1.060, .17, .165), (-.402, 1.170, 1.220, 1.100, 1.062, .138, .13)]
    rings = [[Vector(p) for p in ((0, y, zi), (w, y, zl), (ws, y, zs), (0, y, zb), (-ws, y, zs), (-w, y, zl))] for y, zi, zl, zs, zb, w, ws in jaw]
    inside = [[(950, 425), (930, 425)], [(966, 442), (940, 442)], [(970, 462), (965, 466)]]
    outside = [[(908, 428), (902, 445), (905, 462)], [(928, 445), (922, 465), (942, 487)], [(960, 474), (965, 482), (975, 490)]]
    ins, out = t("Mouth"), t("Jaw")
    part(n + "Jaw", rings, [patch(0, 1 / 6, inside, ins), patch(1, 5 / 6, inside, ins), patch(1 / 6, .5, outside, out), patch(5 / 6, .5, outside, out)], (False, True))
    bpy.data.objects[n + "Jaw"].data.vertices[18].co.y -= .018
    tooth = [(384, 985), (408, 985), (400, 1035)]  # clean ivory from a claw
    for name, base, tip, thick in (("ToothUp0.L", (.098, -.418, 1.325), (.098, -.423, 1.262), .024), ("ToothUp1.L", (.037, -.446, 1.325), (.037, -.446, 1.285), .017),
                                   ("ToothDown.L", (.118, -.365, 1.230), (.116, -.370, 1.277), .020)):
        nail(n + name, base, tip, thick, (.4, -1, 0), tooth, t("Tooth"), slim=True)
    a = (.16, -1, .12)
    c0, e = Vector((.245, -.025, 1.645)), lambda q: [(792 - q * s, 333 - q * c) for s, c in ((.64, .77), (.87, .5), (.98, .17), (.98, -.17))]
    way = Vector(a).normalized()
    part(n + "Ear.L", ear(c0, way, .142, .058, a),
         halves([e(50), e(54), e(20)], t("Ear")), (True, True), True)
    puff(n, way)
    body = [(1.31, .03, .22, .15), (1.17, .02, .305, .22), (1.02, .0, .285, .225), (.87, -.005, .24, .195), (.71, -.005, .215, .185)]
    rings = [ring((0, y, z), w, d, corners=8) for z, y, w, d in body]
    # Near is the character's right here
    near = [[(955, 542), (935, 525), (900, 520)], [(975, 570), (940, 560), (915, 560)],
            [(975, 610), (930, 610), (912, 620)], [(985, 668), (935, 665), (905, 680)], [(988, 718), (940, 712), (890, 715)]]
    far = [[(955, 542), (985, 565), (985, 560)], [(975, 570), (1000, 578), (1012, 572)],
           [(975, 610), (1005, 610), (1024, 620)], [(985, 668), (1005, 670), (1018, 680)], [(988, 718), (1000, 715), (1012, 705)]]
    back = [[(1080, 840), (1040, 870)], [(1085, 850), (1035, 885)], [(1080, 855), (1030, 885)], [(1070, 865), (1030, 890)], [(1060, 870), (1030, 890)]]
    x, y, w, h = t("Chest")
    b = t("Back")
    part(n + "Torso", rings, [patch(0, .25, far, (x + 28, y, 28, h)), patch(1, .75, near, (x + 28, y, -28, h)),
                              patch(.5, .25, back, b), patch(.5, .75, back, b)], (False, False))
    belt(n, t, (.80, .655), (.228, .195), (.24, .21), (.30, .18, -.228), (912, 715, 1044, 811))
    limb(n + "Hips", [((0, 0, .71), .215, .185), ((0, 0, .59), .22, .19), ((0, 0, .46), .10, .13)],
         halves([[(1075, 850), (1040, 850)], [(1080, 860), (1030, 865)], [(1075, 880), (1030, 885)]], t("Hips")), corners=6, mirror=False)
    shoulder = [((.30, .02, 1.32), .06, .07), ((.33, .02, 1.27), .135, .145), ((.38, .02, 1.155), .17, .18), ((.42, .02, 1.03), .13, .145)]
    sign = [[(850, 503), (810, 497), (775, 503)], [(880, 535), (810, 500), (740, 530)], [(894, 580), (810, 575), (728, 580)], [(880, 612), (805, 622), (742, 604)]]
    arms(n, shoulder, sign, t,
         [((.425, .02, 1.07), .118, .125), ((.48, .01, .89), .112, .12)],
         [[(835, 645), (745, 648)], [(828, 705), (738, 706)]],
         [((.475, .0, .93), .105, .11), ((.52, -.01, .79), .136, .145), ((.555, -.025, .67), .115, .122)],
         [[(822, 715), (742, 718)], [(838, 750), (752, 765)], [(838, 782), (745, 805)]],
         [((.55, -.025, .69), .128, .135), ((.575, -.04, .59), .145, .155)],
         [[(850, 796), (800, 800), (750, 825), (724, 852)], [(866, 832), (820, 838), (775, 862), (750, 898)]],
         [((.57, -.035, .625), .115, .134), ((.597, -.06, .51), .153, .208), ((.60, -.075, .415), .122, .183)],
         [[(880, 848), (820, 845), (768, 880)], [(925, 878), (850, 875), (765, 912)], [(932, 885), (850, 908), (790, 938)]],
         [(380, 985), (418, 985), (402, 1045)],
         [((.608, -.185, .445), (.58, -.252, .265)), ((.615, -.075, .425), (.585, -.128, .24)), ((.608, .035, .44), (.58, .002, .265))], .061,
         [((.54, -.17, .57), .066), ((.49, -.265, .46), .057)], ((.49, -.26, .485), (.47, -.31, .355)))
    legs(n, t, [((.13, 0, .64), .13, .135), ((.173, -.025, .46), .163, .173), ((.18, 0, .29), .10, .108)],
         [[(1095, 832), (1020, 832)], [(1112, 865), (1005, 875)], [(1100, 895), (1010, 900)]],
         [((.18, .0, .33), .095, .10), ((.185, .015, .12), .108, .112)],
         [[(1070, 932), (1042, 935)], [(1060, 970), (1028, 972)]],
         [((.19, .135, .06), .10, .06), ((.19, .03, .10), .135, .10), ((.195, -.14, .072), .16, .072), ((.20, -.23, .038), .145, .038)],
         [[(1035, 982), (995, 1005), (980, 1045)], [(1075, 985), (1030, 1005), (1010, 1055)], [(1130, 990), (1085, 1005), (1045, 1055)], [(1175, 1010), (1130, 1008), (1080, 1025)]],
         [(806, 1075), (848, 1075), (843, 1130)], .087, -.218, -.345, .050)
    spike = [(530, 288), (560, 325), (572, 292)]  # clean fur from the older bear, whose red both share
    mane(n, t, spike, [((.0, .11, 1.53), (0, .31, 1.545), .15, .085), ((.0, .13, 1.39), (0, .35, 1.44), .21, .09),
                       ((.14, .09, 1.36), (.255, .30, 1.42), .17, .10), ((-.14, .09, 1.36), (-.255, .30, 1.42), .17, .10)])
    tail(n, t, [((0, .135, .625), .062, .062), ((0, .215, .645), .095, .092), ((0, .30, .67), .037, .037)])


def tip_tail(n, t, spec, pins):
    part(n + "Tail", [ring(c, w, d, a, UP, 5) for (c, w, d), a in zip(spec, runs([s[0] for s in spec]))], halves(pins, t("Tail")), (False, True))


def belt(n, t, heights, top, bottom, middle, art):
    """A plain strap, and the two linked rings on a small plate in front, a little taller than the strap."""
    b = t("Strap")
    strap = [[(858, 742), (922, 742)], [(866, 800), (922, 800)]]
    part(n + "Belt", [ring((0, -.01, z), wd, d, corners=8) for z, (wd, d) in zip(heights, (top, bottom))],
         [patch(*share, strap, b) for share in ((0, .25), (1, .75), (.5, .25), (.5, .75))], (False, False))
    (wide, tall, y), (x0, y0, x1, y1), (tx, ty, tw, th) = middle, art, t("Rings")
    shape = [(-.5, -.24), (-.27, -.5), (.27, -.5), (.5, -.24), (.5, .24), (.27, .5), (-.27, .5), (-.5, .24)]
    z = sum(heights) / 2
    mesh = bpy.data.meshes.new(n + "Rings")
    mesh.from_pydata([(a * wide, y, z + b_ * tall) for a, b_ in shape], [], [tuple(range(8))])
    atlas, drawn = mesh.uv_layers.new(name="Atlas"), mesh.uv_layers.new(name="Art")
    for i, (a, b_) in enumerate(shape):
        atlas.data[i].uv = (tx + .5 + (a + .5) * (tw - 1)) / 256, 1 - (ty + .5 + (.5 - b_) * (th - 1)) / 128
        drawn.data[i].uv = (x0 + (a + .5) * (x1 - x0)) / 1254, 1 - (y0 + (.5 - b_) * (y1 - y0)) / 1254
    mesh.polygons[0].use_smooth = True
    o = bpy.data.objects.new(n + "Rings", mesh)
    bpy.context.scene.collection.objects.link(o)
    o.vertex_groups.new(name="Part " + n + "Rings").add(range(8), 1, "REPLACE")
    assert mesh.polygons[0].normal.y < 0


def arms(n, shoulder, sign, t, upper, upper_pins, fore, fore_pins, cuff, cuff_pins, hand, hand_pins, claw_pins, tips, thick, thumb, thumbnail):
    rings = [ring(c, w, d, a) for (c, w, d), a in zip(shoulder, runs([s[0] for s in shoulder]))]
    plain, marked = t("Shoulder"), t("Sign")
    for side in (1, -1):
        turned = rings if side > 0 else [[Vector((-p.x, p.y, p.z)) for p in q] for q in rings]
        has = (n == "Older") == (side > 0)
        o, = part(n + "Shoulder" + (".L" if side > 0 else ".R"), turned[1:], [patch(0, .5, sign[1:], marked if has else plain), patch(1, .5, sign[1:], plain)], (True, False))
        o.data.vertices[18].co = sum(turned[0], Vector()) / 6 + Vector((.02 * side, 0, .022))
    limb(n + "UpperArm.L", upper, halves(upper_pins, t("UpperArm")))
    limb(n + "Forearm.L", fore, halves(fore_pins, t("Forearm")))
    limb(n + "Cuff.L", cuff, halves(cuff_pins, t("Cuff")))
    palm = [[(230, 825), (320, 840)], [(215, 840), (325, 860)], [(205, 850), (325, 868)]] if n == "Older" else [[(1070, 860), (1020, 865)], [(1090, 875), (1010, 885)], [(1090, 890), (1010, 900)]]
    limb(n + "Hand.L", hand, [patch(0, .5, hand_pins, t("Hand")), patch(1, .5, palm, t("Palm"))], (False, True))
    for side in (".L", ".R"):  # a round knuckle end instead of a flat one
        bpy.data.objects[n + "Hand" + side].data.vertices[18].co.z -= .055 if n == "Older" else .042
    limb(n + "Thumb.L", [(c, w, w) for c, w in thumb], halves([[hand_pins[1][0], hand_pins[1][1]], [hand_pins[2][0], hand_pins[2][1]]], t("Thumb")), (False, True), corners=4)
    for i, (base, tip) in enumerate(tips):
        nail(f"{n}Claw{i}.L", base, tip, thick, (1, -.3, 0), claw_pins, t("Claw"))
    nail(n + "ClawThumb.L", *thumbnail, thick * .85, (.3, -1, 0), claw_pins, t("Claw"), slim=True)


def legs(n, t, thigh, thigh_pins, shin, shin_pins, foot, foot_pins, toe_pins, apart, back, front, thick):
    limb(n + "Thigh.L", thigh, halves(thigh_pins, t("Thigh")))
    limb(n + "Shin.L", shin, halves(shin_pins, t("Shin")))
    x, y, w, h = t("Foot")
    side = [[(r_[-1][0], r_[-1][1] - 14), (r_[-1][0] - (12 if n == "Older" else -12), r_[-1][1] - 16)] for r_ in foot_pins]
    s = t("FootSide")
    # Five corners: ridge, outer and inner edge, and a flat sole
    top = [[Vector((c[0] + a * wd, c[1], v * 2 * hi)) for a, v in ((0, 1), (.92, .55), (.95, 0), (-.95, 0), (-.92, .55))] for c, wd, hi in foot]
    wide = foot_pins
    # Share 0 is the top of the foot. The drawing runs from the outer to the inner edge
    split = [[r_[1], r_[0]] for r_ in wide], [[r_[1], r_[2]] for r_ in wide]
    part(n + "Foot.L", top, [patch(0, .2, split[0], (x + 20, y, 20, h)), patch(1, .8, split[1], (x + 20, y, -20, h)), patch(.2, .5, side, s), patch(.8, .5, side, s)], (True, True), True)
    for name in (".L", ".R"):
        bpy.data.objects[n + "Foot" + name].data.vertices[20].co.y += .035
    middle = foot[-1][0][0]
    for i, v in enumerate((-apart, 0, apart)):
        nail(f"{n}Toe{i}.L", (middle + v, back + abs(v) * .25, thick * .90), (middle + v * 1.15, front + abs(v) * .4, .012), thick, UP, toe_pins, t("Toe"), slim=True)


def mane(n, t, pins, spikes):
    """Flat spikes, so they change the outline. The art shows single tips here, not a sheet of fur."""
    for i, (base, tip, wide, deep) in enumerate(spikes):
        o, = claw(f"{n}Mane{i}", base, tip, 1, pins, t("Mane"))
        way = (Vector(tip) - Vector(base)).normalized()
        foot = ring(base, wide, deep, way, UP, corners=4)
        old = ring(base, 1, 1, way, UP, corners=4)
        for v in o.data.vertices:
            k = min(range(4), key=lambda k: (old[k] - v.co).length)
            if (old[k] - v.co).length < 1e-4:
                v.co = foot[k] if k != 2 else foot[1]  # one flat underside
        b = bmesh.new()
        b.from_mesh(o.data)
        bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-6)
        b.to_mesh(o.data)
        b.free()


def tail(n, t, spec):
    pins = [[(200, 830), (300, 850)], [(210, 845), (310, 860)], [(230, 862), (300, 872)]] if n == "Older" else [[(1080, 850), (1020, 865)], [(1085, 870), (1015, 885)], [(1070, 895), (1020, 900)]]
    tip_tail(n, t, spec, pins)


_part = part


def part(name, rings, patches, *more, **options):
    """Tiles with a negative width run to the left, for the character's right half of an unmirrored drawing."""
    flipped = []
    for first, last, rows, (x, y, w, h) in patches:
        flipped.append((first, last, rows, (x, y, w, h)) if w > 0 else (last, first, [row[::-1] for row in rows], (x + w, y, -w, h)))
    return _part(name, rings, flipped, *more, **options)


older()
younger()
for body, drop in (("Older", .075), ("Younger", .045)):  # shorter legs: everything between ankle and hip shrinks, the rest comes down
    for o in bpy.data.objects:
        if o.name.startswith(body):
            leg = any(k in o.name for k in ("Hips", "Thigh", "Shin", "Foot", "Toe"))
            o["drop"] = drop
            for v in o.data.vertices:
                v.co.z -= drop * min(max((v.co.z - .17) / .50, 0), 1) if leg else drop
(HERE / "textures/tiles.json").write_text(json.dumps(TILES, indent=1) + "\n")
runpy.run_path(str(HERE / "paint.py"), init_globals=dict(REPO=REPO))["paint_all"]()
for body, drop, x in (("Older", .075, -.85), ("Younger", .045, .75)):
    print(body, sum(len(f.vertices) - 2 for o in bpy.data.objects if o.name.startswith(body) for f in o.data.polygons), "triangles")
    runpy.run_path(str(HERE / "rig.py"))["rig"](body, drop).location.x = x
runpy.run_path(str(HERE / "paint.py"))["paint"]["export"](HERE.parent / "godot/Bearrate.glb")
bpy.ops.wm.save_as_mainfile(filepath=str(HERE / "Bearrate.blend"))
