# Tour payoff: a tour against the same days of training

Tours are built (`scripts/core/Tours.gd`). This document holds the numbers the operator decided the tour tuning on, and the decisions.

The full tables are in `data/tour_payoff.md`, which the runner writes.

## Rerun it

```sh
G="C:/Users/austi/AppData/Local/Programs/Godot/Godot_v4.8-stable_win64_console.exe"
"$G" --headless --path . --import
"$G" --headless --quiet --path . res://scenes/sim/TourPayoff.tscn -- --seeds=100 --out="$(pwd -W)/docs/experiments/data/tour_payoff.md" > tour.log 2>&1
```

100 seeds take 94 s on this machine (measured).

## What one sample is

`scripts/sim/tour_payoff.gd` plays a game with the daily policy from the calendar experiments: work the player's show unless fatigue is 70 or more, otherwise `CareerSimulator._choose_action`. At ages 150 (Rookie), 700 (Pro) and 1300 (Legend) it saves the game with `GM.save_state()` and branches:

- **train** keeps playing the policy.
- **Each tour arm** books the tour through `GM.book_tour()` with one tuning, then plays the policy on the days the tour does not hold.

Every branch starts from the same saved state, RNG included, and runs the same window: the booking day, the tour's days, then 7 recovery days. A tour day runs the tour's `daily` gains through the training formula (`TrainingSystem.compute_effective_delta`), so fatigue lowers its gains the same way it lowers training's.

The three tours in `Tours.TABLE` give 5 base points a day across two focus stats. "x1.0 gains" is that base. One standard training session gives 2 or 3 points to one stat for 10 fatigue.

## Results (100 seeds, 0 samples skipped)

Core-stat gain of a tour as a multiple of the train branch's gain over the same window. Each cell is Rookie / Pro / Legend.

| Gains | Fatigue per tour day | Strong Style, 21 days | Lucha Circuit, 14 days |
|---|---|---|---|
| x0.5 | +0 | 2.4 / 1.8 / 2.2 | 1.5 / 1.2 / 1.7 |
| x0.5 | +3 | 1.5 / 1.2 / 1.6 | 1.1 / 1.0 / 1.5 |
| x0.5 | +6 | 1.3 / 1.0 / 1.3 | 1.0 / 1.0 / 1.4 |
| x1.0 | +0 | 4.1 / 3.1 / 4.1 | 2.5 / 2.6 / 3.2 |
| x1.0 | +3 | 2.6 / 2.1 / 2.8 | 2.1 / 1.8 / 2.8 |
| x1.0 | +6 | 2.3 / 1.9 / 2.5 | 1.7 / 1.6 / 2.2 |
| x1.5 | +0 | 5.4 / 4.7 / 5.8 | 3.7 / 3.4 / 5.2 |
| x1.5 | +3 | 3.8 / 3.0 / 4.0 | 2.8 / 2.5 / 3.9 |
| x1.5 | +6 | 3.3 / 2.8 / 3.4 | 2.6 / 2.5 / 3.4 |

Absolute numbers for one cell, Strong Style at Pro age over 29 days:

| Arm | Core stats | Power + toughness | Fame | Shows worked |
|---|---|---|---|---|
| train | +26.2 | +8.0 | +1.7 | 4.0 |
| x1.0, +3 fatigue | +54.1 | +51.8 | +6.0 | 2.0 |
| x1.0, +6 fatigue | +50.3 | +48.0 | +5.8 | 2.0 |

## How to read it

- **Training is slow under this policy.** It gains about 0.9 core points a day, because shows, weekend rest and fatigue rests take most days. A tour day at x1.0 gives up to 5 points before fatigue.
- **The focus stats move far more than the totals.** Training spreads its gains over six stats. A tour puts all of its gains into two. At x1.0 and +3 fatigue, Strong Style gives power and toughness 6.5 times what training gives them.
- **Fatigue is the brake.** Going from +0 to +3 fatigue a day takes about a third off the gain, because efficiency falls as fatigue climbs. Going from +3 to +6 takes off about 10% more. At +0 a tour is free gains, and the rest gap warning means nothing.
- **Missed shows cost little fame today.** The train branch worked 4 shows in the window and gained 1 to 2 fame from them. The completion fame this run paid (2 to 6) outweighed that, which is why the operator cut it. At Legend age fame sits near its cap of 100, so neither branch moves it much.
- **Tours are the only source of moves.** Nothing else appends to `learned_moves`. A Rookie's pool holds 4 moves, a Pro's 8, and a Legend's 12 to 17.

## Back-to-back tours (100 seeds, measured)

`--mode=back_to_back` plays 120 days from one saved state at Rookie age (150) and Pro age (700), x1.0 gains and +3 fatigue, under four plans:

- **train**: the daily policy only.
- **strong_style chained**: the next Strong Style leaves the day after the last one ends.
- **rotate chained**: the same, cycling through all three tours.
- **rotate balanced**: all three tours in turn, with 14 days of the daily policy (training, rest, shows) between them.

```sh
"$G" --headless --quiet --path . res://scenes/sim/TourPayoff.tscn -- --mode=back_to_back --seeds=100 --out="$(pwd -W)/docs/experiments/data/tour_payoff_back_to_back.md" > b2b.log 2>&1
```

`--injury_chance=<p>` overrides the chance per roll. 100 seeds take 43 s on this machine (measured). The full table, with fame, fatigue, shows, tours and moves, is in `data/tour_payoff_back_to_back.md`.

Core-stat gain over the 120 days, on the titles build (two TV shows a week, so the policy works about 31 shows in 120 days where it worked 17 before). "No rolls" is `--injury_chance=0`. "4%" is the injury rolls of issue #8.

| Age | Plan | No rolls | 4% | Injuries at 4% |
|---|---|---|---|---|
| Rookie | train | +106.3 | +106.3 | 0 |
| Rookie | strong_style chained | +259.4 | +190.6 | 3.0 |
| Rookie | rotate chained | +259.9 | +192.1 | 2.9 |
| Rookie | rotate balanced | +234.0 | +211.3 | 1.3 |
| Pro | train | +107.0 | +107.0 | 0 |
| Pro | strong_style chained | +253.3 | +188.3 | 3.0 |
| Pro | rotate chained | +254.9 | +190.3 | 2.9 |
| Pro | rotate balanced | +224.3 | +195.8 | 1.5 |

Chained Strong Style against the balanced plan goes from 1.11x to 0.90x at Rookie age and from 1.13x to 0.96x at Pro age. Chained tours no longer beat the balanced plan, so the 4% chance stays. The balanced plan loses less (10% and 13%) because its 14-day gaps bring fatigue under 80 and it rolls about half as often.

The runner books each next tour the day the wrestler is free, so it never holds a later tour while injured. A severe injury's cancel rule (below) does not move these numbers.

On the earlier one-show-a-week build the same runner measured chained against balanced at 1.30x to 1.11x (Rookie) and 1.16x to 0.95x (Pro). Those runs start from different saved states (the titles build plays the first 150 and 700 days differently), so the cells do not compare one for one.

### How the injury tuning was chosen (40 seeds unless noted, on the one-show-a-week build)

- **Forced rest recovers no fatigue.** In a first build, an injured day recovered fatigue like the Rest action. Injuries then raised chained gains, at every chance tried: Pro chained went from +269 with no rolls to +312 at 3% and +373 at 20%. The rest pulled a wrestler stuck at 100 fatigue (30% efficiency) back to where tour days pay well. An injured wrestler is now laid up. They do nothing, and their fatigue stays where it was.
- **Durations and chance.** These are the ratios of chained Strong Style to balanced, Rookie / Pro.

| Minor / severe rest days | 3% | 4% (100 seeds) | 5% |
|---|---|---|---|
| 3 / 14 | 1.25 / 1.06 | | 1.20 / 0.99 |
| 5 / 21 | 1.23 / 1.02 (100 seeds: 1.21 / 1.02) | | 1.17 / 0.97 |
| 7 / 28 | 1.17 / 0.98 (100 seeds: 1.15 / 0.99) | 1.11 / 0.95 | 1.13 / 0.93 |

The chosen values are 7 and 28 days at 4%. At 3%, Rookie chained still beat balanced by the 15% that Pro chained had before any rolls.

## Operator decisions (2026-12-18)

1. **Gain size: x1.0.**
2. **Fatigue per tour day: +3.**
3. **Move: rolled.** Each tour carries a `move_chance` (Strong Style and Lucha 50%, Dojo Camp 0%). Later, stat values, the tour's style and the species will move the odds, and other move sources may come (for example beating an opponent who used the move).
4. **Tour fame is cut below what shows pay:** Strong Style 6 to 2, Lucha 4 to 2, Dojo Camp 2 to 0. Tours are for stats and moves; shows are how a wrestler rises.
5. **Fatigue gets teeth:** at 80+ fatigue, tour days and matches roll for injury (issue #8). Built at 4% a roll, with a quarter of injuries severe. A minor injury lays the wrestler up for 7 days and a severe one for 28, with no fatigue recovery. A severe injury also cancels the rest of the tour and its completion reward, and any later tour with a day inside the injury. A tour that starts after the wrestler heals stays booked. See the back-to-back section above.

The per-tour tables at the top were run with the old fame values, a guaranteed move and no injury rolls. Their Fame and Moves columns, and `data/tour_payoff.md`, are not current. The back-to-back tables are.
