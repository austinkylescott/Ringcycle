# Calendar follow-ups: tours and one promotion

Ringcycle's calendar is a single seeded scheduler that every timed mechanic runs on. Build the next two pieces on top of it: 2–3 week tours, then a game with exactly one promotion. Ship each as its own PR, stacked on the last one.

## Where things stand

- **PR #4** (`feat/calendar-scheduler-prompt-1`, base `main`) adds the scheduler:
  - `GameClock`, plus `GM.absolute_day` as the only stored time.
  - `GM.rng`, seeded through `GM.new_game(seed)`.
  - `ScheduledEntry` and `Scheduler`. Booking rules are table rows marked block or warn. `player_view` is a visibility filter.
  - `ScheduleWriters`, which writes the season's TV and PLE entries, PLE tiers, tournaments and the monster clock.
  - `SaveCodec` and `GM.save_state()` / `GM.load_state()`.
  - Monte Carlo runners under `scripts/sim/`.
- **PR #5** (`feat/calendar-hints-decline`, base PR #4) adds:
  - escalating death hints at 112, 84, 56, 28 and 7 days;
  - a decline that lowers training and rest efficiency;
  - `GM.life_band()`;
  - `GM.reveal_exact_lifespan()`, with nothing calling it yet;
  - a Status screen;
  - `scripts/tests/run_tests.sh`.
- **Operator decisions:** read the top section of `docs/experiments/calendar-experiments.md`. Do not reopen them. The experiment data and rerun steps are in the same file. The original spec is `docs/prompts/calendar-scheduler.md`.

Branch from `feat/calendar-hints-decline`, or from `main` if #4 and #5 have merged.

## Item 3: tours

The operator decided:

- **Length.** A tour lasts 2–3 weeks. It takes a block of days off the board in exchange for big stat gains or learned moves.
- **Rest.** Rest afterwards is not required. Booking without enough rest only warns (`REST_DAYS_AFTER_TOUR`). Fatigue carries the risk.
- **Overlap with shows.** A tour that covers shows the player works only notifies, like an event you signed up for. It is never refused.
- **What still refuses a booking.** An overlap with another tour, or a tour that runs past death.

Build:

- **Tour data.** A small table of tours with length, focus stat(s), gains and possibly a move, written as data.
- **The Tour button.** It is stubbed in `GymHub.gd` as "Tour (Soon)". Wire it to `Scheduler.book()` with a `TOUR` layer entry that locks its days.
- **Feedback.** Show the booking's warnings to the player.
- **Advancing a locked day.** It applies the tour's daily effect instead of a player action.
- **Interruption.** If the monster dies or retires on tour, `cancel_owner_from` removes the rest of the tour. Decide what partial gains it keeps.

Open questions. Ask the operator with real numbers, and don't pick:

- How big the gains are compared with training.
- Whether a move is guaranteed or rolled.
- What fatigue a tour costs.

Prototype the payoff in the Monte Carlo runner first. Show stat and fame deltas per tour compared with the same days spent training.

## Item 4: one promotion

The operator decided the game runs with a single promotion until the full game slice exists. Other promotions come later, with their own schedules and rosters.

Today `RosterManager` builds six promotions, one per rank E to S. Contract offers, show promotion and title matches all key off rank.

Before writing code, design the shape:

- What rank means with one promotion. Card position within it is the likely answer.
- How the roster and NPC rank-ups work.
- What "contracted" means. Today it is employment, attendance is a normal daily choice, and it isn't tied to story events.
- How title matches change.
- How the scheduler's season writer simplifies.

Present the design and its open questions to the operator before you build. This is a real game-design change, not a refactor.

## Loose ends you may pick up

- The exact-lifespan reveal has no in-game source. The operator wants a rare item, coach or story event. None of those systems exist yet.
- `CareerSimulator` still fakes shows on days 6 and 7. The experiment runner attends real shows. Converge them.
- TV and PLE appearance counts per life are understated, because the simulated player ignores the show calendar. Set targets once a player that plans around shows exists.
- Surprises share the main RNG stream, so a player's choices can change surprises two seasons ahead. A separate seeded stream would fix that.
- `SessionLogger` still logs exact lifespan numbers. They are developer-only.

## How to work here

- **Godot.** Use `C:/Users/austi/AppData/Local/Programs/Godot/Godot_v4.8-stable_win64_console.exe`. On a fresh worktree, run `--headless --path . --import` first.
- **Checks.** Run `bash scripts/tests/run_tests.sh`. The calendar test must report 0 failed. The smoke test must report exactly 4 failed, the same 4 that fail on `main`. The runner also fails on any script error.
- **Godot output.** Send it to a file, never through a pipe. Piping slows runs 3–50×.
- **Processes.** Stop only Godot processes you started. Never kill Godot by name, because the operator may have the editor open.
- **Import churn.** If `--import` modifies `icon.svg.import`, revert it. `docs/.gdignore` keeps Godot from importing the experiment files.
- **Golden-seed hash.** Explain any change with a trace diff in the commit body.
