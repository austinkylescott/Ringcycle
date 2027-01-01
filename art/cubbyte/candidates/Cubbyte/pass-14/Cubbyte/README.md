# Cubbyte 14

The two rigged bear cubs with new heads, faces and poses, made from [the official art](references/Cubbyte-Official-Art-v2.png) with `/art-to-model`.

![In the illustration's pose](validation/Illustration.png)

## 🔴 Decision requested

Promotion. The user approved the draft, the finished look and the motion. Cubbyte 13 stays current until the user promotes this pass.

## What changed

A revision of Cubbyte 13, aimed at likeness and mood.

| | Cubbyte 13 | Now |
| --- | --- | --- |
| Head | Angular, cheek fur flares sideways | Round dome, cheek fur follows the jaw |
| Muzzle | Flat and boxy | One big round dome right below the eyes |
| Mouth | The older grin stops short of the cheek | It climbs the right cheek. Mouths are paint, fangs are shape |
| Eyes and mouth | Drawn size | Eyes 1.18 times and mouths 1.15 times the drawn size, so the mood survives at game size |
| Poses | Stiff, heads level | The older cub leans in, the younger one leaps, and both keep their chins up |
| Backs of the paws | Flat | Rounder. Claws, thumbs and size did not change |

[The trait list](references/character.md) says what was read from the art and what was decided here. The pictures of the experiments are in [validation/likeness](validation/likeness).

- Older cub: cocky.
- Younger cub: joyful.

## Asset numbers and controls

| | Older | Younger |
| --- | --- | --- |
| Triangles | 896 | 896 |
| Texture | 256 x 128, 96 colours | 256 x 128, 96 colours |
| Bones | 21 | 21 |

- **Files:** [the GLB](godot/Cubbyte.glb) for the game, [the .blend](blender/Cubbyte.blend) as source. `make.py`, `head.py`, `face.py` and `assemble.py` made the heads and are history. `assemble.py` refuses to run again.
- **Rigs:** `Older` and `Younger`, with the same bone names as in 13. A fist closes with `Fingers`, `Claws` and `Thumb`.
- **Eyes:** the materials `OlderEyes` and `YoungerEyes` hold four frames: open, angry, half closed, closed. Move their UVs by 32 texels, 0.125 of the width, per frame. Both cubs keep laughing in every frame.
- **Clip:** `Poses`, 4 seconds at 24 frames, one pose every 12 frames: rest, illustration, guard, stride, crouch, reach up, reach forward, head turned. It moves both rigs. To play one cub alone, strip the other rig's tracks.
- **Again:** `pose.py` makes the clip, `proofs.py` the pictures, `motion_check.py` looks for cuts and sliding feet, `likeness/measure.py` compares the heads with the art.

### 🟡 Keep the chins up

From the game camera a level head turns the younger cub's round eyes into a scowl and hides his laugh. Any idle, walk or hurt clip should tip his head back about 25 degrees, and the older cub's about 12. The rest pose is the neutral pose of the rig, so it stays level and looks sterner than 13.

## Tested

| Check | Result |
| --- | --- |
| `character_pass.py check` | Passed |
| Locks for shape, paint and pose | Passed |
| Feet in all 97 frames | Passed. One foot always touches the ground, none sinks or slides |
| Paws, forearms and legs in all 97 frames | Passed. Nothing cuts more than 1 mm into another part |
| Godot stage in all eight poses | Passed, 69 pixels high in the game view |
| Bones and tracks after import in Godot | Passed, none lost or renamed |
| Likeness against 13 | Better on both heads, see below |
| Blind tests | 14 preferred in six of six comparisons, see below |
| Eye frames | Seen in Blender only. Nothing in the game shifts them yet |
| In a match, with walk, attack and hurt clips | Untested. Those clips do not exist |

**Likeness.** The same cameras, fitted to 13, measured both versions. Errors are shares of the head's width.

| | 13 older | 14 older | 13 younger | 14 younger |
| --- | --- | --- | --- | --- |
| Mean landmark error | 0.060 | 0.019 | 0.047 | 0.024 |
| Outline overlap | 0.792 | 0.909 | 0.801 | 0.907 |
| Muzzle overlap | 0.736 | 0.841 | 0.728 | 0.879 |

15 single landmarks got worse, mostly because the eyes are larger than drawn:

- Older, 5 of 34: outer corner, top and lower edge of the right eye (0.014, 0.014 and 0.006 to 0.042, 0.035 and 0.034), top of the left eye (0.061 to 0.069), lip (0.021 to 0.027).
- Younger, 10: top of both eyes (right 0.016 to 0.051, left 0.026 to 0.036), outer corner of the left eye (0.024 to 0.041), inner corner of the right eye (0.013 to 0.017), both irises (0.008 to 0.028 and 0.011 to 0.023), right ear (0.026 to 0.041), right cheek points (0.027 to 0.032 and 0.006 to 0.012), right mouth corner (0.025 to 0.026).

**Blind tests.** [The raw answers](validation/likeness/Blind-Tests.md) include the unfavourable ones. At game size reviewers still read the older cub as "eager, fierce, playful", and said the younger cub's mouth could pass for a yelp. There was one reviewer per picture, and four of the six comparisons judged a slightly earlier version. Only the illustration's pose was tested.

## Remaining differences

- The older muzzle is a little more angular than drawn, and his far eye shows too much.
- The younger cub's eyes show more white than drawn, and his hair is a flat wedge at game size.
- The angry and half closed eye frames look much alike.
- Limbs are thinner, feet smaller and claws straighter than drawn, as in 13.
- The heads sink further into the shoulders than in 13, and a raised chin hides much of the collar from behind.
- In the crouch the neck shows between chin and collar.
- From behind a raised paw, slivers of the thumb claw show at the wrist.

**Invented:** the far half of each head, the depth of the muzzles, the profiles, the backs of heads and ears, the angry, half closed and closed eyes, and the rounder backs of the paws. Kept from 13: tails, backs, the back of the collar, the thumbs and the fourth claw.
