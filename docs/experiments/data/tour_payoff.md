# Tour payoff against training

Written by `scripts/sim/tour_payoff.gd`: 100 game seeds, 0 samples skipped (death in the window), 94 s.

Each row is the mean change over one window: the booking day, the tour's days, then 7 recovery days. `train` plays the policy the whole window. Fatigue is the value at the window's end. Shows counts the player's shows worked.

## Rookie, age 150: Strong Style Excursion — 21 days (Power, Toughness)

| Arm | Core stats | vs train | x train | Focus stats | Fame | Fatigue at end | Shows | Moves |
|---|---|---|---|---|---|---|---|---|
| train | +25.0 | +0.0 | 1.0 | +7.9 | +1.0 | 55 | 4.0 | 0.00 |
| x0.5 gains, +0 fatigue/day | +60.8 | +35.8 | 2.4 | +56.1 | +6.0 | 70 | 1.0 | 1.00 |
| x0.5 gains, +3 fatigue/day | +38.2 | +13.2 | 1.5 | +34.2 | +6.0 | 50 | 0.0 | 1.00 |
| x0.5 gains, +6 fatigue/day | +33.2 | +8.3 | 1.3 | +29.3 | +6.0 | 50 | 0.0 | 1.00 |
| x1.0 gains, +0 fatigue/day | +102.2 | +77.2 | 4.1 | +97.5 | +6.2 | 70 | 1.0 | 1.00 |
| x1.0 gains, +3 fatigue/day | +65.8 | +40.8 | 2.6 | +61.8 | +6.0 | 50 | 0.0 | 1.00 |
| x1.0 gains, +6 fatigue/day | +57.0 | +32.1 | 2.3 | +53.0 | +6.0 | 50 | 0.0 | 1.00 |
| x1.5 gains, +0 fatigue/day | +135.6 | +110.6 | 5.4 | +130.9 | +6.4 | 70 | 1.0 | 1.00 |
| x1.5 gains, +3 fatigue/day | +94.9 | +70.0 | 3.8 | +91.0 | +6.0 | 50 | 0.0 | 1.00 |
| x1.5 gains, +6 fatigue/day | +83.1 | +58.1 | 3.3 | +79.1 | +6.0 | 50 | 0.0 | 1.00 |

## Rookie, age 150: Lucha Circuit — 14 days (Agility, Charisma)

| Arm | Core stats | vs train | x train | Focus stats | Fame | Fatigue at end | Shows | Moves |
|---|---|---|---|---|---|---|---|---|
| train | +19.7 | +0.0 | 1.0 | +5.1 | +0.6 | 70 | 3.0 | 0.00 |
| x0.5 gains, +0 fatigue/day | +29.5 | +9.8 | 1.5 | +23.9 | +3.8 | 70 | 1.0 | 1.00 |
| x0.5 gains, +3 fatigue/day | +21.5 | +1.8 | 1.1 | +18.8 | +3.9 | 52 | 1.0 | 1.00 |
| x0.5 gains, +6 fatigue/day | +19.5 | -0.2 | 1.0 | +17.1 | +3.8 | 55 | 1.0 | 1.00 |
| x1.0 gains, +0 fatigue/day | +49.6 | +30.0 | 2.5 | +44.1 | +3.9 | 70 | 1.0 | 1.00 |
| x1.0 gains, +3 fatigue/day | +40.4 | +20.7 | 2.1 | +37.8 | +4.0 | 52 | 1.0 | 1.00 |
| x1.0 gains, +6 fatigue/day | +33.6 | +13.9 | 1.7 | +31.2 | +3.9 | 55 | 1.0 | 1.00 |
| x1.5 gains, +0 fatigue/day | +72.2 | +52.5 | 3.7 | +66.6 | +3.9 | 70 | 1.0 | 1.00 |
| x1.5 gains, +3 fatigue/day | +55.8 | +36.1 | 2.8 | +53.1 | +4.0 | 52 | 1.0 | 1.00 |
| x1.5 gains, +6 fatigue/day | +50.6 | +31.0 | 2.6 | +48.2 | +3.9 | 55 | 1.0 | 1.00 |

## Rookie, age 150: Dojo Camp — 21 days (Technique, Stamina)

| Arm | Core stats | vs train | x train | Focus stats | Fame | Fatigue at end | Shows | Moves |
|---|---|---|---|---|---|---|---|---|
| train | +25.0 | +0.0 | 1.0 | +10.5 | +1.0 | 55 | 4.0 | 0.00 |
| x0.5 gains, +0 fatigue/day | +58.0 | +33.0 | 2.3 | +53.9 | +2.1 | 70 | 1.0 | 0.00 |
| x0.5 gains, +3 fatigue/day | +40.1 | +15.1 | 1.6 | +36.7 | +2.0 | 50 | 0.0 | 0.00 |
| x0.5 gains, +6 fatigue/day | +38.3 | +13.3 | 1.5 | +34.9 | +2.0 | 50 | 0.0 | 0.00 |
| x1.0 gains, +0 fatigue/day | +100.0 | +75.0 | 4.0 | +95.8 | +2.3 | 70 | 1.0 | 0.00 |
| x1.0 gains, +3 fatigue/day | +69.2 | +44.2 | 2.8 | +65.8 | +2.0 | 50 | 0.0 | 0.00 |
| x1.0 gains, +6 fatigue/day | +58.9 | +33.9 | 2.4 | +55.5 | +2.0 | 50 | 0.0 | 0.00 |
| x1.5 gains, +0 fatigue/day | +150.0 | +125.0 | 6.0 | +145.8 | +2.5 | 70 | 1.0 | 0.00 |
| x1.5 gains, +3 fatigue/day | +102.6 | +77.6 | 4.1 | +99.2 | +2.0 | 50 | 0.0 | 0.00 |
| x1.5 gains, +6 fatigue/day | +91.0 | +66.0 | 3.6 | +87.6 | +2.0 | 50 | 0.0 | 0.00 |

## Pro, age 700: Strong Style Excursion — 21 days (Power, Toughness)

| Arm | Core stats | vs train | x train | Focus stats | Fame | Fatigue at end | Shows | Moves |
|---|---|---|---|---|---|---|---|---|
| train | +26.2 | +0.0 | 1.0 | +8.0 | +1.7 | 70 | 4.0 | 0.00 |
| x0.5 gains, +0 fatigue/day | +47.3 | +21.1 | 1.8 | +43.8 | +5.9 | 60 | 2.0 | 1.00 |
| x0.5 gains, +3 fatigue/day | +30.2 | +4.0 | 1.2 | +27.9 | +5.7 | 60 | 2.0 | 1.00 |
| x0.5 gains, +6 fatigue/day | +27.3 | +1.1 | 1.0 | +25.1 | +5.6 | 60 | 2.0 | 1.00 |
| x1.0 gains, +0 fatigue/day | +80.9 | +54.7 | 3.1 | +77.4 | +6.7 | 60 | 2.0 | 1.00 |
| x1.0 gains, +3 fatigue/day | +54.1 | +27.8 | 2.1 | +51.8 | +6.0 | 60 | 2.0 | 1.00 |
| x1.0 gains, +6 fatigue/day | +50.3 | +24.0 | 1.9 | +48.0 | +5.8 | 60 | 2.0 | 1.00 |
| x1.5 gains, +0 fatigue/day | +122.9 | +96.7 | 4.7 | +119.4 | +7.2 | 60 | 2.0 | 1.00 |
| x1.5 gains, +3 fatigue/day | +79.6 | +53.4 | 3.0 | +77.3 | +6.5 | 60 | 2.0 | 1.00 |
| x1.5 gains, +6 fatigue/day | +73.3 | +47.1 | 2.8 | +71.1 | +6.5 | 60 | 2.0 | 1.00 |

## Pro, age 700: Lucha Circuit — 14 days (Agility, Charisma)

| Arm | Core stats | vs train | x train | Focus stats | Fame | Fatigue at end | Shows | Moves |
|---|---|---|---|---|---|---|---|---|
| train | +19.6 | +0.0 | 1.0 | +5.4 | +1.5 | 55 | 3.0 | 0.00 |
| x0.5 gains, +0 fatigue/day | +23.4 | +3.8 | 1.2 | +18.2 | +4.0 | 55 | 1.0 | 1.00 |
| x0.5 gains, +3 fatigue/day | +20.5 | +0.9 | 1.0 | +16.5 | +4.1 | 55 | 1.0 | 1.00 |
| x0.5 gains, +6 fatigue/day | +20.0 | +0.4 | 1.0 | +16.0 | +4.1 | 55 | 1.0 | 1.00 |
| x1.0 gains, +0 fatigue/day | +50.2 | +30.7 | 2.6 | +45.1 | +4.1 | 55 | 1.0 | 1.00 |
| x1.0 gains, +3 fatigue/day | +34.7 | +15.2 | 1.8 | +30.7 | +4.1 | 55 | 1.0 | 1.00 |
| x1.0 gains, +6 fatigue/day | +30.5 | +10.9 | 1.6 | +26.5 | +4.0 | 55 | 1.0 | 1.00 |
| x1.5 gains, +0 fatigue/day | +66.3 | +46.8 | 3.4 | +61.2 | +4.2 | 55 | 1.0 | 1.00 |
| x1.5 gains, +3 fatigue/day | +49.9 | +30.3 | 2.5 | +45.9 | +4.1 | 55 | 1.0 | 1.00 |
| x1.5 gains, +6 fatigue/day | +49.2 | +29.6 | 2.5 | +45.2 | +4.1 | 55 | 1.0 | 1.00 |

## Pro, age 700: Dojo Camp — 21 days (Technique, Stamina)

| Arm | Core stats | vs train | x train | Focus stats | Fame | Fatigue at end | Shows | Moves |
|---|---|---|---|---|---|---|---|---|
| train | +26.2 | +0.0 | 1.0 | +11.0 | +1.7 | 70 | 4.0 | 0.00 |
| x0.5 gains, +0 fatigue/day | +47.1 | +20.8 | 1.8 | +44.2 | +2.1 | 60 | 2.0 | 0.00 |
| x0.5 gains, +3 fatigue/day | +32.9 | +6.6 | 1.3 | +30.9 | +1.6 | 60 | 2.0 | 0.00 |
| x0.5 gains, +6 fatigue/day | +32.1 | +5.8 | 1.2 | +30.1 | +1.6 | 60 | 2.0 | 0.00 |
| x1.0 gains, +0 fatigue/day | +85.9 | +59.7 | 3.3 | +83.0 | +2.6 | 60 | 2.0 | 0.00 |
| x1.0 gains, +3 fatigue/day | +56.3 | +30.1 | 2.1 | +54.3 | +2.0 | 60 | 2.0 | 0.00 |
| x1.0 gains, +6 fatigue/day | +51.3 | +25.1 | 2.0 | +49.3 | +2.0 | 60 | 2.0 | 0.00 |
| x1.5 gains, +0 fatigue/day | +127.9 | +101.7 | 4.9 | +125.0 | +3.2 | 60 | 2.0 | 0.00 |
| x1.5 gains, +3 fatigue/day | +84.2 | +58.0 | 3.2 | +82.2 | +2.5 | 60 | 2.0 | 0.00 |
| x1.5 gains, +6 fatigue/day | +79.2 | +52.9 | 3.0 | +77.2 | +2.5 | 60 | 2.0 | 0.00 |

## Legend, age 1300: Strong Style Excursion — 21 days (Power, Toughness)

| Arm | Core stats | vs train | x train | Focus stats | Fame | Fatigue at end | Shows | Moves |
|---|---|---|---|---|---|---|---|---|
| train | +26.4 | +0.0 | 1.0 | +8.5 | +0.9 | 51 | 4.0 | 0.00 |
| x0.5 gains, +0 fatigue/day | +57.8 | +31.4 | 2.2 | +54.0 | +0.6 | 71 | 2.0 | 1.00 |
| x0.5 gains, +3 fatigue/day | +42.5 | +16.1 | 1.6 | +38.6 | +2.7 | 50 | 0.0 | 1.00 |
| x0.5 gains, +6 fatigue/day | +35.3 | +8.9 | 1.3 | +31.4 | +2.7 | 50 | 0.0 | 1.00 |
| x1.0 gains, +0 fatigue/day | +107.4 | +81.0 | 4.1 | +103.5 | +0.6 | 71 | 2.0 | 1.00 |
| x1.0 gains, +3 fatigue/day | +73.9 | +47.5 | 2.8 | +69.9 | +2.7 | 50 | 0.0 | 1.00 |
| x1.0 gains, +6 fatigue/day | +66.8 | +40.4 | 2.5 | +62.9 | +2.7 | 50 | 0.0 | 1.00 |
| x1.5 gains, +0 fatigue/day | +154.0 | +127.6 | 5.8 | +150.1 | +0.8 | 71 | 2.0 | 1.00 |
| x1.5 gains, +3 fatigue/day | +106.8 | +80.4 | 4.0 | +102.9 | +2.7 | 50 | 0.0 | 1.00 |
| x1.5 gains, +6 fatigue/day | +89.3 | +62.9 | 3.4 | +85.4 | +2.7 | 50 | 0.0 | 1.00 |

## Legend, age 1300: Lucha Circuit — 14 days (Agility, Charisma)

| Arm | Core stats | vs train | x train | Focus stats | Fame | Fatigue at end | Shows | Moves |
|---|---|---|---|---|---|---|---|---|
| train | +18.8 | +0.0 | 1.0 | +6.1 | +0.9 | 71 | 4.0 | 0.00 |
| x0.5 gains, +0 fatigue/day | +32.0 | +13.1 | 1.7 | +28.3 | +0.6 | 71 | 2.0 | 1.00 |
| x0.5 gains, +3 fatigue/day | +27.4 | +8.5 | 1.5 | +23.6 | +0.4 | 78 | 1.0 | 1.00 |
| x0.5 gains, +6 fatigue/day | +27.0 | +8.1 | 1.4 | +23.0 | +2.6 | 50 | 0.0 | 1.00 |
| x1.0 gains, +0 fatigue/day | +60.0 | +41.1 | 3.2 | +56.3 | +0.6 | 71 | 2.0 | 1.00 |
| x1.0 gains, +3 fatigue/day | +53.0 | +34.2 | 2.8 | +49.3 | +0.4 | 78 | 1.0 | 1.00 |
| x1.0 gains, +6 fatigue/day | +41.2 | +22.4 | 2.2 | +37.2 | +2.6 | 50 | 0.0 | 1.00 |
| x1.5 gains, +0 fatigue/day | +97.5 | +78.7 | 5.2 | +93.8 | +0.6 | 71 | 2.0 | 1.00 |
| x1.5 gains, +3 fatigue/day | +73.2 | +54.4 | 3.9 | +69.4 | +0.4 | 78 | 1.0 | 1.00 |
| x1.5 gains, +6 fatigue/day | +64.7 | +45.9 | 3.4 | +60.8 | +2.6 | 50 | 0.0 | 1.00 |

## Legend, age 1300: Dojo Camp — 21 days (Technique, Stamina)

| Arm | Core stats | vs train | x train | Focus stats | Fame | Fatigue at end | Shows | Moves |
|---|---|---|---|---|---|---|---|---|
| train | +26.4 | +0.0 | 1.0 | +9.6 | +0.9 | 51 | 4.0 | 0.00 |
| x0.5 gains, +0 fatigue/day | +59.0 | +32.5 | 2.2 | +55.4 | +0.6 | 71 | 2.0 | 0.00 |
| x0.5 gains, +3 fatigue/day | +42.5 | +16.0 | 1.6 | +38.8 | +1.3 | 50 | 0.0 | 0.00 |
| x0.5 gains, +6 fatigue/day | +36.0 | +9.5 | 1.4 | +32.3 | +1.3 | 50 | 0.0 | 0.00 |
| x1.0 gains, +0 fatigue/day | +107.5 | +81.1 | 4.1 | +103.9 | +0.7 | 71 | 2.0 | 0.00 |
| x1.0 gains, +3 fatigue/day | +74.4 | +48.0 | 2.8 | +70.8 | +1.3 | 50 | 0.0 | 0.00 |
| x1.0 gains, +6 fatigue/day | +66.6 | +40.2 | 2.5 | +63.0 | +1.3 | 50 | 0.0 | 0.00 |
| x1.5 gains, +0 fatigue/day | +155.3 | +128.9 | 5.9 | +151.8 | +0.8 | 71 | 2.0 | 0.00 |
| x1.5 gains, +3 fatigue/day | +108.0 | +81.6 | 4.1 | +104.4 | +1.3 | 50 | 0.0 | 0.00 |
| x1.5 gains, +6 fatigue/day | +90.6 | +64.2 | 3.4 | +86.9 | +1.3 | 50 | 0.0 | 0.00 |
