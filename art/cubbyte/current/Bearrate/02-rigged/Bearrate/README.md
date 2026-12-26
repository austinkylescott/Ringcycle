# Bearrate 02

Two rigged bears built from [the official art](references/Bearrate-Official-Art-v2.png) with `/art-to-model`.

![In the illustration's pose](validation/Illustration.png)

## Decision requested

None open. The user approved shape, paint and poses at their gates, where they were locked, and promoted the model on 2026-12-26.

## What changed

New build. It replaces Bearrate 01, which was already in the archive. That model and the PS1 concepts were not used. [The trait list](references/character.md) says what was read from the art and what was decided here.

- Older bear: closed smirk with one tusk on its left, low lids, two bolts, sign on the left shoulder.
- Younger bear: open laugh on its own jaw bone, one bolt, sign on the right shoulder.
- Both muzzles are short and wide, because the first versions read as wolves.

## Asset numbers and controls

| | Older | Younger |
| --- | --- | --- |
| Triangles | 851 | 889 |
| Texture | 256 x 128, 97 colours | 256 x 128, 97 colours |
| Bones | 21 | 22, with `Jaw` |

- **Files:** [the GLB](godot/Bearrate.glb) for the game, [the .blend](blender/Bearrate.blend) as source. `build.py` and `rig.py` are history and would overwrite the .blend.
- **Rigs:** `Older` and `Younger`, with the same bone names. A fist closes with `Fingers`, `Claws` and `Thumb`.
- **Eyes:** the materials `OlderEyes` and `YoungerEyes` hold four frames: open, angry, hurt, closed. Move their UVs by 32 texels, 0.125 of the width, per frame.
- **Clip:** `Poses`, 4 seconds at 24 frames, one pose every 12 frames: rest, illustration, guard, stride, crouch, reach up, reach forward, head turned. It moves both rigs. To play one bear alone, strip the other rig's tracks.
- **Again:** `pose.py` makes the clip, `proofs.py` the pictures.

## Tested

| Check | Result |
| --- | --- |
| `character_pass.py check` | Passed |
| Locks for shape, paint and pose | Passed |
| Feet on the ground in all 97 frames | Passed, at most 8 mm off, in two frames of the younger bear |
| Godot stage in the illustration's pose | Passed, 71 pixels high in the game view |
| Bones and tracks after import in Godot | Passed, none lost or renamed |
| Eye frames | Seen in Blender only. Nothing in the game shifts them yet |
| In a match, with walk, attack and hurt clips | Untested. Those clips do not exist |

## Remaining differences

- The older bear crouches less deeply than drawn, because its legs are short, and its raised fist sits further out.
- Its muzzle is shorter and narrower than drawn, so it reads as a bear.
- From the game camera the tusk almost disappears and the eyes look sterner.
- Claws are straight, not curved. The back of a fist is a plain block with painted fingers.
- The younger bear has thinner neck fur than drawn. From its left, its raised hand covers part of the face.
- The older bear's cream runs a little past the corner of the mouth.

**Invented:** the backs, the tails, the far shoulders, the right side of the older mouth, the fourth claw and the thumbs, the back of the belt, the inside of the younger mouth, and one shared red.
