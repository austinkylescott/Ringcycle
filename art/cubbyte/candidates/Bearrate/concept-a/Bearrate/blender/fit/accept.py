"""Write the reasons for open items into trace.json, from two measurements only. Run from the repo root after scoring:
python accept.py RENDER
  a colour class   half an atlas texel of edge error already misses the target (ceiling.py), and the model scores at least that well
  shading          none of the tried light mixes reaches .7 there (lights.py, validation/lights.json), and the model is within .02 of the best
Run lights.py again after any change to geometry or normals. Both tests are estimates of what is reachable, not proofs.
Everything else stays open and is listed in the README. No target is changed."""
import json, sys
from pathlib import Path
import ceiling

HERE = Path(__file__).resolve().parent
best = json.loads((HERE.parents[1] / "validation/lights.json").read_text())["best_per_region"]
reasons, left = {}, []
for item, (value, target, share, half) in ceiling.table(sys.argv[1]).items():
    region = item.rsplit(" ", 1)[0]
    if half is not None and half < target and value >= half - .005:
        reasons[item] = f"at the estimated limit of the 128 px nearest-filtered atlas. The concept against itself, moved half a texel, scores {half:.2f}, the model scores {value:.2f}, the target is {target}"
    elif item.endswith("shading") and best[region] < target and value >= best[region] - .02:
        reasons[item] = f"the best of the 92 light mixes tried on the final geometry reaches {best[region]:.2f}, the model scores {value:.2f}. Painting the remaining light into the atlas is excluded"
    else:
        left.append(f"{item} {value:.3g}")
path = HERE / "trace.json"; trace = json.loads(path.read_text(encoding="utf8")); trace["accept"] = reasons
path.write_text(json.dumps(trace, indent=1), encoding="utf8")
print(len(reasons), "accepted", len(left), "still open:", "; ".join(left))
