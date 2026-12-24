# Measurements

Observed values are read from the two references. Inferred values were chosen or solved. All pixels are concept pixels on the 1254 x 1254 canvas.

## Camera

| Value | Result | Kind |
| --- | --- | --- |
| Focal length | 1,904 px, a 36.5 degree view | Inferred, starting from 1,600. The hold-out run gives 1,839 |
| Elevation | 2.8 degrees down | Inferred. The hold-out run gives 2.2 |
| RMS error of the crisp traced corners | 1.34 px over 34 poses | Measured |
| Hidden corners | 15.5 px median over 17 corners held back in a second run, [record](../../validation/holdout-fit.json) | Measured. The held corners are ones another pose also shows. A corner nobody sees can be this far off, more in depth |

Depth is the weak axis. One view fixes where a corner lies on the canvas, and only the shared mirrored shapes limit how far away it is.

## Proportions

Units are body units. One unit covers about 520 px on the older and 508 px on the younger.

| | Older | Younger | Kind |
| --- | --- | --- | --- |
| Height to the ear tips, at rest | 1.80 | 1.55 | Inferred from the solve |
| Younger to older | 1 | .86 | Observed in the concept. The illustration gives about .85 |
| Head width with ears, height | .90, .53 | .64, .50 | Solved, near side observed |
| Muzzle | Long box | Short wedge, open mouth | Observed |
| Shoulder span with both deltoids | 1.13 | .97 | Near side observed |
| Upper arm, forearm, hand, longest side | .46, .54, .39 | .45, .35, .27 | Near arm observed |
| Thigh, shin, foot length | .46, .28, .54 | .41, .25, .45 | Observed from the front only |

## Observed and inferred

| Feature | Observed | Inferred |
| --- | --- | --- |
| Head | Near half, brow edge, muzzle box, one ear front, the rim of the other | Far half is the mirror. Back of the skull |
| Mouth, older | Lip line, tusk, dark wedge | Hooked corner and small teeth come from the illustration. The far corner is plain |
| Mouth, younger | Opening, four fangs, tongue | Hollow, two small teeth and smile corner come from the illustration |
| Torso | Front plates, belt, buckle, near side | Back, hump and the three middle mane blades. The two outer blades on each side end at traced tips |
| Hanging arm | Whole front | Inner side, flat so it does not cover the chest |
| Raised arm | Hand, cuff, part of the forearm | Same blocks as the hanging arm, mirrored. Upper arm posed by search |
| Palms | Dark hollow behind the claws | Heel pad and its colour |
| Legs, feet | Front and one side of each | Back, flat sole |
| Tail | Not shown in either image | Short pointed stub, asked for by the user |

## Crisp corners more than 6 px from their trace

A crisp corner has weight .7 or more.

| Corner | Error | Reason |
| --- | --- | --- |
| Older head T+ | 10.0 px | Muzzle top edge. The head template is symmetric and the concept's bridge leans to the near side. The model moves the corner onto its trace afterwards |
| Younger forearm L a1 | 7.5 px | Elbow of the raised arm, half behind the chest. The forearm block is shared with the hanging arm |
| Older digits L l2 | 6.7 px | Three equal claws share one row. The concept paints the middle claw wider |
| Older foot L fo0, R3 | 6.2, 7.0 px | Same shared template, so the left foot misses in its own places. This reason is inferred |
| Older foot R R4 | 6.6 px | Both feet share one template, and this foot is painted slightly shorter than the other |

Corners below weight .7 with larger errors: older ear E4 19.4, younger ear E4 19.2, older forearm a1 21.5, digits br 13.3, chest n1 11.1, foot fi0 10.5 and 9.4, younger foot G4 10.5. Each is covered by another part or sits in shadow in the concept.

## Corrected after the first solve

Digits br, foot a1 and b2, ear E4, the ankle weights and the background tolerance (16 to 11). Every corrected corner had been read from the wrong limb or from a shadow edge. The first scored round came after these corrections.

## Moved after the solve

| Change | Why it was needed |
| --- | --- |
| Raised palms turned 32 and 65 degrees | The solve left their roll free. A search in `blender/fit/fist.py` chose the roll that puts the claw row over the inner face |
| Hanging forearm and hand moved .09 units toward the camera along the sight line, and scaled to match | One picture cannot fix depth. The concept draws the forearm over the shoulder block, which shows the order |
| Two raised cuff corners per bear pulled inside the concept outline | The solve had placed corners nobody sees outside the silhouette |
