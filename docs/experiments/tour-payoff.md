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

## Back-to-back tours (40 seeds, measured)

A throwaway variant of the runner played 120 days from the same saved state, x1.0 gains and +3 fatigue, booking the next tour the day after the last one ended. Tour fame was still 6, 4 and 2 here.

| Age | Plan | Core stats | Fame | Fatigue at end | Shows worked |
|---|---|---|---|---|---|
| Pro | Train and work shows | +107 | +10 | 57 | 17 |
| Pro | Strong Style, back to back | +269 | +30 | 100 | 0 |
| Pro | Rotate all three tours | +270 | +24 | 86 | 0 |
| Pro | Tour, then rest 7 days | +240 | +17 | 96 | 6 |

Rookie age reads the same. Fatigue has no teeth: at 100 it only lowers training efficiency to 30%. And tours out-earned shows on fame.

## Operator decisions (2026-12-18)

1. **Gain size: x1.0.**
2. **Fatigue per tour day: +3.**
3. **Move: rolled.** Each tour carries a `move_chance` (Strong Style and Lucha 50%, Dojo Camp 0%). Later, stat values, the tour's style and the species will move the odds, and other move sources may come (for example beating an opponent who used the move).
4. **Tour fame is cut below what shows pay:** Strong Style 6 to 2, Lucha 4 to 2, Dojo Camp 2 to 0. Tours are for stats and moves; shows are how a wrestler rises.
5. **Fatigue gets teeth:** at 80+ fatigue, tour days and matches roll for injury, starting near 3% a day. A severe injury cancels the rest of the tour. Not built yet; tracked in issue #8.

The tables above were run with the old fame values and a guaranteed move. Stat gains are unaffected; the Fame and Moves columns in `data/tour_payoff.md` are not current.
