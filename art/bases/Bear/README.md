# Bear base body

A plain upright bear with a big head, a thin torso, thin limbs and big paws. Copy `Bear.blend` and reshape it. The .blend is the source, there is no build script.

![Eight views](Sheet.png)

- **Source:** the younger bear of Cubbyte 11. The rig hierarchy and the bone names come from it. The torso, arms and legs were rebuilt from even rings. The muzzle, ears, paws and feet are plain copies of [Orphanode 02](../../cubbyte/current/Orphanode/02-rigged/Orphanode/), and so is the front of the face, with a softer brow and wider cheeks. The crown and the back of the skull are new, because Orphanode's hood hides them.
- **Triangles:** 1,022 with the mirror applied. The two hands take 360 of them. Every part is closed, claws included.
- **Hands:** three fingers and an opposable thumb, four claws each. The feet have three claws. There is no gripping paw yet. Orphanode's fist is shaped around its own scythe, so copy it only for a pole of that size and angle.
- **Suits:** Orphanode and Bearchive. Bearrate's build needs wider shoulders and thicker limbs.

`Body` is the left half with a live mirror modifier. It faces -Y with the feet on z = 0, in an A-pose. Every part is a closed shell seated in its neighbour.

- **Select a part** by its vertex group: `Part Head`, `Part Muzzle`, `Part Nose`, `Part Ear.L`, `Part Torso`, `Part Arm.L`, `Part Hand.L`, `Part Digits.L`, `Part HandClaws.L`, `Part Leg.L`, `Part Foot.L`, `Part FootClaws.L`. These groups have no bone. Delete them before export.
- **Bones** in `Rig`: Root, Pelvis, Spine, Chest, Neck, Head, and with `.L` and `.R` UpperArm, Forearm, Hand, Fingers, Thigh, Shin, Foot. Fingers moves the three fingers. The thumb follows the Hand.

Move the bones together with the rings when a limb changes length.

Checked on a copy: 60 degrees at the elbows, wrists, knees and head leaves no gap. Wider shoulders, shorter legs and a head 20% larger each took one edit and stayed clean.
