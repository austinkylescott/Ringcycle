# Logibear build-a

A heavy, calm guardian built from [the official art](references/Logibear-Official-Art-v2.png) with `/art-to-model`. Left and right are the character's own.

![In the illustration's pose](validation/Illustration.png)

## Decision requested

Promote it to `current`, or leave it a candidate. The user approved the draft, the finished look and the motion at the three gates.

## What changed

New build. The archived Logibear 01 and the PS1 concepts were not used. [The trait list](references/character.md) says what was read from the art and what was decided here.

- One pear-shaped body, a small head and short legs, corrected for the art's low camera.
- Violet and white swap sides below one wide gold band, which runs on over the back.
- Modeled: ears with real holes, hollow gauntlets, teardrops, gems and the broken ring. Painted: band, circuit lines, seals.

## Asset numbers and controls

| | |
| --- | --- |
| Triangles | 900, the limit, with 112 in the ring |
| Texture | One, 256 x 128, 127 colours |
| Bones | 12: `Root`, `Body`, `Head`, `Ring`, and `Arm`, `Gauntlet`, `Leg`, `Foot` on each side |

- **Files:** [the GLB](godot/Logibear.glb) for the game, [the .blend](blender/Logibear.blend) as source. `build.py`, `touch.py`, `finish.py`, `rig.py` and the tile list `layout.py` are history. Do not run them. The first three stop while the shape lock exists.
- **Ring:** the separate mesh `Halo` on the bone `Ring`.
- **Eyes:** the material `Eyes` holds four frames: open, angry, half, closed. Move its UVs by 64 texels, 0.25 of the width, per frame.
- **Clip:** `GuardianPoses`, 8 seconds at 24 frames, one pose every 24 frames: rest, illustration, guard, stride, crouch, reach up, reach forward, head turned. These are test poses, not game animations.
- **Again:** `pose.py` makes the clip, `motion_check.py` tests it, `seal.py` locks and exports it. `proofs.py`, `movies.py` and `stage.py` make the pictures and videos.

## Tested

| Check | Result |
| --- | --- |
| `character_pass.py check` | Passed |
| Locks for shape, paint and pose | Passed |
| All 193 frames: gauntlets, head, body, legs and ring | Passed, no contact. Gauntlets come within 0.031 units of the body |
| All 193 frames: joints, feet and floor | Passed, no gaps, no sliding, nothing below the floor |
| Godot stage in all eight poses | Passed, 122 pixels high in the game view |
| Outside review of the finished look | One reviewer, on an earlier version. Its seven major points were reworked. The final version was not reviewed again |
| Eye frames | Seen in Blender only. Nothing in the game shifts them yet |
| In a match, with walk, attack and hurt clips | Untested. Those clips do not exist |

## Remaining differences

- Short dark arms show between body and gauntlets, most of all in the crouch. The art hides them. The belly is too wide for the cuffs to touch the shoulders.
- The gauntlets hang a little in front of the flanks.
- The face is stern from the game camera and calmer, almost sleepy, at eye level.
- The legs allow only a shallow crouch. He reaches with one arm at a time, and guard leaves a small gap between the gauntlets.
- Ears, gems and openings show corners close up. Thin lines and small rings break up at game size.

**Invented:** the back with its band, the branch round the right flank, the curved fold on the left flank, the back of the head and ears, the short white tail, the dark arms, the inside and back of the gauntlets, and the three-sided section of the ring.
