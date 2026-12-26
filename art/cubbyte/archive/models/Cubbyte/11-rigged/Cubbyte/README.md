# Cubbyte: PS1 concept fidelity

![Version 10, PS1 concept, revised model](validation/comparisons/Lead.png)

## Decision requested

Approved on 2026-12-23: this package replaces `10-rigged` as `11-rigged`. It rebuilds both brothers' heads, muzzles, hands and feet so they read as
the model behind the PS1 concept. Every silhouette measure improves on version 10 for both brothers.

- Whole pair: [direct](validation/comparisons/Direct.png), [blink](validation/comparisons/Blink.gif), [overlay](validation/comparisons/Overlay.png), silhouette difference [before](validation/comparisons/Difference-v10.png) and [after](validation/comparisons/Difference-revised.png)

| Comparison | Older | Younger |
| --- | --- | --- |
| 1 Full character | [sheet](validation/comparisons/Older-1-Full.png) | [sheet](validation/comparisons/Younger-1-Full.png) |
| 2 Head silhouette | [sheet](validation/comparisons/Older-2-Head-silhouette.png) | [sheet](validation/comparisons/Younger-2-Head-silhouette.png) |
| 3 Facial polygons | [sheet](validation/comparisons/Older-3-Facial-polygons.png) | [sheet](validation/comparisons/Younger-3-Facial-polygons.png) |
| 4 Muzzle and nose | [sheet](validation/comparisons/Older-4-Muzzle-nose.png) | [sheet](validation/comparisons/Younger-4-Muzzle-nose.png) |
| 5 Eyes | [sheet](validation/comparisons/Older-5-Eyes.png) | [sheet](validation/comparisons/Younger-5-Eyes.png) |
| 6 Hands and claws | [sheet](validation/comparisons/Older-6-Hands-claws.png) | [sheet](validation/comparisons/Younger-6-Hands-claws.png) |
| 7 Feet and claws | [sheet](validation/comparisons/Older-7-Feet-claws.png) | [sheet](validation/comparisons/Younger-7-Feet-claws.png) |

Version 10 to revised, on the concept's own canvas:

| Region | Silhouette overlap, Older | Mean outline error, Older | Silhouette overlap, Younger | Mean outline error, Younger |
| --- | --- | --- | --- | --- |
| Body | .844 to .976 | 13.3 to 1.4 px | .826 to .971 | 10.0 to 1.2 px |
| Head | .859 to .980 | 14.7 to 1.3 px | .848 to .986 | 9.8 to .5 px |
| Hands | .786 to .965 | 14.1 to 1.3 px | .635 to .948 | 16.5 to 1.3 px |
| Feet | .777 to .982 | 13.8 to .5 px | .798 to .975 | 7.9 to .5 px |

| Inside the outline | Older | Younger |
| --- | --- | --- |
| Muzzle cream overlap | .577 to .816 | .546 to .861 |
| Mouth red overlap | .360 to .851 | .561 to .817 |
| Eye white overlap | .098 to .594 | .386 to .615 |
| Shading correlation, head / hands / feet | .53 / .37 / .47 to .73 / .80 / .83 | .68 / .75 / .47 to .82 / .87 / .81 |

The model was fitted to this view, so these numbers show a good fit, not an independent test. Before
corners were snapped to the trace, one symmetric head fitted them to 5.5 px RMS for the older and 2.1 px for the younger. A stricter
test hides corners and predicts them from the matching corner in the other view. The median miss is about 8 px.
All values: `validation/measurements.json`. Method and uncertainty: [measurements.md](references/construction/measurements.md).

## Changes

- **Head:** new skull from the concept's planes: crown edge, brow corner, temple, cheek corner and one tuft each side.
  The ears are eight-sided dishes. The older crest is one jagged sheet with a thin fold. The younger bolt is one slab whose lower tip
  is painted on the forehead, as in the concept.
- **Muzzle and nose:** a flat bridge, long side facets, a lip plane and one chin point replace the rings. The nose is a
  trapezoid block flush with the bridge.
- **Eyes:** repainted at the concept's texel size from traced outlines. One lid shape serves both eyes. The gaze is set per eye.
- **Hands:** one paw volume with an eight-corner outline and three claws seated in the front face. No grooves.
- **Feet:** a planted wedge with three pyramid claws reaching the ground and a flat sole.
- **Shading:** each part has its own smoothing angle. Skull, muzzle, fists and claws are mostly smooth. Feet, crest and limbs keep hard edges.

Changed outside the four target regions, because the new parts needed it: arms and legs are now six-sided, the chest
crescent is repainted at the new texel size with a higher tip, collar and metal colours are slightly adjusted, and
every pose now rests on the ground. Torso, collar, ring and stud geometry, the bone hierarchy and the clip structure are kept.

### Alternatives rejected

Same camera, pose and light. Sheets: [older head](validation/comparisons/Prototype-Head.png), [younger head](validation/comparisons/Prototype-Head-Younger.png), [paw](validation/comparisons/Prototype-Paw.png), [feet](validation/comparisons/Prototype-Feet.png). Numbers: `validation/prototypes/metrics.json`.

| Key | Alternative | Why not |
| --- | --- | --- |
| A | Version 10 parts in the solved pose | Older head overlap .866, younger hands .713. Pose alone does not fix the shape |
| B | Modelled mouth cavity | Lower muzzle shading match on the older brother (.779 against .814) and about equal on the younger (.896 against .890). It adds edges the concept lacks and blocks the painted closed mouths |
| C | Raised knuckle ledge | Numbers cannot separate it. Rejected by eye: it casts a crease the concept does not have |
| D | Flat facets everywhere | Muzzle shading .644 and .843, against .814 and .890 |
| E | One smooth group | Better on the older head (.751 against .724) but clearly worse on feet (.756 and .731, against .830 and .812) |
| F | Muzzle split at the bridge | Leaves a dark V beside the nose. Muzzle .793 and .878 |

## Asset

| | Older | Younger |
| --- | --- | --- |
| Triangles (version 10) | 1,604 (2,392) | 1,608 (2,396) |
| Atlas | 128 x 128, nearest | 128 x 128, nearest |
| Materials | Matte, plus a glossier one for the nose on the same atlas | Same |
| Skeleton | 18 bones, independent | 18 bones, independent |

- Source: `blender/Cubbyte.blend`. Textures: `blender/textures`. Export: `godot/Cubbyte.glb`, skinned, with one 157-frame clip per brother.
- Expressions: Open, Closed, Angry, Blink, Happy and Hurt. In Blender set the rig's `expression` property from 0 to 5. In Godot use the menus, which swap the atlases in `godot/faces`.
- No projected concept art, baked light or camera-facing geometry. The comparison lights cast no shadows.

## Verification

Blender 5.3.1 and Godot 4.8. Run from this folder with `BLENDER` and `PYTHON` (NumPy, SciPy, OpenCV and Pillow) set:

```sh
$PYTHON blender/fit/solve.py blender/fit/fit.json                      # optional: repeat the reconstruction
$PYTHON blender/fit/refine.py blender/fit/fit.json blender/fit/parts.json
$PYTHON blender/fit/marks.py blender/fit/marks.json
sh blender/fit/prototypes.sh                                           # before the build: they share textures
$BLENDER -b -P blender/build.py
$BLENDER -b blender/Cubbyte.blend -P blender/check.py
$BLENDER -b blender/Cubbyte.blend -P blender/render.py -- match poses views close spin
$PYTHON blender/fit/measure.py validation/measurements.json revised=validation/comparisons/Concept.png
$PYTHON blender/proofs.py
godot --headless --path godot --import && godot --path godot -- --verify
```

| Check | Result |
| --- | --- |
| Closed meshes, no degenerate faces, weights, three claws on all eight extremities | Pass |
| Claws, nose, ears and hair stay seated over all 157 frames | Pass |
| Ground contact in all 14 key poses | Pass: lowest point 0.000 |
| Older brother crossing his own skin | None |
| Younger brother crossing his own skin | **Present:** small wrist overlaps in 14 and 13 frames around the concept and illustration poses |
| Contact between separate parts | **Present:** head and collar when turning; fists against head or ears in Raise and Overhead. Listed in `validation/check.txt` |
| Godot: import, two skeletons, nearest filter, expression swaps, two light angles, independent playback | Pass |
| Gameplay integration, other engines and devices | Not tested |

Evidence: [seven views, elevated and underside](validation/Views.png), [poses and expressions](validation/Poses.png),
close-ups [older](validation/Closeups-Older.png) and [younger](validation/Closeups-Younger.png), [turntable](validation/turntable/Spin.mp4),
[clay](validation/Clay.png), [wire](validation/wireframe/Front.png), [checker](validation/uv-checker/Front.png), [atlases](validation/Atlases.png),
Godot at [32](validation/Godot32.png) and [110](validation/Godot-110.png) degrees.

## Remaining differences

1. **Surface richness.** The concept has soft per-texel highlights on brows, fists and claws. Matching them would mean painting light into the texture, which the brief excludes.
2. **Collar ring.** Kept from version 10. It is larger, lighter and hangs differently from the concept's.
3. **Older left arm.** The elbow angle and upper-arm outline are off by up to about 15 px.
4. **Older far ear.** Its inner edge shows beside the crest, where the concept hides it. A mirrored ear cannot match both sides.
5. **Mouth edge.** Partly covered texels leave a softer red edge than the concept's dark corners.
6. **Illustration pose.** Leg posing is inherited, so one foot still dangles.

Hidden surfaces (backs, palms, soles) are inferred. Bolt lean and paw depth are artistic choices the concept does not settle.
The next useful pass is the collar ring and the older left arm.
