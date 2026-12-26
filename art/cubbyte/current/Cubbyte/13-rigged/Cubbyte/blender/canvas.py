"""Draws onto the surface of a body, looking along a chosen direction, so a shape keeps its proportions however the texture stretches.
Taken over from the Bearrate package. Lengths are Blender units, each body standing at x 0."""
import numpy as np

F = 4  # samples across one texel
INK = (10, 14, 50)


class Canvas:
    def __init__(self, base, objects, fur):
        """base: rows of the bake. objects: name -> (atlas corners in texels, positions), one entry per triangle."""
        high, wide = base.shape[:2]
        self.fur, self.base = fur, base * 255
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
        view[mask] = self.fur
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
        some = share > 0
        self.paint[some] += (np.array(colour, float) - self.paint[some]) * share[some][:, None]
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
