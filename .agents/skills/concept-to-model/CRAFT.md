# Naming and fixing a residual

Learned while rebuilding Cubbyte 11. Find the symptom, confirm the cause with the test, then apply the fix.

| Symptom | Likely cause | Test | Fix |
| --- | --- | --- | --- |
| Everything shifts or scales together | Camera | Score the old model in the solved camera | Solve again. One picture barely fixes the lens, so keep the prior |
| One part is off, but its shape is right | Pose | Move the part in 2D until it fits | Bone pose, not vertices |
| Outline off by several px after posing | Shape | Same part, clay render | Move corners. Rebuild the part if its planes differ |
| Outline fits, facets look wrong | Normals or triangulation | Edges drawn over the concept | Flip the diagonal, or set the crease angle per part |
| Dark V or streak on a smooth surface | Vertex normals split where a steep neighbour meets it | Clay render, close | One smoothing group across that corner |
| Dark band under hair or a fold | An underside faces the camera | Turn the head up | Stand the fold upright and make it thin |
| Small spike beside a claw or tooth | Its hidden root breaks the surface | Close-up from three sides | Shrink and sink the root |
| Marking too wide | Half-covered texels look full once lit | Compare at one texel | Trace slightly inside the outline |
| Region is flat, too yellow or too dark | Base colour, not light | `colour shift` in `score` | Shift the swatch by the measured difference |
| Scores well but lost its personality | The concept simplified a trait | Same feature beside the illustration | Recover the intent within the concept's outline, usually with the mouth line, lid angle or a posture bone |
| Shading pattern reversed | Light direction | `light` | Use its key direction for the matched render |

## Construction

- Characters in this style use few, large planes. Rings of evenly spaced faces read as a modern model.
- Bilateral symmetry supplies the second view of a head. The other hand supplies the second view of a hand. Test how much parts can share before giving each its own mesh.
- A mirrored eye usually shares its lid with the other eye. Only the gaze differs.
- Seat every attached part inside its neighbour, and check that through all animation frames.
- Claws and digits: count them on the concept and check the count on the exported mesh.
- Paint small markings from outlines projected onto the solved mesh. Only outlines cross over, never pixels.
- The concept may paint what looks modelled. If no edge or parallax follows a feature, try paint first.

## Reading the numbers

- Overlap saturates. Several constructions will tie on it, so use shading, close-ups and other angles to choose.
- Snapping corners to the trace drives corner error to zero and proves nothing. Report the error before snapping and the hidden-corner figure.
- Thin markings score low on overlap even when they look right. Cubbyte 11 reached about .6 on eyes, and .8 to .9 on muzzle, mouth and claws.
- Score the old model in the new camera and pose once. It shows how much of its error was shape.

## Working

- Builds that write the same texture files must run one after another. Renders from the saved .blend can run at the same time.
- Never rerun a baseline's own scripts. Open its .blend from your own script and do not save.
- Keep a build plus check under about 15 seconds, so that a round stays cheap.
