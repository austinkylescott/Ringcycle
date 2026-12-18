# Titles, appearances and fame: the calendar experiments after one promotion

Build step 6 of `docs/design/one-promotion.md`. This reruns the calendar experiments on the one promotion with two shows, titles and No. 1 Contender's matches. It compares appearances and fame with the run before PR 1, and measures title shots per PLE cycle against the ADR 0001 target.

The full tables are in `data/calendar_experiments.md`, which the runner writes. The "before PR 1" column comes from the same runner on the commit before PR 1: six promotions, one title a promotion, and no contender's matches. Both runs use the daily policy, 1920 lives in 96 games of 20, with the same game seeds.

## Rerun it

```sh
G="C:/Users/austi/AppData/Local/Programs/Godot/Godot_v4.8-stable_win64_console.exe"
"$G" --headless --path . --import
GODOT="$G" SHARDS=6 bash scripts/sim/run_calendar_experiments.sh
```

The run took 32 minutes on this machine (measured): 1310 s for the six lives runs, 141 s for the surprise seeds and 482 s for the win requirement sweep. That is about 14 minutes more than before PR 1. The added cost is the NPC card every episode now runs, plus the sweep.

The title numbers are experiment 7. `TITLE_WINS_SWEEP` (default `2 3 4 5`) and `TITLE_GAMES` (default 48) set the sweep. `--mode=summarize --sections=titles` writes experiment 7 on its own.

## Appearances and fame

| Per life, daily policy | Before PR 1 | Now |
|---|---:|---:|
| TV appearances, mean | 268.7 | 484.9 |
| TV appearances, p5 / p50 / p95 | 227 / 267 / 321 | 412 / 484 / 556 |
| TV skipped (fatigue 70 or more), mean | 205.8 | 142 |
| PLE appearances, mean | 37 | 78.2 |
| PLE skipped, mean | 41.2 | 0.1 |
| Fame at death, mean | 99.2 | 99.3 |
| Lives that die at the 100-fame cap, % | 80.4 | 85.1 |
| Reached a Legend stage, % | 86.7 | 89.1 |
| Lifespan, mean days | 2190.5 | 2193.8 |

- **TV appearances rose 80%.** The promotion now airs two episodes a week, and the policy works every show below 70 fatigue. Episodes on offer went from about 73 to 96 a year (worked plus skipped, over a 6.5-year life). The policy also skips fewer of them.
- **PLE appearances doubled.** Before PR 1, more than half of all PLEs were skipped at 70 fatigue. Now almost none are. Inferred: the two episodes fall on Tuesday and Friday, so fatigue has fallen by the Sunday PLE. The data does not record fatigue on PLE days.
- **Fame tells little.** Fame is capped at 100, and 4 lives in 5 die at the cap in both runs. The share at the cap rose by 4.7 points, which fits the extra appearances and the champion's ×1.25. The run does not record the day a life first hits the cap, so it cannot say how much sooner that happens.

## Title shots per PLE cycle

A PLE cycle ends at each PLE. A cycle is *eligible* when the wrestler's card position, or a midcard title, makes them eligible for a title. It is *busy* when they worked at least 5 of its 8 episodes. The target is a title shot every 2 to 3 busy eligible cycles.

| Daily policy, `CONTENDER_MIN_WINS` = 3 | Value |
|---|---:|
| PLE cycles lived | 150,396 |
| Eligible cycles, % of cycles | 84.6 |
| Busy eligible cycles, % of eligible | 93.6 |
| Busy eligible cycles in the title picture, % | 42.3 |
| of those, the only qualifier (contender outright), % | 88.8 |
| of the rest, No. 1 Contender's matches won, % | 39.8 |
| **Title shots per busy eligible cycle** | **0.395, one every 2.53 cycles** |
| Title shots worked (PLE worked), % | 99.6 |
| Lives that won a title, % | 98 |
| Episode title matches per title per PLE cycle | 0.240 |
| PLE title matches per title per PLE | 0.460 |

The target holds at 3 wins: one shot every 2.53 busy eligible cycles. Episode defenses land at 0.24 per title per cycle, against the design's one every 4 cycles (0.25).

**What limits the rate.** The player's own qualifying is the gate. They reach 3 wins since the last PLE in 42% of busy cycles. Once they qualify, they usually get the shot: in 89% of those cycles they are the only qualifier, and they win 40% of the real contender's matches. NPCs rarely qualify, because an NPC works only its home show's 4 episodes a cycle and wrestles on about 2 in 3 of them (inferred: a show's cast starts with 3 at each card position, and the card pairs off 2). A player who works both shows gets up to 8 matches. So the win requirement mostly sets how often the player qualifies, and only a little how often they face NPCs for the shot.

### The win requirement sweep

The daily policy over 48 games for each value (data in `data/calendar_experiments.md`):

| Wins to qualify | In the title picture, % | Title shots per busy eligible cycle | One shot every N cycles |
|---:|---:|---:|---:|
| 2 | 52.9 | 0.441 | 2.27 |
| **3 (kept)** | 42.5 | 0.396 | 2.52 |
| 4 | 31.5 | 0.308 | 3.25 |
| 5 | 21.4 | 0.212 | 4.72 |

3 lands in the middle of the 2 to 3 band. 2 is also inside it, near the fast edge, and 4 misses it. `Titles.CONTENDER_MIN_WINS` stays at the design's 3.

## Win rates by stat gap

`ShowManager.roll_finals` now takes any number of scores. For two scores it draws the same numbers in the same order as before. Rerunning `scripts/sim/matchup_odds.gd` rewrote `data/matchup_odds.md` byte for byte, so `matchup-odds.md` still holds: about 50/50 at comparable stats, whatever the card-position gap. At equal scores each of 2, 3 or 4 wrestlers wins about 1 in N (calendar test, 6000 rolls each).

## Choices made in this build

These are reversible defaults:

- **Title names.** "Clash Midcard Title", "Clash World Title", "Uprising Midcard Title" and "Uprising World Title" (`Titles.KINDS` and `Titles.create`).
- **First champions.** The strongest eligible NPC on each show's cast, by combat score.
- **One qualifier.** They are the No. 1 Contender outright, with no match.
- **Midcard champions.** A reigning midcard champion is eligible for the world title and no longer for a midcard title, so they cannot challenge for the other show's midcard title.
- **Filling a title match.** A Big Four PLE with no contender, or a vacant title, takes the eligible NPC on the show's cast with the most wins since the last PLE who has no other title match that night. Ties go to cast order. The player is never a filler, so every title shot of theirs comes from a No. 1 Contender's match.
- **Episode defenses.** A title is defended with chance 1/12 on each of its show's 3 episodes outside the PLE week, against that filler. A player-champion defends only if they work that episode.
- **Missed matches.** A No. 1 Contender's match the player was booked in but did not work goes on without them at the PLE. A title match the player does not work lapses, and the champion keeps the title.
- **The NPC card.** Every episode pairs off its show's cast at each card position, worked or not. Without it, NPCs above the player's position never wrestled and could never qualify. It also gives NPCs more matches toward the push.
