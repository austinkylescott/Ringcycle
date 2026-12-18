# Matchup odds: win rate against the combat-score gap

ADR 0002 removed the card-position bonus from match odds. A match is now each side's combat score plus a roll (`ShowManager.roll_finals`), and nothing else. This document holds the measured win rates and the matchup-read thresholds picked from them.

The full tables are in `data/matchup_odds.md`, which the runner writes.

## Rerun it

```sh
G="C:/Users/austi/AppData/Local/Programs/Godot/Godot_v4.8-stable_win64_console.exe"
"$G" --headless --path . --import
"$G" --headless --quiet --path . res://scenes/sim/MatchupOdds.tscn -- --out="$(pwd -W)/docs/experiments/data/matchup_odds.md" > odds.log 2>&1
```

The run takes about 5 s on this machine (measured). The runner seeds its own generator, so a rerun writes the same file.

## Win rate by gap

The gap is the player's combat score minus the opponent's. Each row is 20,000 matches through `ShowManager.roll_finals`, so a win rate has a standard error of about 0.35 points. Each side rolls the mean of two uniform draws times 40, so only the gap enters the result.

| Gap | Win % | Read |
|---:|---:|---|
| +15 | 89.9 | Favored |
| +10 | 79.5 | Favored |
| +5 | 66.2 | Favored |
| +2.5 | 58.4 | Even |
| 0 | 50.3 | Even |
| -2.5 | 42.0 | Even |
| -5 | 33.6 | Even |
| -7.5 | 26.6 | Underdog |
| -10 | 19.9 | Underdog |
| -15 | 10.1 | Underdog |
| -17.5 | 6.8 | Outclassed |
| -20 | 4.2 | Outclassed |

## The read thresholds

The read names the odds in four bands. `ShowManager.MATCHUP_READS` holds the gaps.

| Read | Gap | Measured win rate |
|---|---|---|
| Favored | +5 or more | 66% or more, 2 in 3 |
| Even | -5 up to +5 | 34% to 66% |
| Underdog | -15 up to -5 | 10% to 34% |
| Outclassed | below -15 | under 10%, 1 in 10 |

These are reversible defaults. A different band changes one row of `MATCHUP_READS` and the read test in `calendar_test.gd`.

## Comparable stats across card positions

Each generated NPC (36 a world, 20 worlds) fought a copy of its own stats placed g positions above it, 2,000 matches a pair. The old bonus column adds back the deleted `RANK_ADVANTAGE_PER_TIER`, 15 a position, against the lower one.

| Positions apart | Pairs | Win % now | Win % with the old bonus |
|---:|---:|---:|---:|
| 0 | 720 | 50.0 | 50.0 |
| 1 | 600 | 50.0 | 10.1 |
| 2 | 480 | 50.0 | 0.3 |
| 3 | 360 | 50.0 | 0.0 |

Equal stats now win half the time at any distance, which meets the ADR's target. The "now" column is 50% by construction: card position is not an input to `roll_finals`, and the calendar test checks the same thing through `ShowManager.run_show`. With the old bonus, one position up was a 1 in 10 shot and two positions up was 3 in 1,000.

## How the reads land on an episode

Every ordered pair of NPCs at the same card position, across 20 generated worlds:

| Card position | Mean abs gap | Favored % | Even % | Underdog % | Outclassed % |
|---|---:|---:|---:|---:|---:|
| Opener | 9.6 | 34 | 32 | 23 | 11 |
| Midcard | 17.2 | 42 | 17 | 16 | 25 |
| Headliner | 39.2 | 46 | 8 | 9 | 37 |

The roll is a fixed 40 points, but stats spread wider higher up the card: 20 to 80 at Opener, 400 to 600 at Headliner. Two Headliners a few percent apart are rarely Even. Near 50/50 at the top needs stats within about 5 points. Making the roll scale with stats would change match odds, so it is left to the operator.
