---
name: concept-to-model
description: Turn a form's official art and PS1 concept into a rigged Blender model for Godot, and keep correcting it until it matches.
argument-hint: "<Form> [baseline, e.g. 11-rigged] [what to focus on or keep]"
disable-model-invocation: true
---

# Concept to model

Reconstruct the actual 3D model that could have produced the PS1 concept. Work it as a **residual** loop: measure what differs, name the cause, fix it, measure again.

The target style is a Digimon as the PS1 rendered it in Digimon World 1 and Digital Card Battle: few, large, readable facets and small hand-placed textures.

Two references, two jobs:

- **The PS1 concept decides construction:** facets, proportions, palette, and where each marking sits. It also sets how simple a part is. It is scored in pixels.
- **The official illustration decides character:** expression, attitude, posture and mass, what a marking depicts, how an accessory is built, and what the concept hides or blurs. It is checked trait by trait, since its proportions and line work differ.

**Where the two differ, the illustration wins,** built with the concept's simplicity. Take the look, mood and mass from the illustration and the number of parts from the concept. A paw the concept draws as one block with three claws stays one block with three claws, however many fingers the illustration shows. Following the illustration can cost points in the matched view. Keep the target, leave the item open, and name the trait that overruled it. An existing model decides nothing except the features the user asked to keep.

Read [the character workflow](../../../docs/agents/character-modeling.md) first. It owns the package layout, art rules, required evidence and handoff headings. This skill owns the method. `scripts/concept_fit.py` measures, and [the trace format](../../../docs/agents/concept-trace.md) explains its input.

Run without questions until the handoff. Settle technical doubts by experiment. Stop early only if a reference image is missing, or if the two images contradict each other so badly that they show different characters.

## 1. Open the job

Run `python scripts/character_pass.py start` with `--base new`, or with the current numbered folder. Do all work in the package it prints.

Done when both references and `pass.json` are in the package and you have looked at each reference enlarged, region by region.

## 2. Read both references, then trace

First write `references/construction/character.md`, one row per trait: what the illustration shows, what the concept shows, whether they **agree**, the concept is **coarser**, or they **contradict**, and what the model will do. Cover, for each body, the expression, eyes, mouth and teeth, posture, mass and muscle, hair, every marking, every accessory and the claw counts. Compare enlarged crops of the same feature side by side. Traits that make the character likeable or menacing matter most, because no score protects them. Name each face's mood in one word, such as confident or excited, and hold every later face to that word.

Then trace the concept. Read positions from `concept_fit.py grid`, which enlarges a crop and adds pixel rulers. Write `blender/fit/trace.json`: every visible polygon corner, a rough template for each part, a region box around each thing worth scoring, and the colour classes. Mark blurred or partly hidden corners with a lower weight. List what is **observed** and what is **inferred** in `references/construction/measurements.md`.

Then run `mask` and look at it. Dark characters merge with the background and need a hand-traced outline.

Done when every visible feature of both references has a row, the mask matches the character by eye, each colour panel shows the right pixels, and every region of the character is inside a box.

## 3. Solve

Run `solve`, once plainly and once with `--holdout 0.2`. Look at `overlay`. Fix mistraced corners before blaming the template.

Done when the drawn edges lie on the concept's edges and each remaining corner error above 6 px has a stated reason. Record the hidden-corner figure. It is the honest measure of how much one picture determines, since the ordinary corner error only shows fit.

## 4. Build the grey model

Build closed volumes from the solved vertices, in a neutral A-pose, with the rig, the solved concept pose and the illustration's pose. Where one picture leaves depth open, use the illustration as a loose second view for mass, posture and how parts attach. Use the solved camera for the matched render. Save that render with transparency so its own alpha gives the outline.

Done when the untextured model meets the overlap and outline targets in every region, and front, side, back, top and underside all look like one designed object.

## 5. Close the residuals

Add markings, normals and lights. Fit the lights with `light`. Then repeat rounds:

1. `score` into `validation/ledger.json`, with a note of what changed.
2. `sheets`, and look at every region at full size beside the concept. Note visible flaws the numbers miss.
3. Take the worst residual, by number or by eye. Name its cause with [CRAFT.md](CRAFT.md): trace, camera, pose, shape, normals, marking, colour or light.
4. Fix that cause. A fix that costs a trait in `character.md` is a regression, even if the score improves. When two constructions could explain the residual, build both and score them under the same camera, pose and light. Keep the losers' evidence.
5. Rebuild, and check that nothing which was met has reopened.

`score` says when the loop has **stalled**. Then change the construction, not the numbers.

Done when every item is either met or listed under `accept` in the trace with a reason a reviewer could check, two consecutive rounds found no new visible flaw, and the ledger shows the rounds. "Close enough" is not a reason. An excluded technique, a hidden surface or a contradiction inside the concept is. An item that lost to the illustration may stay open if the handoff names its row in `character.md`.

## 6. Hold it against the illustration, turn it, move it

Render the illustration's pose at its camera angle and put it beside the illustration, whole and by feature. Go through `character.md` and mark each trait as reading or lost at normal viewing size. A lost trait goes back to step 5.

Judge the faces first, from the front, both three-quarter views and the matched view, at normal viewing size. Ask what mood a stranger would name. White showing all round an iris reads as startled or crazed, so let the brow or lid cut the iris and keep white to the sides. Place eyes texel by texel, level with the face. Eyes projected from the concept camera turn skewed and grey from the front. When a mood is off, render two or three designs side by side and pick by eye.

A model can also match one view and be broken. Render every view, pose, close-up and the spin video the workflow requires, check geometry through every animation frame, then run the exported GLB in Godot under two light directions. A flaw found here goes back to step 5, and the matched view is scored again after the fix.

Done when every trait reads or has a stated reason, and each required check is recorded as passed, failed or untested, from renders made after the last build.

## 7. Get fresh eyes

Give one new reviewer the two references, the matched render, the illustration-pose render, the sheets and the turned views. Withhold the scores and your own list of flaws. Ask for the ten most visible differences from the concept, ranked, the traits of the illustration that are lost, and anything that looks broken from another angle. Use a subagent. Without one, do the review yourself from the images alone and say so.

Fix what is fixable through step 5. Repeat with a new reviewer until the list holds only accepted residuals, at most three times.

Done when each reviewer point is fixed or answered in the README.

## 8. Hand off

Write the README, run `compare`, then `check`. Reply with the matched comparison first, then `validation/turntable/Spin.mp4` embedded so it plays in the reply, then the model beside the illustration in its pose, the score table, what was rejected and why, the accepted residuals, the contradictions between the two references, and the choices only the user can make. State plainly that scores come from the view the model was fitted to.

The user decides on promotion. After approval run `python scripts/character_pass.py promote PACKAGE`, update the family README, and rerun `check` in the new location.
