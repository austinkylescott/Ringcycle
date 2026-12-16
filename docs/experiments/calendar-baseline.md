# Calendar baseline: 2000 monster lives on the current code

This is the baseline for the calendar scheduler work in `docs/prompts/calendar-scheduler.md`. It records full monster lives on commit `9e68af7`, before any scheduler change, so later experiments have a fixed point to compare against.

## Rerun it

```sh
G="C:/Users/austi/AppData/Local/Programs/Godot/Godot_v4.8-stable_win64_console.exe"
"$G" --headless --path . --import
"$G" --headless --path . res://scenes/sim/MonteCarloBaseline.tscn -- --lives=2000 --seed=1 > /dev/null 2>&1
```

- `--lives=N` sets how many lives to run. `--seed=S` sets the base seed, and life `i` uses `seed(S + i)`. `--out=res://...csv` sets the output path, which defaults to `res://docs/experiments/data/calendar_baseline.csv`.
- The runner writes the CSV and a Markdown summary with the same name (`calendar_baseline.md`). The tables below come from that summary.
- Send stdout to a file or to `/dev/null`. In Git Bash, piping it through `grep` or `tail` slowed the run from about 0.3 s to 5.5 s per life.

## What one life is

`scripts/sim/monte_carlo_baseline.gd` does the following for each life:

1. It calls `seed(base + i)`. It then resets the world: the calendar goes back to Y1 M1 W1 D1, and coaches, contracts and relationships are cleared. It regenerates the `RM` roster and rolls a new monster with `GM._start_new_wrestler()`.
2. It rolls CareerSimulator's strategy. 25% of lives are specialists, and a specialist drills one stat and never trains a second one.
3. Each day, it picks an action with `CareerSimulator._choose_action`, applies it with `TrainingSystem.apply_training`, then calls `GM.advance_day()`.
4. It reproduces CareerSimulator's fame stub. When the day after the advance is 6 or 7, the monster appears on a show. The appearance counts as a PLE if `PromotionResource.is_ple_week(GM.week)` is true (week 4), and as TV otherwise.
5. The life ends when `advance_day()` reports a death.

The runner changes no gameplay code. It closes the SessionLogger file, because a full run would otherwise write a session log of about 40 MB. Closing it made no measurable speed difference: 114 vs 115 ms/life over 10 lives each, with identical results.

Each life depends only on its seed. Seeds 1500 to 1502, run on their own, produced rows byte-identical to the same seeds inside the 2000-life run.

## Results: 2000 lives, seeds 1 to 2000

Wall clock was 617.6 s, or 309 ms per life, with stdout redirected to a file. With stdout sent to `/dev/null`, a 10-life sample ran at about 115 ms per life. Most of the remaining cost is console output of the `[EVT]` lines from `GM`/`SL` (about 340 lines per life).

| Metric | n | p5 | p25 | p50 | p75 | p95 | mean |
|---|---|---|---|---|---|---|---|
| Lifespan (days) | 2000 | 1858 | 2009 | 2197 | 2377 | 2518 | 2194.8 |
| Lifespan (weeks) | 2000 | 265 | 287 | 313 | 339 | 359 | 313.1 |
| Rookie->Pro (day) | 1821 | 876 | 876 | 876 | 876 | 1086 | 900.2 |
| Pro->Legend (day) | 1799 | 1533 | 1533 | 1533 | 1533 | 1810 | 1562.5 |
| Peak (day) | 2000 | 1857 | 2007 | 2195 | 2374 | 2517 | 2192.9 |
| Peak core-stat sum | 2000 | 1984 | 2403 | 2721 | 3022 | 3284 | 2687.1 |
| Retire available (day) | 2000 | 900 | 1003 | 1095 | 1188 | 1306 | 1098.4 |
| TV appearances | 2000 | 398 | 432 | 471 | 510 | 540 | 470.5 |
| PLE appearances | 2000 | 132 | 142 | 156 | 168 | 178 | 155.9 |

- 179 of 2000 lives (8.9%) never reach Pro.
- 201 of 2000 lives (10.1%) never reach Legend. That is the 179 above plus 22 of the 1821 lives that reached Pro (1.2%).
- Legends reached: Legend_A 1717, Legend_B 82, Legend_C 0.

### Against the calendar

Every life starts on Y1 M1 W1 D1, so a given day of life always falls on the same calendar date. The month and week columns therefore show when in a life something happens, as read on the calendar. They do not show a seasonal effect.

| Event | M1 | M2 | M3 | M4 | M5 | M6 | M7 | M8 | M9 | M10 | M11 | M12 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Rookie->Pro | 24 | 14 | 14 | 20 | 11 | 9 | 14 | 1627 | 23 | 26 | 21 | 18 |
| Pro->Legend | 20 | 17 | 16 | 7 | 12 | 11 | 1610 | 27 | 22 | 14 | 22 | 21 |
| Peak | 153 | 154 | 135 | 135 | 185 | 247 | 220 | 163 | 146 | 149 | 162 | 151 |
| Death | 150 | 162 | 132 | 135 | 186 | 240 | 228 | 164 | 142 | 154 | 164 | 143 |

| Event | W1 | W2 | W3 | W4 |
|---|---|---|---|---|
| Rookie->Pro | 44 | 1668 | 55 | 54 |
| Pro->Legend | 50 | 46 | 51 | 1652 |
| Peak | 514 | 493 | 507 | 486 |
| Death | 532 | 478 | 529 | 461 |

## What the numbers say

- **Evolution runs on a fixed clock.** 1605 of 1821 Pro evolutions (88%) happen exactly on day 876, which is the `DAYS_LIVED` gate in `khet_line.tres`. 1599 of 1799 Legend evolutions (89%) happen exactly on day 1533. The stat floors are already met when the gates open. Day 876 is always Y3 M8 W2 and day 1533 is always Y5 M7 W4, which is why the calendar tables show single spikes. Today, evolution is a calendar event in practice.
- **Peak is death.** No mechanic lowers core stats, so the stat sum is highest on the last training day. In 1155 lives the peak came 1 day before death, in 1986 of 2000 lives it came within 10 days, and it was never more than 18 days before death. Prime and decline do not exist yet, so the spec's "peak lines up with a tentpole" has nothing to line up until a decline curve does.
- **Every never-Pro life is a specialist that neglected a Pro-gate stat.** The 179 never-Pro lives are exactly the specialists that never train stamina (86) or technique (93). Rookie->Pro needs stamina 180 and technique 130. The 22 lives that reach Pro but never Legend are mostly specialists that neglect charisma (Legend A needs 200), with a few others.
- **Legend C is unreachable in the sim.** It needs `championship_won`, and nothing in the simulated loop fires that event.
- **Lifespan is uniform.** Khet rolls 2190 ± 365 days (`lifespan_base` and `lifespan_variance`), so lifespan spans about 1825 to 2555 days with no shape. The bump in deaths around M6 and M7 comes from that window covering those months one more time. It is not a seasonal effect.
- **Show counts are inflated by the stub.** The fame stub counts every day 6 and day 7, so the monster appears on 2 shows every week. Week 4 gives 2 PLE appearances a month, not 1. Fame and show events stop at fame 100, which comes about 17 weeks in, but the count keeps going. Read TV and PLE as "weekend show days alive", not as booked appearances. That is about 471 TV and 156 PLE days per life.
- **Retirement unlocks at about half of life** (median day 1095 of 2197). This matches the 0.45 to 0.55 threshold `GM` rolls.

## Data

- `docs/experiments/data/calendar_baseline.csv` has one row per life (220 KB). The `strategy` column reads `balanced` or `specialist_<drilled>_neglect_<never trained>`. An empty evolution cell means the monster never reached that stage.
- `docs/experiments/data/calendar_baseline.md` is the raw summary the runner wrote, including counts by strategy.
