# Base body

A plain, rigged, untextured body that later characters are reshaped from. Characters only differ in what is moved, so the joints, loops, rig, head and paws are solved once.

The head sets the quality of every character made from it. The first `Bear` had a box for a skull and a peg for a muzzle, and both characters reshaped from it were sent back for that. It now has Orphanode's head, paws and feet. When a character's approved head, paw or foot is better than the base's, put a plain copy of it in the base.

Keep each in `art/bases/<Name>/` with `<Name>.blend`, a grey `Sheet.png`, a `README.md` and an empty `.gdignore`.

## Make one

1. Copy the current model with the closest build into the new folder and open the copy. For an upright bear, look at both Cubbyte 11 bodies and Bearrate's younger bear, and take the one with the cleanest arms, legs and joints.
2. Keep one body. Remove the clothes, accessories, hair, markings, teeth, textures and animation.
3. Clean what is left. Bearrate was solved from picture corners, so its limbs carry stray creases and uneven rings. Give each limb segment five or six sides, with one ring at each end and one at its widest. Merge slivers. Make left and right exact mirrors.
4. Build a head that reads as the animal in grey, with cheeks, a brow and a muzzle that grows out of them.
5. Give each hand a palm block, three fingers and an opposable thumb, with a claw on each. The user asked for this on Orphanode, whose art shows three claws. Make each foot one block with three claws. Keep an open paw, and add a gripping paw when one exists that is not shaped around a single prop.
6. Name every part's vertex group `Part <Name>`, such as `Part Muzzle` or `Part Ear.L`, since the lock and target tools read them. Name deform groups after their bones. Keep one armature in an A-pose, facing -Y, with the feet on z = 0.
7. Leave the mirror modifier live on the body.

Aim for 400 to 600 triangles without the hands. Separate fingers add about 180 a hand. The character spends the rest.

## Check it

- The grey sheet looks like one clean, plain body from all eight views, and a stranger names the animal from the head alone.
- Bending each elbow, knee, wrist and neck by 60 degrees leaves no gap.
- Widening the shoulders, shortening the legs and enlarging the head each take one short edit and stay clean. This is the point of the base, so test it on a copy.

The README names the source model, the triangle count, the bone names, and which builds it suits. It is internal, so it needs no gate. Show it with the first grey model made from it.
