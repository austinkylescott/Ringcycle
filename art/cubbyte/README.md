# Cubbyte family

Open **current** and choose a form. Each folder pairs the official illustration with its matching PS1 concept render. The model preview shows what the actual Blender geometry looks like.

| Form | Official art v2 | PS1 concept v2 |
| --- | --- | --- |
| Cubbyte | ![Cubbyte illustration](current/Cubbyte/Cubbyte-Official-Art-v2.png) | ![Cubbyte concept](current/Cubbyte/Cubbyte-PS1-v2.png) |
| Bearrate | ![Bearrate illustration](current/Bearrate/Bearrate-Official-Art-v2.png) | ![Bearrate concept](current/Bearrate/Bearrate-PS1-v2.png) |
| Bearchive | ![Bearchive illustration](current/Bearchive/Bearchive-Official-Art-v2.png) | ![Bearchive concept](current/Bearchive/Bearchive-PS1-v2.png) |
| Orphanode | ![Orphanode illustration](current/Orphanode/Orphanode-Official-Art-v2.png) | ![Orphanode concept](current/Orphanode/Orphanode-PS1-v2.png) |
| Logibear | ![Logibear illustration](current/Logibear/Logibear-Official-Art-v2.png) | ![Logibear concept](current/Logibear/Logibear-PS1-v2.png) |

## Current Cubbyte model

![Cubbyte official art v2, PS1 concept v2 and Blender render 04](current/Cubbyte/Cubbyte-Comparison.png)

[Blender 04](current/Cubbyte/04-blender/source/Cubbyte_04.blend) · [Godot GLB](current/Cubbyte/04-blender/Cubbyte_04.glb) · [Left view](current/Cubbyte/04-blender/source/Cubbyte_04-left.png) · [Alternate angle](current/Cubbyte/04-blender/source/Cubbyte_04-angle.png)

![Cubbyte model 04](current/Cubbyte/04-blender/source/Cubbyte_04.png)

Only Cubbyte has a 3D model so far. The two brothers share one root. This version is posed and unrigged.

## Version history

Illustration, concept and model numbers advance independently. Both PS1 passes used official art v2. All Cubbyte model files use the v2 PS1 reference.

| Folder | Contents |
| --- | --- |
| [Sprites](sprites/Family.png) | Original pixel art and family sheet |
| [Official art v1](archive/official-art-v1/) | First illustrations, before the PS1 concepts |
| [PS1 v1](archive/ps1-v1/) | First concepts based on official art v2. The second pass corrected claws on Cubbyte, Bearchive and Orphanode. Bearrate and Logibear stayed the same. |
| [01 Blender](archive/models/01-blender/) and [01 Pocket](archive/models/01-pocket/) | Parallel A-pose prototypes, including the picoCAD 2 project in Pocket's source folder |
| [02 Refined](archive/models/02-refined/) | First textured and posed Blender model |
| [03 Blender](archive/models/03-blender/) | Revised muzzle, shoulders, pose and shading |
| [04 Blender](current/Cubbyte/04-blender/) | Rebuilt geometry with the v2 PS1 concept embedded as a UV texture. The front view is the closest match. The sides and back are inferred. |

Keep one current set per form. When replacing a model, move its whole numbered folder to the archive so the GLB, Blender source, atlas and previews stay together. Godot skips the archive and model source folders.
