"""How far a version of the two heads is from the official art, seen through a camera that never changes.

  python measure.py fit V13.npz-stem                 once: fits the cameras to Cubbyte 13 and writes cameras.json
  python measure.py NAME STEM TEXTURES LANDMARKS     measures dumps STEM-Older.npz, STEM-Younger.npz. LANDMARKS: V13 or a .json with
                                                     {"Older": {name: [x, z]}, ...} read from the front view of that version
Writes validation/likeness/NAME-Older.png (art, model, both, outlines) and NAME.json.
Needs numpy, scipy, Pillow. Errors are shares of the head's width in the art, cheek point to cheek point.
"""
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage
from scipy.optimize import least_squares
from scipy.spatial import ConvexHull

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import landmarks as L
from render import Camera, load, render

PACKAGE = HERE.parents[1]
ART = next((PACKAGE / "references").glob("*Official-Art*.png"))
OUT = PACKAGE / "validation/likeness"
CAMERAS = HERE / "cameras.json"
WHITE = np.array((255., 255, 255))
BOX = {"Older": (130, 70, 690, 560), "Younger": (710, 300, 1190, 680)}
TOP = {"Older": 345, "Younger": 479}  # rows of the art where the drawn muzzles begin
JAW = {  # the lower edge of each head in the crops of landmarks.py, where it meets the collar and the shoulders
    "Older": [(12, 945), (60, 1012), (130, 1090), (200, 1160), (260, 1200), (380, 1270), (550, 1327), (700, 1372), (850, 1407), (960, 1413), (1050, 1397), (1170, 1352),
              (1300, 1290), (1400, 1232), (1462, 1195), (1700, 1100), (1700, -50), (-50, -50), (-50, 900)],
    "Younger": [(55, 830), (75, 905), (150, 1030), (250, 1115), (370, 1168), (500, 1215), (600, 1230), (700, 1240), (850, 1265), (1000, 1270), (1150, 1240), (1270, 1205),
                (1350, 1170), (1700, 1100), (1700, -50), (-50, -50), (-50, 800)]}


def width(body):
    a = L.art(body)
    return abs(a["cheekR_up"][0] - a["cheekL_up"][0])


def on_surface(m, x, z):
    """The front-most point of the head at this place of the front view."""
    best = None
    for t in m["points"]:
        a, b, c = t[:, [0, 2]]
        d = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
        if abs(d) < 1e-12:
            continue
        v = ((x - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (z - a[1])) / d
        w = ((b[0] - a[0]) * (z - a[1]) - (x - a[0]) * (b[1] - a[1])) / d
        if min(v, w, 1 - v - w) >= -1e-6:
            y = t[0, 1] * (1 - v - w) + t[1, 1] * v + t[2, 1] * w
            best = y if best is None else min(best, y)
    if best is None:
        raise ValueError(f"Nothing at {x}, {z}")
    return x, best, z


def places(m, table):
    """Each landmark in space. Points of fur, hair, chin and fang are corners of the mesh. The top of an ear lies in the middle of its thickness."""
    corners, out = m["points"].reshape(-1, 3), {}
    for n, (x, z) in table.items():
        if n.startswith(("cheek", "hair", "chin", "fang_tip")):
            gap = np.hypot(corners[:, 0] - x, corners[:, 2] - z)
            if gap.min() > .04:
                raise ValueError(f"No corner near {n}")
            out[n] = corners[gap.argmin()]
        elif n in ("earR_top", "earL_top"):
            near = corners[(abs(corners[:, 2] - z) < .03) & (abs(corners[:, 0] - x) < .1)]
            out[n] = (x, near[:, 1].mean(), z)
        else:
            out[n] = on_surface(m, x, z)
    return out


def camera(body):
    return Camera(**json.loads(CAMERAS.read_text())[body])


def fitted(body, at):
    """The camera that brings these landmarks closest to the drawn ones. Large errors count less, so one misplaced feature does not turn the camera."""
    names = list(L.ART[body])
    have, want = np.array([at[n] for n in names]), np.array([L.art(body)[n] for n in names])
    centre, best = have.mean(0), None
    see = lambda q: Camera(q[0], q[1], q[2], np.exp(q[3]), np.exp(q[4]), centre, (q[5], q[6]))
    for turn in (20, 35, 50):
        for far in (1.5, 4):
            start = [turn * (-1 if body == "Older" else 1), 0, 0, np.log(far), np.log(365), *want.mean(0)]
            r = least_squares(lambda q: ((see(q).project(have)[:, :2] - want) / width(body)).ravel(), start, loss="soft_l1", f_scale=.03, x_scale=[10, 10, 10, .5, .2, 20, 20])
            best = r if best is None or r.cost < best.cost else best
    q = best.x
    return dict(turn=q[0], rise=q[1], roll=q[2], far=float(np.exp(q[3])), scale=float(np.exp(q[4])), centre=[float(c) for c in centre], middle=[q[5], q[6]])


def errors(body, at, view):
    want = L.art(body)
    return {n: (view.project([at[n]])[0, :2] - want[n]) / width(body) for n in want}


def art_mask(picture, body):
    """Everything that is not background, above the line of the jaw."""
    plain = np.asarray(picture).min(-1) > 225
    label, _ = ndimage.label(plain)
    empty = label == label[2, 2]
    (x0, y0), k = L.CROP[body]
    shape = Image.new("1", picture.size)
    ImageDraw.Draw(shape).polygon([(x0 + x / k, y0 + y / k) for x, y in JAW[body]], fill=1)
    label, _ = ndimage.label(~empty & np.asarray(shape))
    at = L.art(body)["nose"]
    return ndimage.binary_fill_holes(label == label[int(at[1]), int(at[0])])


def snout(picture, body, mask):
    """The cream muzzle with its mouth and nose, found the same way in the art and in a render: the convex hull of all larger cream areas
    from the top of the drawn muzzle down, less 20 pixels. Higher up, white forehead bolts can look cream."""
    p = np.asarray(picture).astype(float)
    cream = (p[..., 0] > 120) & (p[..., 0] > p[..., 2] + 5) & (p[..., 1] > p[..., 2] - 5) & (p[..., 0] - p[..., 1] < 60) & mask
    yellow = p[..., 2] < p[..., 0] * .55
    cream[:TOP[body] - 20] = False
    label, n = ndimage.label(ndimage.binary_opening(cream & ~yellow))
    size = ndimage.sum(np.ones_like(label), label, range(1, n + 1))
    y, x = np.nonzero(np.isin(label, 1 + np.flatnonzero(np.asarray(size) > 150)))
    spots = np.c_[x, y]
    shape = Image.new("1", picture.size)
    ImageDraw.Draw(shape).polygon([tuple(map(int, spots[i])) for i in ConvexHull(spots).vertices], fill=1)
    return np.asarray(shape) & mask


def overlap(a, b):
    return float((a & b).sum() / (a | b).sum())


def edge(mask):
    return mask & ~ndimage.binary_erosion(mask, iterations=2)


def measure(name, stem, textures, table):
    art = Image.open(ART).convert("RGB")
    report = {}
    for body in ("Older", "Younger"):
        m = load(f"{stem}-{body}.npz")
        at, view = places(m, table[body]), camera(body)
        off = errors(body, at, view)
        size = {n: float(np.hypot(*e)) for n, e in off.items()}
        again = {n: float(np.hypot(*e)) for n, e in errors(body, at, Camera(**fitted(body, at))).items()}
        shown, mask, _ = render(m, view, art.size, Image.open(Path(textures) / f"{body}.png"), back=WHITE, fine=2)
        wanted = art_mask(art, body)
        muzzle = snout(art, body, wanted), snout(shown, body, mask)
        report[body] = dict(mean=float(np.mean(list(size.values()))), worst=max(size, key=size.get), refitted=float(np.mean(list(again.values()))),
                            outline=overlap(wanted, mask), muzzle=overlap(*muzzle), landmarks={n: round(s, 4) for n, s in sorted(size.items(), key=lambda s: -s[1])},
                            shift={n: [round(float(v), 4) for v in e] for n, e in off.items()})
        x0, y0, x1, y1 = BOX[body]
        lines = np.asarray(art).astype(float) * .35 + 160
        for m_, colour in ((wanted, (220, 0, 0)), (muzzle[0], (220, 0, 0)), (mask, (0, 90, 220)), (muzzle[1], (0, 90, 220))):
            lines[edge(m_)] = colour
        lines = Image.fromarray(lines.clip(0, 255).astype(np.uint8))
        pen = ImageDraw.Draw(lines)
        for n, (x, y) in L.art(body).items():
            a, b = view.project([at[n]])[0, :2]
            pen.line([(x, y), (a, b)], fill=(0, 120, 0), width=2)
            pen.ellipse([x - 3, y - 3, x + 3, y + 3], fill=(220, 0, 0))
        row = Image.new("RGB", ((x1 - x0) * 4, y1 - y0))
        for i, p in enumerate((art, shown, Image.blend(art, shown, .5), lines)):
            row.paste(p.crop((x0, y0, x1, y1)), (i * (x1 - x0), 0))
        OUT.mkdir(exist_ok=True)
        row.save(OUT / f"{name}-{body}.png")
        r = report[body]
        print(f"{name} {body}: landmarks {r['mean']:.3f} (camera fitted again {r['refitted']:.3f}), outline {r['outline']:.3f}, muzzle {r['muzzle']:.3f}, worst",
              ", ".join(f"{n} {s:.3f}" for n, s in list(r["landmarks"].items())[:6]))
    (OUT / f"{name}.json").write_text(json.dumps(report, indent=1))
    return report


if __name__ == "__main__":
    if sys.argv[1] == "fit":
        if CAMERAS.exists():
            sys.exit("The cameras are fixed")
        CAMERAS.write_text(json.dumps({b: fitted(b, places(load(f"{sys.argv[2]}-{b}.npz"), L.V13[b])) for b in ("Older", "Younger")}, indent=1))
        print(CAMERAS.read_text())
    else:
        name, stem, textures, table = sys.argv[1:5]
        measure(name, stem, textures, L.V13 if table == "V13" else json.loads(Path(table).read_text()))
