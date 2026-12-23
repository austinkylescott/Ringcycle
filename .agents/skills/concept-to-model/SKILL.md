---
name: concept-to-model
description: Turn a form's official art and PS1 concept into a rigged Blender model for Godot, and keep correcting it until it matches.
argument-hint: "<Form> [baseline, e.g. 11-rigged] [what to focus on or keep]"
disable-model-invocation: true
---

# Concept to model

Reconstruct the actual 3D model that could have produced the PS1 concept. Work it as a **residual** loop: measure what differs, name the cause, fix it, measure again.

The PS1 concept decides shape, facets, proportions and markings. The official art decides personality and what the concept hides. An existing model decides nothing except the features the user asked to keep.

Read [the character workflow](../../../docs/agents/character-modeling.md) first. It owns the package layout, art rules, required evidence and handoff headings. This skill owns the method. `scripts/concept_fit.py` measures, and [the trace format](../../../docs/agents/concept-trace.md) explains its input.

Run without questions until the handoff. Settle technical doubts by experiment. Stop early only if a reference image is missing, or if the two images contradict each other on something that defines the character.

## 1. Open the job

Run `python scripts/character_pass.py start` with `--base new`, or with the current numbered folder. Do all work in the package it prints.

Done when both references and `pass.json` are in the package and you have looked at each reference enlarged, region by region.

## 2. Trace the concept

Read positions from `concept_fit.py grid`, which enlarges a crop and adds pixel rulers. Write `blender/fit/trace.json`: every visible polygon corner, a rough template for each part, a region box around each thing worth scoring, and the colour classes. Mark blurred or partly hidden corners with a lower weight. List what is **observed** and what is **inferred** in `references/construction/measurements.md`.

Then run `mask` and look at it. Dark characters merge with the background and need a hand-traced outline.

Done when the mask matches the character by eye, each colour panel shows the right pixels, and every region of the character is inside a box.

## 3. Solve

Run `solve`, once plainly and once with `--holdout 0.2`. Look at `overlay`. Fix mistraced corners before blaming the template.

Done when the drawn edges lie on the concept's edges and each remaining corner error above 6 px has a stated reason. Record the hidden-corner figure. It is the honest measure of how much one picture determines, since the ordinary corner error only shows fit.

## 4. Build the grey model

Build closed volumes from the solved vertices, in a neutral A-pose, with the rig and the solved concept pose. Use the solved camera for the matched render. Save that render with transparency so its own alpha gives the outline.

Done when the untextured model meets the overlap and outline targets in every region, and front, side, back, top and underside all look like one designed object.

## 5. Close the residuals

Add markings, normals and lights. Fit the lights with `light`. Then repeat rounds:

1. `score` into `validation/ledger.json`, with a note of what changed.
2. `sheets`, and look at every region at full size beside the concept. Note visible flaws the numbers miss.
3. Take the worst residual, by number or by eye. Name its cause with [CRAFT.md](CRAFT.md): trace, camera, pose, shape, normals, marking, colour or light.
4. Fix that cause. When two constructions could explain the residual, build both and score them under the same camera, pose and light. Keep the losers' evidence.
5. Rebuild, and check that nothing which was met has reopened.

`score` says when the loop has **stalled**. Then change the construction, not the numbers.

Done when every item is either met or listed under `accept` in the trace with a reason a reviewer could check, two consecutive rounds found no new visible flaw, and the ledger shows the rounds. "Close enough" is not a reason. An excluded technique, a hidden surface or a contradiction inside the concept is.

## 6. Turn it and move it

A model can match one view and be broken. Render every view, pose and close-up the workflow requires, check geometry through every animation frame, then run the exported GLB in Godot under two light directions. A flaw found here goes back to step 5, and the matched view is scored again after the fix.

Done when each required check is recorded as passed, failed or untested, from renders made after the last build.

## 7. Get fresh eyes

Give one new reviewer the two references, the matched render, the sheets and the turned views. Withhold the scores and your own list of flaws. Ask for the ten most visible differences from the concept, ranked, and anything that looks broken from another angle. Use a subagent. Without one, do the review yourself from the images alone and say so.

Fix what is fixable through step 5. Repeat with a new reviewer until the list holds only accepted residuals, at most three times.

Done when each reviewer point is fixed or answered in the README.

## 8. Hand off

Write the README, run `compare`, then `check`. Reply with the matched comparison first, then the score table, what was rejected and why, the accepted residuals, and the choices only the user can make. State plainly that scores come from the view the model was fitted to.

The user decides on promotion. After approval run `python scripts/character_pass.py promote PACKAGE`, update the family README, and rerun `check` in the new location.
