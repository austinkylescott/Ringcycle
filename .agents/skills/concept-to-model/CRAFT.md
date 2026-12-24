# Craft

Learned on Cubbyte 11 and Bearrate. Find the symptom, confirm the cause, then apply the fix.

| Symptom | Likely cause | Test | Fix |
| --- | --- | --- | --- |
| Everything shifts or scales together in `match` | Camera | Compare the head and the feet. Both are off the same way | Move the `Match` camera, not the model |
| One part is off, but its shape is right | Pose | Turn the bone until it fits | Bone pose, not vertices |
| Outline off after posing | Shape | Same part on the grey sheet | Move whole rings. Rebuild the part if its planes differ |
| Outline fits, facets look wrong | Normals or triangulation | Edges drawn over the grey render | Flip the diagonal, or set the crease angle per part |
| Dark V or streak on a smooth surface | Vertex normals split where a steep neighbour meets it | Grey render, close | One smoothing group across that corner |
| Dark band under hair or a fold | An underside faces the camera | Turn the head up | Stand the fold upright and make it thin |
| Small spike beside a claw or tooth | Its hidden root breaks the surface | Close-up from three sides | Shrink and sink the root |
| A held item seems to balance on the fingertips, or the wrist looks twisted | The hand points along the item instead of supporting it | Hide the item and ask what the empty hand is doing | Rebuild the grip: the item rests in the palm, the claws close in front of it, the hand carries on the line of the forearm |
| Elbow or knee pinches flat when bent | One blended ring at the joint | Bend it 90 degrees on the grey sheet | Two rigid segments that overlap inside the joint |
| Marking too wide | Half-covered texels look full once lit | Compare at one texel | Paint slightly inside the outline |
| Matches the concept but lost its personality | The concept simplified a trait | Same feature beside the illustration | Follow the illustration, with the mouth line, lid angle or posture first |
| Looks thin or boxy beside the illustration | Mass was taken from the concept | Compare shoulder, chest and wrist widths as a share of the head | Widen the ring at the middle of the mass. One extra ring makes a ball |
| Many small creases on a limb | Corners were moved one by one | Grey sheet | Rebuild the limb from even rings |

## Construction

- Characters in this style use few, large planes. Rings of evenly spaced faces read as a modern model, so vary their spacing.
- Seat every attached part inside its neighbour, and check that through all animation frames.
- Claws and digits: count them on the concept and check the count on the exported mesh.
- A claw is a pyramid that stands on the flat end face of its paw. All its base corners lie inside that face, so give the paw an end wide enough for the outer claws.
- Cloth is a thin closed solid with a few large folds. Torn edges are cut into the mesh as a few big teeth.
- The concept may paint what looks modelled. If no edge or parallax follows a feature, try paint first.

## Faces

- Judge the face first, from the front, both three-quarter views and the matched view, at normal viewing size. Ask what mood a stranger would name.
- Place eyes texel by texel in a small grid, level with the face. Eyes projected from the concept's camera turn skewed and grey from the front. Sample eye and cheek texels without averaging.
- White all round an iris reads as startled or crazed. Let the brow or lid cut the iris, and keep white to the sides.
- Confident: low lids, a flat brow, one plain smirk line. Excited: raised mouth corners, a flatter brow, large eyes with a bright highlight, few teeth. Many teeth under a steep brow read as a snarl.
- Heads are symmetrical. A mirrored eye usually shares its lid with the other. Only the gaze differs.

## When eye and overlay disagree

`scripts/concept_fit.py` can solve the concept's camera from traced corners and measure outlines, see [the trace format](../../../docs/agents/concept-trace.md). Use it to answer one question, such as whether the camera or the model is wrong. It is not a target. Bearrate spent about 70 scored rounds on it, and the best-scoring version was not the one the user wanted.

## Working

- The .blend is the source of the shape. Scripts paint the atlas, render, check and export it.
- Never rerun a baseline's own scripts. Open its .blend from your own script and do not save.
- Name a bone differently from every object, such as `Grip.R` for the bone that holds `Bow`. Godot renames one of two equal names.
- With two rigs in one file, Godot imports each clip with tracks for both. Strip the other rig's tracks, as Bearchive's `inspect.gd` does, or a character stands still while its clip plays.
- Renders from the saved .blend can run at the same time. Builds that write the same texture files cannot.
