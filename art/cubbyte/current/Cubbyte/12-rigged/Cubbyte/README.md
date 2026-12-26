# Cubbyte 12

Two rigged bear cubs built from [the official art](references/Cubbyte-Official-Art-v2.png) with `/art-to-model`.

![In the illustration's pose](validation/Illustration.png)

## Decision requested

None open. The user approved shape, paint and poses at their gates, where they were locked, and promoted the model on 2026-12-26.

## What changed

New build. It replaces Cubbyte 11, which was already in the archive. The archived models and the PS1 concepts were not used. [The trait list](references/character.md) says what was read from the art and what was decided here.

- Older cub: cocky. Wide grin with one fang on its right, heavy lids, eyes to its left, two bolts, sign on the right cheek.
- Younger cub: joyful. Open laugh with one small fang on its left, round green eyes, one bolt that runs into the hair, sign on the left cheek.
- After Gate 1 the eyes moved apart, each eye got its own tile so both look the same way, and the cheek fur was redrawn.

## Asset numbers and controls

| | Older | Younger |
| --- | --- | --- |
| Triangles | 887 | 891 |
| Texture | 256 x 128, 97 colours | 256 x 128, 97 colours |
| Bones | 21 | 21 |

- **Files:** [the GLB](godot/Cubbyte.glb) for the game, [the .blend](blender/Cubbyte.blend) as source. `build.py` and `rig.py` are history and refuse to run again.
- **Rigs:** `Older` and `Younger`, with the same bone names. A fist closes with `Fingers`, `Claws` and `Thumb`.
- **Eyes:** the materials `OlderEyes` and `YoungerEyes` hold four frames: open, angry, half closed, closed. Move their UVs by 32 texels, 0.125 of the width, per frame.
- **Clip:** `Poses`, 4 seconds at 24 frames, one pose every 12 frames: rest, illustration, guard, stride, crouch, reach up, reach forward, head turned. It moves both rigs. To play one cub alone, strip the other rig's tracks.
- **Again:** `pose.py` makes the clip, `proofs.py` the pictures.

## Tested

| Check | Result |
| --- | --- |
| `character_pass.py check` | Passed |
| Locks for shape, paint and pose | Passed |
| Feet in all 97 frames | Passed. One foot always touches the ground, and nothing sinks more than 3 mm |
| Paws against head, body, legs, feet and each other in all 97 frames | Passed, no overlap |
| Godot stage in all eight poses | Passed, 67 pixels high in the game view. Godot warns of one leaked object when the stage closes |
| Bones and tracks after import in Godot | Passed, none lost or renamed |
| Eye frames | Seen in Blender only. Nothing in the game shifts them yet |
| In a match, with walk, attack and hurt clips | Untested. Those clips do not exist |

## Remaining differences

- The art enlarges the near paws and feet. The model cannot, so the older cub's stride and the younger cub's raised foot look smaller than drawn.
- The younger cub shows less of its raised sole than drawn.
- In the crouch the older cub's neck shows between chin and collar.
- A hard edge between two blues shows on the older cub's thigh from the side and behind.
- From the game camera the collar ring and the cheek sign shrink to a few pixels, and the grins look smaller.
- Claws are straight, not curved.

**Invented:** the backs, the tails, the far cheeks, the left half of the older mouth and the right half of the younger one, the fourth claw and the thumbs, the back of the collar, the backs of the ears and head, and the angry, half closed and closed eyes.
