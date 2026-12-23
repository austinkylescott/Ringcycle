# Construction notes

Everything here is measured on the PS1 concept (`references/ps1-concept`, 1254 x 1254 px). The annotated sheets are
`Study-*.png` in this folder. Raw numbers are in `blender/fit/fit.json`, `parts.json`, `marks.json`,
`validation/measurements.json` and `validation/landmarks.json`.

## Camera, scale and pose (solved)

One perspective camera, one symmetric head per brother and one mirrored hand, foot and shin per brother were solved
together from the traced corners (`fit/landmarks.py`, `fit/solve.py`).

| Quantity | Value | Confidence |
| --- | --- | --- |
| Focal length | 2171 px, 32.2 degree view | Low. Runs settled between 20 and 34 degrees, and an orthographic fit is almost as good (5.45 against 5.37 px) |
| Camera elevation | 7.5 degrees above level | Fair |
| Corner error before snapping | 5.5 px RMS overall; Older head 5.5, Younger head 2.1 | Measured |
| Key light | About 51 degrees up, almost frontal | Fair. Fitted from shading, r = .60 to .72 |

After the solve each traced corner is moved in the image plane onto its traced pixel, by at most .03 units. The
5.5 and 2.1 px figures show how well a symmetric head can fit the corners. The near-zero corner errors after snapping are
a fit residual and prove nothing by themselves.

**Hidden corners.** `scripts/concept_fit.py` repeated the solve from `fit/trace.json` six times, each time hiding 15% of the
corners that a second view still shows, 90 in all. Median miss: 8 px overall, 4 px for feet, 9 px for hands, 24 px for the older head
(10 corners), 12 px for the younger head (5) and 45 px for shins (6). That solver has fewer shape rules than `fit/solve.py`, so
it is a cautious estimate. It shows that one picture leaves real freedom, mostly in depth and in the heads' far sides.

## Observed in the concept

- **Skull:** few, large planes. A flat crown edge runs ear to ear, a brow corner sits above the eye, the temple drops
  straight to a cheek corner, and a single cheek tuft leaves the jaw line. Shading is smooth inside each plane group.
- **Muzzle:** not stacked rings. A flat bridge ends at the top edge of the nose. The sides run back in a few long
  facets to an almost vertical edge at the cheek. The lip plane folds under to one chin point. The cream continues
  as paint onto the cheek, with a stepped texel edge.
- **Nose:** a flat-topped trapezoid block level with the bridge, with one soft highlight.
- **Mouth:** flat paint. Its edge steps in texels and no facet edge or parallax follows it.
- **Paws:** one bear-paw volume with an eight-corner outline. Three claws leave the lower front face. There are no finger grooves.
- **Feet:** a wedge, narrow at the ankle and wide at the toes, with three pyramid claws filling the front edge down to the ground.
- **Texture:** head texels are about 6 px and body texels about 12 px. Marking edges use partial-coverage texels.

## Inferred

- Depth of every part, from bilateral symmetry and the second view given by the other hand or foot.
- The back of the head and ears, palms, soles, heels and the far side of the crest and bolt. The concept never shows them.
- Lean and thickness of the younger brother's bolt.
- One hand and one foot design per brother. Sharing test, RMS px (`validation/share-test.txt`): the same hand on both
  brothers 5.6, one per brother 3.0 (used), one per side 3.1; feet 4.6, 3.8 (used), 3.7. A free mesh per limb fits to
  .2 to .6 px but has too few observations to mean anything.

## Version 10 against the concept

Mean corner displacement in the delivered version 10 render, px:

| | Head | Claw tips, hands | Claw tips, feet |
| --- | --- | --- | --- |
| Older | 25.7 | 27.4 | 24.2 |
| Younger | 20.2 | 26.3 | 23.4 |

| Discrepancy | Older | Younger |
| --- | --- | --- |
| Nose line tilt | 6.4 degrees | 5.2 degrees |
| Jaw line, tuft to chin | 1.5 degrees | 5.6 degrees |
| Ear top edge | 9.2 degrees | 3.0 degrees |
| Muzzle back edge | 4.0 degrees | 7.8 degrees |
| Largest single corner | Far ear, 73 px | Left hand claw, 50 px |

Structural differences: ringed, rounded skull and muzzle; soft pill nose; fingers split by dark grooves; claw bases that
end in a point; narrow, rounded feet; bolt modelled down to its tip where the concept paints the tip on the forehead.

Posing version 10's own parts with the solved camera and pose separates pose from shape. Silhouette overlap for the
older head only moves from .859 to .866, hands .786 to .836 and feet .777 to .880. For the younger brother the head
goes from .848 to .910, hands .635 to .713 and feet .798 to .870. Most of the error was shape.

## Uncertainty

Traced corners are good to about 1 to 2 px on silhouettes and 3 to 5 px inside the head, where shading is smooth.
The concept is an image, not a render of a known mesh, so its two views of a part need not agree exactly. The 3 to
6 px that shared, mirrored parts cannot explain may be that inconsistency, tracing error or real asymmetry. The data cannot tell which.
