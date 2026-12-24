# Orphanode

## Decision requested

Promote this as `01-rigged`, the first Orphanode model? You approved the grey model at Gate 2 and the painted model at Gate 3. You then asked for the official art's colours, and that repaint is waiting for your eye. The model has not been promoted.

Baseline: new. Focus: is this unmistakably Orphanode from its official art, built as simply as the PS1 concept?

- [Matched comparison](validation/comparisons/Direct.png), concept beside model
- [Spin video](validation/turntable/Spin.mp4), one turn in the concept pose and one at rest
- [Model beside the illustration, in its pose](validation/comparisons/Character.png)
- [Faces](validation/comparisons/Faces.png), [all views](validation/Views.png), [all poses](validation/Poses.png)

## Changes

Everything is new. The body started from `art/bases/Bear`. The illustration decided character and colour, the concept decided construction, and the approved turnaround decided the back, the hood, the cloak and the heights. [character.md](references/construction/character.md) lists each trait.

- **Colour:** the greys of the official art, at the user's request after Gate 3. Grey fur, charcoal cloth and pole, white muzzle, claws and bolt, steel blade. It replaces the concept's dusky purple. Only the colours changed, not the shapes, UVs or drawn faces.
- **Mood:** menacing. Steep brow, pale eyes, a one-sided snarl with a tusk.
- **Build:** big hooded head, thin torso with a small belly, thin limbs with thick knees, oversized paws and feet.
- **Hands:** the open hand has three thick digits with claws. The gripping hand is one block with three claws.
- **Cloak:** one closed sheet with five torn teeth. The loose pixels are left out.
- **Scythe:** a separate object on its own bone. It can be taken out of the hand.

**Invented parts.** The references do not show the back of the hood, the back of the cloak, the soles or the back of the feet. The first two follow the turnaround, the others are plain guesses. The Blink, Angry and Hurt faces are new designs.

## Asset

| | |
| --- | --- |
| Triangles, body and hands | 780, budget 500 to 1,000 |
| Triangles, clothing and scythe | 392, budget 400 |
| Atlases | `Body` and `Gear`, 128 x 128 each, nearest filter |
| Materials | 2, matte and lit |
| Bones | 27 |
| Clip | `Poses`, 14 key poses, 0.5 seconds apart |

- **Rig:** Root, Pelvis, Spine, Chest, Neck, Head. Each arm has UpperArm, Forearm, Hand, Fingers. Each leg has Thigh, Shin, Foot. Six cape bones hang from the Chest. `Grip.R` hangs from the right hand and holds the scythe.
- **Export:** one GLB, Y up, sampled animation starting at zero, no cameras or lights.
- **Expressions:** in Blender set the rig property `expression` from 0 to 3. In Godot use the images in `godot/faces`. The jaw does not move.
- **Scythe in Godot:** `Scythe` is a mesh under a `BoneAttachment3D`. Reparent it to drop it. The preview has a switch that does this.

## Verification

Blender 5.3.1 and Godot 4.8 stable. Run from this folder.

```
blender -b blender/Orphanode.blend --python-exit-code 1 -P blender/check.py
blender -b blender/Orphanode.blend --python-exit-code 1 -P blender/export.py
blender -b blender/Orphanode.blend --python-exit-code 1 -P blender/render.py
godot --headless --path godot --import
godot --path godot -- --verify
```

`Orphanode.blend` is the source. `paint.py` and `poses.py` ran in the live window and record how the atlases and poses were made.

| Check | Result |
| --- | --- |
| Closed parts, outward normals, no zero-area faces, every corner weighted | Passed, [check.txt](validation/check.txt) |
| Every part stays closed in all 157 frames | Passed |
| Feet within .02 of the floor in every key pose | Passed |
| Scythe clear of the body | **Failed** in the Rest pose, where the pole goes through the right foot and .15 below the floor, and in 5 frames between key poses. It also cuts the left hand in 1 frame between poses |
| Contact within one part, such as arm against belly | Untested by script, no clear break seen in the pose sheet |
| Godot import, hierarchy, filter, clip, scythe out and back | Passed, [godot.txt](validation/godot.txt) |
| Godot under two light directions | Rendered, [light 25](validation/Godot-light25.png), [light -120](validation/Godot-light-120.png) |
| Godot at light energy 1.0, as in `CombatSandbox.tscn` | **Too bright.** Muzzle, claws, blade and belly run together as white and the grey fur turns pale, [image](validation/Godot-sandboxEnergy.png). It uses the preview's ambient light, not the sandbox scene itself |
| In-game size, the sandbox scene itself, retargeted animation | Untested |

One reviewer saw the grey model before Gate 2. Nobody but the user has reviewed the painted model.

## Remaining differences

**Against the concept,** the colours differ on purpose.

**Largest mismatch in shape.** Both eyes show in the concept pose. In both references the far eye is almost hidden behind the muzzle and brow.

- The ears sit slightly higher and wider than in the illustration.
- In the illustration's pose the left foot is lower and larger, and the top claw of the gripping hand covers part of the muzzle.
- The gripping claws reach slightly past the pole.
- The clasp's lower edge stands slightly off the collar in profile.
- The cloak's longest tooth is plainer than in the concept.
- The preview light is at 0.28, lower than Bearrate's 0.55, so that the colours show as painted.

Next useful experiment: put Orphanode and Bearrate in the combat sandbox and settle one light for both, before changing any paint.
