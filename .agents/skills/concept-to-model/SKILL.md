---
name: concept-to-model
description: Turn a form's official art and PS1 concept into a rigged Blender model for Godot, in a live Blender session with user approval at each gate.
argument-hint: "<Form> [baseline, e.g. 11-rigged] [what to focus on or keep]"
disable-model-invocation: true
---

# Concept to model

Settle the design in 2D, then rebuild that one design in 3D, by eye, in a Blender window the user can also see. The user judges it four times, at **gates**, while changes are still cheap.

The style is a Digimon as the PS1 rendered it in Digimon World 1 and Digital Card Battle: few, large, readable facets, small hand-placed textures and shading painted into the model.

**One target.** Until Gate 1 there are two references. The official art decides the look: face, mood, posture, mass, markings, accessories and colours. The PS1 concept decides how simply each part is built. The **target** merges them, and every conflict is settled there. Once the user approves it, the model answers to the target alone. The references then serve two uses: the poses, and a last look for lost personality. If the target itself turns out wrong, change the target with the user, then the model.

Read these first:

- [The character workflow](../../../docs/agents/character-modeling.md): package layout, art rules, required evidence and handoff headings.
- [Live Blender](../../../docs/agents/blender-live.md): how to open the window, look at the model, lock approved work and save safely.
- [CRAFT.md](CRAFT.md): construction, faces, paint and shading, and how to name what is wrong.

## Working rules

- **A round** is one named flaw, one change, one look. Take a `snap` before it and read `changes` after it. Undo a change that did not help, or that moved something you did not mean to move.
- **Approved work is locked.** Work in the order head, body, pose, paint. After each approval write its lock, and run `verify` before you show anything. A failing lock means undo, or ask the user to reopen that stage. Reopening a stage reopens the ones after it.
- **Three rounds that do not cure a flaw mean the part is wrong.** Rebuild it from scratch in two different ways, compare both with the target, and keep the better one.
- **Bring no known major flaw to a gate.** Major means a stranger would notice it at normal viewing size. If a major flaw survives the rebuild, show both versions and ask the user to choose.
- **At a gate, stop.** Send the images and video, what is still minor, and one question, then end the turn. Continue only on the user's answer. A gate overrides any instruction to keep going without questions.
- Between gates, settle doubts by experiment instead of asking.

**Review**, before Gates 2, 3 and 4. Give a new reviewer image paths only: the target, the model from the same sides, and the outline picture. Use another provider if you can. Ask for the most visible differences, ranked, each marked major or minor. Fix every major one, then have a different new reviewer look at the fixed version with the same question. Go to the gate when a review finds nothing major, or when each remaining major flaw has had its rebuild.

## 1. Open the job

Run `character_pass.py start`, with `--base new` or the current numbered folder. Work only in the package it prints. Copy the closest base body to `blender/<Form>.blend` in the package, or the baseline's .blend for a revision. Open that copy in live Blender. If Blender's tools are missing, stop and say so, since the rest depends on them.

Done when the references are in the package, you have looked at each one enlarged, region by region, and a sheet rendered from the live window is on screen.

## 2. Read the character

Write `references/construction/character.md`, one row per trait: what the illustration shows, what the concept shows, and what the target will show. Cover the expression, eyes, mouth and teeth, posture, mass, hair, every marking and which side it is on, every accessory, the colours and the claw counts. Add the proportions measured from the illustration: heads tall, and the widths of the shoulders, chest, belly, wrists and feet as a share of the head.

Name the mood of each face in one word, such as confident or excited. Every later face answers to that word.

Done when every visible feature of both references has a row, and every contradiction has one answer.

## 3. Draw the target, then Gate 1

Follow [TARGET.md](TARGET.md).

**Gate 1.** Show the body sheet and the head sheet beside both references. Ask: is this exactly the character you want modelled? Include the contradictions you settled and the parts you invented. A comment on style is a comment on the target, so redraw it and show it again.

Done when the user has approved the target without open remarks, and `character_pass.py pin-target` has recorded it.

## 4. Model the head, then Gate 2

The head decides whether the character is recognised, so it is finished before the body starts.

1. Put the head pictures of the target in the scene as reference images, scaled to the model.
2. Build the skull, cheeks, brow, muzzle, nose and ears until `target` with the head's parts shows matching outlines from every side. The muzzle grows out of the cheeks. A box stuck on a ball is the most common failure.
3. Add what frames the face, such as a hood or hair.
4. Lay out the face's UVs and paint the eyes, brow, mouth and markings, as CRAFT.md describes. The paint is rough, but the mood must read.

**Gate 2.** Show the head outline picture, the head in grey and in paint from the front, side and three-quarter views beside the target, and name the mood. Ask: is this the face?

Done when the user has approved it and the lock `Head` exists.

## 5. Model the body, then Gate 3

1. Move whole rings and parts until the outlines fit the target from the front, side and back. Move the joints with them.
2. Match the big masses. Then place the few facets that carry the form.
3. Build each kind of hand and foot on its own: open paw, gripping paw, foot. Compare each one enlarged.
4. Add clothing, accessories and props as closed parts, each seated in its neighbour. Give a prop the character holds its own mesh and bone, so it can leave the hand.
5. Lock `Body` with `--parts all` for your own use. Then pose the concept's pose, and place a camera named `Match` until the model sits over the concept. Pose the illustration's pose too. Change poses with bones only.

Judge the body without texture. Paint hides bad form.

**Gate 3.** Show the outline picture, the grey sheet, the match image, the hands and feet enlarged, and a grey spin video in the concept pose. Ask: is this the right body? This is the go or no-go for the model.

Done when the silhouette reads as the character from every side without texture, the triangle budget holds, the user has approved it, and the locks `Head`, `Body` and `Pose` pass. `Pose` covers the concept and illustration markers.

## 6. Paint and shade it, then Gate 4

Paint one nearest-filtered atlas per body, as CRAFT.md describes: final face, then markings, then plain areas. Apply the mirror before you paint anything one-sided, such as a snarl or a bolt. When the mood is not clearly the chosen word, render three designs side by side and pick by eye. Then bake the shade with `character_shade.py`.

Export, and judge the result in the [character stage](../../../docs/agents/blender-live.md#the-character-stage), which shows the game's light and camera distance. Paint that only works in Blender does not count.

**Gate 4.** Show the outline picture in paint, the stage pictures with the face close-ups and the game view, the model in the illustration's pose beside the illustration, and a painted spin video. Ask: is this the character?

Done when every row of `character.md` reads at normal viewing size or has a stated reason, the user has approved it, and the lock `Paint` exists.

## 7. Finish

Start from the `check.py`, `export.py`, `render.py` and `godot/preview` of the newest package that has them, and adapt them.

Now do the work the workflow document asks for once: expressions, the remaining key poses, geometry checks through every frame, export, Godot under two light directions, and the full set of renders and the spin video. A visible flaw found here gets fixed and checked again. `verify` tells you whether the fix changed the approved look. If it did, show the user.

Done when all locks pass, `character_pass.py check` passes, and each required check is recorded as passed, failed or untested, from renders made after the last change.

## 8. Hand off

Write the README, run `compare`, then `check`. Reply with the target beside the model, then `validation/turntable/Spin.mp4` embedded, then the model beside the illustration in its pose, the remaining flaws, and the choices only the user can make. State which parts were invented.

The user decides on promotion. After approval run `character_pass.py promote PACKAGE`, update the family README, and rerun `check` in the new location. Offer any head, paw or foot that is better than the one in the base body to `art/bases`, see [BASE-BODY.md](BASE-BODY.md).

End with what these instructions got wrong, and fix them in their own commit.
