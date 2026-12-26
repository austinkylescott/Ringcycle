# Target

A drawing of the finished model: PS1 build, official design, final colours, from every side that matters. It is where the two references become one, so it has to be right before anything is modelled. Redrawing costs minutes. A wrong head found after painting costs the head, the paint and the poses.

If the form's folder in `current` already holds `<Form>-Turnaround-v<N>.png`, give it to the generator as a third reference. [Orphanode's](../../../art/cubbyte/current/Orphanode/Orphanode-Turnaround-v1.png) shows the right amount of facets and painted shading.

## Who draws it

Use your own image generator if you have one. In T3 Code without one, hand the brief to Codex with `delegate_task` (provider `codex`, its default model, `reasoningEffort` medium). Give absolute paths to the references and to the output files. If neither can generate images, give the user the filled brief to run in ChatGPT, and wait for the files.

## Brief

Fill the brackets from `character.md`. Say what is there. Name only the traits that a generator is likely to change.

```text
Use image generation to draw two sheets of one character, and save them as PNGs at [BODY SHEET PATH] and [HEAD SHEET PATH].
Look at the references first.
1. [OFFICIAL ART PATH] decides the design: face, mood, build, markings, accessories and colours.
2. [PS1 CONCEPT PATH] decides how simple it is, and how it is shaded: few large flat facets, blocky paws, soft painted light and shadow.

Body sheet: the same character four times in one row, front, its left side, back, and front three-quarter turned 40 degrees so its left side shows.
Head sheet: only the head, with its [HOOD, HAIR] and without neck or shoulders, three times in one row, large: front, its left side, and the same three-quarter view. It is the same head as on the body sheet, after that sheet is right.
- Plain flat magenta background, #ff00ff. No ground, shadow on the ground, text, labels or extra characters.
- Orthographic, no perspective, seen at eye level in every view. Same height, feet on one line, eyes on one line in the front and side views. Clear space between the figures.
- Neutral A-pose: standing straight, arms 45 degrees down and away from the body, hands open and empty, legs slightly apart.
- Look: a PlayStation 1 game model as in Digimon World, about 600 triangles. Limbs have five or six flat sides with hard edges. The outline is made of straight lines with visible corners. No rounded surfaces and no fine fur.
- Shading: painted into the texture. Top planes light, undersides and joints dark, darkest under the chin and where parts overlap. Large pixels.
- Colours: [HEX PER AREA, FROM THE OFFICIAL ART].
- Expression: [ONE WORD], as in the official art. [WHAT MAKES IT: LIDS, BROW, MOUTH LINE].
- Build: [HEAD TO BODY RATIO, LIMB THICKNESS, CHEST AND BELLY].
- Must keep: [CLAWS PER HAND AND FOOT, TEETH, MARKINGS WITH THEIR SIDE, ACCESSORIES].
- [CLOTH] hangs straight down at rest. Show how it attaches at the back.

Look at the result. If the views disagree with each other or with the official art, correct it.
Reply with the paths and what you could not get right.
```

Draw a held prop as its own sheet, front and edge-on, from the same references.

## Check it before the user sees it

Hold both sheets beside the references and go through `character.md`:

- Every trait is present, on the right side of the body, with the right count.
- Ears, eyes, shoulders, belt line, knees and feet sit at the same height in all views, and the head is the same head on both sheets.
- The front view has the illustration's build, and the face has its mood.
- It looks like something that could be built from about 600 triangles.

Expect too many facets and smooth surfaces, and drift towards a cuter, stockier character: a larger head, thicker limbs, a snarl reduced to one tooth, torn cloth with many tiny teeth, and a toe claw missing in profile. Name these in the brief when they matter.

Correct one thing at a time until the list holds. If five tries do not get there, show the user the best two with what is wrong in each.

## When the views will not agree

One-sided markings, big props and unusual builds come out different in every view, and more redrawing does not settle them. After two rounds, build a rough guide in Blender: the big masses with flat colours, and every marking placed once. Render it from every side the target needs, on magenta, and have the generator paint over those pictures without moving an outline or a marking. Logibear's package keeps such a brief, `references/construction/target-brief-v3.md`, for its two halves, gold band and ring. The guide also gives the model its first measurements.

## Cut and pin it

Cut the approved sheets into `references/target`, one figure per file, at the sheet's own resolution: `Front.png`, `Side.png`, `Back.png`, `ThreeQuarter.png`, `HeadFront.png`, `HeadSide.png`, `HeadThreeQuarter.png`. A form with two bodies gets one folder per body, such as `references/target/Archer/Front.png`. Keep the whole sheets in `references/construction`. Then run `python scripts/character_pass.py pin-target PACKAGE`. If the user later approves a change to the target, replace the pictures and pin again.
