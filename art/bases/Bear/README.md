# Bear base body

A plain upright bear with a big head, a thin torso, thin limbs and big paws. Copy `Bear.blend` and reshape it. The .blend is the source, there is no build script.

![Eight views](Sheet.png)

- **Source:** the younger bear of Cubbyte 11. The rig hierarchy and the bone names come from it. The mesh was rebuilt from even rings.
- **Triangles:** 648 with the mirror applied. That is 48 over the 600 target, all of it in the hidden bases of the claws, which keep every part closed.
- **Suits:** Orphanode and Bearchive. Bearrate's build needs wider shoulders and thicker limbs.

`Body` is the left half with a live mirror modifier. It faces -Y with the feet on z = 0, in an A-pose. Every part is a closed shell seated in its neighbour.

- **Select a part** by its vertex group: `Part Head`, `Part Muzzle`, `Part Nose`, `Part Ear.L`, `Part Torso`, `Part Arm.L`, `Part Hand.L`, `Part HandClaws.L`, `Part Leg.L`, `Part Foot.L`, `Part FootClaws.L`. These groups have no bone. Delete them before export.
- **Bones** in `Rig`: Root, Pelvis, Spine, Chest, Neck, Head, and with `.L` and `.R` UpperArm, Forearm, Hand, Thigh, Shin, Foot.

Move the bones together with the rings when a limb changes length.

Checked on a copy: 60 degrees at the elbows, wrists, knees and neck leaves no gap. Wider shoulders, shorter legs and a head 20% larger each took one edit and stayed clean.
