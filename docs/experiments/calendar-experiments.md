# Calendar experiments: seeded Monte Carlo on the scheduler

## Operator decisions (2026-12-15)

The operator settled the questions this document left open. Those marked "later step" are not built yet.

- **Cadence: per day (experiment 1).** The player decides every day. Skipping the training animation jumps to the next decision.
- **Lifespan: kept at about 6.5 years (experiment 6).** The flat 2190 ± 365 day roll stays.
- **PLEs: one a month, every one a big event (experiment 4).** The Big 4 fall in months 1, 4, 7 and 10, and month 4 is the flagship. Each PLE entry carries its tier (`regular`, `big4` or `flagship`) from `ScheduleWriters.PLE_TIER_BY_MONTH`.
- **Tournaments: two a season (experiment 4).** Month 6's PLE is a single-night tournament. Month 12 is a multi-day tournament: one TENTPOLE round entry per day of the PLE week, ending with the final on the PLE. Both are rows in `ScheduleWriters.TOURNAMENTS`. Names are placeholders.
- **Hints: the first one lands 112 days before death (experiment 5).** Built: five stages in `ScheduleWriters.HINT_STAGES` (112, 84, 56, 28 and 7 days out) escalate through body tells, coach remarks, the press and a stat decline (`Wrestler.DECLINE`).
- **Lifespan readout.** Built: the Status screen shows a fuzzy band (`GM.life_band()`). The exact date shows only after `GM.reveal_exact_lifespan()`. No item, coach or story beat calls it yet.
- **Tours (later step).** A tour lasts 2 to 3 weeks. Rest after a tour is a warning, never a refusal, and so is a tour over the player's own shows. `Scheduler.book()` refuses only on `no_overlap` and `within_lifespan`.
- **Promotions (later step).** The player works for one promotion for now.

These are the experiments that `docs/prompts/calendar-scheduler.md` asks for under "Prototype and decide by experiment". Each one runs thousands of headless monster lives through `GM.advance_day()` on the day-keyed scheduler.

This document settles two choices: surprise timing (experiment 2) and the resolution order inside `advance_day()` (experiment 3). The other four belong to the operator. For those, it gives the numbers and the options and picks nothing.

Every table here comes from `docs/experiments/data/calendar_experiments.md`, which the runner writes. That file has the full tables.

## Rerun it

```sh
G="C:/Users/austi/AppData/Local/Programs/Godot/Godot_v4.8-stable_win64_console.exe"
"$G" --headless --path . --import
GODOT="$G" bash scripts/sim/run_calendar_experiments.sh
```

- The script runs every experiment and rewrites `docs/experiments/data/calendar_experiments*.{md,csv}`. Shard CSVs go to `.godot/calendar_experiments/`.
- Defaults are 100 game seeds of 20 lives each (2000 lives per run), split over 10 processes, plus 500 seeds per surprise mode. Override with `GAMES`, `LIVES_PER_GAME`, `SHARDS` and `SURPRISE_SEEDS`.
- The `ROLL_ON_DAY` arm edits the `SURPRISE_MODE` constant in `ScheduleWriters.gd` for one run and restores the file on exit.
- Measured wall clock on this machine: 555 s for the six 2000-life runs (12,000 lives, 26.3 M simulated days), and 50 s for the 1000 surprise seeds. With `--quiet`, one process runs at about 120 µs per day, training and shows included. Without `--quiet`, the console output of `ShowManager` and `SessionLogger` dominates the run time.

## What one run is

`scripts/sim/calendar_experiments.gd` ports `scripts/sim/monte_carlo_baseline.gd` (the baseline, `docs/experiments/calendar-baseline.md`) to the new clock. It differs from the baseline in three ways.

1. **One game holds many lives.** `GM.new_game(seed)` starts a game, and the runner plays it until 20 monsters have died. Each monster is born on its predecessor's death day, as in the real game, so birthdays fall all over the calendar. In the baseline, every life started on Y1 M1 W1 D1.
2. **Shows are real.** On a day when `SM.todays_show()` returns the player's promotion's TV or PLE entry, the monster works it with `SM.run_show()`, unless fatigue is 70 or more. Otherwise it plays `CareerSimulator._choose_action`. The day's action comes first and `advance_day()` second, which is the order `GymHub` uses.
3. **Runner-only prototypes.** The tentpole and tournament entries (experiment 4), the weekly plan (experiment 1), the alternative hint leads (experiment 5), and the peak curves and lifespan distributions (experiment 6) all live in the runner. No gameplay code reads them. The extra schedule entries do not change any outcome: 10 lives with and without them gave byte-identical per-life columns.

## Done-means distributions (daily policy, current order, 2000 lives)

| Metric | p5 | p50 | p95 | mean | operator target |
|---|---|---|---|---|---|
| Lifespan (days) | 1865 | 2195 | 2519 | 2190.7 | TBD |
| Lifespan (years of 336 days) | 5.6 | 6.5 | 7.5 | 6.5 | TBD |
| TV appearances per life | 225 | 265 | 321 | 267.6 | TBD |
| PLE appearances per life | 14 | 43 | 68 | 37.8 | TBD |
| Tentpoles during the life, 2/yr | 11 | 13 | 15 | 13.0 | TBD |
| Tentpoles during the life, 4/yr | 22 | 26 | 30 | 26.1 | TBD |
| Surprises per life | 32 | 44 | 57 | 43.9 | TBD |
| Surprises per game year (12,989 years) | 3 | 7 | 11 | 6.7 | TBD |

Over the same run, these checks found no violations:

- **Show placement.** In every week of every promotion across 12,989 simulated game years (3,740,832 promotion-weeks), TV fired on the scheduled days and the PLE fired only on week 4 day 7.
- **Hidden entries.** At each of the 2000 deaths, `player_view` showed no HIDDEN entry and no HINTED entry before its day.
- **Hints.** Every death had a hint fire at least 28 days before it.
- **Countdown.** On every simulated day, `lifespan_days` equalled the `lifespan_end` day minus today.

Two notes on reading the appearance counts:

- **These counts are shows worked, not shows booked.** `CareerSimulator`'s policy ignores the show calendar. It trains until fatigue reaches 70 and then rests, so it skips about 207 TV shows per life because it is too tired.
- **PLE appearances are bimodal (p25 17, p50 43).** There are two groups of lives. In one, the monster arrives at PLEs tired and skips about 62 of roughly 79. In the other, it works most of them, and 814 of those 1073 lives end as Legend_C, the stage that needs a title win. My guess at the cause is that the policy's fatigue cycle locks to the 7-day week. Set the appearance targets after a show-aware policy exists, because this policy understates them.

## Experiment 1: per-day choice vs one weekly plan (operator's call)

**Setup.** Both arms use the same policy. The weekly arm makes one plan on day 1 of each week, or on the birth day, and plans through day 7. The plan has a slot for each day: work a show if one is scheduled and projected fatigue is under 70, otherwise run `_choose_action` on the projected fatigue and morale. Nothing in the plan changes mid-week.

**What counts as a meaningful decision.** A decision is meaningful when the monster can work a show, or when fatigue is between 40 and 69. In that fatigue band, training still pays, but at an efficiency of 0.72 or less, and the rest threshold is close. The daily arm counts days that meet this. The weekly arm counts plan slots that meet it, using projected state.

| Metric (mean per life) | daily | weekly |
|---|---|---|
| Decision points | 2190.7 days | 314.3 plans |
| Actions | 2190.7 | 2194.4 |
| Meaningful decisions | 1437.3 | 1442.6 slots in plans |
| Decision points with at least one meaningful decision | 65.6% | 100% |
| TV worked / skipped | 267.6 / 207.1 | 269.1 / 206.7 |
| PLE worked / skipped | 37.8 / 40.5 | 36.7 / 41.6 |
| Weeks a show day changed under the plan | n/a | 4.7 |
| Weeks fatigue of 70+ hit a planned non-rest day | n/a | 0 |
| Reached Pro / a Legend stage | 93.2% / 87.0% | 91.5% / 86.0% |
| Legend A / B / C | 31.8 / 1.7 / 53.5% | 28.3 / 1.5 / 56.2% |
| Fame at death | 99.3 | 99.4 |
| Core-stat sum at death, p50 | 2340 | 2328 |
| Deaths from overwork | 0 | 0 |

**What the numbers say.**

- **A weekly plan cuts decision points 7×.** It covers the same 1440 meaningful choices, made in 314 sittings instead of 2191.
- **Outcomes match within noise.** Every gap in the Pro and Legend-path shares is under 2 standard errors of the difference (about 1 to 1.6 points at n = 2000 per arm).
- **Fatigue never breaks a weekly plan.** Fatigue and morale move by fixed amounts, so the projection is exact and the plan never trains a monster at 70 or more.
- **Only promotion moves break a weekly plan.** A rank-up or a contract moves the monster to a promotion with a different show day. That happened in 4.7 weeks per life, about 1.5% of weeks. In those weeks, the plan either missed the new show or planned for a show that no longer existed.
- **Nothing can die of overwork.** No mechanic kills a monster except `lifespan_end`.

**Options.**

- **Per day.** The player can react to a promotion move, a surprise or a hint on the day it happens. The cost is about 2190 decisions per life, a third of which are not meaningful by the definition above.
- **Per week.** The player makes 314 decisions per life, every one with something at stake, and outcomes do not change under this policy. The cost is that a mid-week promotion move leaves the plan on the wrong show day, though TV worked per life did not drop measurably (269.1 vs 267.6). A surprise or hint that lands mid-week cannot change the plan until day 1. A rule that reopens the plan when a public entry changes would remove both costs.

## Experiment 2: surprise timing (settled: `PREROLL_SEASON`)

**Setup.** 500 seeds per mode, each run for 1008 days (3 seasons). Each seed was played three ways:

- uninterrupted;
- with a save at a random day, 10 days of another seed, then a load (from disk for odd seeds, in memory for even ones);
- with one action changed on a random day in season 1.

| | PREROLL_SEASON | ROLL_ON_DAY |
|---|---|---|
| Save/load trace identical to the uninterrupted run | 100% (500/500) | 100% (500/500) |
| Fired surprises already on the schedule the day before | 100% | 0% |
| HIDDEN surprises pending in a schedule dump (mid-season 1) | 10.1 | 0 |
| Surprises changed by one action change, rest of season 1 | 0 of 1665 | 2569 changed vs 1708 |
| Same, season 2 | 0 of 3380 | 5810 changed vs 3334 |
| Same, season 3 | 5559 changed vs 3342 | 6310 changed vs 3385 |

"Changed" counts surprises present in one run and missing in the other, so a full reshuffle scores about twice the base count.

**Recommendation: `PREROLL_SEASON`, which is already the constant.**

- **Save/load does not decide it.** Both modes are deterministic across save and load, because the RNG state is saved.
- **Debuggability decides it.** In pre-roll, every surprise is a HIDDEN entry on the schedule before it fires, so a schedule dump shows what will happen and when.
- **Save-scumming decides it too.** In roll-on-day, a surprise exists only on its day. Changing one action reshuffles every later surprise, so reloading and acting differently re-rolls tomorrow's surprise.
- **The protection has a limit.** In pre-roll, an action change cannot touch the current or next season, but it does change the season after. Season N+2 is rolled from the shared RNG at the start of season N+1. If surprises should never depend on player choices, give them their own seeded stream. That is a separate change, and nothing here needs it.

## Experiment 3: resolution order (settled: keep the current order)

**Setup.** Five orders of `GM.day_steps` were run, 2000 lives each.

- **current**: age, tick, resolve, coaches, roster, evolution, week.
- **resolve_before_tick**: today's entries resolve at the end of the day just played.
- **age_after_resolve**: death is checked before the day's aging.
- **evolution_before_resolve**: the evolution check runs before death.
- **week_before_resolve**: the week boundary runs before death.

| Observable | current | resolve before tick | age after resolve | evolution before resolve | week before resolve |
|---|---|---|---|---|---|
| Days per life where `lifespan_days` != end - today | 0 | 2074.5 | 2081.4 | 0 | 0 |
| Newborn `days_lived` after its birth advance | 0 | 0 | 1 | 0 | 0 |
| Days acted minus rolled lifespan, mean | 0 | +0.1 | 0 | 0 | 0 |
| Last action was a show on the `lifespan_end` day | 0% | 13.2% | 0% | 0% | 0% |
| Evolutions in the advance that killed the monster | 0 | 0 | 0 | 0 | 0 |
| Deaths on week day 1 / `week_started` sent to the dying monster | 293 / 0 | 293 / 0 | 286 / 0 | 293 / 0 | 305 / 305 |
| Contract offers in the advance that killed the monster | 0 | 0 | 0 | 0 | 305 |

**Recommendation: keep the current order. `day_steps` is unchanged, and its comment now cites this experiment.**

- **The current order is the only one tested with no off-by-one and no event aimed at a dead monster.**
- **Resolving before the tick shifts the lifespan by a day.** Each death lands a day late in the countdown, and 13% of monsters work a show on the day they die.
- **Aging after death ages the newborn on its birth day.** The countdown then reads one day short for its whole life.
- **Running the week boundary first aims it at the dying monster.** On every death that falls on day 1, `week_started` and a contract offer go to the monster that is about to die.
- **Moving evolution before death changed nothing observable here.** Evolution is age-gated at day 876 and day 1533, and no life ended on one of those days.

On "show before or after aging": `GymHub` runs a show as the day's action, before `advance_day()`. So the show always precedes that day's aging, whatever the order of `day_steps`. No show outcome reads age, so this choice has no observable effect.

## Experiment 4: event density (operator's call: lineup and flavour)

**Setup.** Tentpoles sit on the PLE day of evenly spaced months:

| Tentpoles per year | Months |
|---|---|
| 1 | 12 |
| 2 | 6 and 12 |
| 4 | 3, 6, 9 and 12 |
| 6 | every second month |

A tournament fills week 2 of month 8 (one per year), or of months 4 and 10 (two per year). An event counts when the monster is alive on its first day.

| Big events per year | p5 per life | p50 | p95 | mean |
|---|---|---|---|---|
| 1 tentpole | 5 | 7 | 8 | 6.5 |
| 2 tentpoles | 11 | 13 | 15 | 13.0 |
| 2 tentpoles + 1 tournament | 16 | 20 | 23 | 19.5 |
| 4 tentpoles | 22 | 26 | 30 | 26.1 |
| 4 tentpoles + 1 tournament | 28 | 33 | 38 | 32.6 |
| 4 tentpoles + 2 tournaments | 33 | 39 | 45 | 39.1 |
| 6 tentpoles | 33 | 39 | 45 | 39.1 |
| 6 tentpoles + 2 tournaments | 44 | 52 | 60 | 52.1 |

The data file has all twelve combinations.

- **Events per year equal N + T exactly.** Events per life equal (N + T) × the lifespan in years, about 6.5 years at the current lifespan.
- **The p5 to p95 spread comes from the lifespan roll.** At the current flat roll it is about ±20%.
- **Pick the per-life target first.** The density follows from it as target ÷ lifespan in years. The lifespan feel (experiment 6) changes this: the short distribution (about 4 years) needs about 60% more events per year for the same total.

## Experiment 5: hint lead time (operator's call: how much to hint, and through what fiction)

**Setup.** For each lead K, the runner places a first hint at death − K and counts what the monster still works after it.

| Lead K (days) | shows after hint, mean | PLEs after | at least one tentpole after (2/yr) | (4/yr) | hint after retire unlock | hint in a PLE week | hint in a tentpole week (2/yr / 4/yr) |
|---|---|---|---|---|---|---|---|
| 7 | 1 | 0.1 | 4.5% | 8.5% | 100% | 24.5% | 4.5 / 8.5% |
| 14 | 2 | 0.3 | 9.1% | 17.5% | 100% | 25.8% | 4.5 / 9.0% |
| 28 (game value when measured) | 4 | 0.5 | 16.6% | 34.3% | 100% | 25.8% | 3.6 / 8.3% |
| 56 | 8 | 1.1 | 33.5% | 66.8% | 100% | 25.8% | 4.1 / 8.2% |
| 112 (chosen) | 16 | 2.1 | 67.0% | 100% | 100% | 25.8% | 4.7 / 8.3% |

- **Shows left after the hint scale with K.** It works out to about one show per week and one PLE per 8 weeks, at this policy's attendance.
- **Pick K by how many big events the hint should still leave.** "A last tentpole after the warning" goes from rare at 28 days to likely at 56 days with 4 tentpoles per year, or at 112 days with 2.
- **Every hint lands after the retire unlock, at any K tested.** `prime_turn` sits at 45% to 55% of life, which is 800 days or more before death. If the hint should come before the retire option, it needs a lead near half the lifespan, or the retire option has to move later.
- **The week a hint lands in is chance.** "Inside a show week" is 100% for every K, because every promotion runs TV every week. A PLE week catches the hint 1 time in 4, and a tentpole week N in 48 times, both as uniform placement predicts.

## Experiment 6: lifespan alignment (operator's call: lifespan feel)

**Setup.** The three peak shapes are runner-only:

- **fraction:** the peak falls at 0.65 × lifespan.
- **evolution:** the peak falls 112 days after the last evolution inside the lifespan. If there was none, it falls back to the fraction peak.
- **plateau:** the peak window runs from 0.55 to 0.70 of the lifespan.

A point peak's window is ±14 days. There are three lifespan distributions:

- **flat:** the current 2190 ± 365 days.
- **short:** 1008 to 1680 days.
- **long:** 2688 to 3360 days.

Short and long lifespans are re-drawn per life from a separate seeded stream, and each peak is placed on the life's real birthday. Evolution ages past a life's simulated death are unknown. This affected 13% of lives under the long distribution, which are counted as never reaching Legend.

| Peak window holds a tentpole | 2 tentpoles/yr | 4 tentpoles/yr |
|---|---|---|
| flat, fraction | 15.9% | 34.5% |
| flat, evolution | 15.5% | 31.6% |
| flat, plateau | 100% | 100% |
| short, fraction | 18.2% | 36.3% |
| short, evolution | 16.6% | 33.8% |
| short, plateau | 99% | 100% |
| long, fraction | 17.1% | 34.9% |
| long, evolution | 15.9% | 31.6% |
| long, plateau | 100% | 100% |

**What the numbers say: shape and lifespan barely matter, but window width and density do.** Birthdays are spread evenly over the year once lives run back to back. So the share is close to (window length × tentpoles per year) ÷ 336 days, whatever the curve or the lifespan. The formula gives 17.3% and 34.5% for a 29-day window, against the 15.5% to 18.2% and 31.6% to 36.3% measured. Any plateau longer than the gap between tentpoles always contains one. Predicted shares, where an asterisk marks the 25-60% band:

| Peak window | 1/yr | 2/yr | 4/yr | 6/yr |
|---|---|---|---|---|
| ±7 days | 4% | 9% | 18% | 27% * |
| ±14 days | 9% | 17% | 35% * | 52% * |
| ±28 days | 17% | 34% * | 68% | 100% |
| ±42 days | 25% * | 51% * | 100% | 100% |

**Options.** "Often enough to matter, not every time" can be set by the peak window and the tentpole density together. The lifespan distribution and the curve shape do not change the share; they change what the peak means in a life. The lifespan distribution also decides whether a peak tied to evolution exists. With short lifespans, 11.9% of lives never evolve inside their lifespan, against 6.8% at flat. That is because Legend is gated at day 1533, and the short distribution tops out at 1680 days.

The one way to move the share without the window is to anchor births to the calendar, for example by having each monster start at a season start. In that case the shape and lifespan would decide alignment. That design question is the operator's.

## Other findings that change the design

- **The scheduler kept every past entry forever (fixed).** On the calendar test's seed it held 11,002 entries after 20 years and 161,687 after 321 years, and `cancel_owner_from` and `entries_for` scanned all of them on every death. Each season boundary now prunes every entry that ended before it, keeping a tour for `REST_DAYS_AFTER_TOUR` more days because the rest warning reads it. The same run now holds 997 entries at year 20 and 1,005 at year 321. Both lookups read a per-owner index.
- **Appearance targets need a show-aware policy first.** The current policy skips 44% of TV and is bimodal on PLEs. Those numbers measure the policy, not the calendar.

## Data

- `docs/experiments/data/calendar_experiments.md` is the generated summary with every table.
- `docs/experiments/data/calendar_experiments_daily.csv` and `calendar_experiments_weekly.csv` hold one row per life, 2000 each.
- `calendar_experiments_daily_calendar.csv` and `calendar_experiments_weekly_calendar.csv` hold the hint and peak columns for experiments 5 and 6, keyed by `game_seed` and `life`.
- The order runs and the surprise runs are kept as summaries only. The script regenerates their shards.
