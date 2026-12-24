"""Reconstruct a character from its PS1 concept and score renders against it.

One trace file (JSON) describes the concept. See docs/agents/concept-trace.md for its fields.
  grid IMAGE OUT.png X0 Y0 X1 Y1     enlarged crop with pixel rulers, for reading corner positions
  mask TRACE OUT.png [--render PNG]  what counts as character; look at it before trusting a score
  solve TRACE FIT [--holdout 0.2]   camera, part poses and vertices from traced corners
  overlay TRACE FIT OUT.png         traced corners and solved edges drawn on the concept
  light TRACE NORMAL ALBEDO         key, second and ambient light from the concept's shading
  score TRACE LEDGER RENDER         one round: every region against target, worst first
  sheets TRACE OUTDIR NAME=PNG ...  magnified crops of the concept beside each render
Needs numpy, scipy, opencv-python-headless and Pillow.
"""
import argparse
import json
import sys
from pathlib import Path

import cv2
import numpy as np
from scipy.optimize import least_squares

CRISP = .7          # corners at or above this weight count toward the reported error
SHADES = ("overlap", "outline_px", "shading_r")


def load(path):
    trace = json.loads(Path(path).read_text(encoding="utf8"))
    trace["concept"] = Path(path).resolve().parent / trace["concept"]
    return trace


def picture(path, alpha=False):
    image = cv2.imread(str(path), cv2.IMREAD_UNCHANGED if alpha else cv2.IMREAD_COLOR)
    if image is None:
        raise ValueError(f"Cannot read image {path}")
    return image


def painted(trace):
    """The concept and its traced outline, if a dark character needs one."""
    image, rule = picture(trace["concept"]), trace.get("background", {})
    if "outline" not in rule:
        return image, None
    front = np.zeros(image.shape[:2], np.uint8)
    for key, value in (("outline", 1), ("holes", 0)):
        for polygon in rule.get(key, []):
            cv2.fillPoly(front, [np.array(polygon, np.int32)], value)
    return image, front


def rendered(trace, path):
    """A render over the concept's background. Its own alpha, when present, decides the silhouette."""
    image = picture(path, alpha=True)
    concept = picture(trace["concept"])
    if concept.shape[:2] != image.shape[:2]:
        raise ValueError(f"Render {image.shape[1::-1]} must use the concept canvas {concept.shape[1::-1]}")
    if image.shape[2] < 4:
        if "outline" in trace.get("background", {}):
            raise ValueError(f"A traced outline needs a render with transparency: {path}")
        return image, None
    cover = image[..., 3:] / 255
    back = np.median(np.concatenate([concept[:, :40], concept[:, -40:]], 1), 1)[:, None]
    return (image[..., :3] * cover + back * (1 - cover)).round().astype(np.uint8), (image[..., 3] > 127).astype(np.uint8)


# ---------------------------------------------------------------- reconstruction
def rodrigues(r):
    return cv2.Rodrigues(np.asarray(r, float).reshape(3, 1))[0]


def euler(degrees):
    x, y, z = (rodrigues(np.eye(3)[i] * np.radians(a)) for i, a in enumerate(degrees))
    return z @ y @ x


class Solver:
    """Shared vertices per part, one pose per visible copy, one camera. -y faces the viewer, z is up."""

    def __init__(self, trace, holdout=0., seed=7):
        height, width = picture(trace["concept"]).shape[:2]
        self.centre, self.unit = np.array([width / 2, height / 2]), trace["pixels_per_unit"]
        camera = trace.get("camera", {})
        self.camera0 = np.array([np.log(camera.get("focal", 2.2 * width)), camera.get("elevation", 5.) / 10,
                                 camera.get("height", 1.)])
        self.spread = np.array(camera.get("spread", [.5, 8., .1]), float) / [1, 10, 1]
        self.parts, self.poses, self.x0, rng = {}, {}, [*self.camera0], np.random.default_rng(seed)
        for key, part in trace["parts"].items():
            template = np.array(list(part["vertices"].values()), float)
            spread = np.broadcast_to(np.asarray(part.get("spread", .06), float), 3) * np.ones_like(template)
            if part.get("symmetric"):
                spread[np.abs(template[:, 0]) < 1e-6, 0] = 1e-4
            names = list(part["vertices"])
            for vertex in part.get("ground", []):
                spread[names.index(vertex), 2] = .004
            self.parts[key] = dict(names=names, template=template, spread=spread, like=part.get("like"),
                                   symmetric=bool(part.get("symmetric")), at=self.reserve(template.size))
        for key, pose in trace["poses"].items():
            part = self.parts[pose["part"]]
            index, flip, seen, weight = [], [], [], []      # no points: the pose stays at its first guess
            for label, (u, v, *w) in pose["points"].items():
                side = label[-1] if part["symmetric"] and label[-1] in "+-" else ""
                index.append(part["names"].index(label[:-1] if side else label))
                flip.append(-1. if side == "-" else 1.)
                seen.append((u, v))
                weight.append(w[0] if w else 1.)
            weight = np.array(weight)
            self.poses[key] = dict(part=pose["part"], labels=list(pose["points"]), index=index, seen=np.array(seen, float).reshape(-1, 2),
                                   flip=np.stack([flip, np.ones(len(flip)), np.ones(len(flip))], 1).astype(float), weight=weight,
                                   held=np.zeros(len(weight), bool), turn=euler(pose.get("turn", (0, 0, 0))), place=np.array(pose["at"], float),
                                   scale=pose.get("scale", 1.), mirror=np.array([-1. if pose.get("mirror") else 1., 1., 1.]),
                                   upright=pose.get("upright", False), at=self.reserve(6),
                                   slack=np.broadcast_to(np.asarray(pose.get("slack", .15), float), 3))
        self.x0 = np.array(self.x0)
        self.hide(holdout, rng)

    def hide(self, share, rng):
        """Hold back corners whose vertex a second view still shows, so predicting them tests the shared shape."""
        views = {}
        for pose in self.poses.values():
            for i, vertex in enumerate(pose["index"]):
                if pose["weight"][i] >= CRISP:
                    views.setdefault((pose["part"], vertex), []).append((pose, i))
        views = [v for v in views.values() if len(v) > 1]
        for v in (views[k] for k in rng.permutation(len(views))[:round(share * len(views))]):
            pose, i = v[rng.integers(len(v))]
            pose["held"][i] = True

    def reserve(self, count):
        start = len(self.x0)
        self.x0 += [0.] * count
        return slice(start, start + count)

    def camera(self, x):
        focal, tilt = np.exp(x[0]), np.radians(x[1] * 10)
        view = np.array([[1, 0, 0], [0, -np.sin(tilt), -np.cos(tilt)], [0, np.cos(tilt), -np.sin(tilt)]])
        return focal, np.array([0, 0, x[2]]) - view[2] * focal / self.unit, view

    def vertices(self, x, key):
        part = self.parts[key]
        return part["template"] + x[part["at"]].reshape(-1, 3)

    def place(self, x, pose, points):
        change = x[pose["at"]]
        turn = change[:3] * ([0, 0, 1] if pose["upright"] else 1)
        return points * pose["mirror"] @ (rodrigues(turn) @ pose["turn"]).T * pose["scale"] + pose["place"] + change[3:]

    def project(self, x, points):
        focal, position, view = self.camera(x)
        local = (points - position) @ view.T
        return self.centre + focal * local[:, :2] / local[:, 2:]

    def predict(self, x, pose):
        points = self.vertices(x, pose["part"])[np.array(pose["index"], int)] * pose["flip"]
        return self.project(x, self.place(x, pose, points))

    def residual(self, x):
        out = [(x[:3] - self.camera0) / self.spread]
        for key, part in self.parts.items():
            out.append(x[part["at"]] / part["spread"].ravel())
            if part["like"]:
                out.append((self.vertices(x, key) - self.vertices(x, part["like"])) / .05)
        for pose in self.poses.values():
            error = (self.predict(x, pose) - pose["seen"]) * (pose["weight"] * ~pose["held"])[:, None] / 1.5
            out += [error, x[pose["at"]][:3] / .5, x[pose["at"]][3:] / pose["slack"]]
        return np.concatenate([np.ravel(a) for a in out])

    def sparsity(self):
        """Which unknowns each residual can depend on. Keeps finite differences fast."""
        count, rows = len(self.x0), []

        def block(size, *used):
            row = np.zeros(count, bool)
            for part in used:
                row[part] = True
            rows.append(np.repeat(row[None], size, 0))
        block(3, slice(0, 3))
        for part in self.parts.values():
            size = part["template"].size
            block(size, part["at"], *([self.parts[part["like"]]["at"]] if part["like"] else []))
            if part["like"]:
                block(size, part["at"], self.parts[part["like"]]["at"])
        for pose in self.poses.values():
            block(2 * len(pose["index"]), slice(0, 3), self.parts[pose["part"]]["at"], pose["at"])
            block(6, pose["at"])
        return np.concatenate(rows).astype(int)

    def solve(self):
        result = least_squares(self.residual, self.x0, loss="soft_l1", x_scale="jac", max_nfev=80,
                               jac_sparsity=self.sparsity())
        return result.x


def rms(values):
    return round(float(np.sqrt(np.mean(np.square(values)))), 2) if len(values) else None


def solve(args):
    trace = load(args.trace)
    solver = Solver(trace, args.holdout)
    x = solver.solve()
    focal, position, view = solver.camera(x)
    fit = dict(camera=dict(focal=focal, elevation=x[1] * 10, position=position.tolist(), view=view.tolist(),
                           centre=solver.centre.tolist(),
                           fov=float(2 * np.degrees(np.arctan(solver.centre[0] / focal)))), parts={}, poses={})
    for key, part in solver.parts.items():
        fit["parts"][key] = dict(zip(part["names"], solver.vertices(x, key).round(5).tolist()))
    used, held = [], []
    for key, pose in solver.poses.items():
        error = np.linalg.norm(solver.predict(x, pose) - pose["seen"], axis=1)
        crisp = pose["weight"] >= CRISP
        used += [*error[crisp & ~pose["held"]]]
        held += [*error[pose["held"]]]
        basis = solver.place(x, pose, np.vstack([np.zeros(3), np.eye(3)]))
        fit["poses"][key] = dict(part=pose["part"], rms=rms(error[crisp]), origin=basis[0].tolist(),
                                 basis=(basis[1:] - basis[0]).T.tolist(),
                                 error=dict(zip(pose["labels"], error.round(1).tolist())))
    fit.update(rms=rms(used), holdout_median=round(float(np.median(held)), 2) if held else None, holdout_corners=len(held))
    Path(args.fit).write_text(json.dumps(fit, indent=1), encoding="utf8")
    print(f"focal {focal:.0f} px, view {fit['camera']['fov']:.1f} deg, elevation {x[1] * 10:.1f} deg")
    print(f"corner error {fit['rms']} px" + (f", hidden corners median {fit['holdout_median']} px over {len(held)}" if held else ""))
    for key, pose in sorted(fit["poses"].items(), key=lambda item: -(item[1]["rms"] or 0)):
        worst = sorted(pose["error"].items(), key=lambda item: -item[1])[:3]
        print(f"  {key}: {pose['rms']} px, worst", ", ".join(f"{a} {b}" for a, b in worst))


def overlay(args):
    trace, fit, zoom = load(args.trace), json.loads(Path(args.fit).read_text(encoding="utf8")), 2
    image = (cv2.resize(picture(trace["concept"]), None, fx=zoom, fy=zoom, interpolation=cv2.INTER_NEAREST) * .75).astype(np.uint8)
    camera = fit["camera"]

    def pixel(points):
        local = (points - np.array(camera["position"])) @ np.array(camera["view"]).T
        return np.array(camera["centre"]) + camera["focal"] * local[:, :2] / local[:, 2:]
    at = lambda p: tuple(int(round(c * zoom)) for c in p[:2])
    for key, pose in fit["poses"].items():
        part = trace["parts"][pose["part"]]
        for side in ((1, -1) if part.get("symmetric") else (1,)):
            world = np.array(list(fit["parts"][pose["part"]].values())) * [side, 1, 1] @ np.array(pose["basis"]).T + pose["origin"]
            where = dict(zip(fit["parts"][pose["part"]], pixel(world)))
            for edge in part.get("edges", []):
                a, b = edge.split("-")
                cv2.line(image, at(where[a]), at(where[b]), (120, 255, 90) if side == 1 else (255, 200, 80), 1, cv2.LINE_AA)
        for label, point in trace["poses"][key]["points"].items():
            crisp = len(point) < 3 or point[2] >= CRISP
            cv2.circle(image, at(point), 4, (40, 40, 255) if crisp else (0, 190, 255), -1 if crisp else 1, cv2.LINE_AA)
            for colour, width in (((0, 0, 0), 3), ((255, 255, 255), 1)):
                cv2.putText(image, label, (at(point)[0] + 6, at(point)[1] - 5), 0, .42, colour, width, cv2.LINE_AA)
    cv2.imwrite(args.out, image)


# ---------------------------------------------------------------- measurement
def separate(image, rule):
    """Character pixels, by difference from the side borders of the canvas."""
    height = image.shape[0]
    values = image.astype(int)
    border = np.median(np.concatenate([values[:, :40], values[:, -40:]], 1), 1)[:, None]
    front = np.abs(values - border).max(2) > rule.get("tolerance", 16)
    if "floor" in rule:                                         # a painted contact shadow is not part of the model
        front &= ~((np.arange(height)[:, None] > rule["floor"][0]) & (values.max(2) < rule["floor"][1]))
    front = cv2.morphologyEx(front.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3)))
    front = cv2.morphologyEx(front, cv2.MORPH_CLOSE, np.ones((5, 5)))
    for x0, y0, x1, y1 in [(0, 0, image.shape[1], height)] + rule.get("solid", []):
        limit = 600 if (x0, y0) == (0, 0) else np.inf           # dark markings can match the background
        window = front[y0:y1, x0:x1]
        count, labels, stats, _ = cv2.connectedComponentsWithStats(1 - window)
        for i in range(1, count):
            x, y, w, h, area = stats[i]
            if area < limit and x > 0 and y > 0 and x + w < window.shape[1] and y + h < window.shape[0]:
                window[labels == i] = 1
    count, labels, stats, _ = cv2.connectedComponentsWithStats(front)
    for i in range(1, count):
        if stats[i, cv2.CC_STAT_AREA] < rule.get("speck", 1500):
            front[labels == i] = 0
    return front


def segment(image, trace, front=None):
    """Foreground, colour classes and smoothed brightness. The same rule reads the concept and every render."""
    front = separate(image, trace.get("background", {})) if front is None else front
    hsv = cv2.cvtColor(cv2.GaussianBlur(image, (3, 3), 0), cv2.COLOR_BGR2HSV).astype(int)
    classes = {}
    for key, (low, high) in trace.get("colours", {}).items():
        hue = (hsv[..., 0] >= low[0]) & (hsv[..., 0] <= high[0]) if low[0] <= high[0] else (hsv[..., 0] >= low[0]) | (hsv[..., 0] <= high[0])
        inside = hue & ((hsv[..., 1:] >= low[1:]) & (hsv[..., 1:] <= high[1:])).all(2) & (front > 0)
        classes[key] = cv2.morphologyEx(inside.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3)))
    grey = cv2.GaussianBlur(cv2.cvtColor(image, cv2.COLOR_BGR2GRAY), (0, 0), 2.5).astype(float)
    return dict(front=front, classes=classes, grey=grey, image=image)


def overlap(a, b):
    return float((a & b).sum() / max(1, (a | b).sum()))


def outlines(a, b):
    """Edge pixels of both masks, each holding its distance to the other outline. Taken over the whole canvas, so a
    region that only grazes the silhouette still finds the edge it should be compared with."""
    edges = [cv2.morphologyEx(np.pad(m, 1, mode="edge"), cv2.MORPH_GRADIENT, np.ones((3, 3)))[1:-1, 1:-1] > 0 for m in (a, b)]
    far = [cv2.distanceTransform((~e).astype(np.uint8), cv2.DIST_L2, 5) if e.any() else np.full(e.shape, float(max(e.shape))) for e in edges]
    return [(edges[0], far[1]), (edges[1], far[0])]


def outline(pairs, cut=np.s_[:, :]):
    """Mean distance between the two outlines inside one box, both ways, in pixels."""
    values = np.concatenate([far[cut][edge[cut]] for edge, far in pairs])
    return float(values.mean()) if len(values) else None


def region(concept, render, boxes):
    """Boxes are fixed on the concept, so a part in the wrong place costs overlap."""
    parts, shade = [], ([], [])
    colours, lines = {}, concept["lines"]
    for x0, y0, x1, y1 in boxes:
        cut = np.s_[y0:y1, x0:x1]
        a, b = concept["front"][cut], render["front"][cut]
        parts.append((overlap(a, b), outline(lines, cut)))
        for key in concept["classes"]:
            p, q = concept["classes"][key][cut] > 0, render["classes"][key][cut] > 0
            both = p & q
            if p.sum() > max(150, .01 * a.sum()):
                colours.setdefault(key, []).append((overlap(p, q), *([*(render["image"][cut][both].mean(0) - concept["image"][cut][both].mean(0))[::-1]] if both.sum() > 60 else [np.nan] * 3)))
            if both.sum() > 300:
                for store, source in zip(shade, (concept, render)):
                    store.append(source["grey"][cut][both] - source["grey"][cut][both].mean())
    out = dict(overlap=round(float(np.mean([p[0] for p in parts])), 3))
    found = [p[1] for p in parts if p[1] is not None]
    if found:
        out["outline_px"] = round(float(np.mean(found)), 2)
    if shade[0]:
        a, b = map(np.concatenate, shade)
        out["shading_r"] = round(float(np.corrcoef(a, b)[0, 1]), 3) if a.std() and b.std() else 0.
    if colours:
        out["markings"] = {k: round(float(np.mean([r[0] for r in v])), 3) for k, v in colours.items()}
        shift = {k: np.nanmean([r[1:] for r in v], 0) for k, v in colours.items() if not np.isnan([r[1:] for r in v]).all()}
        out["colour_shift_rgb"] = {k: [int(round(float(c))) for c in v] for k, v in shift.items()}
    return out


def compare(trace, path):
    concept, front = painted(trace)
    render, cover = rendered(trace, path)
    concept, render = segment(concept, trace, front), segment(render, trace, cover)
    concept["lines"] = outlines(concept["front"], render["front"])
    return {key: region(concept, render, boxes) for key, boxes in trace["regions"].items()}


def gaps(result, target):
    """Distance past each target. Positive means open."""
    out = {}
    for key, row in result.items():
        out[key + " overlap"] = target["overlap"] - row["overlap"]
        if "outline_px" in row:
            out[key + " outline"] = (row["outline_px"] - target["outline_px"]) / 50
        for name, value in row.get("markings", {}).items():
            out[f"{key} {name}"] = target["marking"] - value
        if "shading_r" in row:
            out[key + " shading"] = target["shading_r"] - row["shading_r"]
    return out


def score(args):
    trace = load(args.trace)
    target = dict(overlap=.96, outline_px=1.5, marking=.8, shading_r=.7) | trace.get("targets", {})
    ledger = Path(args.ledger)
    rounds = json.loads(ledger.read_text(encoding="utf8")) if ledger.exists() else []
    result = compare(trace, args.render)
    accepted = trace.get("accept", {})                          # item -> reason it cannot or should not be met
    gap = {name: g for name, g in gaps(result, target).items() if name not in accepted}
    total = round(float(sum(max(0, g) for g in gap.values())), 3)
    before = rounds[-1]["regions"] if rounds else {}
    rounds.append(dict(round=len(rounds) + 1, note=args.note, open=total, regions=result))
    ledger.write_text(json.dumps(rounds, indent=1), encoding="utf8")
    worst = lambda key: max((g for name, g in gap.items() if name.startswith(key + " ")), default=0)
    for key, row in sorted(result.items(), key=lambda item: -worst(item[0])):
        cells = [f"{k} {row[k]}" + (f" ({row[k] - before[key][k]:+.3f})" if k in before.get(key, {}) else "") for k in SHADES if k in row]
        print(("OPEN  " if worst(key) > 0 else "met   ") + key + ": " + ", ".join(cells))
        if row.get("markings"):
            print("        markings", row["markings"], "colour shift", row["colour_shift_rgb"])
    still = [name for name, g in sorted(gap.items(), key=lambda item: -item[1]) if g > 0]
    print(f"Round {len(rounds)}: {len(still)} open, {len(accepted)} accepted, total gap {total}", [r["open"] for r in rounds[-6:]])
    print("Next:", ", ".join(still[:5]) if still else "numbers met. Judge by eye and from every other angle")
    if still and len(rounds) >= 3 and min(r["open"] for r in rounds[-2:]) > min(r["open"] for r in rounds[:-2]) * .97:
        print("STALLED: two rounds without progress. Change the construction or explain the residual")


def sheets(args):
    from PIL import Image, ImageDraw
    trace, out = load(args.trace), Path(args.outdir)
    out.mkdir(parents=True, exist_ok=True)
    images, front = [], {}
    for name, (image, cover) in [("PS1 concept", painted(trace))] + [
            (n, rendered(trace, path)) for n, path in (item.split("=", 1) for item in args.renders)]:
        images.append((name, Image.fromarray(image[..., ::-1])))
        front[name] = segment(image, trace, cover)["front"] > 0
    base = front["PS1 concept"]
    for key, boxes in trace["regions"].items():
        rows = []
        for x0, y0, x1, y1 in boxes:
            box = (max(0, x0 - 12), max(0, y0 - 12), min(images[0][1].width, x1 + 12), min(images[0][1].height, y1 + 12))
            zoom = max(1, min(4, round(620 / (box[2] - box[0]))))
            crops = [(name, im) for name, im in images]
            name = images[-1][0]
            mask = np.full((*base.shape, 3), (24, 30, 44), np.uint8)
            mask[base & front[name]], mask[base & ~front[name]], mask[~base & front[name]] = (98, 104, 114), (240, 70, 60), (50, 170, 245)
            crops.append((f"{name}: red missing, blue extra", Image.fromarray(mask)))
            size = ((box[2] - box[0]) * zoom, (box[3] - box[1]) * zoom)
            sheet = Image.new("RGB", (len(crops) * (size[0] + 8), size[1] + 34), "#111929")
            for i, (label, im) in enumerate(crops):
                sheet.paste(im.crop(box).resize(size, Image.Resampling.NEAREST), (i * (size[0] + 8), 34))
                ImageDraw.Draw(sheet).text((i * (size[0] + 8) + 8, 8), label, fill="white", font_size=17)
            rows.append(sheet)
        page = Image.new("RGB", (max(r.width for r in rows), sum(r.height for r in rows)), "#111929")
        y = 0
        for r in rows:
            page.paste(r, (0, y))
            y += r.height
        page.save(out / (key.replace(" ", "-") + ".png"))


def light(args):
    """Directions point from the surface to the light, in world axes. Normal pass: colour = normal / 2 + .5, raw."""
    trace = load(args.trace)
    (concept, front), normal, albedo = painted(trace), picture(args.normal), picture(args.albedo)
    n = normal[..., ::-1] / 127.5 - 1
    n /= np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-6)
    linear = lambda c: np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
    luma = linear(concept[..., ::-1] / 255) @ [.2126, .7152, .0722]
    a, b, rng = segment(concept, trace, front)["classes"], segment(albedo, trace)["classes"], np.random.default_rng(0)
    directions, values, group, names = [], [], [], []
    for key in trace.get("shade", list(a)):
        ys, xs = np.nonzero(cv2.erode(a[key] & b[key], np.ones((5, 5))))
        if len(ys) < 800:
            continue
        pick = rng.choice(len(ys), min(5000, len(ys)), False)
        directions.append(n[ys[pick], xs[pick]])
        values.append(luma[ys[pick], xs[pick]] / np.median(luma[ys[pick], xs[pick]]))
        group.append(np.full(len(pick), len(names)))
        names.append(key)
    if not names:
        raise ValueError("No colour class covers enough of both images")
    directions, values, group = map(np.concatenate, (directions, values, group))
    model = lambda p: (np.maximum(0, directions @ p[:3]) + np.maximum(0, directions @ p[3:6]) + p[6]) * np.append(1, p[7:])[group]
    starts = [[*k, *s, .4, *[1] * (len(names) - 1)] for k in ([-.5, -.5, .8], [.5, -.5, .8], [0, -.8, .5]) for s in ([.3, .3, .1], [-.3, .3, .1])]
    best = min((least_squares(lambda p: np.append(model(p) - values, .05 * p[3:6]), s, loss="soft_l1", f_scale=.12) for s in starts), key=lambda r: r.cost).x
    for label, v in (("key", best[:3]), ("second", best[3:6])):
        size = np.linalg.norm(v)
        print(label, (v / max(size, 1e-9)).round(2).tolist(), f"strength {size:.2f}")
    print(f"ambient {best[6]:.2f}")
    for i, key in enumerate(names):
        print(f"  {key}: r {np.corrcoef(model(best)[group == i], values[group == i])[0, 1]:.2f}")


def grid(args):
    x0, y0, x1, y1 = args.box
    image = picture(args.image)[y0:y1, x0:x1]
    if not image.size:
        raise ValueError("Box lies outside the image")
    zoom = max(1, 1600 // max(image.shape[:2]))
    image = cv2.resize(image, None, fx=zoom, fy=zoom, interpolation=cv2.INTER_NEAREST)
    step = max(10, round(40 / zoom, -1))
    for axis, start, end in ((0, x0, x1), (1, y0, y1)):
        for value in range(int(-(-start // step) * step), end, int(step)):
            at, reach = (value - start) * zoom, image.shape[axis] if value % 100 == 0 else 10
            cv2.line(image, (at, 0) if axis == 0 else (0, at), (at, reach) if axis == 0 else (reach, at), (255, 255, 255), 1)
            where = (at + 2, 24) if axis == 0 else (12, at + 5)
            cv2.putText(image, str(value), where, 0, .42, (0, 0, 0), 3, cv2.LINE_AA)
            cv2.putText(image, str(value), where, 0, .42, (255, 255, 255), 1, cv2.LINE_AA)
    cv2.imwrite(args.out, image)


def mask(args):
    trace = load(args.trace)
    image, front = rendered(trace, args.render) if args.render else painted(trace)
    found = segment(image, trace, front)
    out = image.copy()
    out[found["front"] == 0] = (200, 0, 200)
    rows = [out]
    for key, inside in found["classes"].items():                # one panel per colour class
        panel = (image * .25).astype(np.uint8)
        panel[inside > 0] = image[inside > 0]
        cv2.putText(panel, key, (30, 60), 0, 1.6, (255, 255, 255), 3, cv2.LINE_AA)
        rows.append(panel)
    cv2.imwrite(args.out, np.hstack(rows))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    command = commands.add_parser("grid")
    command.set_defaults(run=grid)
    for name in ("image", "out"):
        command.add_argument(name)
    command.add_argument("box", type=int, nargs=4)
    for run, names in ((mask, ["out"]), (solve, ["fit"]), (overlay, ["fit", "out"]), (light, ["normal", "albedo"]),
                       (score, ["ledger", "render"]), (sheets, ["outdir"])):
        command = commands.add_parser(run.__name__)
        command.set_defaults(run=run)
        for name in ("trace", *names):
            command.add_argument(name)
        if run is mask:
            command.add_argument("--render")
        if run is solve:
            command.add_argument("--holdout", type=float, default=0., help="share of crisp corners to hide and predict")
        if run is score:
            command.add_argument("--note", default="", help="what changed this round")
        if run is sheets:
            command.add_argument("renders", nargs="+", metavar="NAME=PNG")
    args = parser.parse_args()
    try:
        args.run(args)
    except (OSError, ValueError, KeyError) as exc:
        sys.exit(f"{type(exc).__name__}: {exc}")


if __name__ == "__main__":
    main()
