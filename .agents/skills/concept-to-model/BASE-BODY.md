# Base body

A plain, rigged, untextured body that later characters are reshaped from. Characters only differ in what is moved, so the joints, loops and rig are solved once.

Keep each in `art/bases/<Name>/` with `<Name>.blend`, a grey `Sheet.png`, a `README.md` and an empty `.gdignore`.

## Make one

1. Copy the current model with the closest build into the new folder and open the copy. For an upright bear, look at both Cubbyte 11 bodies and Bearrate's younger bear, and take the one with the cleanest arms, legs and joints.
2. Keep one body. Remove the clothes, accessories, hair, markings, teeth, textures and animation.
3. Clean what is left. Bearrate was solved from picture corners, so its limbs carry stray creases and uneven rings. Give each limb segment five or six sides, with one ring at each end and one at its widest. Merge slivers. Make left and right exact mirrors.
4. Simplify each paw to one block with three pyramid claws, and each foot likewise.
5. Name every part and vertex group plainly, such as `UpperArm.L`. Keep one armature in an A-pose, facing -Y, with the feet on z = 0.
6. Leave the mirror modifier live on the body.

Aim for 400 to 600 triangles. The character spends the rest.

## Check it

- The grey sheet looks like one clean, plain body from all eight views.
- Bending each elbow, knee, wrist and neck by 60 degrees leaves no gap.
- Widening the shoulders, shortening the legs and enlarging the head each take one short edit and stay clean. This is the point of the base, so test it on a copy.

The README names the source model, the triangle count, the bone names, and which builds it suits. It is internal, so it needs no gate. Show it with the first grey model made from it.
