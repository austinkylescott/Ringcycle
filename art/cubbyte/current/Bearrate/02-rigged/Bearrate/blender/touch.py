"""What the official art cannot give through pins: both eyes and their other frames, the forehead bolts and the chest straight from
the front, the clean shoulder, the closed side of the older bear's mouth, and the back.

Everything is drawn onto the surface itself, looking along a chosen direction, so a shape keeps its proportions wherever the texture
stretches. Lengths are Blender units, each body standing at x 0. Returns the touch picture."""
import numpy as np

F = 4  # samples across one texel
RED, DARK, DEEP, LIGHT, SHINE = ((189, 16, 32), (112, 8, 20), (52, 5, 12), (222, 36, 48), (250, 112, 106))
BLACK, INK, WHITE, CREAM, SHADE = ((14, 13, 14), (40, 8, 12), (250, 249, 246), (243, 236, 224), (205, 192, 172))
TONGUE = (206, 36, 54)
GREEN, LEAF, MOSS = (62, 176, 46), (140, 222, 92), (18, 84, 26)


class Canvas:
    def __init__(self, base, objects):
        """base: rows of the bake. objects: name -> (atlas corners in texels, positions), one entry per triangle."""
        high, wide = base.shape[:2]
        self.base = base * 255
        self.paint = np.repeat(np.repeat(self.base, F, 0), F, 1).astype(float)
        self.hit = np.zeros((high * F, wide * F), bool)
        self.spot = np.full((high * F, wide * F, 3), np.nan)
        self.way = np.zeros((high * F, wide * F, 3))
        self.art = np.zeros((high * F, wide * F, 2))
        self.owner = np.full((high * F, wide * F), -1)
        self.names = sorted(objects, key=lambda n: (n.endswith(".L"), n))  # where both sides share a tile, the left one counts
        for i, name in enumerate(self.names):
            for uv, co, art in zip(*objects[name]):
                p = uv * F
                low, top = np.floor(p.min(0)).astype(int) - 2, np.ceil(p.max(0)).astype(int) + 3
                low, top = low.clip(0), np.minimum(top, (wide * F, high * F))
                x, y = np.meshgrid(np.arange(low[0], top[0]) + .5, np.arange(low[1], top[1]) + .5)
                (ax, ay), (bx, by), (cx, cy) = p
                area = (bx - ax) * (cy - ay) - (cx - ax) * (by - ay)
                if abs(area) < 1e-6:
                    continue
                v = ((x - ax) * (cy - ay) - (cx - ax) * (y - ay)) / area
                w = ((bx - ax) * (y - ay) - (x - ax) * (by - ay)) / area
                edge = .5 * F * max(np.linalg.norm(p[j] - p[j - 1]) for j in range(3)) / abs(area)  # half a texel more, as at tile edges
                inside = (v >= -edge) & (w >= -edge) & (v + w <= 1 + edge)
                exact = (v >= 0) & (w >= 0) & (v + w <= 1)
                rows, cols = y[inside].astype(int), x[inside].astype(int)
                free = exact[inside] | (self.owner[rows, cols] != i)
                rows, cols, v, w = rows[free], cols[free], v[inside][free], w[inside][free]
                self.spot[rows, cols] = co[0] * (1 - v - w)[:, None] + co[1] * v[:, None] + co[2] * w[:, None]
                self.art[rows, cols] = art[0] * (1 - v - w)[:, None] + art[1] * v[:, None] + art[2] * w[:, None]
                n = np.cross(co[1] - co[0], co[2] - co[0])
                self.way[rows, cols] = n / max(np.linalg.norm(n), 1e-9)
                self.owner[rows, cols] = i

    def see(self, parts, view, centre=(0, 0, 0), facing=0.0):
        """Horizontal and vertical place of every sample of these parts, seen by someone looking at the side `view` faces."""
        view = np.array(view, float) / np.linalg.norm(view)
        right = np.cross(view, (0, 0, 1)) * -1  # to the right in the picture
        right /= np.linalg.norm(right)
        up = np.cross(view, right)
        up = up if up[2] > 0 else -up
        mine = np.isin(self.owner, [i for i, n in enumerate(self.names) if n in parts])
        if not mine.any():
            raise ValueError(f"Nothing of {parts} in the atlas. There are {self.names}")
        if facing is not None:
            mine &= (self.way * view).sum(-1) > facing
        d = self.spot - np.array(centre)
        return mine, (d * right).sum(-1), (d * up).sum(-1)

    def drawn(self, part, side):
        """The places of the official art on one side of a part, in its pixels."""
        return (self.owner == self.names.index(part)) & (self.spot[..., 0] * side > 0), self.art[..., 0], self.art[..., 1]

    def heal(self, tile, box=(0, 0, 1, 1), dark=105, reach=1.6):
        """Black lines inside a box of the tile take the colours around them."""
        x, y, w, h = (v * F for v in tile)
        view = self.paint[y:y + h, x:x + w]
        a, b, c, d = int(box[0] * w), int(box[1] * h), int(box[2] * w), int(box[3] * h)
        mask = np.zeros((h, w), bool)
        mask[b:d, a:c] = view[b:d, a:c].max(-1) < dark
        for _ in range(round(reach * F)):
            grown = mask.copy()
            for step, axis in ((1, 0), (-1, 0), (1, 1), (-1, 1)):
                grown |= np.roll(mask, step, axis)
            mask = grown
        view[mask] = RED
        for _ in range(160):
            around = np.pad(view, ((1, 1), (1, 1), (0, 0)), "edge")
            view[mask] = ((around[:-2, 1:-1] + around[2:, 1:-1] + around[1:-1, :-2] + around[1:-1, 2:]) / 4)[mask]
        self.hit[y:y + h, x:x + w] |= mask

    def flat(self, tile):
        """A tile as it lies in the atlas: across from 0 to 1, down from 0 to 1."""
        x, y, w, h = (v * F for v in tile)
        mine, a, b = np.zeros(self.hit.shape, bool), np.zeros(self.hit.shape), np.zeros(self.hit.shape)
        mine[y:y + h, x:x + w] = True
        a[y:y + h, x:x + w] = (np.arange(w) + .5) / w
        b[y:y + h, x:x + w] = ((np.arange(h) + .5) / h)[:, None]
        return mine, a, b

    def calm(self, tile, reach=1.0):
        """Hatching shrinks to a mesh of single texels. Blur it into soft shading, and keep the tile's own edges."""
        x, y, w, h = (v * F for v in tile)
        view, r = self.paint[y:y + h, x:x + w], max(1, round(reach * F))
        for _ in range(2):
            for axis in (0, 1):
                wide = np.pad(view, [(r, r) if i == axis else (0, 0) for i in range(3)], "edge")
                view = sum(np.take(wide, range(i, i + view.shape[axis]), axis) for i in range(2 * r + 1)) / (2 * r + 1)
        self.paint[y:y + h, x:x + w] = view
        self.hit[y:y + h, x:x + w] = True

    def lay(self, mask, colour, strength=1.0, move=None):
        """move: (dx, dy) in texels to draw the same thing on another tile."""
        share = np.where(mask, strength, 0.0)
        if move:
            share = np.roll(share, (move[1] * F, move[0] * F), (0, 1))
        self.paint += (np.array(colour, float) - self.paint) * share[..., None]
        self.hit |= share > .02

    def polygon(self, seen, points, colour, outline=0, line=INK, **more):
        mine, x, y = seen
        if outline:
            self.lay(mine & (near(x, y, points, True) < outline), line, **more)
        self.lay(mine & within(x, y, points), colour, **more)

    def stroke(self, seen, points, width, colour, **more):
        """Tapers towards both ends."""
        mine, x, y = seen
        gap, along = near(x, y, points, False, True)
        self.lay(mine & (gap < width / 2 * np.clip(np.minimum(along, 1 - along) * 5 + .35, 0, 1)), colour, **more)

    def disc(self, seen, x0, y0, rx, ry, colour, only=None, **more):
        mine, x, y = seen
        mask = mine & (((x - x0) / rx) ** 2 + ((y - y0) / ry) ** 2 < 1)
        self.lay(mask & only if only is not None else mask, colour, **more)

    def glow(self, seen, x0, y0, rx, ry, colour, strength=.6):
        """A soft patch of light or shadow."""
        mine, x, y = seen
        self.lay(mine, colour, np.nan_to_num(np.clip(1 - np.sqrt(((x - x0) / rx) ** 2 + ((y - y0) / ry) ** 2), 0, 1)) * strength)

    def fill(self, tile, colour):
        x, y, w, h = (v * F for v in tile)
        self.paint[y:y + h, x:x + w] = colour
        self.hit[y:y + h, x:x + w] = True

    def copy(self, source, target):
        (x, y, w, h), (a, b, _, _) = (tuple(v * F for v in t) for t in (source, target))
        self.paint[b:b + h, a:a + w] = self.paint[y:y + h, x:x + w]
        self.hit[b:b + h, a:a + w] = True

    def picture(self):
        high, wide = self.base.shape[:2]
        small = self.paint.reshape(high, F, wide, F, 3).mean((1, 3))
        hit = self.hit.reshape(high, F, wide, F).any((1, 3))
        return np.dstack([small / 255, hit]).astype(np.float32)


def within(x, y, points):
    out = np.zeros(x.shape, bool)
    x, y = np.nan_to_num(x, nan=1e6), np.nan_to_num(y, nan=1e6)
    for (ax, ay), (bx, by) in zip(points, points[1:] + points[:1]):
        if ay != by:
            out ^= ((ay > y) != (by > y)) & (x < (bx - ax) * (y - ay) / (by - ay) + ax)
    return out


def near(x, y, points, closed, share=False):
    """Distance to a line, and how far along it."""
    best, at = np.full(x.shape, 1e6), np.zeros(x.shape)
    x, y = np.nan_to_num(x, nan=1e6), np.nan_to_num(y, nan=1e6)
    pairs = list(zip(points, points[1:] + points[:1] if closed else points[1:]))
    total, done = sum(np.hypot(b[0] - a[0], b[1] - a[1]) for a, b in pairs), 0
    for (ax, ay), (bx, by) in pairs:
        long = np.hypot(bx - ax, by - ay)
        t = np.clip(((x - ax) * (bx - ax) + (y - ay) * (by - ay)) / max(long ** 2, 1e-12), 0, 1)
        gap = np.hypot(x - ax - t * (bx - ax), y - ay - t * (by - ay))
        at = np.where(gap < best, (done + t * long) / total, at)
        best, done = np.minimum(best, gap), done + long
    return (best, at) if share else best


def shift(points, dx, dy, sx=1.0, sy=1.0):
    return [(x * sx + dx, y * sy + dy) for x, y in points]


FRONT, BACK, LEFT, RIGHT = (0, -1, 0), (0, 1, 0), (1, 0, 0), (-1, 0, 0)
# A bolt as in the art, one unit high, its lower tip at 0, 0
BOLT = [(0, 0), (.02, .40), (-.16, .33), (-.06, 1.0), (.30, 1.0), (.17, .62), (.34, .68)]


def chest(c, n, points, wide, top, bottom):
    """The jagged white from the art, straight from the front. Points: x from -1 to 1 as seen from the front, y from 1 at the top."""
    seen = c.see([n + "Torso"], FRONT, facing=.02)
    c.lay(seen[0], RED)
    mine, x, y = seen
    c.lay(mine, DEEP, np.clip((y - top - .005) / .045, 0, 1))  # the shadow of the head
    for side in (-1, 1):  # chest muscles and belly
        c.glow(seen, side * wide * .95, top - .02, wide * .75, .13, LIGHT, .75)
        c.stroke(seen, [(side * wide * 1.45, top - .10), (side * wide * 1.05, top - .19), (side * wide * .30, top - .215)], .018, DARK)
        c.stroke(seen, [(side * wide * 1.15, bottom + .16), (side * wide * .55, bottom + .115), (side * wide * .15, bottom + .13)], .014, DARK)
        c.stroke(seen, [(side * wide * 1.0, bottom + .07), (side * wide * .5, bottom + .035), (side * wide * .1, bottom + .045)], .012, DARK)
    shape = [(x * wide, bottom + y * (top - bottom)) for x, y in points]
    c.polygon(seen, shape, WHITE, outline=.010)
    mine, x, y = seen
    inside = mine & within(x, y, shape)
    c.lay(inside & (near(x, y, shape, True) < .016), SHADE, .55)
    c.lay(inside & (y < bottom + .10), SHADE, .35)


def back(c, n, wide, top, bottom, line):
    """Plain red. The spine and the shoulder blades are only soft light and shadow."""
    seen = c.see([n + "Torso"], BACK, facing=-.05)
    c.lay(seen[0], RED)
    for side in (-1, 1):
        c.glow(seen, side * wide * .50, top - .20, wide * .52, .20, LIGHT, 1)
        c.glow(seen, side * wide * .50, top - .40, wide * .60, .10, DARK, .7)
        c.glow(seen, side * wide * 1.0, (top + bottom) / 2, wide * .35, .30, DARK, .8)
        c.glow(seen, side * wide * .32, bottom + .12, wide * .25, .12, LIGHT, .6)
    c.stroke(seen, [(0, top - .06), (0, bottom)], line, DARK, strength=.55)


def fur(x, count, tall):
    """The jagged edge of a shadow in fur: a row of points across a tile."""
    return np.abs((x * count) % 1 - .5) * 2 * tall


def limbs(c, tiles, dim=0.0, lift=0.0):
    """Muscles as in the art: a light top, and below it shadow with a hard furry edge.
    dim takes light off the older bear and lift adds it to the younger, so both show one red."""
    for tile in ("Sign", "Shoulder"):
        c.heal(tiles[tile], dark=128 if lift else 105)
    for tile in ("UpperArm", "Forearm", "Thigh", "Shin", "Palm"):
        c.heal(tiles[tile], dark=100, reach=.8)
    for tile, low, points in (("Sign", .74, 6), ("Shoulder", .74, 5), ("UpperArm", .66, 5), ("Forearm", .74, 6), ("Thigh", .72, 6), ("Shin", .80, 4), ("Palm", 2, 1)):
        c.calm(tiles[tile])
        mine, x, y = seen = c.flat(tiles[tile])
        c.lay(mine, RED, dim)
        c.glow(seen, .36, .32, .40, .34, LIGHT, lift)
        c.glow(seen, .34, .28, .16, .17, SHINE, lift * .75)
        edge = low + .32 * np.clip(1 - x / .55, 0, 1) ** 1.3 + .16 * np.clip((x - .65) / .35, 0, 1) - fur(x, points, .13)  # only from the side to the back, not a band all round
        c.lay(mine & (y > edge), DARK, .8)
        c.lay(mine & (y > edge + .19), DEEP, .6)
    for tile, line in (("UpperArm", [(.60, .0), (.52, .35), (.60, .75)]), ("Forearm", [(.66, .0), (.56, .30), (.62, .72)]), ("Thigh", [(.72, .05), (.64, .38), (.70, .72)])):
        c.stroke(c.flat(tiles[tile]), line, .075, DARK)  # between two muscles, on the outside
    c.fill(tiles["Hips"], RED)
    mine, x, y = seen = c.flat(tiles["Hips"])
    c.glow(seen, 0, .35, .30, .5, LIGHT, .9)
    c.lay(mine, DARK, np.clip(1 - np.abs(x - .42) / .20, 0, 1) * .8)  # the crease beside the thigh
    c.lay(mine, DARK, np.clip((y - .5) * 2, 0, 1) * .8)
    mine, x, y = c.flat(tiles["Palm"])
    for at in (.30, .52, .74):
        c.stroke((mine, x, y), [(at, .45), (at, 1.05)], .06, DARK)


def fingers(c, tiles, n, claws, tip):
    """Back of the hand: one light ridge above each claw, and a clean groove between them."""
    c.heal(tiles["Hand"], dark=150, reach=1.0)
    c.calm(tiles["Hand"])
    seen = c.see([n + "Hand.L"], LEFT, facing=None)
    seen = (seen[0] & c.flat(tiles["Hand"])[0], *seen[1:])
    gap = abs(claws[1] - claws[0])
    c.glow(seen, claws[1], tip + .24, gap * 2.2, .09, DARK, .45)  # below the cuff
    for y in claws:
        c.glow(seen, y, tip + .09, gap * .52, .11, LIGHT, 1)
        c.glow(seen, y, tip + .10, gap * .26, .06, SHINE, .8)
    for a, b in zip(claws, claws[1:]):
        c.stroke(seen, [((a + b) / 2, tip - .03), ((a + b) / 2, tip + .07), ((a + b) / 2 * .97, tip + .15)], gap * .17, DEEP)


def claws(c, tiles):
    """Ivory, bright along the ridge, darker underneath and at the root."""
    for tile in ("Claw", "Toe", "Tooth"):
        if tile in tiles:
            mine, x, y = c.flat(tiles[tile])
            c.lay(mine, (253, 247, 230))
            c.lay(mine, (190, 164, 122), np.clip(x - .25, 0, 1) ** 1.2 * .9)
            c.lay(mine, (92, 58, 48), np.clip(1 - y / .16, 0, 1) * (.75 if tile != "Tooth" else 0))


def feet(c, tiles, n, apart, front, tall):
    """The top of the foot from above: three toes with grooves between them."""
    c.fill(tiles["Foot"], RED)
    c.fill(tiles["FootSide"], RED)
    mine, x, y = c.flat(tiles["FootSide"])
    c.lay(mine, DARK, np.clip(x * 1.3 - .1, 0, 1))
    centre = {"Older": .247, "Younger": .197}[n]
    seen = c.see([n + "Foot.L"], (0, -.5, 1), (centre, front, tall), facing=None)
    seen = (seen[0] & c.flat(tiles["Foot"])[0], *seen[1:])
    s = apart / .116
    for at in (-apart, 0, apart):
        c.glow(seen, at, .075 * s, .062 * s, .085 * s, LIGHT, 1)
        c.glow(seen, at - .008, .070 * s, .030 * s, .045 * s, SHINE, .8)
    for at in (-apart / 2, apart / 2):
        c.stroke(seen, [(at, -.02), (at * 1.02, .10 * s), (at * .9, .17 * s)], .020 * s, DEEP)
    c.glow(seen, 0, .34 * s, .20 * s, .13 * s, DARK, .8)


def strap(c, tiles):
    """Black leather with grey edges and one stud. The tile covers a quarter of the way round."""
    c.fill(tiles["Strap"], (24, 23, 25))
    mine, x, y = seen = c.flat(tiles["Strap"])
    c.lay(mine, (74, 73, 76), np.clip(1 - np.abs(y - .35) / .30, 0, 1) * .6)
    c.lay(mine & ((y < .11) | (y > .89)), (124, 122, 126))
    stud(c, seen, .60, .125, .30)
    c.fill(tiles["Cuff"], (24, 23, 25))
    mine, x, y = seen = c.flat(tiles["Cuff"])
    c.lay(mine, (84, 83, 87), np.clip(1 - np.abs((x * 3) % 1 - .02) / .16, 0, 1) * .6)
    c.lay(mine & ((y < .13) | (y > .87)), (124, 122, 126))
    for at in (1 / 6, .5, 5 / 6):
        stud(c, seen, at, .062, .30)


def stud(c, seen, x, wide, tall):
    c.disc(seen, x, .5, wide, tall, BLACK)
    c.disc(seen, x, .5, wide * .78, tall * .80, (158, 158, 163))
    c.disc(seen, x - wide * .10, .43, wide * .50, tall * .50, WHITE)


def nape(c, tiles, n, low, high, wide):
    """Tufts across the back of the head and neck, and spikes that are dark at the root."""
    seen = c.see([n + "Head"], (0, 1, .15), (0, 0, 0), facing=.12)
    c.glow(seen, 0, high, wide * .9, (high - low) * .7, LIGHT, .8)
    for side in (-1, 1):  # short locks beside the crest
        for k, z in enumerate((low + (high - low) * .45, low + (high - low) * .85)):
            x = side * wide * (.72 - k * .14)
            c.stroke(seen, [(x - side * wide * .10, z + .05), (x, z), (x + side * wide * .10, z - .055)], .018, DARK)
    mine, x, y = c.flat(tiles["Mane"])
    c.lay(mine, RED)
    c.lay(mine, DARK, np.clip(1 - y / .40, 0, 1) * .9)
    c.lay(mine, LIGHT, np.clip((y - .25) * 2, 0, 1))
    c.lay(mine, SHINE, np.clip((y - .55) * 2, 0, 1) * .45)
    c.lay(c.see([n + "Ear.L"], BACK, facing=.1)[0], RED)


def sign(c, part, view, centre, flip, size):
    """The circle and bolt of the shoulder, centred on the ring."""
    seen = c.see([part], view, centre)
    s = size
    c.polygon(seen, [(flip * x * s, y * s) for x, y in [(.45, .75), (.80, 1.05), (1.02, 2.03), (2.25, 2.42), (2.62, 1.98), (1.75, 1.66), (1.55, .80), (.90, .30)]], BLACK)
    c.disc(seen, 0, 0, s, s, BLACK)
    c.disc(seen, 0, 0, s * .47, s * .47, LIGHT)


def eye_frames(c, tiles, n, view, centre, draw):
    """The same place in four frames: open, angry, hurt, closed."""
    seen = c.see([n + "Head"], view, centre, facing=None)
    x, y, w, h = (v * F for v in tiles["Eyes"])
    mine = np.zeros_like(seen[0])
    mine[y:y + h, x:x + w] = seen[0][y:y + h, x:x + w]
    seen = (mine, seen[1], seen[2])
    c.fill(tiles["Eyes"], RED)
    c.glow(seen, .02, -.075, .13, .05, LIGHT, .8)
    for f in ("EyesAngry", "EyesHurt", "EyesClosed"):
        c.copy(tiles["Eyes"], tiles[f])
    for f in ("Eyes", "EyesAngry", "EyesHurt", "EyesClosed"):
        move = tiles[f][0] - tiles["Eyes"][0], tiles[f][1] - tiles["Eyes"][1]
        draw(seen, f, dict(move=move) if any(move) else {})


def open_eye(c, seen, ball, lid, more, iris, pupil, glint, white=True):
    """ball: outline of the eye. lid: (y at the nose, y at the ear), everything above is lid."""
    mine, x, y = seen
    shape = within(x, y, ball)
    under = y < lid[0] + (lid[1] - lid[0]) * (x + .055) / .11
    see = mine & shape & under
    c.lay(see, WHITE, **more)
    ix, iy, r = iris
    c.disc(seen, ix, iy, r, r * 1.08, MOSS, only=see, **more)
    c.disc(seen, ix, iy - r * .10, r * .82, r * .86, GREEN, only=see, **more)
    c.disc(seen, ix, iy - r * .50, r * .58, r * .38, LEAF, only=see, **more)
    c.disc(seen, ix, iy + r * .08, pupil, pupil * 1.15, BLACK, only=see, **more)
    c.disc(seen, glint[0], glint[1], glint[2], glint[2], WHITE, only=see, **more)


def older(c, tiles):
    n = "Older"
    chest(c, n, [(-.55, .96), (-.30, .72), (.02, .52), (.30, .84), (.36, .66), (1.0, 1.02), (.84, .70), (.98, .56), (.52, .42), (.56, .50), (.24, .24), (.80, .34),
                 (.46, .12), (.08, -.02), (-.06, .24), (-.40, .12), (-.22, .44), (-.78, .22), (-.46, .56), (-1.0, .40), (-.74, .72), (-1.06, .74)], .27, 1.33, .87)
    back(c, n, .40, 1.50, .82, .030)
    # Shoulders: ink of the sign goes, then the sign comes back straight on one side
    limbs(c, tiles, dim=.40)
    fingers(c, tiles, n, HANDS[n][0], HANDS[n][1])
    claws(c, tiles)
    feet(c, tiles, n, .106, -.275, .09)
    strap(c, tiles)
    nape(c, tiles, n, 1.46, 1.74, .24)
    sign(c, n + "Shoulder.L", (1, -.72, .08), (.70, -.125, 1.30), 1, .086)
    face_older(c, tiles, n)


def face_older(c, tiles, n):
    head = [n + "Head"]
    top = c.see(head, (0, -1, .55), facing=.0)
    mine, x, y = top
    # Red over the baked bolts, then two that lean the same way, as drawn
    base = np.nan_to_num(c.spot[..., 2])
    brow = mine & (np.abs(x) < .20) & (base > 1.66) & (c.spot[..., 1] < .06)
    c.lay(brow, RED)
    c.glow((brow, x, y), 0, y_of(0, -.36, 1.72), .05, .05, LIGHT, .8)
    low, high = y_of(0, -.37, 1.715), y_of(0, -.08, 1.87)
    for at in (-.085, .045):
        c.polygon(((brow | mine) & (c.spot[..., 1] < -.06), x, y), shift(BOLT, at, low, .15, (high - low) * .98), WHITE, outline=.007)

    def draw(seen, frame, more):
        patch = [(-.085, -.040), (-.075, .010), (-.02, .042), (.055, .056), (.108, .072), (.088, .045), (.112, .034), (.086, .014), (.102, -.006), (.080, -.022), (.085, -.045), (.03, -.050), (-.03, -.052)]
        c.polygon(seen, patch, BLACK, **more)
        ball = [(-.052, -.006), (-.040, -.028), (-.012, -.040), (.020, -.040), (.046, -.026), (.058, .000), (.056, .022), (.02, .034), (-.03, .020)]
        lid = {"Eyes": (.006, .018), "EyesAngry": (-.010, .024), "EyesHurt": (-.004, -.006), "EyesClosed": (-1, -1)}[frame]
        if frame == "EyesClosed":
            c.polygon(seen, ball, DARK, **more)
            c.stroke(seen, [(-.060, -.010), (-.01, -.030), (.062, -.004)], .014, BLACK, **more)
            return
        open_eye(c, seen, ball, lid, more, (.004, -.006, .031), .013, (.020, .006, .010))
    eye_frames(c, tiles, n, EYE_OLDER[0], EYE_OLDER[1], draw)
    # The right side of the mouth has no tusk: cream over it, then a flatter line
    eyes = c.flat(tiles["Eyes"])[0]  # the eye faces keep their place in the drawing, but not its paint
    side, near_ = ((m & ~eyes, a, b) for m, a, b in (c.drawn(n + "Head", -1), c.drawn(n + "Head", 1)))
    # Cream only on the stub of the muzzle and, with a furry edge, just behind the mouth. The cheeks stay red
    x3, y3, z3 = (np.nan_to_num(c.spot[..., k]) for k in range(3))
    here = np.isin(c.owner, [c.names.index(n + "Head")]) & ~eyes
    grey = c.paint.max(-1) - c.paint.min(-1) < 90
    low = here & (z3 < 1.67) & (y3 < -.02)
    c.lay(low & (y3 > -.357) & (grey | (c.paint.max(-1) < 165)), RED)
    for s in (-1, 1):
        c.glow((low & (x3 * s > 0), y3, z3), -.20, 1.575, .13, .085, LIGHT, 1)
        c.glow((low & (x3 * s > 0), y3, z3), -.21, 1.590, .07, .040, SHINE, .5)
    c.lay(low, DARK, np.clip((1.44 - z3) / .10, 0, 1) * (y3 > -.30) * .8)
    c.lay(here & (y3 < -.357), CREAM)
    back_ = np.clip((y3 + .357) / .057, 0, 1)  # from the muzzle's root to the smile's corner
    c.lay(here & (y3 >= -.357) & (z3 < 1.56 - .06 * back_ ** 2) & (y3 < -.300 + fur(z3, 28, .020)), CREAM)
    # The tusk is a part of its own: the paint has only its thin dark edge, and the smirk that rises behind it.
    # The mouth sits high, over a heavy lower jaw
    for s, way in ((1, (1, -.5, 0)), (-1, (-1, -.5, 0))):
        mine, x, y = c.see(head, way, facing=.0)
        cheek = mine & ~eyes & (x3 * s > 0) & (y3 < -.27), x * s, y
        across = lambda px, py: float(np.dot((px, py), (.5, 1)) / np.hypot(1, .5))  # towards the ear is positive
        root, tip, lip = across(.210, -.415), across(.232, -.435), across(.160, -.515)
        c.glow(cheek, (lip + root) / 2, 1.385, .26, .055, SHADE, .9)
        if s > 0:
            c.stroke(cheek, [(lip - .06, 1.448), (root - .02, 1.446), (root + .06, 1.460), (root + .095, 1.485), (root + .110, 1.515)], .024, INK)
            c.stroke(cheek, [(root + .090, 1.524), (root + .128, 1.504)], .017, INK)
            c.polygon(cheek, [(root - .058, 1.430), (root + .060, 1.430), (tip + .012, 1.600), (tip - .012, 1.600)], INK)
        else:
            c.stroke(cheek, [(lip - .06, 1.448), (root - .02, 1.446), (root + .05, 1.455), (root + .09, 1.475)], .020, INK)
    # The black around the eyes lives in the eye tile, and the bridge of the nose has one clean edge
    for s in (side, near_):
        c.polygon(s, [(372, 256), (420, 256), (420, 304), (384, 306), (366, 290)], RED)
    x3, y3, z3 = (np.nan_to_num(c.spot[..., k]) for k in range(3))
    y3 = np.nan_to_num(c.spot[..., 1])
    front = c.see(head, FRONT, facing=.8)
    muzzle = (front[0] & (y3 < -.485), *front[1:])
    c.fill(tiles["Snout"], CREAM)
    c.glow(muzzle, 0, 1.345, .22, .05, SHADE, .9)
    for s in (-1, 1):
        c.glow(muzzle, s * .08, 1.430, .11, .030, (176, 158, 134), .9)
    c.stroke(muzzle, [(0, 1.57), (0, 1.480)], .018, INK)
    c.stroke(muzzle, [(-.24, 1.452), (-.10, 1.450), (-.035, 1.462), (0, 1.480), (.035, 1.462), (.10, 1.450), (.24, 1.452)], .020, INK)


def y_of(x, y, z, view=(0, -1, .55)):
    """Height of a point in the picture seen along `view`."""
    v = np.array(view, float) / np.linalg.norm(view)
    right = -np.cross(v, (0, 0, 1))
    right /= np.linalg.norm(right)
    up = np.cross(v, right)
    up = up if up[2] > 0 else -up
    return float(np.dot((x, y, z), up))


HANDS = dict(Older=((-.255, -.095, .065), .42), Younger=((-.193, -.075, .043), .405))  # places of the claws, and the end of the hand
EYE_OLDER = ((.50, -.85, .10), (.188, -.305, 1.695))
EYE_YOUNGER = ((.50, -.85, .10), (.160, -.27, 1.487))


def younger(c, tiles):
    n = "Younger"
    chest(c, n, [(-1.0, .86), (-.62, .74), (-.78, 1.0), (.0, .66), (-.10, .97), (.26, .80), (.30, .90), (.62, .80), (.86, .56), (.60, .60), (.84, .30), (.52, .44),
                 (.56, .12), (.36, .24), (.12, -.02), (-.40, .40), (.02, .28), (-.26, .60), (-.42, .46), (-.72, .66)], .20, 1.20, .775)
    back(c, n, .29, 1.30, .72, .024)
    limbs(c, tiles, lift=1)
    fingers(c, tiles, n, HANDS[n][0], HANDS[n][1])
    claws(c, tiles)
    feet(c, tiles, n, .087, -.23, .076)
    strap(c, tiles)
    nape(c, tiles, n, 1.28, 1.53, .21)
    sign(c, n + "Shoulder.R", (-1, -.72, .08), (-.505, -.075, 1.145), -1, .064)
    face_younger(c, tiles, n)


def face_younger(c, tiles, n):
    head = [n + "Head"]
    top = c.see(head, (0, -1, .55), facing=.0)
    mine, x, y = top
    base = np.nan_to_num(c.spot[..., 2])
    brow = mine & (np.abs(x) < .15) & (base > 1.488) & (c.spot[..., 1] < .06)
    c.lay(brow, RED)
    x3, y3, z3 = (np.nan_to_num(c.spot[..., k]) for k in range(3))
    here = np.isin(c.owner, [c.names.index(n + "Head")])
    for s in (-1, 1):  # clean red around the eyes: their black lives in the eye tile
        c.polygon(c.drawn(n + "Head", s), [(824, 345), (878, 316), (925, 320), (934, 348), (905, 370), (888, 402), (824, 402)], RED)
    grey = c.paint.max(-1) - c.paint.min(-1) < 90
    c.lay(here & grey & (z3 < 1.55) & (y3 > -.300), RED)
    c.lay(here & (y3 < -.298) & (z3 > 1.30), CREAM)
    c.lay(here & (z3 > 1.42) & (y3 > -.311), RED)
    c.fill(tiles["Jaw"], CREAM)
    c.lay(c.flat(tiles["Jaw"])[0], SHADE, np.clip((c.flat(tiles["Jaw"])[1] - .45) * 1.6, 0, 1) * .8)
    low, high = y_of(0, -.335, 1.495), y_of(0, -.06, 1.665)
    c.polygon((mine & (c.spot[..., 1] < -.05), x, y), shift(BOLT, -.022, low, .24, (high - low)), WHITE, outline=.007)

    # Under the upper lip it is dark. The front of the muzzle gets a clean lip and a groove below the nose
    y3, z3 = np.nan_to_num(c.spot[..., 1]), np.nan_to_num(c.spot[..., 2])
    here = np.isin(c.owner, [c.names.index(n + "Head")])
    c.lay(here & (y3 < -.300) & (c.way[..., 2] < -.45), DEEP)
    c.lay(here & (y3 < -.27) & (y3 > -.35) & (z3 < 1.335) & (c.way[..., 1] < -.35) & (np.abs(np.nan_to_num(c.spot[..., 0])) < .165), DEEP)
    c.fill(tiles["Mouth"], DEEP)
    inside = c.see([n + "Jaw"], (0, -.35, 1), facing=None)
    tongue = (inside[0] & (c.way[..., 2] > .3), *inside[1:])
    far, close = (y_of(0, y, z, (0, -.35, 1)) for y, z in ((-.20, 1.25), (-.425, 1.15)))
    c.disc(tongue, 0, (far + close) / 2 + .01, .112, abs(far - close) * .56, TONGUE)
    c.glow(tongue, 0, (far + close) / 2 - .02, .06, .09, (238, 84, 92), .8)
    c.stroke(tongue, [(0, far), (0, close + .03)], .010, (130, 14, 32))
    front = c.see(head, FRONT, facing=.6)
    muzzle = (front[0] & (y3 < -.446), *front[1:])
    c.fill(tiles["Snout"], CREAM)
    c.stroke(muzzle, [(0, 1.42), (0, 1.35), (.035, 1.328), (.12, 1.322)], .014, INK)
    c.stroke(muzzle, [(0, 1.42), (0, 1.35), (-.035, 1.328), (-.12, 1.322)], .014, INK)

    def draw(seen, frame, more):
        patch = [(-.070, -.034), (-.070, .014), (-.045, .040), (.00, .054), (.06, .058), (.116, .050), (.100, .028), (.112, .006), (.088, -.014), (.076, -.038), (.03, -.052), (-.03, -.052)]
        c.polygon(seen, patch, BLACK, **more)
        ball = [(-.052, -.012), (-.042, -.028), (-.012, -.036), (.020, -.036), (.048, -.026), (.060, -.004), (.054, .024), (.026, .046), (-.014, .052), (-.044, .036)]
        lid = {"Eyes": (.030, .042), "EyesAngry": (.000, .040), "EyesHurt": (-.004, -.002), "EyesClosed": (-1, -1)}[frame]
        if frame == "EyesClosed":
            c.polygon(seen, ball, DARK, **more)
            c.stroke(seen, [(-.058, -.020), (-.03, .004), (.0, .012), (.03, .004), (.062, -.018)], .014, BLACK, **more)
            return
        open_eye(c, seen, ball, lid, more, (.000, .002, .042), .018, (.018, .020, .015))
    eye_frames(c, tiles, n, EYE_YOUNGER[0], EYE_YOUNGER[1], draw)


def touch(name, base, objects, tiles):
    c = Canvas(base, objects)
    dict(Older=older, Younger=younger)[name](c, tiles)
    return c.picture()
