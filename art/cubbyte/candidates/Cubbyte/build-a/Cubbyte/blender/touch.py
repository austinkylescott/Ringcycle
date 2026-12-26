"""What the pins cannot give: the faces straight from the front, the eye frames, the V, clean limbs, and the back.
Shapes marked `art` are traced in pixels of the official art and moved onto the model by a small map per feature."""
from pathlib import Path
import runpy

import numpy as np

globals().update(runpy.run_path(str(Path(__file__).with_name("canvas.py"))))
WHITE, BLACK, CREAM, SHADE, TAN = (250, 249, 247), (10, 11, 16), (251, 240, 226), (222, 200, 174), (168, 138, 112)
THROAT, RED, ROSE, YELLOW = (64, 16, 20), (222, 78, 84), (250, 128, 128), (252, 238, 40)
TONES = dict(Older=dict(base=(24, 74, 246), dark=(12, 42, 170), deep=(6, 18, 84), light=(70, 116, 255), shine=(150, 178, 255)),
             Younger=dict(base=(48, 152, 252), dark=(22, 98, 200), deep=(8, 44, 112), light=(92, 184, 255), shine=(168, 220, 255)))


def flat_(p, view):
    """Where a point lies in the picture of someone looking at the side `view` faces."""
    v = np.array(view, float) / np.linalg.norm(view)
    right = -np.cross(v, (0, 0, 1))
    right /= np.linalg.norm(right)
    up = np.cross(v, right)
    up = up if up[2] > 0 else -up
    return float(np.dot(p, right)), float(np.dot(p, up))


def traced(points, x0, px0, kx, z0, py0, kz, shear=0.0):
    return [(x0 + (px - px0 - shear * (py - py0)) * kx, z0 + (py0 - py) * kz) for px, py in points]


def turned(points, about, degrees):
    """The heads are tilted in the art. This turns a traced shape upright, clockwise on the page."""
    a = np.radians(degrees)
    return [(about[0] + (x - about[0]) * np.cos(a) - (y - about[1]) * np.sin(a), about[1] + (x - about[0]) * np.sin(a) + (y - about[1]) * np.cos(a)) for x, y in points]


def oval(cx, cy, rx, ry, tilt=0):
    """An ellipse in pixels of the art, its top leaning to the right by `tilt` degrees."""
    a, k = np.radians(tilt), np.linspace(0, 2 * np.pi, 28, endpoint=False)
    x, y = rx * np.cos(k), ry * np.sin(k)
    return [(cx + p * np.cos(a) - q * np.sin(a), cy + p * np.sin(a) + q * np.cos(a)) for p, q in zip(x, y)]


def cheek_fur(c, tiles, n, t, half):
    """The points of the cheeks: light on top, a dark furry edge underneath and along the jaw. half: the outline, from the chin up."""
    face = c.see([n + "Skull"], FRONT, facing=None)
    front = (face[0] & c.flat(tiles["Face"])[0], *face[1:])
    back = (face[0] & c.flat(tiles["Skull"])[0], *face[1:])
    jaw, low, notch, high, top = half[:5], half[4], half[5], half[6], half[7]
    size = high[0]
    for s in (-1, 1):
        flip = lambda pts: [(s * a, b) for a, b in pts]
        for seen in (front, back):
            mine, x, y = seen
            for tip, root in ((high, top), (low, notch)):  # light along the upper side of each point
                c.glow(seen, s * (tip[0] * .80 + root[0] * .10), tip[1] + size * .005, size * .20, size * .10, t["light"], 1)
            gap, along = near(x, y, flip(jaw), False, True)
            thin = np.clip((1 - np.nan_to_num(along)) * 3, .35, 1)  # the lower point stays blue up to its edge
            c.lay(mine & (gap < thin * (size * .075 + fur(np.nan_to_num(along), 11, size * .07))) & (x * s > 0), t["dark"], .85)
            c.lay(mine & (gap < thin * (size * .025 + fur(np.nan_to_num(along), 11, size * .06))) & (x * s > 0), t["deep"], .85)
            gap, along = near(x, y, flip([high, notch]), False, True)
            c.lay(mine & (gap < size * .020 + fur(np.nan_to_num(along), 3, size * .025)) & (y < high[1] - .004), t["dark"], .9)
            inner = (notch[0] - size * .10, notch[1] + size * .018)
            c.stroke(seen, flip([(notch[0] + size * .02, notch[1]), inner]), size * .036, t["dark"])


def ring_shape(w, h):
    y, x = (np.mgrid[0:h * 8, 0:w * 8] + .5) / 8
    cx, cy, R = w / 2, h - w / 2 - .2, w / 2 - .4
    d = np.hypot(x - cx, y - cy)
    hoop = np.abs(d - R * .76) < R * .27
    link = (np.abs(x - cx) < w * .105) & (y > .3) & (y < cy - R * .30)
    return x, y, cx, cy, R, d, hoop, link


def ring_mask(w, h):
    *_, hoop, link = ring_shape(w, h)
    return (hoop | link).reshape(h, 8, w, 8).mean((1, 3)) > .42


def ring_paint(c, tile):
    tx, ty, w, h = tile
    x, y, cx, cy, R, d, hoop, link = ring_shape(w, h)
    lit = 1 - np.abs(d - R * .72) / (R * .27)  # round section
    side = .5 - .5 * ((x - cx) * .6 + (y - cy) * .8) / R
    tone = np.clip(.18 + .62 * lit * (.45 + .75 * side), 0, 1)
    bar = 1 - np.abs(x - cx + w * .02) / (w * .105)
    tone = np.where(link, np.clip(.22 + .85 * bar, 0, 1), tone)
    edge = (hoop & (np.abs(np.abs(d - R * .76) - R * .27) < .5)) & ~link
    tone = np.where(edge, tone * .55, tone)
    steel = np.array((52, 52, 60)) + (np.array((250, 250, 252)) - (52, 52, 60)) * tone[..., None]
    steel = steel.reshape(h, 8, w, 8, 3).mean((1, 3))
    c.paint[ty * F:(ty + h) * F, tx * F:(tx + w) * F] = np.repeat(np.repeat(steel, F, 0), F, 1)
    c.hit[ty * F:(ty + h) * F, tx * F:(tx + w) * F] = True


def fur(x, count, tall):
    """A row of points across a tile, for the jagged edge of a shadow."""
    return np.abs((x * count) % 1 - .5) * 2 * tall


def coat(c, tiles, t):
    """Limbs keep the soft light of the art. The hatching becomes one furry shadow towards the back and the joint."""
    for tile, low, points in (("UpperArm", .74, 5), ("Forearm", .80, 6), ("Thigh", .74, 7), ("Shin", .82, 6), ("Palm", 2, 1), ("Thumb", 2, 1)):
        c.heal(tiles[tile], dark=150, reach=.8)
        c.calm(tiles[tile])
        mine, x, y = seen = c.flat(tiles[tile])
        c.lay(mine, t["base"], .65 if t is TONES["Older"] else .92)
        c.glow(seen, .34, .30, .34, .34, t["light"], .55)
        c.glow(seen, .30, .24, .16, .16, t["shine"], .35)
        edge = low + .30 * np.clip(1 - x / .60, 0, 1) - .15 * np.clip((x - .60) / .40, 0, 1) - fur(x, points, .13)  # none in front
        c.lay(mine & (y > edge), t["dark"], .60)
        c.lay(mine & (y > edge + .17), t["deep"], .28)
        c.lay(mine, t["dark"], np.clip((x - .60) / .40, 0, 1) * .45)


def tail(c, tiles, t):
    """A ball of fur: dark at the root, light on top and at the end."""
    c.fill(tiles["Tail"], t["base"])
    mine, x, y = seen = c.flat(tiles["Tail"])
    c.glow(seen, .05, .75, .75, .50, t["light"], 1)
    c.glow(seen, .05, .70, .40, .28, t["shine"], .6)
    c.lay(mine, t["dark"], np.clip((x - .60) / .40, 0, 1) * .7)
    c.lay(mine & (y < .20 + fur(x, 4, .14)), t["dark"], .9)


def hands(c, tiles, n, t, roots, wrist):
    """Back of the hand: one light ridge above each claw and a dark groove between them."""
    view = (.8, -.5, .1)
    c.fill(tiles["Hand"], t["base"])
    seen = c.see([n + "Hand.L"], view, facing=None)
    seen = (seen[0] & c.flat(tiles["Hand"])[0], *seen[1:])
    at = [flat_(p, view) for p in roots]
    gap = abs(at[2][0] - at[0][0]) / 2
    top = flat_(wrist, view)
    c.glow(seen, top[0], top[1] - gap * .7, gap * 1.5, gap * .8, t["light"], 1)
    for x, z in at:
        c.glow(seen, x, z + gap * .75, gap * .52, gap * 1.0, t["light"], 1)
        c.glow(seen, x - gap * .08, z + gap * .85, gap * .28, gap * .55, t["shine"], 1)
    for (a, za), (b, zb) in zip(at, at[1:]):
        x, z = (a + b) / 2, (za + zb) / 2
        c.stroke(seen, [(x, z - gap * .8), (x, z + gap * .25), (x + (top[0] - x) * .22, z + gap * 1.15)], gap * .27, t["deep"])
    for x, z in at:  # the dark rim out of which each claw grows
        c.disc(seen, x, z + gap * .02, gap * .47, gap * .47, t["deep"])
    mine, x, y = c.flat(tiles["Palm"])
    c.lay(mine, t["dark"], np.clip(y * 1.2 - .2, 0, 1) * .8)


def claws(c, tiles):
    """Ivory, bright along the ridge, darker on the sides and in the root."""
    for tile in ("Claw", "Toe"):
        mine, x, y = c.flat(tiles[tile])
        c.lay(mine, (253, 248, 238))
        c.lay(mine, (196, 172, 144), np.clip((x if tile == "Claw" else 1 - x) - .35, 0, 1) ** 1.1)
        c.lay(mine, (120, 92, 84), np.clip(1 - y / .14, 0, 1) * .7)


def feet(c, tiles, n, t, roots, back):
    """The top of the foot from above and in front: three toes with grooves between them."""
    c.fill(tiles["Foot"], t["base"])
    c.fill(tiles["FootSide"], t["dark"])
    mine, x, y = c.flat(tiles["FootSide"])
    c.lay(mine, t["deep"], .35)
    view = (0, -.8, 1)
    seen = c.see([n + "Foot.L"], view, facing=None)
    seen = (seen[0] & c.flat(tiles["Foot"])[0], *seen[1:])
    at = [flat_(p, view) for p in roots]
    gap = abs(at[2][0] - at[0][0]) / 2
    top = flat_(back, view)
    for x, z in at:
        c.glow(seen, x, z + gap * 1.0, gap * .52, gap * 1.05, t["light"], 1)
        c.glow(seen, x - gap * .10, z + gap * 1.10, gap * .30, gap * .60, t["shine"], 1)
    for (a, za), (b, zb) in zip(at, at[1:]):
        x, z = (a + b) / 2, (za + zb) / 2
        c.stroke(seen, [(x, z - gap * .8), (x, z + gap * .45), (x + (top[0] - x) * .15, z + gap * 1.35)], gap * .26, t["deep"])
    for x, z in at:
        c.disc(seen, x, z + gap * .08, gap * .46, gap * .46, t["deep"])
    c.glow(seen, top[0], top[1], gap * 1.8, gap * .8, t["dark"], .9)


def trunk(c, tiles, n, t, v, notch, wide, collar, bottom):
    """The white V from the art, straight from the front, and a plain back."""
    seen = c.see([n + "Torso"], FRONT, facing=None)
    seen = (seen[0] & c.flat(tiles["Chest"])[0], *seen[1:])
    c.fill(tiles["Chest"], t["base"])
    mine, x, y = seen
    tall = collar - bottom
    c.glow(seen, 0, bottom + tall * .22, wide * .8, tall * .28, t["light"], 1)
    for s in (-1, 1):
        c.glow(seen, s * wide * .95, (collar + bottom) / 2, wide * .38, tall * .8, t["dark"], .6)
    c.lay(mine & (y < bottom + tall * .02 + fur(x / wide, 4, .03)), t["dark"], .8)
    c.lay(mine & (y > collar - .035), t["deep"], .9)
    rise = collar + .05 - v
    half = [(0, v), (wide * .24, v + rise * .24), (wide * .21, v + rise * .28), (wide * .48, v + rise * .53), (wide * .45, v + rise * .57), (wide * .70, v + rise * .82), (wide * .86, v + rise)]
    inner = [(wide * .40, v + rise), (wide * .20, notch + tall * .10), (wide * .18, notch + tall * .055), (0, notch)]
    left = half + inner
    shape = left + [(-a, b) for a, b in left[-2:0:-1]]
    c.polygon(seen, shape, WHITE, outline=.007, line=t["deep"])
    inside = mine & within(x, y, shape)
    c.lay(inside & (near(x, y, shape, True) < .012), (206, 210, 224), .7)
    c.lay(inside, (188, 192, 208), np.clip((y - collar + .05) / .05, 0, 1) * .8)
    c.fill(tiles["Back"], t["base"])
    seen = mine, x, y = c.flat(tiles["Back"])  # across from the spine to the side
    c.glow(seen, .45, .34, .45, .28, t["light"], 1)
    c.glow(seen, .40, .78, .45, .22, t["light"], .8)
    c.lay(mine, t["dark"], np.clip(1 - y / .16, 0, 1) * .9)
    c.lay(mine, t["dark"], np.clip((x - .62) / .38, 0, 1) * .8)
    c.lay(mine, t["dark"], np.clip(1 - x / .22, 0, 1) * .45)
    c.lay(mine & (y > .93 - fur(x, 5, .08)), t["dark"], .8)


def collar(c, tiles, studs):
    """Black leather with a pale edge and round studs. Across the tile runs one side, from the front to the back."""
    c.fill(tiles["Collar"], (22, 22, 26))
    mine, x, y = seen = c.flat(tiles["Collar"])
    c.lay(mine, (78, 78, 86), np.clip(1 - np.abs(y - .36) / .26, 0, 1) * np.clip(1 - np.abs(x - .30) / .4, .25, 1) * .8)
    c.lay(mine & (y < .10), (96, 96, 104))
    c.lay(mine & (y > .90), (8, 8, 10))
    for at in studs:
        c.disc(seen, at, .54, .062, .30, (4, 4, 6))
        c.disc(seen, at, .52, .046, .235, (150, 150, 158))
        c.disc(seen, at - .008, .45, .026, .14, WHITE)


def ear_paint(c, tiles, t):
    """The thick rim, light on top, round a black hollow with a ragged edge. Across the tile: from the top down one side."""
    c.fill(tiles["Ear"], t["base"])
    mine, x, y = seen = c.flat(tiles["Ear"])
    c.glow(seen, .10, .26, .55, .30, t["light"], 1)
    c.glow(seen, .12, .24, .28, .17, t["shine"], 1)
    c.lay(mine, t["dark"], np.clip((x - .55) / .45, 0, 1) * .75)
    c.lay(mine & (y > .92 - fur(x, 7, .10)), BLACK)
    c.fill(tiles["EarBack"], t["base"])
    mine, x, y = c.flat(tiles["EarBack"])
    c.lay(mine, t["dark"], .10 + .25 * y)


def head_coat(c, tiles, n, t, crown, wide, brow, rim, clear=()):
    """Clean fur over the whole head: light on the forehead, dark towards the jaw, tufts at the back."""
    c.fill(tiles["Face"], t["base"])
    for eye in ("Eyes", "EyesR"):
        c.fill(tiles[eye], t["base"])
    seen = c.see([n + "Skull"], FRONT, facing=None)
    seen = (seen[0] & (c.flat(tiles["Face"])[0] | c.flat(tiles["Eyes"])[0] | c.flat(tiles["EyesR"])[0]), *seen[1:])
    mine, x, y = seen
    for s in (-1, 1):
        c.glow(seen, s * wide * .42, brow, wide * .52, wide * .22, t["light"], 1)
        c.glow(seen, s * wide * .42, brow + wide * .02, wide * .32, wide * .12, t["shine"], .9)
    c.lay(mine, t["dark"], np.clip((rim + wide * .30 - y) / (wide * .42), 0, 1) * .95)
    c.lay(mine & (y < rim + wide * .10 + fur(x / wide, 7, wide * .07)), t["deep"], .55)
    c.fill(tiles["Skull"], t["base"])
    mine, x, y = c.see([n + "Skull"], FRONT, facing=None)
    seen = mine, x, y = mine & c.flat(tiles["Skull"])[0], x, y
    c.lay(mine, t["dark"], np.clip((rim + wide * .30 - y) / (wide * .42), 0, 1) * .95)
    c.lay(mine & (y < rim + wide * .10 + fur(x / wide, 7, wide * .07)), t["deep"], .55)
    for tile in ("Cheek", "Tuft"):
        c.heal(tiles[tile], dark=130, reach=.8)
        c.fill(tiles[tile], t["base"])
        mine, x, y = c.flat(tiles[tile])
        c.lay(mine, t["light"], np.clip(1 - x / .5, 0, 1) * .8)
        c.lay(mine, t["dark"], np.clip((x - .45) / .4, 0, 1) * .9)


def snout(c, tiles, n, t, wide, low, high, mid, root):
    """Cream, shaded towards the jaw, with a furry dark edge where it meets the head."""
    c.fill(tiles["Muzzle"], CREAM)
    mine, u, v = c.flat(tiles["Muzzle"])
    seen = c.see([n + "Muzzle"], FRONT, facing=None)
    seen = (seen[0] & mine, *seen[1:])
    _, x, y = seen
    r_ = np.hypot(x / wide, (y - mid) / ((high - low) / 2))
    c.lay(seen[0], SHADE, np.clip((r_ - .62) / .38, 0, 1) * np.clip(.75 - (y - mid) / (high - low), .15, 1))
    c.lay(seen[0], SHADE, np.clip((low + (high - low) * .16 - y) / ((high - low) * .16), 0, 1) * .8)
    angle = np.arctan2(y - mid, x) / (2 * np.pi)
    # Seen from the side the cream is a round ball: its edge comes forward above and below
    depth = np.nan_to_num(c.spot[..., 1])
    edge = root - .30 * (high - low) * np.clip(np.abs(np.nan_to_num(y) - mid) / ((high - low) / 2), 0, 1) ** 2.2 - fur(np.nan_to_num(angle), 34, .022)
    c.lay(seen[0] & (depth > edge - .012), t["deep"], 1)
    c.lay(seen[0] & (depth > edge), t["base"], 1)
    c.lay(seen[0] & (depth > edge) & (y < mid), t["dark"], .7)
    return seen


def mouth(c, seen, n, loop, tongue, creases, line):
    mine, x, y = seen
    c.polygon(seen, loop, THROAT, outline=line, line=BLACK)
    hole = mine & within(x, y, loop)
    (tx, ty, rx, ry) = tongue
    shape = ((x - tx) / rx) ** 2 + ((y - ty) / ry) ** 2
    c.lay(hole & (shape < 1.25), BLACK, .75)
    c.lay(hole & (shape < 1), RED)
    c.lay(hole & (shape < 1), ROSE, np.nan_to_num(np.clip(1 - np.hypot((x - tx) / (rx * .8), (y - ty + ry * .15) / (ry * .6)), 0, 1)))
    c.stroke((hole & (shape < 1), x, y), [(tx + rx * .05, ty + ry), (tx + rx * .12, ty + ry * .2)], line * .8, (150, 36, 46))
    for crease in creases:
        c.stroke(seen, crease, line * (1.8 if len(crease) > 2 else 1.3), BLACK)


def eye_frames(c, tiles, n, t, draw):
    """The same place in four frames: open, angry, half, closed. Each eye is drawn as if it were his left one."""
    mine, x, y = c.see([n + "Skull"], FRONT, facing=None)
    for side, r in ((1, ""), (-1, "R")):
        first = tiles["Eyes" + r]
        seen = (mine & c.flat(first)[0], x * side, y)
        for f in ("EyesAngry", "EyesHalf", "EyesClosed"):
            c.copy(first, tiles[f + r])
        for f in ("Eyes", "EyesAngry", "EyesHalf", "EyesClosed"):
            move = tiles[f + r][0] - first[0], tiles[f + r][1] - first[1]
            draw(seen, f, side, dict(move=move) if any(move) else {})


def sign(c, part_, view, centre, flip, k, path, hole, eyes):
    """Circle and bolt on the cheek. art: the path in pixels from the middle of the circle."""
    seen = c.see([part_], view, centre, facing=.0)
    for eye in eyes:
        seen = (seen[0] & ~c.flat(eye)[0], *seen[1:])
    line = [(flip * a * k, -b * k) for a, b in path]
    r1 = 21 * k
    mine, x, y = seen
    gap = near(x, y, line, False)
    c.lay(mine & (gap < 12.5 * k), BLACK)
    c.disc(seen, 0, 0, r1 * 1.38, r1 * 1.38, BLACK)
    c.lay(mine & (gap < 7.6 * k), YELLOW)
    c.disc(seen, 0, 0, r1, r1, YELLOW)
    c.disc(seen, 0, 0, r1 * .56, r1 * .56, hole)


FUR = dict(Older=[(0, .980), (.205, .988), (.325, 1.030), (.425, 1.092), (.508, 1.158), (.452, 1.190), (.492, 1.240), (.388, 1.285)],
           Younger=[(0, .792), (.155, .800), (.255, .830), (.335, .876), (.392, .922), (.348, .948), (.388, .988), (.305, 1.022)])  # as in build.py


ACROSS = dict(Older=.318, Younger=.260)  # twice the distance from the nose to the middle of an eye


def older(c, tiles):
    n, t = "Older", TONES["Older"]
    coat(c, tiles, t)
    tail(c, tiles, t)
    hands(c, tiles, n, t, [(.525, -.165, .315), (.605, -.065, .305), (.665, .045, .325)], (.50, -.02, .50))
    claws(c, tiles)
    feet(c, tiles, n, t, [(.120, -.235, .072), (.232, -.250, .078), (.342, -.225, .072)], (.215, .05, .19))
    trunk(c, tiles, n, t, .490, .635, .290, .850, .42)
    collar(c, tiles, (.22, .42, .72))
    ring_paint(c, tiles["Ring"])
    ear_paint(c, tiles, t)
    head_coat(c, tiles, n, t, 1.565, .365, 1.445, .985)
    face = c.see([n + "Skull"], FRONT, facing=.0)
    face = (face[0] & c.flat(tiles["Face"])[0], *face[1:])
    # art: two bolts that lean the same way
    one = [(412, 172), (455, 190), (490, 218), (498, 233), (488, 231), (515, 268), (521, 286), (512, 283), (525, 326), (495, 290), (478, 270), (473, 255), (483, 259), (463, 231), (451, 225), (461, 229), (435, 200)]
    two = [(475, 180), (505, 195), (538, 226), (548, 241), (539, 238), (556, 268), (567, 290), (557, 283), (565, 328), (545, 290), (531, 268), (527, 257), (537, 264), (521, 236), (510, 231), (519, 235), (497, 205)]
    c.polygon(face, traced(one, -.040, 525, .00150, 1.312, 326, .00142, .30), WHITE, outline=.007, line=t["deep"])
    c.polygon(face, traced(two, .045, 565, .00150, 1.312, 328, .00142, .30), WHITE, outline=.007, line=t["deep"])
    cheek_fur(c, tiles, n, t, FUR[n])
    for s in (-1, 1):  # the crease between brow and nose
        c.stroke(face, [(s * a, b) for a, b in ((.086, 1.292), (.068, 1.288), (.052, 1.312))], .011, BLACK)
    path = [(0, 0), (43, 6), (52, -38), (92, -30)]
    sign(c, n + "Skull", (-.76, -.65, .05), (-.352, -.105, 1.160), 1, .00185, path, t["base"], (tiles["Eyes"], tiles["EyesR"]))

    def art(points):
        return traced(turned(points, (400, 305), -18), .085, 468, -.00130, 1.264, 347, .00158)

    def draw(seen, frame, side, more):
        patch = [(472, 357), (471, 343), (463, 323), (445, 290), (428, 272), (408, 260), (385, 252), (360, 249), (340, 251), (322, 252), (341, 262), (322, 272), (337, 282), (322, 294), (336, 302), (324, 312), (338, 316), (325, 322), (342, 328), (380, 342), (410, 354), (428, 360)]
        c.polygon(seen, art(patch), BLACK, **more)
        ball = [(369, 333), (365, 315), (369, 296), (380, 281), (394, 275), (412, 281), (434, 294), (448, 309), (457, 330), (455, 350), (430, 357), (410, 350)]
        if frame == "EyesClosed":
            c.polygon(seen, art(ball), t["dark"], **more)
            c.stroke(seen, art([(350, 318), (385, 344), (430, 354), (470, 346)]), .020, BLACK, **more)
            return
        lid = dict(Eyes=(200, 200), EyesAngry=(334, 276), EyesHalf=(318, 308))[frame]  # height of the lid at the nose and at the ear
        mine, x, y = seen
        shape = art(ball)
        a, b = (z for _, z in art([(476, lid[0]), (340, lid[1])]))
        see = mine & within(x, y, shape) & (y < a + (b - a) * (x - .078) / .194)
        c.lay(see, WHITE, **more)
        c.lay(see & within(x, y, art([(360, 262), (440, 270), (450, 306), (425, 293), (396, 280), (374, 286)])), (196, 200, 216), **more)
        inside = (see, x, y)  # art: black rim, a crescent of blue, and a pupil that melts into the inner lid
        for points, colour in ((oval(432, 327, 29, 37, 6), BLACK), (oval(432, 327, 24, 32, 6), (18, 72, 176)), (oval(428, 337, 20, 22, 6), (24, 150, 246)),
                               (oval(423, 347, 13, 11), (96, 214, 255)), (oval(445, 331, 13, 21, 6), BLACK), (oval(435, 313, 11, 12), WHITE)):
            shape = art(points)
            if frame == "EyesAngry":  # straight ahead, at an opponent
                shape = [(x + .020, z) for x, z in shape]
            elif side > 0:  # he looks to his left: the same drawing moved over, not mirrored
                shape = [(ACROSS[n] - x, z) for x, z in shape]
            c.polygon(inside, shape, colour, **more)
    eye_frames(c, tiles, n, t, draw)
    seen = snout(c, tiles, n, t, .305, .926, 1.294, 1.105, -.150)
    loop = [(-.168, 1.165), (-.125, 1.130), (-.085, 1.112), (-.04, 1.100), (0, 1.095), (.05, 1.099), (.105, 1.108), (.085, 1.065), (.055, 1.03), (.02, 1.007), (-.02, .997), (-.065, 1.002), (-.10, 1.02), (-.13, 1.05), (-.15, 1.085)]
    mouth(c, seen, n, loop, (-.022, 1.020, .075, .040), [[(-.186, 1.150), (-.172, 1.172), (-.146, 1.180)], [(.005, 1.215), (.005, 1.095)], [(.095, 1.110), (.125, 1.112), (.150, 1.130)]], .0075)
    nose(c, tiles)


def younger(c, tiles):
    n, t = "Younger", TONES["Younger"]
    coat(c, tiles, t)
    tail(c, tiles, t)
    hands(c, tiles, n, t, [(.395, -.122, .295), (.455, -.048, .288), (.498, .032, .302)], (.38, -.015, .435))
    claws(c, tiles)
    feet(c, tiles, n, t, [(.078, -.180, .054), (.160, -.190, .058), (.240, -.172, .054)], (.148, .03, .146))
    trunk(c, tiles, n, t, .415, .535, .190, .700, .38)
    collar(c, tiles, (.24, .46, .74))
    ring_paint(c, tiles["Ring"])
    ear_paint(c, tiles, t)
    head_coat(c, tiles, n, t, 1.255, .285, 1.165, .80)
    mine, x, y = c.flat(tiles["Tuft"])  # the bolt runs on into the hair, with a dark underside
    c.lay(mine, WHITE)
    c.lay(mine, (206, 214, 232), np.clip((x - .55) / .3, 0, 1))
    face = c.see([n + "Skull"], FRONT, facing=.0)
    face = (face[0] & c.flat(tiles["Face"])[0], *face[1:])
    bolt = [(-.004, 1.085), (.034, 1.128), (.075, 1.170), (.098, 1.205), (.10, 1.30), (-.06, 1.30), (-.050, 1.215), (-.068, 1.168), (-.012, 1.178), (.004, 1.170), (-.010, 1.130)]
    c.polygon(face, bolt, WHITE, outline=.006, line=t["deep"])
    cheek_fur(c, tiles, n, t, FUR[n])
    path = [(0, 0), (-42, -9), (-34, -47), (-73, -56)]
    sign(c, n + "Skull", (.72, -.69, .05), (.298, -.050, .918), 1, .00150, path, t["base"], (tiles["Eyes"], tiles["EyesR"]))

    def art(points):
        return traced(turned(points, (950, 490), 1), .060, 898, .00140, 1.002, 531, .00184)

    def draw(seen, frame, side, more):
        patch = [(899, 498), (905, 480), (918, 463), (938, 450), (960, 446), (980, 451), (997, 465), (1014, 481), (1006, 485), (1014, 493), (1005, 499), (1011, 509), (1002, 514), (1006, 522), (996, 524), (1000, 531), (975, 530), (955, 526), (932, 517), (910, 506)]
        c.polygon(seen, art(patch), BLACK, **more)
        ball = [(912, 503), (913, 489), (920, 473), (933, 463), (948, 459), (964, 460), (980, 470), (990, 489), (988, 507), (976, 526), (955, 524), (932, 515)]
        if frame == "EyesClosed":
            c.polygon(seen, art(ball), t["dark"], **more)
            c.stroke(seen, art([(906, 508), (925, 488), (952, 480), (980, 488), (1000, 510)]), .016, BLACK, **more)
            return
        lid = dict(Eyes=(400, 400), EyesAngry=(484, 456), EyesHalf=(482, 482))[frame]
        mine, x, y = seen
        a, b = (z for _, z in art([(905, lid[0]), (995, lid[1])]))
        see = mine & within(x, y, art(ball)) & (y < a + (b - a) * (x - .075) / .14)
        c.lay(see, WHITE, **more)
        c.lay(see & within(x, y, art([(960, 455), (985, 465), (995, 490), (984, 486), (974, 472)])), (196, 200, 214), **more)
        inside = (see, x, y)  # art: no white between iris and nose, bright green below, the pupil high
        for points, colour in ((oval(941, 487, 30, 35, 18), BLACK), (oval(940, 487, 26, 31, 18), (12, 96, 40)), (oval(937, 495, 23, 20, 18), (24, 168, 66)),
                               (oval(936, 505, 17, 10, 18), (88, 236, 118)), (oval(934, 483, 14, 19, 18), BLACK), (oval(942, 473, 12, 11), WHITE)):
            shape = art(points)
            if frame == "EyesAngry":
                shape = [(x + .010, z) for x, z in shape]
            elif side < 0:  # the same to the right, which leaves a sliver of white beside the nose
                shape = [(ACROSS[n] - x, z) for x, z in shape]
            c.polygon(inside, shape, colour, **more)
    eye_frames(c, tiles, n, t, draw)
    seen = snout(c, tiles, n, t, .234, .752, 1.040, .895, -.100)
    loop = [(-.105, .938), (-.075, .917), (-.04, .908), (0, .917), (.04, .908), (.08, .917), (.112, .941), (.10, .905), (.075, .860), (.04, .834), (0, .826), (-.035, .834), (-.07, .863), (-.095, .905)]
    mouth(c, seen, n, loop, (.0, .855, .055, .034), [[(-.120, .922), (-.108, .940), (-.090, .948)], [(.096, .950), (.114, .942), (.126, .922)], [(.004, .975), (.004, .917)]], .006)
    nose(c, tiles)


def nose(c, tiles):
    c.fill(tiles["Nose"], BLACK)
    seen = c.flat(tiles["Nose"])
    c.glow(seen, 0, .62, .42, .34, (120, 120, 130), 1)
    c.glow(seen, 0, .60, .22, .18, WHITE, .9)


def touch(name, base, objects, tiles):
    c = Canvas(base, objects, TONES[name]["base"])
    dict(Older=older, Younger=younger)[name](c, tiles)
    return c.picture()
