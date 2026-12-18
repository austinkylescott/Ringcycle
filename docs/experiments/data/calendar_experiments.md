# Calendar experiments: generated summary

Written by `scripts/sim/calendar_experiments.gd --mode=summarize`. Every number below is measured; the interpretation is in `docs/experiments/calendar-experiments.md`.

## Done-means distributions (daily policy, current order)

1920 lives in 96 games of 20 lives; each monster is born on its predecessor's death day.

| Metric | n | p5 | p25 | p50 | p75 | p95 | mean | operator target |
|---|---|---|---|---|---|---|---|---|
| Lifespan (days) | 1920 | 1864 | 2014 | 2192 | 2379 | 2516 | 2193.8 | TBD |
| Lifespan (years of 336 days) | 1920 | 5.5 | 6 | 6.5 | 7.1 | 7.5 | 6.5 | TBD |
| TV appearances per life | 1920 | 412 | 445 | 484 | 525 | 556 | 484.9 | TBD |
| PLE appearances per life | 1920 | 67 | 72 | 78 | 85 | 90 | 78.2 | TBD |
| Tentpoles alive for, 1/yr | 1920 | 5 | 6 | 7 | 7 | 8 | 6.5 | TBD |
| Tentpoles alive for, 2/yr | 1920 | 11 | 12 | 13 | 14 | 15 | 13 | TBD |
| Tentpoles alive for, 4/yr | 1920 | 22 | 24 | 26 | 28 | 30 | 26.1 | TBD |
| Tentpoles alive for, 6/yr | 1920 | 33 | 36 | 39 | 42 | 45 | 39.2 | TBD |
| Surprises per life | 1920 | 31 | 39 | 44 | 49 | 57 | 44.1 | TBD |
| Surprises per game year | 12486 | 3 | 5 | 7 | 8 | 11 | 6.7 | TBD |

| Check over the daily run | violations | checked |
|---|---|---|
| Show placement: each show's episode on its weekday, PLE only on week 4 day 7 (promotion-weeks) | 0 | 599328 |
| Game years simulated (full years) | 0 | 12486 |
| HIDDEN or unreached HINTED entries in player_view at each death | 0 | 1920 |
| Deaths without a hint >= 112 days before | 0 | 1920 |
| Days where lifespan_days != lifespan_end - today | 0 | 1920 |

## Experiment 1: per-day choice vs one weekly plan

| Metric | daily | weekly |
|---|---|---|
| Lives | 1920 | 1920 |
| Decision points per life (days / weekly plans) | 2193.8 | 313.8 |
| Actions per life (days acted) | 2193.8 | 2190.5 |
| Meaningful decisions per life (see definition) | 1429.9 | 1428.9 |
| Decision points with >= 1 meaningful decision, % | 65.2 | 99.9 |
| TV worked per life | 484.9 | 483.8 |
| TV skipped per life (fatigue >= 70 or not planned) | 142 | 142 |
| PLE worked per life | 78.2 | 78.2 |
| PLE skipped per life | 0.1 | 0 |
| Weeks a show day changed under the plan (promotion moved mid-week) | 0 | 0 |
| Weeks fatigue >= 70 hit a planned non-rest day | 0 | 6 |
| Days acted at fatigue >= 70 (overwork) | 0 | 7.6 |
| Reached Pro, % | 92.4 | 90.2 |
| Reached a Legend stage, % | 89.1 | 87 |
|   Legend_A, % | 24.5 | 24.2 |
|   Legend_B, % | 2 | 2.2 |
|   Legend_C, % | 62.6 | 60.6 |
| Rookie->Pro age, p50 | 876 | 876 |
| Pro->Legend age, p50 | 1533 | 1533 |
| Fame at death, mean | 99.3 | 99.2 |
| Core-stat sum at death, p50 | 2286 | 2267 |
| Career stress at death, mean | 0 | 0.1 |

## Experiment 2: surprise timing

| Mode | seeds | save/load trace identical, % | surprises per 3-year run | fired surprises on the calendar the day before, % | HIDDEN surprises pending at the nudge day | season 1 changed / after nudge | season 2 changed / total | season 3 changed / total |
|---|---|---|---|---|---|---|---|---|
| PREROLL_SEASON | 498 | 100 | 20.1 | 100 | 10.1 | 0 / 1656 | 0 / 3362 | 6308 / 3250 |
| ROLL_ON_DAY | 498 | 100 | 20.1 | 0 | 0 | 3169 / 1670 | 6502 / 3314 | 6451 / 3329 |

## Experiment 3: resolution order inside advance_day

| Observable | current | resolve_before_tick | age_after_resolve | evolution_before_resolve | week_before_resolve |
|---|---|---|---|---|---|
| Lives | 1920 | 1920 | 1920 | 1920 | 1920 |
| Days acted minus rolled lifespan, mean | 0 | 0.1 | 0 | 0 | 0 |
| days_lived at death minus rolled lifespan, mean | 0 | 0.1 | -0.1 | 0 | 0 |
| Newborn days_lived after its birth advance, mean | 0 | 0 | 1 | 0 | 0 |
| Days per life where lifespan_days != end - today, mean | 0 | 2077.4 | 2070.8 | 0 | 0 |
| Lives whose last action was a show on the lifespan_end day, % | 0 | 18 | 0 | 0 | 0 |
| Evolutions in the advance that killed the monster | 0 | 0 | 0 | 0 | 0 |
| Deaths on week day 1 | 267 | 289 | 261 | 267 | 281 |
|   of those, week_started sent to the dying monster | 0 | 0 | 0 | 0 | 281 |
| Pushes in the advance that killed the monster | 0 | 0 | 0 | 0 | 0 |
| Reached a Legend stage, % | 89.1 | 88.6 | 87.8 | 89.1 | 89.3 |
| TV worked per life, mean | 484.9 | 483.6 | 482.4 | 484.9 | 483.8 |
| PLE worked per life, mean | 78.2 | 78 | 77.8 | 78.2 | 78 |

## Experiment 4: big events per life by tentpole and tournament density

Tentpoles sit on the PLE day of evenly spaced months; a tournament fills week 2 of its month. An event counts when the monster is alive on its first day.

| Density per year | p5 per life | p50 | p95 | mean | per lived year |
|---|---|---|---|---|---|
| 1 tentpoles + 0 tournaments | 5 | 7 | 8 | 6.5 | 1 |
| 1 tentpoles + 1 tournaments | 11 | 13 | 15 | 13 | 2 |
| 1 tentpoles + 2 tournaments | 16 | 20 | 23 | 19.6 | 3 |
| 2 tentpoles + 0 tournaments | 11 | 13 | 15 | 13 | 2 |
| 2 tentpoles + 1 tournaments | 16 | 20 | 23 | 19.6 | 3 |
| 2 tentpoles + 2 tournaments | 22 | 26 | 30 | 26.1 | 4 |
| 4 tentpoles + 0 tournaments | 22 | 26 | 30 | 26.1 | 4 |
| 4 tentpoles + 1 tournaments | 28 | 33 | 37 | 32.6 | 5 |
| 4 tentpoles + 2 tournaments | 33 | 39 | 45 | 39.1 | 6 |
| 6 tentpoles + 0 tournaments | 33 | 39 | 45 | 39.2 | 6 |
| 6 tentpoles + 1 tournaments | 39 | 46 | 52 | 45.7 | 7 |
| 6 tentpoles + 2 tournaments | 44 | 52 | 60 | 52.2 | 8 |

## Experiment 5: hint lead time

| Lead K | shows after hint, mean | p50 | PLEs after, mean | tentpoles after (2/yr), mean | >= 1 tentpole after (2/yr), % | tentpoles after (4/yr), mean | >= 1 (4/yr), % | hint after retire unlock, % | hint in a PLE week, % | hint in a tentpole week (2/yr), % | (4/yr), % |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 7 days | 1.6 | 2 | 0.2 | 0.1 | 5 | 0.1 | 9.5 | 100 | 26 | 5 | 9.5 |
| 14 days | 3.2 | 3 | 0.4 | 0.1 | 8.8 | 0.2 | 17.6 | 100 | 26.1 | 3.8 | 8.1 |
| 28 days | 6.5 | 6 | 0.9 | 0.2 | 16.6 | 0.3 | 33.8 | 100 | 24.2 | 3.7 | 7.8 |
| 56 days | 12.9 | 13 | 1.9 | 0.3 | 33.1 | 0.7 | 67.6 | 100 | 24.2 | 3.9 | 8.3 |
| 112 days | 27.7 | 28 | 3.9 | 0.7 | 66.4 | 1.3 | 100 | 100 | 24.2 | 4.1 | 7.8 |

## Experiment 6: peak window vs tentpoles

Share of lives whose peak window (point peak +/- 14 days, or the plateau) contains a tentpole. Cells marked * fall in the 25-60% band.

| Combination | 2 tentpoles/yr, % | 4 tentpoles/yr, % | no evolution inside lifespan (falls back to fraction), % |
|---|---|---|---|
| flat lifespan, fraction peak | 15.7 | 30.8 * | - |
| flat lifespan, evolution peak | 15.5 | 32.5 * | 7.6 |
| flat lifespan, plateau peak | 100 | 100 | - |
| short lifespan, fraction peak | 17.6 | 35.7 * | - |
| short lifespan, evolution peak | 17 | 33.8 * | 10.3 |
| short lifespan, plateau peak | 99.2 | 100 | - |
| long lifespan, fraction peak | 17.1 | 34.1 * | - |
| long lifespan, evolution peak | 15.6 | 32.6 * | 7.6 |
| long lifespan, plateau peak | 100 | 100 | - |

| Lifespan distribution | p5 days | p50 | p95 |
|---|---|---|---|
| flat | 1864 | 2192 | 2516 |
| short | 1038 | 1355 | 1649 |
| long | 2722 | 3039 | 3331 |

Long lifespans: 10.9% of lives had not reached Legend by their simulated death, so their evolution age past it is unknown (treated as no Legend).

## Experiment 7: titles

A PLE cycle ends at each PLE. Eligible: the wrestler's card position, or a midcard title, makes them eligible for a title at that PLE. Busy: they worked at least 5 of the cycle's 8 episodes. In the title picture: in a No. 1 Contender's match, or the contender outright. Operator target: a title shot every 2 to 3 busy eligible cycles. Titles.CONTENDER_MIN_WINS = 3.

| Metric | value |
|---|---|
| PLE cycles lived | 150396 |
| Eligible cycles, % of cycles | 84.6 |
| Busy eligible cycles, % of eligible | 93.6 |
| Busy eligible cycles in the title picture, % | 42.3 |
|   of those, the only qualifier (contender outright), % | 88.8 |
|   of the rest, No. 1 Contender's matches won (one not worked counts as lost), % | 39.8 |
| Title shots per busy eligible cycle | 0.395 |
|   one title shot every N busy eligible cycles | 2.53 |
| Title shots per eligible cycle, any workload | 0.389 |
| Title shots worked (PLE worked), % | 99.6 |
| Title wins per life, mean | 3.82 |
| Lives that won a title, % | 98 |
| Title defenses as champion per life, mean | 8.16 |
| Episode title matches per title per PLE cycle | 0.240 |
| PLE title matches per title per PLE | 0.460 |

### Win requirement sweep

| Wins to qualify | lives | busy eligible cycles | in the title picture, % | title shots per busy eligible cycle | one every N cycles |
|---|---|---|---|---|---|
| 2 | 960 | 60044 | 52.9 | 0.441 | 2.27 |
| 3 (current) | 960 | 59823 | 42.5 | 0.396 | 2.52 |
| 4 | 960 | 59928 | 31.5 | 0.308 | 3.25 |
| 5 | 960 | 60619 | 21.4 | 0.212 | 4.72 |

