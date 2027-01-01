"""A small renderer for dumped bodies (numpy only), so that a version can be looked at and measured through a fixed camera in a second.
The light is that of the game's character stage, worked out per corner as in Godot."""
import numpy as np
from PIL import Image

HEAD = ("Skull", "Muzzle", "Fang", "Nose", "Ear", "Tuft", "Jaw", "Mouth")
SUN, AMBIENT = .5, .55
a, b = np.radians(25), np.radians(42)
LIGHT = np.array((np.sin(a) * np.cos(b), -np.cos(a) * np.cos(b), np.sin(b)))
BACK = np.array((38, 48, 61), float)


class Camera:
    """Looks at the head from `turn` (to the character's left is positive) and `rise`, rolled, from `far` away. Or flat, when far is None."""
    def __init__(self, turn, rise, roll, far, scale, centre, middle):
        self.turn, self.rise, self.roll, self.far, self.scale = turn, rise, roll, far, scale
        self.centre, self.middle = np.array(centre, float), np.array(middle, float)
        t, e, r = np.radians((turn, rise, roll))
        way = np.array((np.sin(t) * np.cos(e), -np.cos(t) * np.cos(e), np.sin(e)))
        right = np.array((np.cos(t), np.sin(t), 0))
        up = np.cross(way, right)
        self.way, self.right, self.up = way, right * np.cos(r) + up * np.sin(r), up * np.cos(r) - right * np.sin(r)

    def project(self, points):
        d = np.asarray(points, float) - self.centre
        x, y, z = d @ self.right, d @ self.up, d @ self.way
        k = self.scale if self.far is None else self.scale * self.far / (self.far - z)
        return np.stack([self.middle[0] + x * k, self.middle[1] - y * k, z], -1)


def load(path, parts=HEAD):
    m = dict(np.load(path))
    keep = np.array([p.startswith(tuple(parts)) for p in m["part"]]) if parts else np.ones(len(m["part"]), bool)
    return {k: v[keep] for k, v in m.items()}


def render(m, camera, size, texture=None, moved=0, fine=2, back=BACK, flat=False, cull=True):
    """RGB picture, mask, and which triangle each pixel shows. texture: PIL image or None for grey. moved: texels the eyes shift along."""
    wide, high = size[0] * fine, size[1] * fine
    p = camera.project(m["points"])
    p[..., :2] *= fine
    depth = np.full((high, wide), -1e9)
    colour = np.zeros((high, wide, 3)) + back
    hit = np.full((high, wide), -1)
    tex = np.asarray(texture.convert("RGB"), float) if texture is not None else None
    lit = np.clip(m["normals"] @ LIGHT, 0, 1) * SUN + AMBIENT if not flat else np.ones(m["normals"].shape[:2])
    for i in range(len(p)):
        (ax, ay, az), (bx, by, bz), (cx, cy, cz) = p[i]
        area = (bx - ax) * (cy - ay) - (cx - ax) * (by - ay)
        two = m["material"][i].endswith("Ring")
        if abs(area) < 1e-9 or cull and area > 0 and not two:
            continue
        x0, x1 = int(max(min(ax, bx, cx), 0)), int(min(max(ax, bx, cx) + 1, wide))
        y0, y1 = int(max(min(ay, by, cy), 0)), int(min(max(ay, by, cy) + 1, high))
        if x1 <= x0 or y1 <= y0:
            continue
        x, y = np.meshgrid(np.arange(x0, x1) + .5, np.arange(y0, y1) + .5)
        v = ((x - ax) * (cy - ay) - (cx - ax) * (y - ay)) / area
        w = ((bx - ax) * (y - ay) - (x - ax) * (by - ay)) / area
        u = 1 - v - w
        z = az * u + bz * v + cz * w
        ok = (u >= -1e-9) & (v >= -1e-9) & (w >= -1e-9) & (z > depth[y0:y1, x0:x1])
        if not ok.any():
            continue
        u, v, w = u[ok], v[ok], w[ok]
        if camera.far is not None:  # perspective-correct
            q = 1 / (camera.far - np.array((az, bz, cz)))
            u, v, w = u * q[0], v * q[1], w * q[2]
            s = u + v + w
            u, v, w = u / s, v / s, w / s
        shade = (lit[i, 0] * u + lit[i, 1] * v + lit[i, 2] * w)[:, None]
        if tex is None:
            c = np.full((len(u), 3), 190.)
        else:
            at = m["uv"][i, 0] * u[:, None] + m["uv"][i, 1] * v[:, None] + m["uv"][i, 2] * w[:, None]
            tx = at[:, 0] * tex.shape[1] + (moved if m["material"][i].endswith("Eyes") else 0)
            c = tex[(at[:, 1] * tex.shape[0]).astype(int).clip(0, tex.shape[0] - 1), tx.astype(int).clip(0, tex.shape[1] - 1)]
            c = np.where(shade > 1, 1, 1) * c
        # Light works on linear colour
        c = 255 * np.clip((c / 255) ** 2.2 * shade, 0, 1) ** (1 / 2.2)
        rows, cols = np.nonzero(ok)
        depth[y0:y1, x0:x1][ok] = z[ok]
        colour[rows + y0, cols + x0] = c
        hit[rows + y0, cols + x0] = i
    picture = colour.reshape(size[1], fine, size[0], fine, 3).mean((1, 3))
    return Image.fromarray(picture.astype(np.uint8)), (hit >= 0).reshape(size[1], fine, size[0], fine).mean((1, 3)) > .5, hit[::fine, ::fine]
