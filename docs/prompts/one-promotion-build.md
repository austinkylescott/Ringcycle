# Build one promotion, then make fatigue bite

Ringcycle runs on one seeded scheduler. Tours exist. The operator has settled the design of a single promotion and the tour risk. Build both, as four PRs stacked in order. Nothing in this prompt is open for redesign: if the code disagrees with a decision, stop and ask the operator rather than choosing.

## Read first

- `GLOSSARY.md`. Use its words in code you add, tests, commits and PR bodies: wrestler (never monster), card position, push, show, episode, event, title shot. Don't rename existing identifiers outside the code you touch.
- `docs/adr/0001-one-promotion-two-shows.md`, `0002-card-position-never-sets-match-odds.md` and `0003-fatigue-carries-tour-risk.md`. These are decided.
- `docs/design/one-promotion.md`. This is the build plan, with the current code mapped to file and function.
- Issue #8, the injury rolls.

## Where things stand

- `main` has only PR #4. PRs #5, #7 and #9 merged into `feat/calendar-hints-decline`, not `main`. Branch from `main` if that branch has landed there. Otherwise branch from `feat/calendar-hints-decline`. Base each PR on the previous one. GitHub retargets a stacked PR when its base merges, so check each PR's base before you push.
- Today there are six promotions, one per rank E to S. `get_promotion_for_rank` has 9 call sites in 4 files: `RosterManager` (6), `GameManager`, `ShowManager` and `scripts/sim/monte_carlo_baseline.gd`.
- Every match is one-on-one (`ShowManager._resolve_player_match`). `RANK_ADVANTAGE_PER_TIER` adds score for each rank of difference.
- `Wrestler.gd` has an injury function that nothing calls.

## PR 1: one promotion, contract and push

These are build-order steps 1 and 2 of the design doc.

- Collapse world generation to one promotion. E to S stays as the internal key for card position, and the player sees only the names Opener to Headliner. Move prestige to a table keyed by card position with today's values. Delete `get_promotion_for_rank` and migrate all 9 call sites in this PR.
- Put the player under contract from day one. Remove the weekly contract offer.
- Add the push rule, the same for the player and NPCs. A push needs the next position's fame threshold (20, 40, 55, 70 or 85) plus 5 wins and a winning record since the last push. Show a push announcement in place of the contract offer. There are no drops down the card. NPCs move up without a roster transfer.
- Bump `SAVE_VERSION` to 2. The golden-seed hash will change, so explain it with a trace diff.

## PR 2: two shows, opponents and odds

These are steps 3 and 4.

- Add 2 weekly shows as data on the promotion. Each has a name, a weekday and a home cast. Deal the 48 NPCs across the shows. The season writer writes one episode entry per show per week, carrying the show's id. Give the player a free choice of which episode to work.
- Opponents come from that show's cast at the player's card position. A rival or enemy can come from anywhere.
- Delete `RANK_ADVANTAGE_PER_TIER`. Show a matchup read before each match (Favored, Even, Underdog or Outclassed), taken from the combat-score gap. Pick its thresholds from measured win rates, and state them in the PR.
- Measure win rate against stat gap. The target is about 50/50 at comparable stats, whatever the card-position gap.

## PR 3: titles

This is step 5.

- Each show has a midcard title (Midcard and Upper midcard) and a world title (Main event and Headliner). NPCs hold all four at the start.
- To qualify, a wrestler must be eligible by card position, or be the reigning midcard champion going for the world title. They also need 3 or more wins since the last PLE. A player who qualifies for both shows challenges on the show they worked more episodes of in the last 28 days.
- Before each PLE, each show books one No. 1 Contender's match per title. With 2 qualifiers it is singles, with 3 a Triple Threat, and with 4 or more a Fatal 4-Way of the top 4 by wins. NPCs fill the match without the player. This needs a multi-way match resolver.
- The winner gets the title shot at the PLE. A Big Four PLE defends all titles. Other PLEs defend titles that have a contender. Episodes see a defense about once every 4 PLE cycles. A champion gets ×1.25 fame per match. Title matches feed the rivalry with extra weight and are never forced into a feud.
- Rerun the calendar experiments (step 6). Compare appearances and fame with the numbers before PR 1. Measure title shots per PLE cycle against the target of one shot every 2 to 3 cycles for an eligible wrestler who works most episodes. Tune the win requirement to hit it.

## PR 4: injury rolls (issue #8)

- At 80+ fatigue, each tour day and each match rolls for injury through the existing `Wrestler` injury function. Start near 3% a day. A minor injury forces rest days. A severe injury cancels the rest of the tour through `Scheduler.cancel_owner_from`.
- Rerun the back-to-back variant from `docs/experiments/tour-payoff.md`. It was a throwaway, so rebuild it into `scripts/sim/tour_payoff.gd` behind a flag. Show before and after numbers. Done means chained tours no longer beat a balanced plan by a wide margin.
- This PR doesn't depend on PRs 1 to 3. If they stall, branch it on its own.

## Choices that are yours

These are reversible defaults. Make each one and name it in the PR body:
- show names and weekdays;
- title names;
- matchup-read thresholds;
- injury durations;
- the exact rest days a minor injury forces.

Anything that changes a rule in the ADRs goes to the operator first, with numbers.

## Not in scope

- Dropping down the card, and costs for skipping shows.
- Contracts that lapse, and more than one promotion.
- A brand split, and story-booked title matches.
- Feud scenes.
- Moves learned from opponents. Move odds from stats, tour style or species.

## How to work here

- **Godot.** Use `C:/Users/austi/AppData/Local/Programs/Godot/Godot_v4.8-stable_win64_console.exe`. Run `--headless --path . --import` on a fresh worktree, and again after adding any new `class_name`. Without it, the tests hang on "Identifier not declared".
- **Checks.** Run `bash scripts/tests/run_tests.sh`. The calendar test must report 0 failed. The smoke test must report exactly 4 failed, the same 4 that fail on `main`. Add calendar tests for each rule you build: a push, opponent choice by show, odds with no rank bonus, contender booking, multi-way results, and the injury cancelling a tour.
- **Godot output.** Send it to a file, never through a pipe. Piping slows runs 3 to 50 times.
- **Processes.** Stop only Godot processes you started. Never kill Godot by name, because the operator may have the editor open.
- **Import churn.** Revert `icon.svg.import` if `--import` changes it.
- **Golden-seed hash.** Explain every change with a trace diff in the commit body.
- **Python is not installed.** Edit with the editor tools or with `sed` and `perl`.
- **Stash.** Never use a bare `git stash`. Other sessions share the stack.
