---
name: art-to-model
description: Turn a form's official art into a rigged model that could stand in Digimon World, in Blender, with user approval at each gate.
argument-hint: "<Form> [new, or the current numbered folder] [what to focus on or keep]"
disable-model-invocation: true
---

# Art to model

Build a simple smooth body, pin every part of it onto the official illustration, and let the script shrink that drawing into the character's small texture. The detail comes from the drawing, not from triangles.

**The official art decides who the character is. The real Digimon World models decide how it is built.** There is no concept render and no drawn target between them. Where the drawing hides something, decide it, write it down and show it at Gate 1.

Read these first:

- [The character workflow](../../../docs/agents/character-modeling.md): style limits, package, proofs, handoff.
- [CRAFT.md](CRAFT.md): building with rings, pinning, touch-up, faces, symptoms.
- [Live Blender](../../../docs/agents/blender-live.md): the window, the views, locks, the Godot stage.
- [The Digimon library](../../../docs/agents/digimon-library.md): the comparison models and their study-only rule.

## Working rules

- **Whole character first.** Get a complete painted draft before you refine any part. A part can only be judged on the character.
- **A round** is one named flaw, one change, one look at the line-up and at the art. Undo a change that did not help. After three rounds without a cure, rebuild the part another way.
- **Answer "it lacks detail" with paint.** Check the pins, the tile size and the touch picture before adding a triangle.
- **Bring no major flaw you know of to a gate.** Major means a stranger would notice it at normal viewing size.
- **At a gate, stop.** Send the pictures, what is still weak, and one question. End the turn and continue on the user's answer. Between gates, settle doubts by experiment.
- Approved work is locked. Run `verify` before you show anything after an approval.

## 1. Open the job

Run `character_pass.py start` with three Digimon under `--beside`, chosen from the library for a similar build. Work only in the package it prints. Look at the illustration enlarged, region by region, and at the chosen Digimon in a line-up.

Write `references/character.md`: the mood of each face in one word, proportions measured from the art (heads tall, widths as a share of the head), and one row per trait with its side: eyes, mouth, markings, clothing, props, claws. List what the art hides and what you decided for it.

Done when every visible feature has a row and every hidden area has an answer.

## 2. Painted draft, then Gate 1

1. Write `blender/build.py` with `character_rings.py`: one part per limb segment, head, torso, claw and garment, in a neutral A-pose. Give each its pins and its tile.
2. Bake the texture with `character_paint.py`, and look at the pins picture first. A wrong pin is the usual cause of wrong paint.
3. Put it in the line-up beside its Digimon. Fix the largest difference, first in the masses, then in the pins. Repeat.
4. Cover the hidden areas: clean fur for the back and the back of the head, a first version of anything one-sided.

**Gate 1.** Show the line-up, the model beside the illustration, and the list of what you invented. Ask: is this the character, and does it belong with the others?

Done when the user approves the masses, proportions and look.

## 3. Finished look, then Gate 2

1. Finish the head: outline from front, side and three-quarter, then eyes and mouth in the touch picture. The mood word must come across at game size.
2. Look at the head from the game camera while it is level, not only in the illustration's pose. Seen from above, a muzzle can hide the mouth and round eyes can scowl. Cure it in the paint now, since the paint is locked at Gate 2.
3. Finish hands, feet, clothing and props. Props the character holds are separate meshes.
4. Paint in the touch picture what the bake cannot know: the back, one-sided marks, seams, and the other eye frames.
5. Export and run the Godot stage, for `Rest` and for the illustration's pose if the rig exists. Paint that only works in Blender does not count.
6. **Review.** Start one fresh reviewer who gets image paths only: illustration, line-up, head close-ups, stage pictures. Ask for the most visible differences from the art and from the Digimon beside it, ranked, each major or minor. Fix every major one, then compare the result with the pictures of the last approved gate, since a cure can spoil what the user liked. Name every shape change at Gate 2. The line-up shows library models, so it may only go to a reviewer on your own provider. Leave it out for any other, unless the user agrees. If none can be started, compare the pictures region by region in writing and say at the gate that no outside review ran.

**Gate 2.** Show the line-up, the head large from three sides, all sides of the body, and the stage's game view. Ask: is this the finished look?

Done when the user approves it and the locks `Shape` (`--parts all`) and `Paint` exist. For a pair, first move the bodies to their final distance, since `Shape` holds it. `Paint` stores object names. If the rig script joins parts, make that lock right after joining and compare the texture files with the approved ones.

From here on `build.py` is history and the .blend is the source. Let `build.py` stop when `validation/locks/Shape.json` exists, so it cannot overwrite approved work.

## 4. Rig and motion, then Gate 3

1. Add one rig per body with a bone `Head`. Limb segments follow one bone each and overlap inside the joint. Blend weights only where a bend shows a gap.
2. Make the clip with markers: `Rest`, `Illustration`, then guard, stride, crouch, reach up, reach forward, and head turned and tilted. Look at the frames between them too, and let a script test every frame for paws, arms and legs that cut into other parts and for feet that slide, float or sink. Judge the mood again in the game view of each pose.
3. Save the lock `Pose` with `--poses` and every marker's name, run `verify`, export, and run the stage again, once for each marker's time. Only the illustration's pictures go into `validation/`.

**Gate 3.** Show the character in the illustration's pose beside the illustration, the pose sheet, the stage's game view, and the spin video embedded. Ask: is it ready?

Done when the user approves the motion.

## 5. Hand off

Render every proof again after the last change, write the README and run `character_pass.py check`. Reply with the line-up, the spin video, the package path, known gaps and what was invented.

The user decides on promotion. After approval run `character_pass.py promote PACKAGE`, add the model to the family README and rerun `check` in its new place.

End with what these instructions got wrong, and fix them in their own commit.
