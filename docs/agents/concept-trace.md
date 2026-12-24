# Concept trace

`scripts/concept_fit.py` reads one JSON file per form. Keep it at `blender/fit/trace.json` in the package. [Cubbyte 11's trace](../../art/cubbyte/current/Cubbyte/11-rigged/Cubbyte/blender/fit/trace.json) is a full example with two bodies.

Pixels are concept pixels, x right and y down. Model space has z up, -y toward the viewer and x to the character's left when it faces the viewer. Rest the feet on z = 0.

| Field | Meaning |
| --- | --- |
| `concept` | Path to the concept, relative to the trace |
| `pixels_per_unit` | Rough scale at the origin |
| `camera` | First guess: `focal` in px, `elevation` in degrees, `height` of the aim point. Optional `spread`: how far each may move (log focal, degrees, units), default `[.5, 8, .1]`. Tighten it when the elevation jumps between solves |
| `parts` | One entry per distinct mesh |
| `poses` | One entry per visible copy of a part |
| `regions` | Name to a list of boxes `[x0, y0, x1, y1]`. Give the body, the head, each facial feature and each kind of extremity its own region |
| `colours` | Class name to low and high HSV, in OpenCV ranges (hue 0 to 179). A low hue above the high hue wraps through red |
| `shade` | Optional. Classes `light` should use |
| `background` | How to separate the character, see below |
| `targets` | Optional: `overlap` .96, `outline_px` 1.5, `marking` .8, `shading_r` .7 |
| `accept` | Item name exactly as `score` prints it, such as `"head ink"`, to the reason it stays open |

**A part** has `vertices` (name to a rough `[x, y, z]`), `spread` (how far a vertex may move, one number or one per axis) and `edges` (`"A-B"`, for the overlay). `symmetric: true` means the list covers one side, and points add `+` or `-` for x above or below zero. `ground` lists vertices that stay at z = 0 inside the part. Give the pose `at` z = 0 and a `slack` like `[.2, .1, .003]` too, or the whole foot can float. `like` names a sibling part it should resemble.

**A pose** has `part`, `at`, `turn` (degrees about x, y, z) and `points` (vertex name to `[u, v]`, or `[u, v, weight]`). Add `scale`, `mirror: true` for the other hand or foot, `upright: true` for parts that only turn about the vertical, and `slack` for how far `at` may move. A pose with empty `points` stays at its first guess, which suits a limb that is almost hidden. Weight 1 is a crisp corner. Below .7 it still guides the fit but leaves the reported error.

**Background.** By default pixels that differ from the canvas side borders count as character. `tolerance` sets how much, `floor: [y, brightness]` drops a painted shadow below that row, and `solid` lists boxes whose enclosed holes are filled. If the character is about as dark as the background, trace it by hand: `outline` and `holes` are lists of polygons. Orphanode and Logibear need this.

Renders must use the concept's canvas size. Save them with transparency, since the alpha then gives the exact outline. A traced `outline` requires it.

`score` appends a round to a ledger, so point it at a scratch file for prototypes.
