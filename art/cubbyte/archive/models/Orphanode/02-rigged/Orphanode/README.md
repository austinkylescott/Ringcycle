# Orphanode

## Decision requested

Approved by the user on 2026-12-25 as `02-rigged`, in place of `01-rigged`. It was built as candidate `redo-a`. The user approved the target, the head, the grey body and the painted model at four gates, then asked for the thumbs.

Baseline: [`01-rigged`](../../../../archive/models/Orphanode/01-rigged/Orphanode/). Focus: is this unmistakably Orphanode from its official art, and does it look finished?

- [Target beside the model](validation/comparisons/TargetBody.png), and [the head alone](validation/comparisons/TargetHead.png)
- [Spin video](validation/turntable/Spin.mp4), one turn in the concept pose and one at rest
- [Model beside the illustration, in its pose](validation/comparisons/Character.png)
- [01, concept and this model](validation/comparisons/Revision.png)
- [Faces](validation/comparisons/Faces.png), [all views](validation/Views.png), [all poses](validation/Poses.png)
- In the game's light: [front](validation/Stage-Front.png), [face](validation/Stage-Face.png), [game size enlarged](validation/Stage-GameZoom.png)

## Changes

The model answers to the approved [target](references/target). [character.md](references/construction/character.md) lists each trait and how the target settled it.

- **Kept from 01:** the skeleton with its bone names, the poses as a starting point, and the scythe's shape. The joints moved to fit the new body, and the scythe is worn at .775 of its old size so that it clears the floor.
- **Head and hood:** rebuilt. The muzzle grows out of the cheeks, the lid cuts the iris, and the face sits back in the hood.
- **Hands:** rebuilt. An open paw with three thick fingers and a thumb, and a fist whose fingers and thumb close over the pole from both sides. The user asked for the thumb, four claws a hand, after Gate 4. The official art, the concept and the target pictures still show three.
- **Body:** new. Thin limbs with the knees thickest, narrow chest, small round belly, three claws per foot.
- **Cloak and clasp:** new. Five big torn teeth. The two rings are linked and lie on the collar.
- **Paint:** new. The official art's greys. Each facet has its own tone, and the soft shade is baked into the vertex colours.
- **Poses:** the scythe clears the body and the floor in every frame. In 01 it went through the right foot. In Stride the left arm hangs further out, so the thumb clears the thigh.

**Invented parts:** the back of the hood and cloak, the soles and heels, and the Blink, Angry and Hurt faces.

## Asset

| | |
| --- | --- |
| Triangles, body, head and hands | 1,144, budget 500 to 1,000 |
| Triangles, clothing, clasp and scythe | 500, budget 400 |
| Atlases | `Orphanode` for head and hood, `OrphanodeBody` for the rest, 256 x 256 each, nearest filter |
| Materials | 2, matte and lit, with vertex colours |
| Bones | 27 |
| Clip | `Poses`, 14 key poses, 0.5 seconds apart |

**Two budget exceptions.** The 1,644 triangles are 244 over the total. They went into the hands and their thumbs, the eight-sided rings and the cloak's folds. The second 256 atlas keeps the face and bolt sharp without starving the body.

- **Rig:** Root, Pelvis, Spine, Chest, Neck, Head. Each arm has UpperArm, Forearm, Hand, Fingers. Each leg has Thigh, Shin, Foot. Six cape bones hang from the Chest. `Grip.R` hangs from the right hand and holds the scythe.
- **Export:** one GLB, Y up, sampled animation starting at zero, no cameras or lights. The meshes `Head` and `Hand` become `HeadMesh` and `HandMesh` on export, because Godot renames a bone that shares a name with a mesh.
- **Expressions:** swap the image of the `Orphanode` material. The images are in `blender/textures` and `godot/faces`. The jaw does not move.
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

`Orphanode.blend` is the source. `shape_head.py`, `shape_body.py`, `poses.py` and `paint.py` ran in the live window and record how it was made.

| Check | Result |
| --- | --- |
| Closed parts, outward normals, no zero-area faces, every corner weighted | Passed, [check.txt](validation/check.txt) |
| Every part stays closed in all 157 frames | Passed |
| Scythe clear of the floor in every frame | Passed, lowest .017 above it |
| Scythe clear of body, head, hood, collar, cloak and left hand in every frame | Passed |
| Locks `Head`, `Body`, `Pose`, `Paint` | Passed. `Body` and `Paint` were locked again with the thumbs. Only the hands changed shape |
| Godot import, hierarchy, filter, baked shade, clip, scythe out and back | Passed, [godot.txt](validation/godot.txt) |
| Godot under two light directions | Rendered, [light 25](validation/Godot-light25.png), [light -120](validation/Godot-light-120.png) |
| Character stage | Rendered. At most .011% of a picture clipped to white |
| Preview light at energy 1.0 | Muzzle, claws, bolt and belly get close to white, [image](validation/Godot-sandboxEnergy.png). The game's fighter light is not this strong |
| Left hand clear of body and hood | Clear in every key pose. The thumb grazes the hood in one frame between Concept and Illustration |
| Contact within one part, such as arm against belly | Untested by script, no clear break seen in the pose sheet |
| Retargeted animation | Untested |

Two reviewers looked at the painted model. The first found four major flaws, which were fixed. The second found none. The paint fixes, the three extra faces and the thumbs made after that have not been reviewed.

## Remaining differences

- **In the illustration's pose the lunge is less wide,** and the head sits higher and turns less than drawn. This is the largest mismatch.
- **When the head looks down, the chin dips into the top of the clasp.** It reads as the chin tucked over the rings. In other head turns the hidden jaw and hood lining touch the clasp out of sight.
- The bolt is cut by the hood's edge, so its tip shifts slightly against the rest when seen from the side.
- The back of the hood has fewer light and dark steps than the target.
- Seen from the exact three-quarter view the head is about a tenth narrower than on the sheet. The front and side fit within 1%. The drawing's angle is not exactly 40 degrees.

Next useful experiment: put Orphanode in the combat sandbox beside Bearrate.
