# Character model

Starts one form in a new thread, in its own worktree off `main`. Look at both references enlarged, fill every bracket, and delete the lines that do not apply.

```text
/pstack:poteto-mode

Goal: a rigged [FORM] model for Godot that is unmistakably the character in its official art, built as simply as its PS1 concept, and sound from every side. It should look like a Digimon in Digimon World 1 or Digital Card Battle.

Read .agents/skills/concept-to-model/SKILL.md in full and follow it for the form [FORM] with baseline "[new, or the current numbered folder]". It is the method, and its eight steps are your todo list in place of a poteto playbook.

Check first that scripts/character_lock.py, docs/agents/blender-live.md, [BASE BODY FOLDER] and [NEWEST FINISHED PACKAGE] exist, and that you have the mcp__blender__ tools. If not, stop and tell me.

Where the skill and poteto mode disagree, the skill wins:
- Stop at Gate 1 (target sheets), Gate 2 (head), Gate 3 (grey body) and Gate 4 (painted model). End your turn there and wait for my answer. "Never block on the human" does not apply at a gate. Between gates, do not ask me anything.
- Look, model and judge yourself in this thread. Delegate only the target drawing and the reviews before Gates 2, 3 and 4, all to codex gpt-6.3-astra at medium, with a new reviewer each time.
- Bring me no major flaw you already know about. After three failed rounds, rebuild the part two ways and keep the better one. My eye decides, not a score.

Target: there is none yet. Draw a body sheet and a head sheet per body, plus [HELD PROP] front and edge-on. Settle what the references hide: [HIDDEN PARTS].

In the target, the official art decides design and colour, and the concept decides how simply each part is built and how it is shaded. Once I approve the target, the model answers to it alone. Left and right below are the character's own.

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
- Judge the paint in the character stage. Pale parts must stay distinct there, and the face must read in the game view. Do not change the stage's light. If it is the problem, show me.

Boundaries:
- Leave current/ and archive/ untouched. The target stays in the package too. Do not promote. I decide that.
- I may move things in the Blender window. Read the scene before each edit and keep my changes.
- Commit the package once, at the handoff. Fixes to the skill or scripts get their own small commits, with a test for scripts.
- At the handoff, open a draft PR against main.

At every gate, lead with the images, embed the spin video from Gate 3 on, and ask one question. Keep it short.
```

## Filling it

- **The body section matters most.** Leave out what the skill already says.
- **Existing turnaround:** name it in the target paragraph as a third reference, with the points where the official art overrules it. Gate 1 stays.
- **Colours from the concept:** say so in place of "design and colour". The skill uses the official art's colours unless told otherwise.
- **Two bodies:** repeat the body section for each. Ask for two independent rigs beneath one root, as in Bearrate 01, and for both bodies to be shown together at each gate. Give their relative height.
- **Base body:** `art/bases/Bear` suits upright bears. Wider builds such as Bearrate's need broader shoulders and thicker limbs. Logibear needs its own.
- **No base body fits:** replace that paragraph with "Make art/bases/[NAME] first, as BASE-BODY.md describes. Keep it plain, commit it on its own, and show it to me with Gate 3." Drop the base from the opening check.
