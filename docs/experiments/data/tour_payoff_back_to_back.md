# Back-to-back tours against a balanced plan

Written by `scripts/sim/tour_payoff.gd --mode=back_to_back`: 100 game seeds, 0 samples skipped (death in the window), 43 s.

Injury chance per roll at 80+ fatigue: 0.040.

Each row is the mean change over 120 days from the same saved state. Fatigue is the value at the window's end. A balanced plan plays the daily policy for 14 days between tours.

## Rookie, age 150

| Plan | Core stats | x train | Fame | Fatigue at end | Shows | Tours | Injuries | Moves |
|---|---|---|---|---|---|---|---|---|
| train | +106.3 | 1.00 | +11.0 | 60 | 30.8 | 0.0 | 0.00 | 0.00 |
| strong_style chained | +190.6 | 1.79 | +9.4 | 98 | 0.0 | 6.3 | 3.03 | 2.30 |
| rotate chained | +192.1 | 1.81 | +7.2 | 94 | 0.0 | 7.1 | 2.92 | 1.70 |
| rotate balanced | +211.3 | 1.99 | +10.8 | 95 | 9.8 | 4.0 | 1.31 | 1.13 |

## Pro, age 700

| Plan | Core stats | x train | Fame | Fatigue at end | Shows | Tours | Injuries | Moves |
|---|---|---|---|---|---|---|---|---|
| train | +107.0 | 1.00 | +0.2 | 37 | 30.4 | 0.0 | 0.00 | 0.00 |
| strong_style chained | +188.3 | 1.76 | +1.5 | 97 | 0.0 | 6.3 | 3.01 | 2.28 |
| rotate chained | +190.3 | 1.78 | +1.5 | 94 | 0.0 | 7.1 | 2.85 | 1.86 |
| rotate balanced | +195.8 | 1.83 | +0.4 | 88 | 10.3 | 4.0 | 1.51 | 0.94 |
