"""How close can any light get to the concept's shading? Renders ten single suns and an ambient pass, mixes them in linear light and scores every mix.
blender -b blender/Bearrate.blend -P blender/fit/lights.py -- FOLDER      render the passes (from the package folder)
python PACKAGE/blender/fit/lights.py FOLDER OUT.json                      mix and score (from the repo root), about 40 seconds"""
import json, os, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent; sys.dont_write_bytecode = True
WAYS = [(0, -.25, .95), (.35, -.25, .9), (-.35, -.25, .9), (0, -.6, .8), (.45, -.55, .7), (-.45, -.55, .7), (0, .3, .95), (0, -.95, .3), (.8, -.4, .45), (-.8, -.4, .45)]
try:
    import bpy
except ImportError:
    bpy = None

if bpy:
    sys.path.insert(0, str(HERE.parent)); import studio
    folder = Path(sys.argv[sys.argv.index("--") + 1]); studio.gpu(12)
    for i in range(len(WAYS) + 1):
        studio.LIGHTS["concept"] = dict(world=(0, 0, 0), suns=[(WAYS[i - 1], 3., True)]) if i else dict(world=(.8, .8, .8), suns=[])
        studio.light("concept"); studio.concept(folder / f"pass{i}.png")
else:
    import cv2
    import numpy as np
    from concurrent.futures import ProcessPoolExecutor
    sys.path.insert(0, "scripts"); import concept_fit as C
    linear = lambda x: np.where(x <= .04045, x / 12.92, ((x + .055) / 1.055) ** 2.4)
    screen = lambda x: np.where(x <= .0031308, x * 12.92, 1.055 * np.maximum(x, 1e-9) ** (1 / 2.4) - .055)

    def start(folder):
        global passes, alpha, trace
        images = [cv2.imread(f"{folder}/pass{i}.png", -1) for i in range(len(WAYS) + 1)]; alpha = images[0][..., 3]
        passes = [linear(i[..., :3] / 255.).astype(np.float32) for i in images]; trace = C.load(HERE / "trace.json")

    def score(mix):
        path = f"{sys.argv[1]}/mix{os.getpid()}.png"
        cv2.imwrite(path, np.dstack([np.clip(screen(sum(w * passes[i] for i, w in mix)) * 255, 0, 255), alpha]).astype(np.uint8))
        return mix, {k: v["shading_r"] for k, v in C.compare(trace, path).items() if "shading_r" in v}

    if __name__ == "__main__":
        value = lambda r: sum(min(v, .7) for v in r[1].values())
        with ProcessPoolExecutor(6, initializer=start, initargs=(sys.argv[1],)) as pool:
            done = list(pool.map(score, [[(0, a), (i, .9)] for i in range(1, 11) for a in (.15, .35)]))
            top = list(dict.fromkeys(m[1][0] for m, _ in sorted(done, key=value, reverse=True)))[:4]
            done += pool.map(score, [[(0, .2), (i, .7), (j, w)] for i in top for j in range(1, 11) if j != i for w in (.25, .5)])
        for p in Path(sys.argv[1]).glob("mix*.png"):
            p.unlink()
        best = max(done, key=value)
        out = dict(mixes=len(done), most_regions_at_target=max(sum(v >= .7 for v in s.values()) for _, s in done), regions=len(best[1]), best_mix=best[0],
                   best_per_region={k: round(max(s[k] for _, s in done), 3) for k in best[1]}, best_mix_scores=best[1])
        Path(sys.argv[2]).write_text(json.dumps(out, indent=1), encoding="utf8"); print(json.dumps(out))
