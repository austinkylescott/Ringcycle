"""Run with python scripts/test_concept_fit.py. Needs the packages listed in concept_fit.py."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import cv2
import numpy as np

import concept_fit

HEAD = {"Crown": (0, 0, 1.5), "Brow": (.3, -.2, 1.3), "Cheek": (.4, 0, 1.0), "Jaw": (.25, -.1, .8), "Chin": (0, -.35, .75),
        "Nose": (.08, -.5, 1.05), "Ear": (.35, .1, 1.6)}


class ConceptFitTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.canvas(self.root / "concept.png")
        self.trace = dict(concept="concept.png", pixels_per_unit=150, camera=dict(focal=1200, elevation=5, height=1),
                          parts={}, poses={}, regions=dict(body=[[90, 90, 310, 310]]),
                          colours=dict(fur=[[100, 100, 40], [130, 255, 255]]))

    @staticmethod
    def canvas(path, shift=0, shade=True):
        image = np.full((400, 400, 3), (72, 48, 36), np.uint8)
        ramp = np.linspace(120, 250, 200).astype(np.uint8)[:, None] if shade else 200
        image[100:300, 100 + shift:300 + shift] = 0
        image[100:300, 100 + shift:300 + shift, 0] = ramp
        cv2.imwrite(str(path), image)

    def cli(self, *args, ok=True):
        (self.root / "trace.json").write_text(json.dumps(self.trace))
        run = subprocess.run([sys.executable, "-B", Path(concept_fit.__file__), args[0], self.root / "trace.json", *map(str, args[1:])],
                             capture_output=True, text=True, cwd=self.root)
        self.assertEqual(run.returncode == 0, ok, run.stdout + run.stderr)
        return run.stdout + run.stderr

    def test_solve_recovers_shape(self):
        rng = np.random.default_rng(3)
        truth = {k: np.array(v) + rng.normal(0, .03, 3) * [v[0] != 0, 1, 1] for k, v in HEAD.items()}
        self.trace["parts"]["Head"] = dict(symmetric=True, spread=.06, vertices=HEAD, edges=["Brow-Cheek"])
        self.trace["poses"]["hidden"] = dict(part="Head", at=[0, 1, 0], points={})
        poses = dict(one=((0, 0, 25), (4, -6, 32), [-.6, 0, 0]), two=((0, 0, -25), (-3, 5, -30), [.6, 0, 0]))
        for key, (guess, _, at) in poses.items():
            self.trace["poses"][key] = dict(part="Head", turn=guess, at=at, points={})
        solver = concept_fit.Solver(concept_fit.load(self.write()))
        labels = [k + s for k, v in HEAD.items() for s in (["+", "-"] if v[0] else [""])]
        points = np.array([truth[k.rstrip("+-")] * [-1 if k[-1] == "-" else 1, 1, 1] for k in labels])
        x = solver.x0.copy()
        x[1] = .9                                               # the true camera sits higher than the first guess
        for key, (_, turn, at) in poses.items():
            placed = points @ concept_fit.euler(turn).T + at + [.05, 0, .02]
            self.trace["poses"][key]["points"] = {k: p.tolist() for k, p in zip(labels, solver.project(x, placed))}
        text = self.cli("solve", "fit.json", "--holdout", ".4")
        fit = json.loads((self.root / "fit.json").read_text())
        self.assertLess(fit["rms"], 1, text)
        self.assertGreater(fit["holdout_corners"], 1)
        self.assertLess(fit["holdout_median"], 1.5, text)
        self.cli("overlay", "fit.json", "overlay.png")
        run = subprocess.run([sys.executable, "-B", concept_fit.__file__, "grid", "concept.png", "grid.png", "90", "90", "190", "140"], cwd=self.root)
        self.assertEqual((run.returncode, cv2.imread(str(self.root / "grid.png")).shape), (0, (800, 1600, 3)))
        self.assertTrue((self.root / "overlay.png").stat().st_size)

    def test_camera_spread_holds_the_first_guess(self):
        self.trace["parts"]["Head"] = dict(symmetric=True, spread=.06, vertices=HEAD)
        self.trace["poses"]["one"] = dict(part="Head", turn=(0, 0, 25), at=[0, 0, 0], upright=True, slack=.01, points={})
        solver = concept_fit.Solver(concept_fit.load(self.write()))
        labels = [k + "+" if v[0] else k for k, v in HEAD.items()]
        points = np.array([HEAD[k.rstrip("+")] for k in labels])
        x = solver.x0.copy()
        x[1] = 1.4                                              # drawn from 14 degrees, guessed at 5
        seen = solver.project(x, points @ concept_fit.euler((0, 0, 25)).T)
        self.trace["poses"]["one"]["points"] = {k: p.tolist() for k, p in zip(labels, seen)}
        found = []
        for spread in ([.5, 8, .1], [.01, .1, .01]):
            self.trace["camera"]["spread"] = spread
            self.cli("solve", "fit.json")
            found.append(json.loads((self.root / "fit.json").read_text())["camera"]["elevation"])
        self.assertGreater(found[0], 6)
        self.assertAlmostEqual(found[1], 5, delta=.5)

    def write(self):
        (self.root / "trace.json").write_text(json.dumps(self.trace))
        return self.root / "trace.json"

    def test_score_rounds(self):
        self.canvas(self.root / "off.png", shift=25)
        text = self.cli("score", "ledger.json", "off.png", "--note", "first")
        self.assertIn("OPEN  body", text)
        self.assertNotIn("STALLED", text)
        self.cli("score", "ledger.json", "off.png")
        self.assertIn("STALLED", self.cli("score", "ledger.json", "off.png"))
        text = self.cli("score", "ledger.json", "concept.png")
        self.assertIn("met   body: overlap 1.0", text)
        self.assertIn("numbers met", text)
        self.assertEqual([r["round"] for r in json.loads((self.root / "ledger.json").read_text())], [1, 2, 3, 4])
        self.trace["accept"] = {"body " + k: "reason" for k in ("overlap", "outline", "fur", "shading")}
        self.assertIn("0 open, 4 accepted", self.cli("score", "ledger.json", "off.png"))
        cv2.imwrite(str(self.root / "small.png"), np.zeros((50, 50, 3), np.uint8))
        self.assertIn("concept canvas", self.cli("score", "ledger.json", "small.png", ok=False))
        self.cli("sheets", "sheets", "off=off.png")
        self.assertTrue((self.root / "sheets/body.png").is_file())

    def test_region_that_grazes_the_silhouette(self):
        self.canvas(self.root / "off.png", shift=4)             # the box holds a sliver of background only in the render
        self.trace["regions"] = dict(inner=[[101, 150, 200, 250]])
        self.trace["colours"] = {}
        self.cli("score", "ledger.json", "off.png")
        found = json.loads((self.root / "ledger.json").read_text())[0]["regions"]["inner"]["outline_px"]
        self.assertLess(found, 6)

    def test_dark_character_needs_outline(self):
        dark = np.full((400, 400, 3), (72, 48, 36), np.uint8)
        dark[100:300, 100:300] = (74, 50, 38)                   # nearly the background colour
        cv2.imwrite(str(self.root / "concept.png"), dark)
        cover = np.zeros((400, 400, 1), np.uint8)
        cover[100:300, 100:300] = 255
        cv2.imwrite(str(self.root / "render.png"), np.dstack([dark, cover]))
        self.trace["colours"] = {}
        self.assertIn("overlap 0.0", self.cli("score", "a.json", "render.png"))
        self.trace["background"] = dict(outline=[[[100, 100], [299, 100], [299, 299], [100, 299]]])
        self.assertIn("overlap 1.0", self.cli("score", "b.json", "render.png"))
        self.assertIn("transparency", self.cli("score", "c.json", "concept.png", ok=False))
        self.cli("mask", "mask.png")
        seen = cv2.imread(str(self.root / "mask.png"))
        self.assertEqual(seen[200, 200].tolist(), [74, 50, 38])
        self.assertEqual(seen[20, 20].tolist(), [200, 0, 200])

    def test_light_direction(self):
        y, x = np.mgrid[-1:1:200j, -1:1:200j]
        inside = x ** 2 + y ** 2 < .95
        normal = np.dstack([x, -np.sqrt(np.clip(1 - x ** 2 - y ** 2, 0, 1)), -y])
        key = np.array([-.4, -.6, .69]) / np.linalg.norm([-.4, -.6, .69])
        lit = np.where(inside, np.maximum(0, normal @ key) * .8 + .15, 0)
        srgb = np.where(lit <= .0031, lit * 12.92, 1.055 * lit ** (1 / 2.4) - .055) * 255
        images = {name: np.full((400, 400, 3), (72, 48, 36), np.uint8) for name in ("concept", "normal", "albedo")}
        images["concept"][100:300, 100:300][inside] = np.dstack([srgb, srgb * .2, srgb * .2])[inside]
        images["albedo"][100:300, 100:300][inside] = (220, 40, 40)
        images["normal"][100:300, 100:300][inside] = ((normal + 1) * 127.5)[..., ::-1][inside]
        for name, image in images.items():
            cv2.imwrite(str(self.root / f"{name}.png"), image)
        text = self.cli("light", "normal.png", "albedo.png")
        found = np.array(json.loads(text.split("key ")[1].split(" strength")[0]))
        self.assertGreater(found @ key, .97, text)


if __name__ == "__main__":
    unittest.main()
