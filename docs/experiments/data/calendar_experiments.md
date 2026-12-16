# Calendar experiments: generated summary

Written by `scripts/sim/calendar_experiments.gd --mode=summarize`. Every number below is measured; the interpretation is in `docs/experiments/calendar-experiments.md`.

## Done-means distributions (daily policy, current order)

2000 lives in 100 games of 20 lives; each monster is born on its predecessor's death day.

| Metric | n | p5 | p25 | p50 | p75 | p95 | mean | operator target |
|---|---|---|---|---|---|---|---|---|
| Lifespan (days) | 2000 | 1865 | 2007 | 2195 | 2372 | 2519 | 2190.7 | TBD |
| Lifespan (years of 336 days) | 2000 | 5.6 | 6 | 6.5 | 7.1 | 7.5 | 6.5 | TBD |
| TV appearances per life | 2000 | 225 | 244 | 265 | 288 | 321 | 267.6 | TBD |
| PLE appearances per life | 2000 | 14 | 17 | 43 | 57 | 68 | 37.8 | TBD |
| Tentpoles alive for, 1/yr | 2000 | 5 | 6 | 7 | 7 | 8 | 6.5 | TBD |
| Tentpoles alive for, 2/yr | 2000 | 11 | 12 | 13 | 14 | 15 | 13 | TBD |
| Tentpoles alive for, 4/yr | 2000 | 22 | 24 | 26 | 28 | 30 | 26.1 | TBD |
| Tentpoles alive for, 6/yr | 2000 | 33 | 36 | 39 | 42 | 45 | 39.1 | TBD |
| Surprises per life | 2000 | 32 | 39 | 44 | 49 | 57 | 43.9 | TBD |
| Surprises per game year | 12989 | 3 | 5 | 7 | 8 | 11 | 6.7 | TBD |

| Check over the daily run | violations | checked |
|---|---|---|
| Show placement: PLE only on week 4 day 7, TV on every scheduled day (promotion-weeks) | 0 | 3740832 |
| Game years simulated (full years) | 0 | 12989 |
| HIDDEN or unreached HINTED entries in player_view at each death | 0 | 2000 |
| Deaths without a hint >= 28 days before | 0 | 2000 |
| Days where lifespan_days != lifespan_end - today | 0 | 2000 |

## Experiment 1: per-day choice vs one weekly plan

| Metric | daily | weekly |
|---|---|---|
| Lives | 2000 | 2000 |
| Decision points per life (days / weekly plans) | 2190.7 | 314.3 |
| Actions per life (days acted) | 2190.7 | 2194.4 |
| Meaningful decisions per life (see definition) | 1437.3 | 1442.6 |
| Decision points with >= 1 meaningful decision, % | 65.6 | 100 |
| TV worked per life | 267.6 | 269.1 |
| TV skipped per life (fatigue >= 70 or not planned) | 207.1 | 206.7 |
| PLE worked per life | 37.8 | 36.7 |
| PLE skipped per life | 40.5 | 41.6 |
| Weeks a show day changed under the plan (promotion moved mid-week) | 0 | 4.7 |
| Weeks fatigue >= 70 hit a planned non-rest day | 0 | 0 |
| Days acted at fatigue >= 70 (overwork) | 0 | 0 |
| Reached Pro, % | 93.2 | 91.5 |
| Reached a Legend stage, % | 87 | 86 |
|   Legend_A, % | 31.8 | 28.3 |
|   Legend_B, % | 1.7 | 1.5 |
|   Legend_C, % | 53.5 | 56.2 |
| Rookie->Pro age, p50 | 876 | 876 |
| Pro->Legend age, p50 | 1533 | 1533 |
| Fame at death, mean | 99.3 | 99.4 |
| Core-stat sum at death, p50 | 2340 | 2328 |
| Career stress at death, mean | 0 | 0 |

## Experiment 2: surprise timing

| Mode | seeds | save/load trace identical, % | surprises per 3-year run | fired surprises on the calendar the day before, % | HIDDEN surprises pending at the nudge day | season 1 changed / after nudge | season 2 changed / total | season 3 changed / total |
|---|---|---|---|---|---|---|---|---|
| PREROLL_SEASON | 500 | 100 | 20.3 | 100 | 10.1 | 0 / 1665 | 0 / 3380 | 5559 / 3342 |
| ROLL_ON_DAY | 500 | 100 | 20.2 | 0 | 0 | 2569 / 1708 | 5810 / 3334 | 6310 / 3385 |

## Experiment 3: resolution order inside advance_day

| Observable | current | resolve_before_tick | age_after_resolve | evolution_before_resolve | week_before_resolve |
|---|---|---|---|---|---|
| Lives | 2000 | 2000 | 2000 | 2000 | 2000 |
| Days acted minus rolled lifespan, mean | 0 | 0.1 | 0 | 0 | 0 |
| days_lived at death minus rolled lifespan, mean | 0 | 0.1 | -0.1 | 0 | 0 |
| Newborn days_lived after its birth advance, mean | 0 | 0 | 1 | 0 | 0 |
| Days per life where lifespan_days != end - today, mean | 0 | 2074.5 | 2081.4 | 0 | 0 |
| Lives whose last action was a show on the lifespan_end day, % | 0 | 13.2 | 0 | 0 | 0 |
| Evolutions in the advance that killed the monster | 0 | 0 | 0 | 0 | 0 |
| Deaths on week day 1 | 293 | 293 | 286 | 293 | 305 |
|   of those, week_started sent to the dying monster | 0 | 0 | 0 | 0 | 305 |
| Contract offers in the advance that killed the monster | 0 | 0 | 0 | 0 | 305 |
| Reached a Legend stage, % | 87 | 85.3 | 86.3 | 87 | 86.3 |
| TV worked per life, mean | 267.6 | 266.5 | 267.4 | 267.6 | 267.9 |
| PLE worked per life, mean | 37.8 | 37.7 | 37.7 | 37.8 | 37.4 |

## Experiment 4: big events per life by tentpole and tournament density

Tentpoles sit on the PLE day of evenly spaced months; a tournament fills week 2 of its month. An event counts when the monster is alive on its first day.

| Density per year | p5 per life | p50 | p95 | mean | per lived year |
|---|---|---|---|---|---|
| 1 tentpoles + 0 tournaments | 5 | 7 | 8 | 6.5 | 1 |
| 1 tentpoles + 1 tournaments | 11 | 13 | 15 | 13 | 2 |
| 1 tentpoles + 2 tournaments | 16 | 20 | 22 | 19.5 | 3 |
| 2 tentpoles + 0 tournaments | 11 | 13 | 15 | 13 | 2 |
| 2 tentpoles + 1 tournaments | 16 | 20 | 23 | 19.5 | 3 |
| 2 tentpoles + 2 tournaments | 22 | 26 | 30 | 26.1 | 4 |
| 4 tentpoles + 0 tournaments | 22 | 26 | 30 | 26.1 | 4 |
| 4 tentpoles + 1 tournaments | 28 | 33 | 38 | 32.6 | 5 |
| 4 tentpoles + 2 tournaments | 33 | 39 | 45 | 39.1 | 6 |
| 6 tentpoles + 0 tournaments | 33 | 39 | 45 | 39.1 | 6 |
| 6 tentpoles + 1 tournaments | 39 | 46 | 53 | 45.6 | 7 |
| 6 tentpoles + 2 tournaments | 44 | 52 | 60 | 52.1 | 8 |

## Experiment 5: hint lead time

| Lead K | shows after hint, mean | p50 | PLEs after, mean | tentpoles after (2/yr), mean | >= 1 tentpole after (2/yr), % | tentpoles after (4/yr), mean | >= 1 (4/yr), % | hint after retire unlock, % | hint in a PLE week, % | hint in a tentpole week (2/yr), % | (4/yr), % |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 7 days | 1 | 1 | 0.1 | 0 | 4.5 | 0.1 | 8.5 | 100 | 24.5 | 4.5 | 8.5 |
| 14 days | 2 | 2 | 0.3 | 0.1 | 9.1 | 0.2 | 17.5 | 100 | 25.8 | 4.5 | 9 |
| 28 days | 4 | 4 | 0.5 | 0.2 | 16.6 | 0.3 | 34.3 | 100 | 25.8 | 3.6 | 8.3 |
| 56 days | 8 | 8 | 1.1 | 0.3 | 33.5 | 0.7 | 66.8 | 100 | 25.8 | 4.1 | 8.2 |
| 112 days | 16 | 16 | 2.1 | 0.7 | 67 | 1.3 | 100 | 100 | 25.8 | 4.7 | 8.3 |

## Experiment 6: peak window vs tentpoles

Share of lives whose peak window (point peak +/- 14 days, or the plateau) contains a tentpole. Cells marked * fall in the 25-60% band.

| Combination | 2 tentpoles/yr, % | 4 tentpoles/yr, % | no evolution inside lifespan (falls back to fraction), % |
|---|---|---|---|
| flat lifespan, fraction peak | 15.9 | 34.5 * | - |
| flat lifespan, evolution peak | 15.5 | 31.6 * | 6.8 |
| flat lifespan, plateau peak | 100 | 100 | - |
| short lifespan, fraction peak | 18.2 | 36.3 * | - |
| short lifespan, evolution peak | 16.6 | 33.8 * | 11.9 |
| short lifespan, plateau peak | 99 | 100 | - |
| long lifespan, fraction peak | 17.1 | 34.9 * | - |
| long lifespan, evolution peak | 15.9 | 31.6 * | 6.8 |
| long lifespan, plateau peak | 100 | 100 | - |

| Lifespan distribution | p5 days | p50 | p95 |
|---|---|---|---|
| flat | 1865 | 2195 | 2519 |
| short | 1038 | 1352 | 1649 |
| long | 2722 | 3039 | 3330 |

Long lifespans: 13% of lives had not reached Legend by their simulated death, so their evolution age past it is unknown (treated as no Legend).

