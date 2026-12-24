# Turnaround sheet

If the form's folder in `current` already holds `<Form>-Turnaround-v<N>.png`, start from that sheet. [Orphanode's](../../../art/cubbyte/current/Orphanode/Orphanode-Turnaround-v1.png) shows what this brief produces.

A generated drawing of the character from the front, side and back. It settles what the two references hide, before anything is modelled. It is a guess the user approves, so it ranks below both references.

## Who draws it

Use your own image generator if you have one. In T3 Code without one, hand the brief to Codex with `delegate_task` (provider `codex`, its default model, `reasoningEffort` medium). Give absolute paths to both references and to the output file. If neither can generate images, give the user the filled brief to run in ChatGPT, and wait for the file.

## Brief

Fill the brackets from `character.md`. Say what is there. Name only the traits that a generator is likely to change.

```text
Use image generation to draw one character turnaround sheet, and save it as a PNG at [OUTPUT PATH].
Look at both references first.
1. [OFFICIAL ART PATH] decides the design: face, mood, build, markings and accessories.
2. [PS1 CONCEPT PATH] decides how simple it is, and the colours: few large flat facets, blocky paws.

Draw the same character three times in one row on a plain light grey background: front, its left side, back.
- Orthographic, no perspective. Same height, feet on one line, eyes on one line in the front and side views.
- Neutral A-pose: standing straight, arms 45 degrees down and away from the body, hands open and empty, legs slightly apart.
- Look: a PlayStation 1 game model as in Digimon World, about 600 triangles. Limbs have five or six flat sides with hard edges. The outline is made of straight lines with visible corners. No rounded surfaces, no smooth shading, no fine fur.
- Expression: [ONE WORD], as in the official art.
- Build: [HEAD TO BODY RATIO, LIMB THICKNESS, CHEST AND BELLY].
- Must keep: [CLAWS PER HAND AND FOOT, TEETH, MARKINGS WITH THEIR SIDE, ACCESSORIES].
- [CLOTH] hangs straight down at rest. Show how it attaches at the back.
- Leave out held items, ground shadow, text, labels and extra characters.

Look at the result. If the three views disagree with each other or with the official art, correct it once.
Reply with the path and what you could not get right.
```

Draw a held weapon as its own sheet, front and edge-on, from the same references.

## Check it before the user sees it

Hold the sheet beside both references and go through `character.md`:

- Every trait is present, on the right side of the body, with the right count.
- Ears, eyes, shoulders, belt line, knees and feet sit at the same height in all views.
- The silhouette of the front view has the illustration's build, and the face has its mood.

Expect a sheet that is too smooth, with too many facets, and drift towards a cuter, stockier character: a larger head, thicker limbs, a snarl reduced to one tooth, torn cloth with many tiny teeth, and a toe claw missing in profile. Name these in the brief when they matter.

Regenerate up to three times, one correction at a time. Then list what is still wrong and model those parts from the references instead. Cut the sheet into `Front.png`, `Side.png` and `Back.png` at one scale in `references/orthographic`, with the feet on the bottom edge, so they line up as reference images in Blender.
