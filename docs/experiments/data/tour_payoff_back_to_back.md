# Back-to-back tours against a balanced plan

Written by `scripts/sim/tour_payoff.gd --mode=back_to_back`: 100 game seeds, 0 samples skipped (death in the window), 31 s.

Injury chance per roll at 80+ fatigue: 0.040.

Each row is the mean change over 120 days from the same saved state. Fatigue is the value at the window's end. A balanced plan plays the daily policy for 14 days between tours.

## Rookie, age 150

| Plan | Core stats | x train | Fame | Fatigue at end | Shows | Tours | Injuries | Moves |
|---|---|---|---|---|---|---|---|---|
| train | +106.4 | 1.00 | +8.4 | 70 | 17.0 | 0.0 | 0.00 | 0.00 |
| strong_style chained | +213.2 | 2.00 | +9.2 | 98 | 0.0 | 6.3 | 3.14 | 2.23 |
| rotate chained | +201.2 | 1.89 | +7.3 | 93 | 0.0 | 7.1 | 3.14 | 1.89 |
| rotate balanced | +191.8 | 1.80 | +5.6 | 93 | 3.8 | 4.0 | 1.91 | 0.96 |

## Pro, age 700

| Plan | Core stats | x train | Fame | Fatigue at end | Shows | Tours | Injuries | Moves |
|---|---|---|---|---|---|---|---|---|
| train | +106.3 | 1.00 | +9.3 | 57 | 17.3 | 0.0 | 0.00 | 0.00 |
| strong_style chained | +192.7 | 1.81 | +9.3 | 96 | 0.0 | 6.5 | 3.07 | 2.34 |
| rotate chained | +194.1 | 1.82 | +7.2 | 94 | 0.0 | 7.1 | 2.99 | 1.84 |
| rotate balanced | +202.7 | 1.91 | +5.0 | 95 | 4.1 | 4.0 | 1.64 | 0.94 |
