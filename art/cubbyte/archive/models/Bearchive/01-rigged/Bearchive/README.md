# Bearchive

## Decision requested

Approved by the user on 2026-12-24 as `01-rigged`, the first Bearchive model. It was built as candidate `live-a`. At Gate 3 the user had both heads and faces rebuilt to match the official art, and the flask paw turned outward.

Baseline: new. Focus: are these unmistakably the two bears of the official art, built as simply as the PS1 concept?

- [Matched comparison](validation/comparisons/Direct.png), concept beside model
- [Spin video](validation/turntable/Spin.mp4), one turn in the concept pose and one at rest
- [Model beside the illustration, in its pose](validation/comparisons/Character.png)
- [Faces](validation/comparisons/Faces.png), [all views](validation/Views.png), [all poses](validation/Poses.png)

## Changes

Everything is new. Both bodies started from `art/bases/Bear`, which is unchanged. The official art decided character and colour, the concept decided how simply each part is built. [character.md](references/construction/character.md) lists each trait.

- **Archer, stern:** domed skull, heavy lids, deep blunt muzzle, closed mouth with one tusk on its left. Broad chest, thick limbs.
- **Herbalist, cheerful:** wide round face, short muzzle, open smile with fangs and tongue. Softer and shorter, pale green fur, yellower hood and cloak.
- **Hands and feet:** one block and three white claws each. The toe claws have a dark line along the ground edge, so they stand out on a pale floor.
- **Bow and flask:** separate objects on their own bones. The flask stands on the herbalist's upturned palm, claws in front of the glass.

**Invented parts.** The references hide the quiver's mount, both straps behind the body, the backs of the hood and cloak, and what hangs behind the archer's left hip, which became a flat pouch. These follow the approved turnaround. The soles and heels are plain guesses. The Blink, Angry and Hurt faces are new designs.

**Settled contradiction.** The official art paints the herbalist's ears almost in the hood's lime. They are fur green here, so they read as the bear's own.

**Turnaround.** The user approved its design and found its drawing too smooth. Use it for placement and hidden parts, not for facets.

## Asset

| | Archer | Herbalist |
| --- | --- | --- |
| Triangles, body and hands | 672 | 656 |
| Triangles, clothing and props | 396 | 404, four over the budget |
| Atlases, 128 x 128, nearest filter | `ArcherBody`, `ArcherGear` | `HerbalistBody`, `HerbalistGear` |
| Bones | 19 | 25 |
| Clip | `Archer` | `Herbalist` |

- **Rigs:** two independent armatures beneath the empty `Bearchive`. Root, Pelvis, Spine, Chest, Neck, Head, and three bones per limb. `Grip.R` holds the bow, `Grip.L` the flask. Six cape bones hang from the herbalist's Chest.
- **Clips:** 14 key poses, 0.5 seconds apart. Godot imports both clips with tracks for both bears. `split_clips()` in the preview gives each bear its own, so they can play apart.
- **Export:** one GLB, Y up, sampled animation starting at zero, no cameras or lights.
- **Expressions:** in Blender set the property `expression` on either rig from 0 to 3. In Godot use the images in `godot/faces`. The jaws do not move.
- **Props in Godot:** `Bow` and `Flask` are meshes under a `BoneAttachment3D`. Reparent one to drop it. The preview has a switch for each.

## Verification

Blender 5.3.1 and Godot 4.8 stable. Run from this folder.

```
blender -b blender/Bearchive.blend --python-exit-code 1 -P blender/check.py
blender -b blender/Bearchive.blend --python-exit-code 1 -P blender/export.py
blender -b blender/Bearchive.blend --python-exit-code 1 -P blender/render.py
godot --headless --path godot --import
godot --path godot -- --verify
```

`Bearchive.blend` is the source. `paint.py` and `poses.py` ran in the live window. Both can run again on the open file.

| Check | Result |
| --- | --- |
| Closed parts, outward normals, no zero-area faces, every corner weighted | Passed, [check.txt](validation/check.txt) |
| Every part stays closed in all 157 frames | Passed |
| All four feet within .03 of the floor in every key pose | Passed |
| Bow clear of the floor in all 157 frames | Passed, lowest point .091 |
| 61 pairs that must stay apart, among them bow and flask against the bodies, and one bear against the other | Passed in all 157 frames |
| Contact inside one body, such as arm against belly | Untested by script, no clear break seen in the pose sheet |
| Base of the herbalist's head inside the cloak's collar | Overlaps on purpose, hidden under the chin. Not in the 61 pairs |
| Godot import, two rigs, hierarchy, filter, props out and back, clips playing apart | Passed, [godot.txt](validation/godot.txt) |
| Godot under two light directions | Rendered, [light 25](validation/Godot-light25.png), [light -120](validation/Godot-light-120.png) |
| `CombatSandbox.tscn` with its own light | Claws, muzzles and markings stay distinct, [image](validation/Godot-sandbox.png). Run from a copy, the scene is unchanged |
| In-game size and retargeted animation | Untested |

One reviewer saw the grey model before Gate 2. Nobody but the user has reviewed the painted model.

## Remaining differences

**Largest mismatch.** Both of the archer's eyes show in the concept pose. In both references the far eye is almost hidden behind the muzzle.

- From straight ahead, one side of the archer's muzzle shows a shaded strip against the cheek. Three shapes were tried.
- The bears stand farther apart than in the references, and the bow is shorter against the archer. Closer together, the archer's arm cut into the herbalist.
- The heads are more angular than the art, and fur tufts are left out.

**Motion limits.** The strap and quiver sit against the archer's neck. The poses turn its head 30 degrees to the left, 10 up and 4 down, against 40 to the right. The herbalist looks down 5 degrees before the muzzle nears the cloak, and crouches less deeply because the satchel hangs in front of the thigh.

Next useful experiment: animate a bow shot, which these poses do not cover. The bow string does not bend.
