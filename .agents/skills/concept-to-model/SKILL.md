---
name: concept-to-model
description: Turn a form's official art and PS1 concept into a rigged Blender model for Godot, in a live Blender session with user approval at each gate.
argument-hint: "<Form> [baseline, e.g. 11-rigged] [what to focus on or keep]"
disable-model-invocation: true
---

# Concept to model

Reshape a rigged base body into the character, by eye, in a Blender window the user can also see. The user judges it three times, at **gates**, while changes are still cheap.

The target style is a Digimon as the PS1 rendered it in Digimon World 1 and Digital Card Battle: few, large, readable facets and small hand-placed textures.

**The illustration wins.** The official art decides the look: face, mood, posture, mass, markings, accessories, and anything the concept hides. The PS1 concept decides how simply each part is built, and the colours. A paw the concept draws as one block with three claws is one block with three claws, however many fingers the illustration shows. The turnaround ranks below both. An existing model decides nothing except what the user asked to keep.

Read these first:

- [The character workflow](../../../docs/agents/character-modeling.md): package layout, art rules, required evidence and handoff headings.
- [Live Blender](../../../docs/agents/blender-live.md): how to open the window, look at the model and save safely.
- [CRAFT.md](CRAFT.md): construction, faces, and how to name what is wrong.

## Working rules

- **A round** is one named flaw, one change, one look at the new sheet beside the references. Undo a change that did not help.
- **Three rounds per part, then move on** and list the flaw for the gate. More rounds of judging your own renders rarely improve them. The user's eye does.
- **Biggest first:** silhouette, then masses, then facets, then small parts.
- **At a gate, stop.** Send the images and video, your own list of flaws and one question, then end the turn. Continue only on the user's answer. A gate overrides any instruction to keep going without questions.
- Between gates, settle doubts by experiment instead of asking.

## 1. Open the job

Run `character_pass.py start`, with `--base new` or the current numbered folder. Work only in the package it prints. Copy the closest base body, or the closest current model if there is no base, to `blender/<Form>.blend` in the package. Open that copy in live Blender. If Blender's tools are missing, stop and say so, since the rest depends on them.

Done when the references are in the package, you have looked at each one enlarged, region by region, and a sheet rendered from the live window is on screen.

## 2. Read the character

Write `references/construction/character.md`, one row per trait: what the illustration shows, what the concept shows, and what the model will do. Cover the expression, eyes, mouth and teeth, posture, mass, hair, every marking and which side it is on, every accessory, and the claw counts. Add the proportions measured from the illustration: heads tall, and the widths of the shoulders, chest, belly, wrists and feet as a share of the head.

Name the mood of each face in one word, such as confident or excited. Every later face answers to that word.

Where the references contradict each other on something the user would notice, such as the colour, pick one and raise it at Gate 1.

Done when every visible feature of both references has a row.

## 3. Draw the turnaround, then Gate 1

Follow [TURNAROUND.md](TURNAROUND.md).

**Gate 1.** Show the sheet beside both references. Ask: is this the character, including the back? Include the contradictions you settled and the parts you invented.

Done when the user has approved a sheet, or told you which parts of it to ignore.

## 4. Shape the grey model, then Gate 2

Start from a clean base body with the closest build in `art/bases`. If none is close, make one first with [BASE-BODY.md](BASE-BODY.md) and keep it for later characters.

Put `Front.png`, `Side.png` and `Back.png` in the scene as reference images, scaled to the model. Then edit the mesh itself, with the mirror on:

1. Move whole rings and parts until the front and side silhouettes fit. Move the joints with them.
2. Match the big masses. Then place the few facets that carry the form.
3. Build the head around the face: muzzle, brow, eye plates, mouth.
4. Add hair, clothing, accessories and props as closed parts, each seated in its neighbour.
5. Fit the rig, pose the concept's pose, and place a camera named `Match` until the model sits over the concept. Give a prop the character holds its own mesh and bone, so it can leave the hand. Use `match` to see both overlaid. Check the pose of the illustration too.

Look at the grey sheet after every round. Paint hides bad form, so work without textures.

Then compare the head alone. Crop the illustration's head, enlarge it, and render the grey head at the same size and angle beside it. Check the outline of the skull, the ears, the depth of the muzzle and the nose. The whole-body sheet is too small to show a wrong head, and paint cannot repair one.

Before the gate, give one new reviewer the references, the approved turnaround, the grey sheet and the match image, as paths only. Ask for the eight most visible problems, ranked. Use another provider if you can. Fix what you agree with, once.

**Gate 2.** Show the match image, the grey sheet with references, and a grey spin video in the concept pose. Ask: is this the right body? This is the go or no-go for the model.

Done when the silhouette reads as the character from the front, side, back and three-quarter view without texture, the triangle budget holds, and the user has approved it.

## 5. Paint it, face first, then Gate 3

Lay out the UVs and paint one nearest-filtered atlas per body. Colours come from the concept, unless the user picks the illustration's. Ask at Gate 1 when the two differ. Start with the eyes, brow and mouth, placed texel by texel as CRAFT.md describes. When the mood is not clearly the chosen word, render three designs side by side and pick by eye. Then the markings, then the plain areas. Apply the mirror before you paint anything one-sided, such as a snarl or a bolt.

Export once and look at the colours in Godot before the gate. The two light the paint differently, and pale paint can turn white in the engine.

**Gate 3.** Show close-ups of the face from the front and both three-quarter views, the match image, the model in the illustration's pose beside the illustration, and a textured spin video. Name the mood you were aiming for. Ask: is this the character?

Done when every row of `character.md` reads at normal viewing size or has a stated reason, and the user has approved it.

## 6. Finish

Start from the `check.py`, `export.py`, `render.py` and `godot/preview` of the newest package that has them, and adapt them.

Now do the work the workflow document asks for once: expressions, key poses, geometry checks through every frame, export, Godot under two light directions, and the full set of renders and the spin video. A visible flaw found here gets fixed and checked again. If a fix changes the approved look, show the user.

Done when `character_pass.py check` passes and each required check is recorded as passed, failed or untested, from renders made after the last change.

## 7. Hand off

Write the README, run `compare`, then `check`. Reply with the matched comparison, then `validation/turntable/Spin.mp4` embedded, then the model beside the illustration in its pose, the remaining flaws, and the choices only the user can make. State which parts were invented.

The user decides on promotion. After approval run `character_pass.py promote PACKAGE`, update the family README, and rerun `check` in the new location.

End with what these instructions got wrong, and fix them in their own commit.
