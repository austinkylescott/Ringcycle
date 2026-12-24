# Character model

Starts one character in a new thread. Merge the workflow to `main` first, then start the thread in its own worktree. Replace the form, the notes and the branch for other characters.

```text
/pstack:poteto-mode

Goal: a rigged Orphanode model for Godot that is unmistakably the character in its official art, built as simply as its PS1 concept, and sound from every side. It should look like a Digimon in Digimon World 1 or Digital Card Battle.

Read .agents/skills/concept-to-model/SKILL.md in full and follow it for the form Orphanode with baseline "new". It is the method, and its seven steps are your todo list in place of a poteto playbook.

Check first that docs/agents/blender-live.md and art/cubbyte/current/Bearrate/01-rigged exist, and that you have the mcp__blender__ tools. If not, stop and tell me.

Where the skill and poteto mode disagree, the skill wins:
- Gate 1 is done, see below. Stop at Gate 2 (grey model) and at Gate 3 (painted model). End your turn there and wait for my answer. "Never block on the human" does not apply at a gate. Between gates, do not ask me anything.
- Look, model and judge yourself in this thread. Delegate only the one review before Gate 2, to codex gpt-6.3-astra at medium.
- Three rounds per part at most. Then list the flaw and move on. My eye decides, not a score.

Turnaround: I approve art/cubbyte/current/Orphanode/Orphanode-Turnaround-v1.png for the back, the hood, the cloak and where things sit in height. The official art overrules it here:
- Thinner arms and legs, with the knees as the thickest point.
- A bared, uneven snarl with the tusk, not a closed mouth with one tooth.
- Four or five big torn teeth on the cloak, not many small ones.
- Three claws on each foot from every side.

What I see in the references:
- Mood: menacing. A small bear who means it, not a cute one in a costume.
- Build: big hooded head, thin torso with a small round belly, thin limbs with thick knees, oversized paws and feet. Closest to Cubbyte's build, not Bearrate's.
- The concept shows this character's open hand as three short thick claw-tipped digits. Build it that way. The gripping hand is one block with three claws.
- Colour: the concept's dusky purple, not the illustration's grey. The illustration is black and white line work.
- The scythe is a separate object that can be taken out of the hand. The cloak is simple closed geometry. Leave out the loose pixels that break off it.

There is no base body yet. Make art/bases/Bear first, as BASE-BODY.md describes. Bearchive will reuse it, so keep it plain. Show it to me with Gate 2.

Boundaries:
- Leave current/ and archive/ untouched. Do not promote. I decide that.
- I may move things in the Blender window. Read the scene before each edit and keep my changes.
- Commit the base body on its own, then the package once at the handoff. Fixes to the skill or scripts get their own small commits, with a test for scripts.
- At the handoff, open a draft PR against main.

At every gate, lead with the images, embed the spin video from Gate 2 on, list the flaws you see yourself, and ask one question. Keep it short.
```

## Adapting it

- **What I see in the references** matters most. Give the mood in one word, the build in one line, and anything where the two images disagree. Leave out what the skill already says.
- No turnaround yet: replace that paragraph with "Draw the turnaround and stop at Gate 1", and allow Codex to generate the image.
- Two bodies: name the mood and build of each.
- Once `art/bases/Bear` exists, replace that paragraph with "Start from art/bases/Bear".
- Logibear needs its own base body.
