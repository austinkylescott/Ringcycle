# Cubbyte · 09 / muzzle revision

[Open Blender source](blender/Cubbyte.blend) · [Binary glTF](godot/Cubbyte.glb) · [Turntable](validation/turntable/Spin.mp4) · [Direct comparison](validation/comparisons/Direct.png) · [Pose tests](validation/Poses.png)

![Illustration, concept and modeled pair](validation/comparisons/Triptych.png)

## Muzzle revision

[Compare the muzzles](validation/comparisons/Muzzles.png) · [Compare the heads](validation/comparisons/Heads.png)

Each row shows identical crops of 08, the PS1 concept and 09. The younger brother appears first in the muzzle comparison. The eyes, rest pose, rig and pose keys are unchanged.

The muzzle uses seven horizontal sections with a curved smile, fuller cheeks and a receding chin. The older brother has a deeper snout. The younger brother has a shorter profile and a higher nose. The bevel follows the slope of the upper muzzle. Custom normals soften the transition between facets on the cream and black surfaces under moving lights. The fang and mouth are atlas details.

The new geometry adds 100 triangles per brother. The noses remain matte under the studio lights and the older brother’s smile projects slightly farther to the right than in the concept.

## Inspect

Open [the standalone project](godot/project.godot) in Godot 4.8 and run the main scene. Drag to orbit, scroll to zoom, select a pose or play the sequence for each brother, and adjust the two light sliders. The parent .gdignore isolates this package from Ringcycle. Copy just the GLB to an imported game folder for integration. No gameplay scene was changed.

Blender opens on frame 1 in a symmetrical A-pose. Enable overlays to see the rigs. The packed images and editable PNGs match at delivery. The timeline uses 24 fps with markers every 12 frames.

| Frame | Pose |
|---|---|
| 1 | Rest |
| 13 / 25 | PS1 / illustration study |
| 37 / 49 | Head turns |
| 61 / 73 | Look up / down |
| 85 / 97 / 109 | Raise / reach / elbow flex |
| 121 / 133 / 145 | Stride / crouch / guard |
| 157 | Exaggerated overhead stretch |

## Construction

| Brother | Triangles | Bones | Material | Atlas |
|---|---:|---:|---|---|
| Older | 2,268 | 18 | Older | 256 × 256 |
| Younger | 2,272 | 18 | Younger | 256 × 256 |

The additional geometry preserves the round pendant, recessed ears and bending loops. Each skin is a triangulated mesh with closed articulated sections. The arms run continuously through the elbows into the hands. The legs run through the knees. Shoulder and hip roots tuck into the torso and the ankles into the boots. Those sockets intentionally overlap. Claws are rigid to the corresponding hand or foot. The collar and ring follow the chest. Each Cubbyte child has Root → Pelvis → Spine → Chest → Neck → Head with paired UpperArm → Forearm → Hand and Thigh → Shin → Foot branches.

The two opaque Principled materials use original sRGB albedo, roughness 0.86 and closest sampling. The skull uses separate UV regions for each eye and the muzzle. The bib occupies the front torso panel. Plain surfaces share tiled color patches. UVs deliberately overlap and texel density favors the face. [Checkers](validation/uv-checker/Front.png) show compression near the poles and small trim. [Alternate atlas files](blender/textures/) replace the complete albedo for Blink, Happy, Closed, Angry and Hurt. These swaps are optional and external. Only the open faces ship inside the GLB.

## Validation and limits

Built in Blender 5.3.1. Exported as binary glTF 2.0, Y up, sampled scene animations, embedded PNGs, no studio objects. Two clips named Older and Younger contain pose studies with interpolated transitions. Godot 4.8 stable imported both skins and all parent chains. The viewer filters each imported clip to its own branch before assigning separate players. Keep that filtering when reusing the viewer logic. The verification run advanced each player and checked that the other head stayed fixed. See [key light](validation/Godot32.png) and [reverse light](validation/Godot-110.png).

[Views](validation/Views.png) · [Clay](validation/Clay.png) · [Wire](validation/wireframe/Front.png) · [Atlases](validation/Atlases.png) · [Measurements](references/construction/measurements.md)

Cycles renders use a plain navy background. The comparison uses a shallow elevated orthographic camera, closer pair spacing and the original 1254 px canvas. The older brother still shows more of the far eye and the muzzle planes are sharper. The younger forelock projects farther sideways and appears thinner in profile. The mouth and fang remain painted. The feet and hand spacing differ, particularly in the [illustration pose](validation/comparisons/Illustration.png). Godot's direct light produces brighter whites. Rear anatomy is inferred. The generated sheets combine turnaround and construction views and are reference only.

The saved mesh passed closed-edge checks. The BVH check sampled all 157 frames for self-crossing within each part, isolated parts and loss of 18 required limb and claw contacts per brother plus six cranial contacts on the older brother and five on the younger. It does not certify collision clearance between different parts. Close poses can overlap the collar or cheeks. The overhead stress key translates elbow and wrist joints to clear the oversized heads. Use Raise for a normal reach. The sequence has no foot locking, combat timing or locomotion loop. Review contact and foot placement in final gameplay animation before shipping.

## Rebuild

Use Blender background mode with -P blender/build.py from this folder. This regenerates the source, GLB and renders. Add -- --spin for the video. Run blender/check.py against the saved blend in background mode for contact checks and run blender/proofs.py with Python for comparison sheets. The scripts use Pillow and imageio-ffmpeg installed in the system temporary directory under cubtools, Windows Arial for proof labels, and OptiX for renders. To rerender only the spin, open the saved file in background mode with -P blender/spin.py -- --spin. In the standalone Godot project run with -- --verify to repeat the playback check and capture both lights.

[Earlier models and references](../../../../archive/) remain in the family archive, including 05 through 08 with their validation images.
