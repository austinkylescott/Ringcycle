# Character modeling in Ringcycle

To build a form from its two reference images, or to rework one, the user runs `/concept-to-model`. It follows this document and adds the modelling method, in a [live Blender window](blender-live.md) with four user approvals. This document alone covers small revisions and reviews.

## Assign one result per agent

Only one agent at a time can use the live Blender window. Parallel agents work on saved files in background Blender. Give each agent a separate job name, a single form, a baseline and one review question. Start parallel worktrees from the same commit containing the inputs. Check that the named baseline actually exists there. Keep two alternatives for one form independent. For sequential refinement, start the next pass from the selected result.

Copy this assignment into an agent thread and replace the second line with one command from the examples.

```text
Follow docs/agents/character-modeling.md through handoff. Work only in the candidate printed by start.
python scripts/character_pass.py start cubbyte Cubbyte wrist-a --base 11-rigged --focus "Check wrist volume during a forward reach" --keep "Heads, muzzles, eyes and feet of 11, proportions and rig hierarchy"
Return a comparison, the package path, validation evidence and remaining differences. Leave current and archive untouched.
```

Two independent first builds can use these assignments.

```sh
python scripts/character_pass.py start cubbyte Bearrate first-a --base new --focus "Reconstruct Bearrate from both references" --keep "Reference proportions, markings, palette and family resemblance"
python scripts/character_pass.py start cubbyte Bearchive first-b --base new --focus "Reconstruct Bearchive from both references" --keep "Reference proportions, markings, palette and family resemblance"
```

Run from the repository root with Python 3.10+. Blender's bundled Python works. Only the comparison helper needs Pillow 10.1+. Use the interpreter and environment that have the dependency. Locate Blender and Godot locally. The examples use the v2 pair in `art/<family>/current/<Form>`. Set `--official` and `--concept` independently for other versions. Add a new family's original PNGs using the same naming pattern before starting a job.

## Build in the printed package

1. Read `pass.json`. It records the review question, protected features and input hashes. If the job exists, resume only your own assignment. Use another name for an alternative. The candidate directory itself reserves the name within a checkout. Use unique names across worktrees too.
2. Inspect the PS1 concept for construction and the official illustration for character. Compare them feature by feature and record where they differ. The illustration wins where they do, built as simply as the concept draws it. Record proportions, inferred depth and uncertainties in `references/construction`. Use original PS1 models as technical references only. A full build settles all of this in one drawn target in `references/target`, approved by the user and pinned with `character_pass.py pin-target`. During modelling the pinned target outranks both references. Reject invented details against the original art before it is pinned.
3. For a revision, inspect the prior model and its validation images. The starter copies scripts, fit data and preview sources only. Bring forward valid construction notes, supplementary sheets and any hand-authored source assets from that form. For manual Blender work, save a separate copy and relink or pack textures locally. For a first build, use Cubbyte 11 as a packaging example. Start the body from the closest base in `art/bases`. Adapt the skeleton, camera, tests and preview to the actual anatomy. Cubbyte's two rigs, part sizes, hard-coded labels and pose frames are specific to Cubbyte.
4. Keep all writes inside your job, including temporary renders and engine caches. Use a unique temporary directory per run. Inspect inherited scripts for relative paths, shared logs, output names, version labels, dependencies and machine-specific GPU assumptions. Never run a generator against the baseline. Leave family READMEs, archives, gameplay and sibling jobs to the coordinator.
5. Make a focused change. Render the matched pose and inspect front, profile, reverse and a close-up that exposes the failure. For hands inspect the palm, side, back and extended wrist. For eyes inspect both obliques and a straight-on gaze. Compare every protected feature against the baseline, and run `character_lock.py verify` so that approved parts are known to be unchanged. Repeat until the change helps in motion and rotation. Record regressions and reject weaker attempts. Keep the original baseline available even when a newer pass exists.

## Shared art and validation criteria

- Aim for the way the PS1 rendered Digimon in Digimon World 1 and Digital Card Battle: blocky shapes, few edges, small hand-placed textures. Leave out detail that only shows close up, such as separate fingers on a paw.
- Build original full-depth low-poly volumes in a neutral A-pose. Use coherent connections, real pivots and appropriate rigid or blended weights. Check untextured recognition. Aim for 500 to 1,000 triangles per body, plus up to 400 for clothing and props. Document exceptions. Preserve character-specific digit counts and markings.
- Use original nearest-filtered albedo atlases. Start at 128² per body or 256² shared. Keep expressions editable. Carry the shading in the model, as PS1 characters do: soft shade baked into the vertex colours with `scripts/character_shade.py`, plus tones painted by hand. Keep it free of a side light, so the character can turn in any scene. Exclude shadows cast on the ground, emission, billboards, projected concept art and borrowed meshes. Use matte lit materials with vertex colours on.
- Save editable Blender source and textures. Export a clean skinned GLB with animation, no studio or shadow geometry. Keep the preview as a separate Godot project with orbit, light and pose controls. Test the installed engine, hierarchy, independent controls for multi-body characters, clip playback, filtering and two light directions.
- Judge colour, face and readability in `scenes/tests/CharacterStage.tscn`, the one scene with the game's light and camera distance. See [the character stage](blender-live.md#the-character-stage). Do not tune a preview light per character.
- Render `validation/turntable/Spin.mp4` after the last build, with one full turn in the concept pose and one at rest. Make it at least 720 pixels high and 5 seconds per turn. The user judges the model in 3D from this video, so watch frames from the front, side and back of it before handing off.
- Render the actual geometry for all validation. Match scale, camera and placement before comparing. Retain the native concept canvas. Include both reference poses, seven rest views, clay, wire, checker, atlas, full rotation, proof triptych and direct pair. Generated art stays in references. Test head turns and tilt, overhead reach, forward reach, flex, stride, deep crouch and guard. Inspect contact, clipping, normals, UV stretch, attachments and silhouette. Adapt the contact checks to the anatomy. Fix and repeat failed cases. Record any inapplicable test and its substitute explicitly.
- Use the file names in `scripts/character_pass.py check` and the Cubbyte package. Run `python scripts/character_pass.py compare PACKAGE` after rendering `validation/comparisons/Concept.png`. It writes the reference pair on a first build or baseline / concept / candidate on a revision. Include a direct pair on revisions too. Add same-scale detail crops for the review question.
- Run `python scripts/character_pass.py check PACKAGE` last. It checks required files, the pinned references and target, the locks and stage pictures, baked shade and basic GLB structure. Packages from before the target sheet keep their older list. It cannot judge likeness, detect stale renders, verify actual engine behavior or approve a design. Report missing evidence even when the command passes.

## Handoff and selection

Write the package README with the following headings. Return the comparison first, then the spin video embedded in the reply (or its absolute path where video cannot play), then the candidate path and any branch or commit needed to retrieve it. Include the complete candidate in a worktree handoff.

| Heading | Evidence |
| --- | --- |
| Decision requested | One question, baseline, focus and links to matched comparison and close-ups |
| Changes | Specific geometry, UV, rig, pose and camera changes. Name protected features and how each was checked |
| Asset | Per-body triangles, atlases, materials, rig hierarchy, export settings and expression controls |
| Verification | Rebuild commands, tool versions, animation frames, inspection views, contact checks and Godot captures. Distinguish passed, failed and untested |
| Remaining differences | Largest mismatch, motion limits, budget exceptions and next useful experiment |

The coordinator compares alternatives at the same scale, records the user's selection and carries approved features into the next brief. A completed test run alone does not imply artistic approval. For a selected revision, confirm current still matches its baseline. Reconcile any concurrent changes before promotion. Only the coordinator promotes, with `python scripts/character_pass.py promote PACKAGE`. It moves the previous package to `archive/models/<Form>/` and the job to the next `current/<Form>/NN-rigged`, or moves nothing if something is wrong. Run it from the repository root, since a shell inside the package locks the folder on Windows. Leave legacy Cubbyte archives in place. Then fix paths to the baseline in the package's scripts, update the family README, verify links, and rerun the package check and `character_lock.py verify`. The lock check also finds a .blend that still looks for its textures in the old folder. Keep rejected alternatives out of current.
