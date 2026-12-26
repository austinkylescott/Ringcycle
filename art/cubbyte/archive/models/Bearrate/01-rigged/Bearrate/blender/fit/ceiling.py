"""Why an item stays open: what the concept scores against itself. Run from the repo root with scipy, opencv and Pillow on the path.
python ceiling.py RENDER          print every open item with its share of the region and the ceiling below
half texel  the concept's own class mask moved by half an atlas texel, mean overlap over four directions. A nearest-filtered atlas cannot
            place an edge better than that, so a score at or above it is as good as the atlas allows"""
import json, sys
from pathlib import Path
import cv2
import numpy as np
HERE = Path(__file__).resolve().parent
sys.path.insert(0, "scripts"); sys.dont_write_bytecode = True
import concept_fit as C

T = C.load(HERE / "trace.json")
TARGET = dict(overlap=.96, outline_px=1.5, marking=.8, shading_r=.7)


def table(render):
    """item -> (score, target, share of the region in the concept, half-texel ceiling)"""
    image, front = C.painted(T); s = image.shape[0] / 1254; concept = C.segment(image, T, front); front = concept["front"]
    pic, cover = C.rendered(T, render); model = C.segment(pic, T, cover); rows = {}
    result = C.compare(T, render)
    for item, gap in C.gaps(result, TARGET).items():
        if gap <= 0:
            continue
        key, name = item.rsplit(" ", 1); row = result[key]
        if name in ("overlap", "outline", "shading"):
            field = dict(overlap="overlap", outline="outline_px", shading="shading_r")[name]
            rows[item] = (row[field], TARGET[field], None, None); continue
        window = np.zeros(front.shape, bool)
        for x0, y0, x1, y1 in T["regions"][key]:
            window[int(y0 * s):int(y1 * s), int(x0 * s):int(x1 * s)] = True
        mask = concept["classes"][name] > 0; half = 3.1 if "Older" in key else 2.8   # pixels: 84 texels per body unit on the face, about 510 pixels per unit
        scores = []
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            moved = cv2.warpAffine(mask.astype(np.uint8), np.float32([[1, 0, dx * half * s], [0, 1, dy * half * s]]), mask.shape[::-1]) > 0
            a, b = mask & window, moved & window; scores.append((a & b).sum() / max((a | b).sum(), 1))
        rows[item] = (row["markings"][name], TARGET["marking"], (mask & window).sum() / ((front > 0) & window).sum(), float(np.mean(scores)))
    return rows


if __name__ == "__main__":
    for item, (value, target, share, half) in table(sys.argv[1]).items():
        print(f"{item:28s} {value:7.3f} target {target}" + (f"  share {share:6.1%}  half texel {half:.3f}" if share is not None else ""))
