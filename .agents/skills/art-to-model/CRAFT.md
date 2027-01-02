# Craft

## Building with rings

- A part is a row of rings, usually 6 corners for a limb and 8 for the head and torso. Five rings make a good arm. Put rings where the outline changes, not at even steps.
- Corner 0 faces front. For parts that run forward, such as a head or a foot, use `front=(0, 0, 1)`, so corner 0 is on top.
- Everything is smooth-shaded. A hard edge comes from a gap between parts or from paint.
- Parts overlap instead of joining. Sink each into its neighbour and leave its hidden end open.
- Hands: one mitt and one thumb, with four claws in all. The fingers are painted. Feet: one block with three claws. A form without hands, such as Logibear, keeps what its art shows.
- A single drawn fang is a small mesh of its own. Painted across the hollow of an open mouth it breaks up. Keep that hollow shallow.
- Belts, cuffs, muscles, seams, small folds and fur texture are paint. Model a thing only if it changes the outline.
- A few large spikes, such as the neck fur of Bearrate, work as thin solid cones. Longer shaggy fur, a mane or a torn hem is a flat sheet pinned across the drawn edge, listed under `cut` in `bake` and given its own material with `both_sides=True`. The drawn edge becomes the cut-out. Two crossed or angled sheets look full from every side.
- Triangles go to the head first, then hands and shoulders. The back and the legs need the fewest.

## Pins and tiles

- One row of pins per ring, from the visible front edge to the outline of the limb in the drawing. Read the pixel positions from an enlarged crop, not from memory.
- Follow the drawn limb. Rows stay at a right angle to it even when it bends in the picture and the model's arm hangs straight.
- Stay a few pixels inside the ink outline, or the edge of the limb turns dark.
- `halves` shows the same art on both halves of a part, which suits limbs. Use `patch` for the torso, and for anything where front and back differ.
- **The back** needs a clean piece of fur without ink or markings, taken from a thigh or a shoulder. Hatched or shadowed areas make black blotches there.
- **One-sided marks**, such as a tusk, a shoulder sign or a bolt, appear twice under `halves` and `mirror=True`. Give that part its own tile per side, or remove the copy in the touch picture.
- The art is drawn at an angle, so the far half of a face is squeezed. Pin both halves to the near side, then restore what differs.
- Tile size sets sharpness. The face gets about a quarter of the atlas, plain fur gets little. Similar claws share one tile.
- Leave room for a strip of eye frames.

## Touch-up

`bake` can be repeated at any time, so never paint in its output. Paint in the touch picture, a transparent PNG of the atlas size whose opaque pixels win.

- **Eyes:** redraw them by hand, texel by texel, straight from the front. An eye taken from an angled drawing looks narrow and grey. Keep the iris colour strong and add one bright texel for the highlight.
- **A sideways look needs a tile per eye.** One eye mirrored to the other side turns both pupils to the nose. Mirror the lids and the white, move the iris across, and give each eye its own strip of frames.
- White all round an iris reads as startled. Let the lid or brow cut it. Low lids and a flat brow read as confident. Raised mouth corners, large eyes and few teeth read as excited. Many teeth under a steep brow read as a snarl.
- **Expressions:** the Digimon have a strip of eye frames, such as open, angry, half and closed. Put the eye faces on a second material with the same image, named `Eyes`, so the game can shift its UVs.
- **Narrow glowing eyes** need about 20 x 5 texels each to stay almonds. With fewer they turn into bars or sunglasses. Soften the step to the fur with one in-between tone.
- Lines around eyes and mouth use a dark tone of the fur. Keep pure black for pupils, nose and black markings.

## Rig and poses

- A closed fist needs three bones per hand beside `Hand`: `Fingers` for the front half of the mitt, `Claws` on them, and `Thumb`. Fingers and claws each turn about 80 degrees towards the palm, and the thumb folds into the mitt.
- A test pose has to differ from `Rest` in the game view. Short legs hide a crouch or a step, so sell it with the lean, the arms and the width of the stance.
- Keep the hand nearly in line with the forearm. A sharp bend opens the cuff.
- Let the two rings that meet in an elbow, wrist or knee follow both bones by half.
- Plan a pose by where the wrists and ankles are and solve the limbs from there, also between the poses, one foot after the other. Set a key on every frame. Feet then stay on the ground, and claws above it.
- A pair stands far enough apart that hands do not meet at rest. Put both rigs in one action with a slot each, so the GLB holds one clip.
- Test every frame for paws that cut into the head, the body, the legs or each other. Pictures of the poses alone miss it. Swing the wrist further out to cure it.
- `pose.py` in the current Cubbyte package sets the keys this way and can be copied. The Bearrate one sets a key on every third frame only.

## Symptoms

| Symptom | Likely cause | Fix |
| --- | --- | --- |
| Looks like plastic or unfinished | Tile too small, or pinned to a plain area | Pin to the drawn shading, enlarge the tile |
| Black blotches | Pins over hatching or shadow | Move them to clean fur, or lower contrast with a higher `ink` |
| White specks at an edge | Pins outside the outline, or an enclosed gap in the drawing | Move them in, or add the gap to `holes` |
| A small colour is gone | Too few texels | Enlarge the tile or paint it in the touch picture |
| A marking is stretched | Rows of pins do not follow the rings | Match the spacing of the rows to the spacing of the rings |
| Thin or boxy limb | Mass missing in the middle | Widen the middle ring |
| Muzzle looks stuck on | It starts too narrow | Widen its first ring into the cheeks, slope the top up to the brow |
| A bear reads as a wolf or a fox | Muzzle too long, narrow or pointed, mouth line low | Short wide muzzle, about half to 60% of the head's width, with a step all round, a deep lower jaw, the front sloping back to the chin, and a round tail |
| Hand seems twisted or a prop balances on the claws | The hand points along the prop | Rest it in the palm, thumb on the other side, hand in line with the forearm |
| Gap or pinch at a joint | Segments do not overlap enough | Sink them deeper before blending weights |
| Cut-out sheet shows as a solid block | Not listed under `cut`, or no `both_sides` material | Add both, then bake again |
| Good close up, unreadable in the match | Contrast too fine | Fewer, larger tones on the face. Judge the game row of the line-up |

## Export

- Export only with `character_paint.py`. It leaves the pins out of the GLB.
- Name a bone differently from every exported object, such as mesh `HeadMesh` on bone `Head`. Godot renames one of two equal names.
- With two rigs in one file, Godot imports each clip with tracks for both. Strip the other rig's tracks, or one body stands still while its clip plays.
- Never run an archived package's scripts. Open its .blend from your own script and do not save.
