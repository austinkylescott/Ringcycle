# Character model

Starts one form in a new thread, in its own worktree off `main`. Look at both references enlarged, fill every bracket, and delete the lines that do not apply.

```text
/pstack:poteto-mode

Goal: a rigged [FORM] model for Godot that is unmistakably the character in its official art, built as simply as its PS1 concept, and sound from every side. It should look like a Digimon in Digimon World 1 or Digital Card Battle.

Read .agents/skills/concept-to-model/SKILL.md in full and follow it for the form [FORM] with baseline "[new, or the current numbered folder]". It is the method, and its seven steps are your todo list in place of a poteto playbook.

Check first that docs/agents/blender-live.md, [BASE BODY FOLDER] and [NEWEST FINISHED PACKAGE] exist, and that you have the mcp__blender__ tools. If not, stop and tell me.

Where the skill and poteto mode disagree, the skill wins:
- Stop at Gate 1 (turnaround), Gate 2 (grey model) and Gate 3 (painted model). End your turn there and wait for my answer. "Never block on the human" does not apply at a gate. Between gates, do not ask me anything.
- Look, model and judge yourself in this thread. Delegate only the turnaround drawing and the one review before Gate 2, both to codex gpt-6.3-astra at medium.
- Three rounds per part at most. Fix the flaws you can see before the gate. List only those that survived three rounds or need my choice. My eye decides, not a score.

Turnaround: there is none yet. Draw one sheet per body, plus [HELD PROP] front and edge-on. Settle what the references hide: [HIDDEN PARTS].

The official art decides design and colour. The concept decides only how simply each part is built. Left and right below are the character's own.

[BODY NAME]:
- Mood: [ONE WORD]. [ONE SENTENCE ON HOW IT COMES ACROSS]
- Build: [HEAD, TORSO, LIMBS, PAWS]. Closest to [EXISTING MODEL]'s build.
- Colour and markings: [FUR, MARKINGS AND THEIR SIDE]
- Pose and gear: [WHAT EACH HAND DOES, WHAT IS WORN AND ON WHICH SIDE]
- Hands and feet: [DIGITS OR ONE BLOCK], [CLAW COUNT] claws on each, from every side.
- Where the two images disagree: [WHAT DIFFERS, AND WHICH ONE TO FOLLOW]

[HELD PROPS] are separate objects that can be taken out of the hand. [WORN ITEMS] stay on the body. Leave out [DETAILS TOO SMALL TO BUILD].

Start from [BASE BODY FOLDER]. It needs [CHANGES TO THE BUILD]. Leave the base itself unchanged.

Watch for:
- Plan a rest pose that keeps held props clear of the body and the floor. Check the frames between the key poses too.
- Before Gate 3, look at the model in Godot at the preview light and in the combat sandbox scene. Pale parts must stay distinct in both. Do not change the sandbox. If its light is the problem, show me.

Boundaries:
- Leave current/ and archive/ untouched. The turnaround stays in the package too. Do not promote. I decide that.
- I may move things in the Blender window. Read the scene before each edit and keep my changes.
- Commit the package once, at the handoff. Fixes to the skill or scripts get their own small commits, with a test for scripts.
- At the handoff, open a draft PR against main.

At every gate, lead with the images, embed the spin video from Gate 2 on, and ask one question. Keep it short.
```

## Filling it

- **The body section matters most.** Leave out what the skill already says.
- **Approved turnaround:** replace the turnaround paragraph with its path and the points where the official art overrules it. Remove Gate 1 and the turnaround drawing from the lines above it.
- **Colours from the concept:** say so in place of "design and colour". The skill uses the concept's colours unless told otherwise.
- **Two bodies:** repeat the body section for each. Ask for two independent rigs beneath one root, as in Bearrate 01, and for both bodies to be shown together at each gate. Give their relative height.
- **Base body:** `art/bases/Bear` suits upright bears. Wider builds such as Bearrate's need broader shoulders and thicker limbs. Logibear needs its own.
- **No base body fits:** replace that paragraph with "Make art/bases/[NAME] first, as BASE-BODY.md describes. Keep it plain, commit it on its own, and show it to me with Gate 2." Drop the base from the opening check.
