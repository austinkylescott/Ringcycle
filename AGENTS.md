## Agent skills

### Issue tracker

Issues live in GitHub Issues for austinkylescott/Ringcycle, managed with the `gh` CLI. See `docs/agents/issue-tracker.md`.

### Triage labels

Default five-role vocabulary: `needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix`. See `docs/agents/triage-labels.md`.

### Domain docs

Single-context: one `GLOSSARY.md` + `docs/adr/` at the repo root. See `docs/agents/domain.md`.

## Which skills to use

- Character art: before starting, revising, reviewing or promoting a Blender/Godot monster, follow [the character workflow](docs/agents/character-modeling.md). Parallel agents own separate candidates. I start full builds from the official art with /art-to-model.

- If I don't yet know what I want: grill-with-docs
- If the task is clear: implement. For a hard bug: diagnosing-bugs
- Use pstack only when I type /pstack:poteto-mode, and during that run use its skills, not the Matt Pocock versions.
  In T3 Code, read `~/.cursor/rules/pstack-models.mdc` if present before assigning roles in that run and follow its model and effort settings.
