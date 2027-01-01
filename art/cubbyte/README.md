# Cubbyte family

Open **current** and choose a form. The official illustration is the only reference for new models. The family starts again with [the new workflow](../../docs/agents/character-modeling.md). Cubbyte and Bearrate have a current model so far.

| Form | Official art v2 | Current model | Last archived model |
| --- | --- | --- | --- |
| Cubbyte | ![Cubbyte illustration](current/Cubbyte/Cubbyte-Official-Art-v2.png) | [14](current/Cubbyte/14-rigged/Cubbyte/) | [13](archive/models/Cubbyte/13-rigged/Cubbyte/) |
| Bearrate | ![Bearrate illustration](current/Bearrate/Bearrate-Official-Art-v2.png) | [02](current/Bearrate/02-rigged/Bearrate/) | [01](archive/models/Bearrate/01-rigged/Bearrate/) |
| Bearchive | ![Bearchive illustration](current/Bearchive/Bearchive-Official-Art-v2.png) | None yet | [01](archive/models/Bearchive/01-rigged/Bearchive/) |
| Orphanode | ![Orphanode illustration](current/Orphanode/Orphanode-Official-Art-v2.png) | None yet | [02](archive/models/Orphanode/02-rigged/Orphanode/) |
| Logibear | ![Logibear illustration](current/Logibear/Logibear-Official-Art-v2.png) | None yet | [01](archive/models/Logibear/01-rigged/Logibear/) |

## Current Cubbyte model

![Official art and Cubbyte 14](current/Cubbyte/14-rigged/Cubbyte/validation/Illustration.png)

Two cubs on two rigs, with four eye frames each and a clip of eight test poses. Walk, attack and hurt clips do not exist yet. New clips should keep the chins up, since a level head looks stern from the game camera. See the [README](current/Cubbyte/14-rigged/Cubbyte/README.md), the [pose sheet](current/Cubbyte/14-rigged/Cubbyte/validation/Poses.png) and the [spin video](current/Cubbyte/14-rigged/Cubbyte/validation/Spin.mp4).

## Current Bearrate model

![Official art and Bearrate 02](current/Bearrate/02-rigged/Bearrate/validation/Illustration.png)

Two bears on two rigs, with four eye frames each and a clip of eight test poses. Walk, attack and hurt clips do not exist yet. See the [README](current/Bearrate/02-rigged/Bearrate/README.md), the [pose sheet](current/Bearrate/02-rigged/Bearrate/validation/Poses.png) and the [spin video](current/Bearrate/02-rigged/Bearrate/validation/Spin.mp4).

## Version history

Illustration and model numbers advance independently. New models count on from the archive. Everything up to Cubbyte 11, Bearrate 01, Bearchive 01, Orphanode 02 and Logibear 01 was built from PS1 concept renders, which are no longer used.

| Folder | Contents |
| --- | --- |
| [Sprites](sprites/Family.png) | Original pixel art and family sheet |
| [Official art v1](archive/official-art-v1/) | First illustrations, before the PS1 concepts |
| [PS1 v1](archive/ps1-v1/) | First concepts based on official art v2. The second pass corrected claws on Cubbyte, Bearchive and Orphanode. Bearrate and Logibear stayed the same. |
| [PS1 v2](archive/ps1-v2/) | Last concept renders, and the Orphanode turnaround |
| [Base bear](archive/bases/Bear/) | Plain body the later models started from |
| [01 Blender](archive/models/01-blender/) and [01 Pocket](archive/models/01-pocket/) | Parallel A-pose prototypes, including the picoCAD 2 project in Pocket's source folder |
| [02 Refined](archive/models/02-refined/) | First textured and posed Blender model |
| [03 Blender](archive/models/03-blender/) | Revised muzzle, shoulders, pose and shading |
| [04 Blender](archive/models/04-blender/) | Rebuilt geometry with the v2 PS1 concept embedded as a UV texture. The front view is the closest match. The sides and back are inferred. |
| [05 Rigged](archive/models/05-rigged/Cubbyte/) | First independent rigs and original atlases, before the 06 head and expression pass. |
| [06 Rigged](archive/models/06-rigged/Cubbyte/) | Alternate head proportions and separately painted pupils. |
| [07 Rigged](archive/models/07-rigged/Cubbyte/) | Revised muzzle, cheek points and lightning forelock with the 05 eyes. |
| [08 Rigged](archive/models/08-rigged/Cubbyte/) | Independent eye UVs and revised gaze. |
| [09 Rigged](archive/models/09-rigged/Cubbyte/) | Rebuilt the muzzle and nose before the hand revision. |
| [10 Rigged](archive/models/Cubbyte/10-rigged/Cubbyte/) | Connected fingers with dark grooves. Last version before the heads, muzzles, hands and feet were rebuilt from the PS1 concept. |
| [11 Rigged](archive/models/Cubbyte/11-rigged/Cubbyte/) | Last Cubbyte of the old workflow. |
| [12 Rigged](archive/models/Cubbyte/12-rigged/Cubbyte/) | First Cubbyte built from the official art. Last version with round mitts, before the flat hands and solid claws. |
| [13 Rigged](archive/models/Cubbyte/13-rigged/Cubbyte/) | Flat hands and solid claws. Last version before the heads, faces and poses were measured against the official art. |
| [Orphanode 01 Rigged](archive/models/Orphanode/01-rigged/Orphanode/) | First Orphanode model. Last version before the head, hands, body and paint were rebuilt from an approved target sheet. |
| [Orphanode 02 Rigged](archive/models/Orphanode/02-rigged/Orphanode/) | One rig, removable scythe. |
| [Bearrate 01 Rigged](archive/models/Bearrate/01-rigged/Bearrate/) | Two rigs. |
| [Bearchive 01 Rigged](archive/models/Bearchive/01-rigged/Bearchive/) | Two rigs, removable bow and flask. |
| [Logibear 01 Rigged](archive/models/Logibear/01-rigged/Logibear/) | One rig, the ring on its own bone. The user set the red seal on the sole. |

Keep one current set per form. When replacing a model, move its whole numbered folder to the archive so the GLB, Blender source, atlas and previews stay together. Godot skips the archive and model source folders.
