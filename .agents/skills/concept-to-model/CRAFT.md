# Craft

Learned on Cubbyte 11, Bearrate, Orphanode, Bearchive and Logibear. Find the symptom, confirm the cause, then apply the fix.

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
| Matches the target but lost its personality | The target simplified a trait | Same feature beside the illustration | Correct the target with the user, with the mouth line, lid angle or posture first |
| Looks thin or boxy | Mass sits in the corners, not in the middle | Outline picture, and widths as a share of the head | Widen the ring at the middle of the mass. One extra ring makes a ball |
| Muzzle looks like a box on a ball | It was added to the head instead of growing out of it | Head outline from the side and three-quarter view | Widen its root into the cheeks, slope its top up to the brow, tuck the lower front corners back |
| Looks unfinished or like plastic, though the shape is right | No shading in the paint | Cover the light: does the colour alone show the form? | Bake the shade, and paint tones by hand where it matters |
| Looks like Minecraft | Random texel noise on every face | Compare one face with the target | Replace noise with a few placed tones |
| An arm looks like a fist at game size | Details sit right at its open end | The game view, not the close-up | A bright rim at the mouth, a dark line round each detail |
| Many small creases on a limb | Corners were moved one by one | Grey sheet | Rebuild the limb from even rings |

## Construction

- Characters in this style use few, large planes. Rings of evenly spaced faces read as a modern model, so vary their spacing.
- Seat every attached part inside its neighbour, and check that through all animation frames.
- Claws and digits: count them on the concept and check the count on the exported mesh.
- A claw is a pyramid that stands on the flat end face of its paw. All its base corners lie inside that face, so give the paw an end wide enough for the outer claws.
- Cloth is a thin closed solid with a few large folds. Torn edges are cut into the mesh as a few big teeth.
- The target may paint what looks modelled. If no edge or parallax follows a feature, try paint first.

## Faces

- Judge the face first, from the front, both three-quarter views and the matched view, at normal viewing size. Ask what mood a stranger would name.
- Place eyes in a small grid, level with the face, or draw them as outlines measured on the front head sheet. Eyes projected from a slanted view turn skewed and grey from the front.
- White all round an iris reads as startled or crazed. Let the brow or lid cut the iris, and keep white to the sides.
- Confident: low lids, a flat brow, one plain smirk line. Excited: raised mouth corners, a flatter brow, large eyes with a bright highlight, few teeth. Many teeth under a steep brow read as a snarl.
- Heads are symmetrical. A mirrored eye usually shares its lid with the other. Only the gaze differs.

## Paint and shade

PS1 characters carry most of their light in the paint. The engine's light only adds to it.

- **Colour first.** Paint each area in the colour it has when fully lit, sampled from the target's lightest facets. The shade only darkens.
- **Bake the shade** with `scripts/character_shade.py` once the shape is locked. It darkens joints, undersides and overlaps in the vertex colours. List props that can leave the hand under `--alone`.
- **Then paint by hand** what a bake cannot know: a lighter top plane on the muzzle, a darker cheek beside it, the hollow around the eye, a light edge on a blade. Two or three tones per area, in large shapes that follow the form.
- **Put one tone on a whole facet in the vertex colours**, by multiplying it into `Shade` after the bake. In the atlas a facet's slanted edge turns into a staircase. Keep the atlas for what is drawn: the face, markings, hems and gleams. Metal can stay in the atlas when its rings are unrolled into straight rows, since the facet edges then follow the texels.
- **Average 16 samples per texel** when a script draws slanted lines, such as a bolt or a mouth. With one sample they turn ragged. Give such faces the fine texel size, and check that each piece really got it.
- **A band that winds over the body is painted, not cut into the mesh.** Logibear's cut version needed about 600 more triangles, lost its dark edge and creased the shade.
- **One-sided paint on a mirrored shape:** keep the shape file with its live mirror, and let the paint script apply the mirror and write a second file. Paint from one plan seen straight through the body, so the areas meet on the flanks.
- **Lift the shade where it does harm.** Inside a hood the bake greys the eyes and muzzle, and it draws dark rings where limb parts overlap. Scale the shade back there, then judge again.
- **Lines around eyes, mouth and teeth** use a dark tone of the area's own colour, with one step between line and fill. Keep pure black for pupils, nose and black markings.
- **One texel size** over the whole character, except up to twice as fine on the face.
- **Pale parts** need a visible step between their lit and shaded sides. White that clips in the stage loses its form.
- **Judge it small as well.** In a match the character is about 100 pixels high. Eyes, muzzle and markings have to survive that.

## When eye and overlay disagree

`scripts/concept_fit.py` can solve the concept's camera from traced corners and measure outlines, see [the trace format](../../../docs/agents/concept-trace.md). Use it to answer one question, such as whether the camera or the pose is wrong. It is not a target. Bearrate spent about 70 scored rounds on it, and the best-scoring version was not the one the user wanted.

## Working

- The .blend is the source of the shape. Scripts paint the atlas, render, check and export it. Export with `export_vertex_color="ACTIVE"`, or the shade stays in Blender.
- Never rerun a baseline's own scripts. Open its .blend from your own script and do not save.
- Name a bone differently from every exported object, such as `HeadMesh` for the mesh on the bone `Head`. Godot renames one of two equal names, and the character stage then skips the face pictures. `check` refuses such a GLB.
- With two rigs in one file, Godot imports each clip with tracks for both. Strip the other rig's tracks, as Bearchive's `inspect.gd` does, or a character stands still while its clip plays.
- Renders from the saved .blend can run at the same time. Builds that write the same texture files cannot.
