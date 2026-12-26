# Character model

Starts one form in a new thread, in its own worktree off `main`. Look at the official art enlarged, fill every bracket, and delete the lines that do not apply.

```text
/art-to-model [FORM] new

Goal: a rigged [FORM] for Godot that is unmistakably the character in its official art and could stand in Digimon World 1 without looking out of place.

Check first that scripts/character_paint.py, docs/agents/digimon-library.md and C:/Code/Digimon World models/library exist. If not, stop and tell me.

Work on your own between the gates and stop at each one. The old models and PS1 concepts in archive/ are not references. Left and right below are the character's own.

[BODY NAME]:
- Mood: [ONE WORD]. [HOW IT COMES ACROSS]
- Build: [HEAD, TORSO, LIMBS]
- Colour and markings: [FUR, MARKINGS AND THEIR SIDE]
- Pose and gear: [WHAT EACH HAND DOES, WHAT IS WORN AND WHERE]
- Hidden in the art: [WHAT TO DECIDE, OR HOW IT SHOULD BE]

Beside it in the line-up: [THREE NAMES FROM THE LIBRARY PAGE].

Commit the package once, at the handoff, and open a draft PR against main. Keep pictures that show Digimon out of the commit and the PR. Do not promote. I decide that.
```

- **The body section matters most.** Leave out what the skill already says.
- **Two bodies:** repeat the section for each and give their relative height. Each body has its own rig, texture and limits.
