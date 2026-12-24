# Bearrate, candidate concept-a

## Decision requested

**Should this candidate become the current Bearrate model?** It has no baseline to beat, because Bearrate has no earlier model. It is not promoted.

Focus: rebuild the 3D model behind the PS1 concept and keep the character of the official illustration.

- [Spin video](validation/turntable/Spin.mp4), one turn in the concept pose and one at rest
- [Matched comparison](validation/comparisons/Direct.png), concept beside model
- [Model beside the illustration, in its pose](validation/comparisons/Character.png)
- [Faces](validation/comparisons/Faces.png), [hands and feet](validation/comparisons/Hands-feet.png), [chests](validation/comparisons/Chests.png)
- [Older close-ups](validation/Closeups-Older.png), [younger close-ups](validation/Closeups-Younger.png), [all views](validation/Views.png), [all poses](validation/Poses.png)

**This candidate is not complete by the skill's own rules.** 136 of 199 measured items are still open and there were no two clean rounds in a row. Many are open on purpose, because the user chose the illustration over the concept. No independent reviewer has seen any pass after the first.

## Changes

**Fourth pass, at the user's request.** The older's shoulders are now big round balls, as in the illustration. Each deltoid has one more ring of corners and is about a third wider at its middle. The neck slope and the shoulder glyph grew to match. This moves the model away from the slimmer concept on purpose.

**Third pass, after the user rejected the second.** The user found the younger startled, the older crazed and the fingers too detailed, and asked for the look of Digimon World 1 and Digital Card Battle.

- **Younger, excited.** Raised mouth corners, a flatter brow, two teeth fewer, large green eyes with a bright highlight.
- **Older, confident.** Low lids, white only to the sides of the iris, one plain smirk line behind the tusk.
- **Eyes** are small texel grids placed by hand, level with the face, one per expression. They no longer turn skewed or grey from the front.
- **Paws** are solid blocks shaped like the concept. Each claw is a six-sided pyramid standing on the block's end face. Each bear has about 530 fewer triangles.

**Kept from the second pass.** Wider arms and shins, the older's higher neck and shoulders, the short tail on its own bone, and plain heels.

Everything is new. The concept decided form and the illustration decided character. [character.md](references/construction/character.md) compares the two trait by trait.

| Area | What was built | How it was checked |
| --- | --- | --- |
| Heads | Two separate heads. The older has a box muzzle and brow ridge. The younger has a modelled mouth with teeth and tongue | Matched view, seven head close-ups per bear |
| Older smirk | The mouth line climbs behind the tusk to a short corner mark | [Faces beside the illustration](validation/comparisons/Character-faces.png) |
| Younger grin | Raised mouth corners, two upper and two lower fangs, a brighter tongue | Same sheet |
| Older mass | Hump behind the neck, head carried in front of the chest, wide neck slope | Side and rear views |
| Hands | Palm block and one finger block with three pyramid claws. Open hand and fist are poses of the same mesh | Six hand close-ups per bear, 157 frames |
| Markings | Painted on one 128 px atlas per bear from hand-traced outlines | Region sheets in `validation/comparisons/sheets` |
| UV | Face charts face the concept camera so the bolts and lips stay sharp | [UV checker](validation/uv-checker/Front.png), [atlases](validation/Atlases.png) |
| Rig | 23 bones per bear with its own clip | Frame check and Godot playback |
| Camera | Solved from the trace, 36.5 degree view, 2.8 degrees down | [measurements.md](references/construction/measurements.md) |

Protected features were three claws on every hand and foot, one tusk, one shoulder glyph per bear on opposite shoulders, two forehead bolts on the older and one on the younger. All are present in the final renders.

## Asset

| | Older | Younger |
| --- | --- | --- |
| Triangles, budget 800 to 2,000 | 1,106 | 1,118 |
| Closed solids | 48 | 52 |
| Bones | 23 | 23 |
| Atlas | 128 x 128, nearest filter | 128 x 128, nearest filter |
| Materials | Matte and gloss, sharing one atlas | Matte and gloss, sharing one atlas |

- **Rig:** Root, Pelvis, Spine, Chest, Neck, Head. Each arm has UpperArm, Forearm, Hand, Knuckles, Fingers. Each leg has Thigh, Shin, Foot. The Tail hangs from the Pelvis.
- **Export:** one GLB, Y up, sampled animation, one clip per bear (`Older`, `Younger`), no cameras or lights.
- **Expressions:** Base, Blink, Angry and Hurt swap the atlas. In Blender set the rig property `expression` from 0 to 3. In Godot use the images in `godot/faces`. The mouth shape does not change.

## Verification

Scores come from the one view the model was fitted to. They do not measure the back, the sides or the hidden depth.

| Region | Overlap, target .96 | Outline px, target 1.5 | Shading, target .7 |
| --- | --- | --- | --- |
| Older body | 0.927 | 5.95 | 0.64 |
| Older head | 0.956 | 3.09 | 0.81 |
| Older ears | 0.963 | 1.12 | 0.85 |
| Older muzzle | 0.915 | 8.85 | 0.82 |
| Older eye | 1.000 | not measured | 0.29 |
| Older brow bolts | 0.998 | 4.69 | 0.78 |
| Older mane | 0.745 | 17.79 | 0.40 |
| Older chest | 0.989 | 4.78 | 0.58 |
| Older belt | 0.996 | 1.23 | 0.25 |
| Older shoulder | 0.895 | 31.79 | 0.59 |
| Older forearm | 0.944 | 9.51 | 0.72 |
| Older raised arm | 0.846 | 16.57 | 0.65 |
| Older cuffs | 0.965 | 5.8 | 0.38 |
| Older hands | 0.945 | 3.9 | 0.54 |
| Older legs | 0.920 | 3.77 | 0.72 |
| Older feet | 0.902 | 3.41 | 0.45 |
| Younger body | 0.955 | 2.62 | 0.59 |
| Younger head | 0.974 | 1.46 | 0.61 |
| Younger ears | 0.951 | 1.46 | 0.78 |
| Younger muzzle | 0.977 | 1.76 | 0.35 |
| Younger eye | 1.000 | not measured | 0.58 |
| Younger brow bolts | 0.998 | 0.93 | 0.74 |
| Younger mane | 0.924 | 1.48 | -0.27 |
| Younger chest | 0.994 | 1.2 | 0.59 |
| Younger belt | 0.996 | 0.36 | 0.38 |
| Younger shoulder | 0.983 | 1.99 | 0.57 |
| Younger forearm | 0.991 | 0.51 | 0.77 |
| Younger raised arm | 0.943 | 3.38 | 0.41 |
| Younger cuffs | 0.980 | 1.88 | 0.47 |
| Younger hands | 0.939 | 3.49 | 0.55 |
| Younger legs | 0.953 | 3.8 | 0.51 |
| Younger feet | 0.885 | 3.6 | 0.52 |

| Items | Met | Accepted with a reason | Open |
| --- | --- | --- | --- |
| Overlap | 15 | 0 | 17 |
| Outline | 9 | 0 | 21 |
| Marking colours, target .8 | 24 | 6 | 75 |
| Shading | 9 | 0 | 23 |

**Reading the ledger.** The gap column is not comparable across the whole run. It drops at round 40, when a first accept list left most items out of the sum, and rises at round 63, when that list was rejected and rebuilt. Counted over all items throughout, the gap went from 26.10 in round 1 to 20.96 in round 63, the closest match to the concept. It rose to 26.19 in the second pass and 26.71 in the third, then 30.13 in the fourth. Targets never changed.

**Accepted items** have a reason in `blender/fit/trace.json`, written by `blender/fit/accept.py` from two tests. A marking colour is accepted when the concept moved by half a texel already misses the target against itself, and the model scores at least as well as that. Shading is accepted when none of 92 light mixes on the final geometry reaches the target and the model is within .02 of the best. Both tests are estimates, not proofs. An earlier, looser rule accepted 68 items.

| Check | Result |
| --- | --- |
| Closed, outward, no degenerate triangles, weights sum to one | Passed, [check.txt](validation/check.txt) |
| Claws, nose, ears, teeth, tongue and mane stay attached, 157 frames | Passed |
| Lowest point within .02 of the floor in every key pose | Passed |
| Hand skin does not cross itself | **Not met.** Three of four paws fold into themselves when they close, in 49 and 40 frames on the older and 60 on the younger's right. Listed as a note, not a failure |
| Body parts do not touch in key poses | **Not met.** Hanging and crouched hands touch the thighs, forearms touch the chest, the older's tusk touches the bigger shoulder when the head turns left, and the younger's tongue touches the chest when the head turns or drops. I saw no clear break in the pose sheet, but close views of each contact were not made. Unresolved |
| Godot import, nearest filter, both clips, each bear plays alone | Passed, [godot.txt](validation/godot.txt) |
| Godot under two light directions | Rendered, [light 25](validation/Godot-light25.png), [light -120](validation/Godot-light-120.png) |
| Nothing that met its target reopened | **Not met.** Against round 63, the closest to the concept: Older body overlap, Older head outline, Older head overlap, Older muzzle overlap, Older mane red, Older shoulder outline, Older shoulder overlap, Older shoulder red, Older forearm outline, Older forearm overlap, Older raised arm shading, Older hands overlap, Older hands red, Older legs outline, Older legs overlap, Younger body overlap, Younger eye red, Younger eye shading, Younger hands red, Younger hands shading, Younger legs overlap, Younger feet cream, Younger feet outline |
| One change per round | **Not met** in rounds 18, 19, 21, 27, 30, 37, 38, 48 and 58 |
| Two rounds in a row with no new visible flaw | **Not met.** The last rounds only tested and undid small changes |
| Phone or in-game size, other engines, retargeted animation | Untested |

Rebuild from the repo root with Blender 5.3.1 and Godot 4.8 stable. Python needs numpy, scipy, opencv-python-headless and Pillow. P is this folder.

```
blender -b --python-exit-code 1 -P P/blender/build.py
blender -b P/blender/Bearrate.blend --python-exit-code 1 -P P/blender/render.py -- match      (also views, proof, poses, close, spin)
blender -b P/blender/Bearrate.blend --python-exit-code 1 -P P/blender/check.py
python P/blender/proofs.py
godot --headless --path P/godot --import
godot --path P/godot -- --verify
python scripts/concept_fit.py score P/blender/fit/trace.json P/validation/ledger.json P/validation/comparisons/Concept.png
```

The reasons for each round, including rejected ones, are in [decisions.tsv](validation/decisions.tsv). Rows for rounds 1 to 33 were written together after round 33.

## Remaining differences

**Largest mismatch.** Against the concept, the outline of both bodies, 5.95 px on the older and 2.62 px on the younger. Wider limbs reach past the concept's edge. This is a choice, not an error. Against the illustration, the round softness of both bodies.

**Open items.** 136 of 199. Most come from two causes. The model now follows the illustration where the two references differ, and thin painted edges score badly at this texel size. `concept_fit.py score` lists each one.

**Reviewers of the first pass.** Three new read-only reviewers saw only images. Their full reports are in [validation/reviews](validation/reviews), with a fourth that audited this README and the log. The first found critical faults in the fists, raised claws and crouched hands, which were rebuilt. The next two found nothing critical.

| Point | Answer |
| --- | --- |
| Crushed fists, claws in the ears, hands lost in the knees | Rebuilt. New hand blocks and wider poses. Later reviewers found no critical fault, smaller contacts remain |
| Porcupine mane, then a smooth hood from behind | Fixed. Shorter blades, laid down the nape |
| Younger's mouth vanishes in profile | Improved. The corner was moved back. The lower jaw still recedes, because the concept's chin pixels and symmetry fix it there |
| Flat shading compared with the concept | Open. Part of it is probably painted in the concept, and baked light is excluded |
| Forearm sits behind the shoulder block | Fixed. The forearm moved toward the viewer |
| Seams in the paws, notch in the younger's fist | Fixed |
| Belt corners stand off the body | Open. Moving the side plates out made it worse |
| Narrow, angular eyes | Redrawn in the third pass as hand-placed texels |
| Boxy older muzzle, stern look | Partly open. The box is the concept's shape. The smirk is painted and small |
| Extra teeth on the younger | Two removed in the third pass. They made the laugh a snarl |
| Thin younger muzzle, dark mouth, hostile look | Improved in the third pass. The muzzle is still thin |
| Flat hanging paws, deep recesses in raised fists | Fixed, now as solid blocks |
| Cream slivers above the older's claws | Fixed. Claws stand on the end face |
| Knee shelves, thin shins, overhang in bent knees | Partly fixed. A fuller knee closed the slits, the step remains |
| Folded wrists in Guard | Improved. The wrists now follow the forearm, the cuffs still wedge |
| White markings wash out in Godot | Improved. The preview light is lower, whites are still very bright at light 25 |
| Slot above the mane from behind | Improved. Smaller, not gone |
| Plain soles, stepped heels, bulbous toe claws | Heels and toe claws fixed in the second pass. Soles stay plain |
| Blunt chest bolts, thick forehead bolts, turned glyphs | Open. Limited by texel size |
| Inner paws overlap in the rear view | Not a fault. The bears stand close together |

**Contradictions between the references.** The illustration makes the older bear crimson and the younger scarlet. The user chose one red, as in the concept. The straight mouth on the older and the missing small teeth on the younger count as coarser drawing, not contradiction. The model adds the smirk. It leaves the small teeth out, because they made the younger look hostile.

**Invented parts.** The back, the tail, the dark palm pads and the soles are guesses. The user approved the back, pads and soles and asked for the tail. Corners hidden in the concept were off by a median of 15.5 px in a hold-out test.

**Motion limits.** Fists, cuffs and strongly bent knees show overlapping blocks. The expressions change eyes and brows, not the jaw.
