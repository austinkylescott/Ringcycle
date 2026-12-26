# Logibear

## Decision requested

Should this candidate become `current/Logibear/01-rigged`? It is the first Logibear model, job `first`, baseline `new`. The user approved the target, the head, the grey body and the painted model at four gates. The later poses and the three extra faces have not been approved.

Focus: is this unmistakably Logibear, built as simply as its PS1 concept and sound from every side?

- [Target beside the model](validation/comparisons/TargetBody.png), and [the head alone](validation/comparisons/TargetHead.png)
- [Spin video](validation/turntable/Spin.mp4), one turn in the concept pose and one at rest
- [Model beside the illustration, in its pose](validation/comparisons/Character.png), and [beside the concept](validation/comparisons/Direct.png)
- [Faces](validation/comparisons/Faces.png), [all views](validation/Views.png), [all poses](validation/Poses.png)
- In the game's light: [front](validation/Stage-Front.png), [face](validation/Stage-Face.png), [game size enlarged](validation/Stage-GameZoom.png)

## Changes

First build. The model answers to the approved [target](references/target). [character.md](references/construction/character.md) lists each trait and how the target settled it.

- **From the base bear:** the skeleton with its bone names, and the head as raw material. The forearm, hand and finger bones are gone.
- **New:** torso, legs, gauntlets, feet, ear rings, gems and the floating ring.
- **Set by the user at Gate 1:** the red seal is on the sole, not on the front of the foot.
- **S-band:** tried painted and cut into the mesh, see [both, painted on top](validation/comparisons/Band-Painted-Cut.png). Painted won. The cut needed about 600 more triangles, lost the brown edge and left creases in the shade.
- **Changed from the target while painting:** a bright rim round each gauntlet's mouth and a brown outline round the teardrops, both from the official art. Without them the gauntlets look like fists in the game view. The amber gem is a little yellower, as in the official art.

**Invented parts:** the back of the head and body, the dark shoulder stubs, the brown ground around the seal, and the Blink, Angry and Hurt faces.

## Asset

| | |
| --- | --- |
| Triangles, body with gauntlets and gems | 1,340 |
| Triangles, ring | 104 |
| Atlases | `Logibear` for the head, `LogibearBody` for the rest and the ring, 256 x 256 each, nearest filter |
| Materials | 2, matte and lit, with vertex colours |
| Bones | 17 |
| Clip | `Poses`, 14 key poses, 0.5 seconds apart |

**Two budget exceptions.** The body is over 1,000 triangles, because the two gauntlets with their teardrops and the ear rings are part of it. The total of 1,444 is 44 over the limit for body and props together. The second atlas keeps the face sharp without starving the body.

- **Rig:** Root, Pelvis, Spine, Chest, Neck, Head. Each arm has Shoulder and UpperArm. Each leg has Thigh, Shin, Foot. `Ring` hangs from Root.
- **Gauntlets:** each hangs on one bone and never bends. `Shoulder` carries the dark stub, so it stays in the body while the gauntlet swings.
- **Ring:** the mesh `RingMesh` on the bone `Ring`. Move the bone, or hide the mesh. The preview has a switch.
- **Export:** one GLB, Y up, sampled animation starting at zero, no cameras or lights.
- **Expressions:** swap the image of the `Logibear` material. The images are in `blender/textures` and `godot/faces`. The jaw does not move.

## Verification

Blender 5.3.1 and Godot 4.8 stable. Run from this folder.

```
blender -b blender/Logibear-Shape.blend --python-exit-code 1 -P blender/paint.py -- blender/Logibear.blend
blender -b blender/Logibear.blend --python-exit-code 1 -P blender/check.py
blender -b blender/Logibear.blend --python-exit-code 1 -P blender/export.py
blender -b blender/Logibear.blend --python-exit-code 1 -P blender/render.py
godot --headless --path godot --import
godot --path godot -- --verify
```

`Logibear-Shape.blend` is the source: the left half with a live mirror, the rig and the poses. `paint.py` applies the mirror, paints both sides from the plan in `layout.py` and writes `Logibear.blend`. The other scripts built the shape in the live window and record how it was made.

| Check | Result |
| --- | --- |
| Closed parts, outward normals, no zero-area faces, every corner weighted | Passed, [check.txt](validation/check.txt) |
| Every part stays closed in all 157 frames | Passed |
| Gauntlets do not bend in any frame | Passed |
| Each stub sits in the body and in its gauntlet in every frame | Passed |
| Ring clear of gauntlets, body, ears, legs and feet in every frame | Passed |
| Gauntlets clear of the body, head, legs, gems and each other in every frame | Passed. The collars sit in the shoulders at rest and lift out on the way to the first pose |
| Nothing below the floor | Passed, lowest .003 under it |
| Locks `Head`, `Body`, `Pose`, `Paint` | Passed |
| Godot import, hierarchy, filter, baked shade, clip, ring on its own bone | Passed, [godot.txt](validation/godot.txt) |
| Godot under two light directions | Rendered, [light 25](validation/Godot-light25.png), [light -120](validation/Godot-light-120.png) |
| Character stage | Rendered. At most .01% of a picture clipped to white |
| Preview light at energy 1.0 | 1.5% of the picture clips to white, [image](validation/Godot-sandboxEnergy.png). The game's fighter light is not this strong |
| Head against torso | Judged by eye in the head turns and the crouch. No gap |
| Retargeted animation | Untested |

**There are no hands, so four tests have substitutes.** Reach aims both gauntlets forward. Flex lifts them outwards and forward. Guard holds both mouths in front of the chest and chin. Overhead raises them beside the ears.

One reviewer looked at the painted model and found no major difference from the target. After that review the ring and gems got stronger highlights, and the three faces and eleven poses were added. Nobody has reviewed those.

## Remaining differences

- **In the illustration's pose the gauntlets reach further out than drawn.** They have to stay clear of the belly. The art draws them in front of it. This is the largest mismatch.
- **The crouch is shallow.** The legs are so short that the body almost sits on the feet already.
- Thin gold lines are stepped up close.
- The mouth is a few pixels in the game view, so the eyes carry the expression there.
- From behind, the ring and the feet are close in colour where they overlap.
- From the side the outline is 3% wider than the target, because the gems stand out from the body.

Next useful experiment: put Logibear in the combat sandbox beside Orphanode, and see whether the ring should drift on its own.
