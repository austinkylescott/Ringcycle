"""Makes the heads of Cubbyte 14: shape from head.py, paint from face.py, on the atlas of Cubbyte 13. Outside Blender, in a few seconds.

  python make.py BASE_TEXTURES OUT [eyes mouth]      then assemble.py puts them on the bodies. eyes, mouth: how much larger than drawn
"""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE / "likeness")]
import numpy as np
from PIL import Image

import face
import head
from measure import camera

FANG = {"Older": ((835, 1092), (775, 1232), .036), "Younger": ((568, 884), (570, 962), .021)}  # middle of the root and tip in the crops of the art, half width


def make(body, spec=None, eyes=1.18, mouth=1.15, textures=None):
    spec = spec or head.SPEC[body]
    tris, m = head.build(body, spec)
    about = face.centre_of_mouth(face.TRACE[body])
    top, tip = head.through(camera(body), body, face.scaled(FANG[body][:2], about, mouth), m.front)
    head.fang(lambda part, tri, group=None: tris.append((part, np.array(tri, float), group or part)), m, top + (0, 0, .004), tip + (0, -.012, 0), FANG[body][2] * mouth)
    shape = head.arrays(tris)
    face.prepare(body, spec, shape)
    shape = face.layout(body, spec, shape)
    return shape, face.head(body, shape, Image.open(Path(textures) / f"{body}.png"), eyes, mouth).done()


def palette(picture, colours=96, rounds=10):
    """Fewer colours, starting from ones far apart so that a small green eye keeps its green. As in scripts/character_paint.py."""
    a = np.asarray(picture)
    kinds, back, weight = np.unique(a[..., :3].reshape(-1, 3), axis=0, return_inverse=True, return_counts=True)
    points, chosen = kinds.astype(float), [int(weight.argmax())]
    gap = ((points - points[chosen[0]]) ** 2).sum(-1)
    while len(chosen) < min(colours, len(kinds)):
        chosen.append(int(gap.argmax()))
        gap = np.minimum(gap, ((points - points[chosen[-1]]) ** 2).sum(-1))
    centres = points[chosen]
    for _ in range(rounds):
        nearest = ((points[:, None] - centres[None]) ** 2).sum(-1).argmin(1)
        for i in np.unique(nearest):
            centres[i] = np.average(points[nearest == i], axis=0, weights=weight[nearest == i])
    nearest = ((points[:, None] - centres[None]) ** 2).sum(-1).argmin(1)
    rgb = np.round(centres)[nearest][back.ravel()].reshape(a[..., :3].shape).astype(np.uint8)
    return Image.fromarray(np.dstack([rgb, a[..., 3]]))


if __name__ == "__main__":
    base, out = Path(sys.argv[1]), Path(sys.argv[2])
    size = [float(a) for a in sys.argv[3:5]] or [1.18, 1.15]
    out.mkdir(parents=True, exist_ok=True)
    for body in head.SPEC:
        shape, atlas = make(body, None, *size, base)
        np.savez(out / f"{body}.npz", **shape)
        atlas = palette(atlas)
        atlas.save(out / f"{body}.png")
        print(body, len(shape["part"]), "triangles in the head,", len(atlas.convert("RGB").getcolors(99999)), "colours")
