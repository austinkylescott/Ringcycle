# Calendar scheduler

Build Ringcycle's calendar into the **single scheduler that every timed mechanic runs on**. Keep the existing time model: **12 months × 4 weeks × 7 days (336-day year), mapped to a pro wrestling schedule.** Weekly TV shows (1–2 per promotion by rank), a monthly PLE on week 4, shows on days 6–7, tours to come. Everything gets scheduled against it: TV, PLEs, annual tentpole events, tours, surprises, lifespan, growth and evolution milestones, contracts and roster ticks. The player-facing calendar shows only scheduled shows, PLEs, tournaments and events. Lifespan, surprises and growth timing stay hidden, but the player should feel them through deliberate in-world hints. This is a monster-raising game, and the hidden clock is the drama.

## Start from the raw material

- Read `GameManager.advance_day()` and its 8-step ordering, `CalendarSystem.gd`, `ShowManager.gd` (PLE and show-name logic), the promotion setup and lifespan ranges in `RosterManager.gd`, `EvolutionSystem.gd`, `TrainingSystem.gd`, and the stubbed Tour button in `GymHub.gd`. Keep `advance_day()` as the only thing that moves time.
- Collapse the duplicated absolute-week formula (`ShowManager.gd:574`, `RosterManager.gd:531`) into one canonical time value. Everything should read from it.
- Run the existing `CareerSimulator` for a batch of full lives and record a baseline: lifespan in days and weeks, evolution timing, peak, TV and PLE appearances per life. Plot these against the calendar.
- Use real wrestling schedules (weekly TV, monthly PLE, annual tentpoles, tour lengths) as pacing reference only.

## Build

1. A day-keyed scheduler with entries of the form `ScheduledEntry {absolute_day, layer (tv | ple | tentpole | tour | surprise | monster_clock | admin), visibility (public | hinted | hidden), payload}`.
   - Known-in-advance entries (shows, PLEs, tournaments, events) are written ahead of time.
   - Surprises are rolled.
   - Monster-clock entries (lifespan end, growth stages, prime and decline) are pushed in as hidden.
   - The player calendar view is a visibility filter and nothing else.
2. Multi-day entries (tours) that lock out days, with validation before commit: booking requirements, clashes, rest and recovery, and what happens to future bookings when the monster dies or retires.
3. One seeded RNG per save, threaded through every roll the calendar touches. Replace global `randf()`/`randi()` wherever they're on that path.
4. Save/load for the scheduler, including pending hidden entries.

## Prototype and decide by experiment

For each choice an experiment can settle, build the cheapest prototype, run it, and recommend an option from what you observed. Show the numbers.

- **Player-choice cadence.** Compare one action per day (current) against one weekly plan resolved across the 7 days. Report actions per life, how often the player faces a meaningful decision, and how each interacts with TV days and PLE weeks. Recommend one, but this is ultimately my call (see below).
- **Surprise timing.** Pre-roll surprises into the schedule at season start, or roll them on the day. Judge by determinism across save/load and by how easy each is to debug.
- **Resolution order inside `advance_day()` and the week boundary.** For example, whether death is checked before or after the day's action, and whether a show resolves before aging.
- **Event density.** Tentpole and tournament density that gives a target number of big events per life.
- **Hint timing.** How far ahead of a hidden death or decline the hints should start.
- **Lifespan alignment.** Lifespan and growth curve shapes that make a peak line up with a tentpole often enough to matter, but not every time.

Use a seeded Monte Carlo of thousands of headless lives on the real day clock.

## Leave these to me

Bring each one back with the tradeoffs, and do not pick:

- per-day vs per-week player choice (bring the experiment's numbers);
- target lifespan feel (short and tragic vs long and nurturing);
- how much of the lifespan to hint, and through what fiction;
- whether exact lifespan can ever be learned;
- the annual tentpole lineup and its seasonal flavor;
- tour structure and length.

For every item under "Leave these to me", stop and present the options with the prototype data; do not pick a default and continue past it.

## Done means

Checks that don't depend on anyone's opinion:

- golden-seed tests: the same seed gives an identical 2-year day-by-day trace, both uninterrupted and across a save/load mid-run;
- a visibility test: no hidden entry ever appears in the player calendar view, and every hidden death in N simulated lives had at least one hinted signal at least K days before it;
- the PLE always falls on week 4 and TV appears on the scheduled days in every simulated year;
- simulation distributions (lifespan, TV, PLE and tentpole appearances per life, surprises per year) reported against targets I set beforehand;
- the Godot headless smoke test passing.
