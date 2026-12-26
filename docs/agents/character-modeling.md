# Character modeling in Ringcycle

Every monster should look as if it could walk into Digimon World 1, and be unmistakably the character in its official art. To build or rework a form, the user runs `/art-to-model`, which holds the method and its three approvals. This page holds the rules that also apply to small revisions and reviews.

## The look

Measured on all 178 models of the original game, see [the library](digimon-library.md).

| | Digimon World | Our limit, enforced by `check` |
| --- | --- | --- |
| Triangles per body | 508 to 731 for most, 644 in the middle | Aim for 500 to 750, at most 900 |
| Texture per body | One, at most 256 x 128 | The same |
| Colours | 52 in the middle, at most 114 | At most 128 |
| Shading | Smooth almost everywhere | Smooth, no vertex colours |

- **Simple smooth shapes, detailed paint.** Fingers, muscles, fur, belts and creases are painted. Shaggy edges are cut out of flat sheets by the texture.
- **The paint comes from the official art.** Each part is pinned onto the illustration and `scripts/character_paint.py` shrinks it into the texture. Ink and hatching become painted shading.
- **The official art wins** on face, mood, proportions, markings and colours. Older models and concept renders in the archive are not references.
- **Bears with hands** have a mitt with painted fingers, a thumb and four claws per hand, and three claws per foot. The user decided this.
- **Original work only.** Never copy a mesh, texture or UV layout from a Digimon model.

## Jobs and packages

One agent owns one form in one job folder. `python` below stands for `uv run --no-project --with pillow python`.

```sh
python scripts/character_pass.py start cubbyte Bearrate build-a --base new --beside LEOM OGRE MONZ
python scripts/character_pass.py check PACKAGE
python scripts/character_pass.py promote PACKAGE
```

- `start` copies the official art and prints the package. Use the current numbered folder as `--base` for a revision, and copy its .blend into the new package by hand.
- Write only inside your package. Leave `current`, `archive`, gameplay and other jobs alone.
- Parallel jobs use separate worktrees or Blender windows, see [live Blender](blender-live.md).
- The .blend is the source of the shape after the look is approved. Keep the scripts and the touch picture in `blender/`.

## Proofs

`check` wants these in `validation/`, rendered after the last change:

| File | Made with |
| --- | --- |
| `Lineup*.png` | `character_lineup.py`, one per body. Git ignores it, since it shows Digimon |
| `Pins*.png` | `character_paint.py`, `pins` |
| `Views.png` | `character_views.py sheet`, in texture |
| `Faces.png` | The head enlarged from front, side and three-quarter, with each eye frame |
| `Poses.png` | Every marked pose |
| `Illustration.png` | The illustration beside the model in its pose |
| `Spin.mp4` | `character_views.py spin --look texture` |
| `Stage-*.png` | The Godot stage |
| `locks/Shape.json`, `Paint.json`, `Pose.json` | `character_lock.py` |

`check` tests files and numbers. It cannot judge likeness or notice an old render.

## Handoff

The README has five short parts: decision requested, what changed, asset numbers and controls, what was tested (passed, failed or untested), and remaining differences including everything invented. The reply leads with the line-up and embeds the spin video, since the user judges the model in motion.

Only the user decides on promotion. `promote` moves the job to the next `current/<Form>/NN-rigged` and the old model to `archive/models/<Form>/`, or moves nothing if something is wrong. Run it from the repository root, since a shell inside the package locks the folder on Windows. Then update the family README and rerun `check` and `character_lock.py verify`.
