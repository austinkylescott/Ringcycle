# The Digimon library

The user's private copy of the 178 models of Digimon World 1, exported from their own disc. It answers one question: does our character belong beside these?

**Study only.** Keep every file, and every picture that shows them, out of the repository, including line-ups in commits, issues and pull requests. Never copy meshes, textures or UVs. Ask the user before sending any of it to an outside service.

## Where

`C:/Code/Digimon World models/library`, or the folder named in the environment variable `DIGIMON_LIBRARY`.

- `out/output/NAME.gltf`: the models. They are stored upside down, and `character_lineup.py` turns them.
- `converter/README.md`: which short name is which Digimon.
- `renders/_lineup.png`, `_tex.png`, `_wire.png`: overviews of shapes, textures and edges.
- `stats.json`: measurements of every model.

If the folder is missing, ask the user. The rest of the workflow still runs without the line-up, but `check` then fails on purpose.

## Line-up

```sh
blender -b --factory-startup --python-exit-code 1 -P scripts/character_lineup.py -- PACKAGE/validation/Lineup.png PACKAGE/godot/FORM.glb LEOM OGRE MONZ
```

For a pair, add `--only` with the start of one body's rig or mesh name, and make one picture per body.

| Form | Good company | For |
| --- | --- | --- |
| Bearrate | LEOM, OGRE, MONZ | Muscle, belt and cuffs, a bear's head |
| Cubbyte | AGUM, GABU, MONZ | Small body, large head, fur |
| Bearchive | MONZ, LEOM, OGRE | Bear build, clothing, held items |
| Orphanode | WARU, MONZ, LEOM | Dark bear, torn edges |
| Logibear | MONZ, YUKI, OGRE | Heavy round body, plain large areas |

## Measured on 2026-12-25

| | Middle | Most (10 to 90%) | Largest |
| --- | --- | --- | --- |
| Triangles | 644 | 508 to 731 | 1,246 |
| Colours in the texture | 52 | | 114 |

Each model has one texture of at most 256 x 128. Almost all triangles are smooth-shaded. The exports hold no vertex colours, though the converter might drop them. Many models carry a strip of eye frames in the texture.
