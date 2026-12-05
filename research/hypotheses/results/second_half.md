# H1 / H2 — second half (holdout) results, reported once

Trading days 2026-06-12 to 2026-12-04. Computed once, after the first-half results and the carry-forward choice (none) were committed. The extra names in the universe carry hindsight bias.

## Pass test (pre-registered; second half, portfolio view, 5 bps)

| Candidate | Carried forward? | Trades (2nd half / year) | Mean R 0 bps | **Mean R 5 bps** | Mean R realism | Bootstrap 90% (5 bps) | Max DD | Without best 2 | Result |
|---|---|---|---|---|---|---|---|---|---|
| C1 H1 both sides (Setup A, no VWAP-cross exit) | no | 291 / 599 | +0.013 | **-0.072** | -0.068 | -0.169 to +0.028 | 34.13 | -30.09 | not eligible (failed in development); would also fail |
| C2 H1 shorts only (Setup A, no VWAP-cross exit) | no | 152 / 327 | +0.073 | **-0.020** | -0.022 | -0.152 to +0.111 | 11.46 | -11.55 | not eligible (failed in development); would also fail |
| C3 H2 Setup B (engine unchanged) | no | 336 / 639 | -0.162 | **-0.379** | -0.378 | -0.465 to -0.290 | 132.53 | -134.80 | not eligible (failed in development); would also fail |

## C1: H1 both sides (Setup A, no VWAP-cross exit)

### Second half (holdout)

**Portfolio view**

| | 0 bps | 5 bps | 5 bps + realism |
|---|---|---|---|
| Trades | 291 | 291 | 291 |
| Win rate | 41% | 40% | 41% |
| Total R | +3.83 | -20.94 | -19.77 |
| Mean R per trade | +0.013 | -0.072 | -0.068 |
| Bootstrap 90% range of mean R | -0.082 to +0.112 | -0.169 to +0.028 | -0.164 to +0.032 |
| Largest drawdown (R) | 22.59 | 34.13 | 33.71 |
| Total without best 2 days | -5.64 | -30.09 | -29.00 |
| Net P&L (Rs) | +4,802 | -16,065 | -15,119 |

| Split | n | Total R 5 bps | Mean R 5 bps |
|---|---|---|---|
| Nifty 50 | 167 | -9.50 | -0.057 |
| Extra (hindsight-picked) | 124 | -11.44 | -0.092 |
| Longs | 182 | -20.86 | -0.115 |
| Shorts | 109 | -0.08 | -0.001 |

| Exit | n | Total R 5 bps | Mean R 5 bps |
|---|---|---|---|
| TIME_STOP_1:30 | 97 | -45.92 | -0.473 |
| SQUARE_OFF_15:15 | 94 | +54.51 | +0.580 |
| STOP | 47 | -57.21 | -1.217 |
| DAILY_STOP | 28 | -17.02 | -0.608 |
| TARGET_2R | 25 | +44.71 | +1.788 |

**Uncapped view (reference)**

| | 0 bps | 5 bps | 5 bps + realism |
|---|---|---|---|
| Trades | 451 | 451 | 451 |
| Win rate | 42% | 41% | 40% |
| Total R | +14.92 | -24.12 | -24.47 |
| Mean R per trade | +0.033 | -0.053 | -0.054 |
| Bootstrap 90% range of mean R | -0.044 to +0.111 | -0.132 to +0.025 | -0.132 to +0.025 |
| Largest drawdown (R) | 17.33 | 35.64 | 35.27 |
| Total without best 2 days | +3.77 | -34.44 | -34.81 |

| Split | n | Total R 5 bps | Mean R 5 bps |
|---|---|---|---|
| Nifty 50 | 270 | -16.93 | -0.063 |
| Extra (hindsight-picked) | 181 | -7.19 | -0.040 |
| Longs | 273 | -19.62 | -0.072 |
| Shorts | 178 | -4.50 | -0.025 |

| Exit | n | Total R 5 bps | Mean R 5 bps |
|---|---|---|---|
| TIME_STOP_1:30 | 181 | -82.23 | -0.454 |
| SQUARE_OFF_15:15 | 151 | +88.48 | +0.586 |
| STOP | 81 | -98.22 | -1.213 |
| TARGET_2R | 38 | +67.85 | +1.786 |

### Whole year (first + second half, for reference only; the test is the second half)

**Portfolio view, whole year**

| | 0 bps | 5 bps | 5 bps + realism |
|---|---|---|---|
| Trades | 599 | 599 | 599 |
| Win rate | 36% | 35% | 35% |
| Total R | -28.32 | -79.45 | -79.29 |
| Mean R per trade | -0.047 | -0.133 | -0.132 |
| Bootstrap 90% range of mean R | -0.113 to +0.019 | -0.198 to -0.066 | -0.197 to -0.066 |
| Largest drawdown (R) | 61.86 | 98.29 | 99.27 |
| Total without best 2 days | -39.32 | -90.02 | -89.89 |
| Net P&L (Rs) | -25,397 | -68,612 | -68,406 |

**Uncapped view, whole year**

| | 0 bps | 5 bps | 5 bps + realism |
|---|---|---|---|
| Trades | 975 | 975 | 975 |
| Win rate | 36% | 35% | 34% |
| Total R | -36.42 | -120.00 | -119.73 |
| Mean R per trade | -0.037 | -0.123 | -0.123 |
| Bootstrap 90% range of mean R | -0.091 to +0.016 | -0.177 to -0.070 | -0.177 to -0.069 |
| Largest drawdown (R) | 74.72 | 136.15 | 135.31 |
| Total without best 2 days | -51.99 | -132.98 | -133.77 |

| Split | n | Total R 5 bps | Mean R 5 bps |
|---|---|---|---|
| Nifty 50 | 590 | -80.52 | -0.136 |
| Extra (hindsight-picked) | 385 | -39.48 | -0.103 |
| Longs | 568 | -71.38 | -0.126 |
| Shorts | 407 | -48.61 | -0.119 |

| Exit | n | Total R 5 bps | Mean R 5 bps |
|---|---|---|---|
| TIME_STOP_1:30 | 421 | -184.16 | -0.437 |
| SQUARE_OFF_15:15 | 266 | +158.76 | +0.597 |
| STOP | 204 | -244.44 | -1.198 |
| TARGET_2R | 84 | +149.84 | +1.784 |

## C2: H1 shorts only (Setup A, no VWAP-cross exit)

### Second half (holdout)

**Portfolio view**

| | 0 bps | 5 bps | 5 bps + realism |
|---|---|---|---|
| Trades | 152 | 152 | 152 |
| Win rate | 43% | 41% | 40% |
| Total R | +11.17 | -3.05 | -3.30 |
| Mean R per trade | +0.073 | -0.020 | -0.022 |
| Bootstrap 90% range of mean R | -0.057 to +0.203 | -0.152 to +0.111 | -0.155 to +0.110 |
| Largest drawdown (R) | 6.20 | 11.46 | 11.01 |
| Total without best 2 days | +2.09 | -11.55 | -11.75 |
| Net P&L (Rs) | +9,942 | -1,505 | -1,678 |

| Split | n | Total R 5 bps | Mean R 5 bps |
|---|---|---|---|
| Nifty 50 | 84 | -6.15 | -0.073 |
| Extra (hindsight-picked) | 68 | +3.10 | +0.046 |
| Shorts | 152 | -3.05 | -0.020 |

| Exit | n | Total R 5 bps | Mean R 5 bps |
|---|---|---|---|
| TIME_STOP_1:30 | 58 | -24.08 | -0.415 |
| SQUARE_OFF_15:15 | 52 | +27.40 | +0.527 |
| STOP | 20 | -24.85 | -1.242 |
| TARGET_2R | 14 | +24.65 | +1.761 |
| DAILY_STOP | 8 | -6.18 | -0.772 |

**Uncapped view (reference)**

| | 0 bps | 5 bps | 5 bps + realism |
|---|---|---|---|
| Trades | 186 | 186 | 186 |
| Win rate | 42% | 41% | 40% |
| Total R | +12.91 | -4.58 | -4.83 |
| Mean R per trade | +0.069 | -0.025 | -0.026 |
| Bootstrap 90% range of mean R | -0.064 to +0.199 | -0.159 to +0.107 | -0.163 to +0.108 |
| Largest drawdown (R) | 7.90 | 11.26 | 11.67 |
| Total without best 2 days | +1.23 | -15.00 | -15.28 |

| Split | n | Total R 5 bps | Mean R 5 bps |
|---|---|---|---|
| Nifty 50 | 109 | -7.68 | -0.070 |
| Extra (hindsight-picked) | 77 | +3.11 | +0.040 |
| Shorts | 186 | -4.58 | -0.025 |

| Exit | n | Total R 5 bps | Mean R 5 bps |
|---|---|---|---|
| TIME_STOP_1:30 | 76 | -31.56 | -0.415 |
| SQUARE_OFF_15:15 | 62 | +32.24 | +0.520 |
| STOP | 30 | -37.16 | -1.239 |
| TARGET_2R | 18 | +31.90 | +1.772 |

### Whole year (first + second half, for reference only; the test is the second half)

**Portfolio view, whole year**

| | 0 bps | 5 bps | 5 bps + realism |
|---|---|---|---|
| Trades | 327 | 327 | 327 |
| Win rate | 37% | 36% | 35% |
| Total R | +1.14 | -28.79 | -30.37 |
| Mean R per trade | +0.003 | -0.088 | -0.093 |
| Bootstrap 90% range of mean R | -0.090 to +0.093 | -0.182 to +0.002 | -0.187 to -0.002 |
| Largest drawdown (R) | 26.17 | 44.54 | 45.62 |
| Total without best 2 days | -7.94 | -37.29 | -38.88 |
| Net P&L (Rs) | -2,368 | -26,842 | -28,078 |

**Uncapped view, whole year**

| | 0 bps | 5 bps | 5 bps + realism |
|---|---|---|---|
| Trades | 421 | 421 | 421 |
| Win rate | 36% | 35% | 34% |
| Total R | -9.12 | -46.69 | -48.44 |
| Mean R per trade | -0.022 | -0.111 | -0.115 |
| Bootstrap 90% range of mean R | -0.111 to +0.070 | -0.200 to -0.020 | -0.204 to -0.024 |
| Largest drawdown (R) | 39.96 | 63.20 | 63.73 |
| Total without best 2 days | -21.14 | -57.63 | -59.34 |

| Split | n | Total R 5 bps | Mean R 5 bps |
|---|---|---|---|
| Nifty 50 | 254 | -35.59 | -0.140 |
| Extra (hindsight-picked) | 167 | -11.10 | -0.066 |
| Shorts | 421 | -46.69 | -0.111 |

| Exit | n | Total R 5 bps | Mean R 5 bps |
|---|---|---|---|
| TIME_STOP_1:30 | 179 | -74.21 | -0.415 |
| SQUARE_OFF_15:15 | 116 | +66.53 | +0.574 |
| STOP | 88 | -105.80 | -1.202 |
| TARGET_2R | 38 | +66.78 | +1.757 |

## C3: H2 Setup B (engine unchanged)

### Second half (holdout)

**Portfolio view**

| | 0 bps | 5 bps | 5 bps + realism |
|---|---|---|---|
| Trades | 336 | 336 | 336 |
| Win rate | 20% | 19% | 19% |
| Total R | -54.44 | -127.31 | -127.18 |
| Mean R per trade | -0.162 | -0.379 | -0.378 |
| Bootstrap 90% range of mean R | -0.248 to -0.074 | -0.465 to -0.290 | -0.465 to -0.290 |
| Largest drawdown (R) | 61.27 | 132.53 | 132.75 |
| Total without best 2 days | -63.28 | -134.80 | -134.47 |
| Net P&L (Rs) | -22,138 | -54,128 | -53,930 |

| Split | n | Total R 5 bps | Mean R 5 bps |
|---|---|---|---|
| Nifty 50 | 202 | -96.22 | -0.476 |
| Extra (hindsight-picked) | 134 | -31.09 | -0.232 |
| Longs | 197 | -85.71 | -0.435 |
| Shorts | 139 | -41.60 | -0.299 |

| Exit | n | Total R 5 bps | Mean R 5 bps |
|---|---|---|---|
| VWAP_CROSS | 232 | -167.90 | -0.724 |
| TARGET_2R | 56 | +88.89 | +1.587 |
| STOP | 36 | -51.79 | -1.439 |
| SQUARE_OFF_15:15 | 7 | +5.87 | +0.838 |
| TIME_STOP_1:30 | 5 | -2.37 | -0.474 |

**Uncapped view (reference)**

| | 0 bps | 5 bps | 5 bps + realism |
|---|---|---|---|
| Trades | 427 | 427 | 427 |
| Win rate | 20% | 18% | 18% |
| Total R | -67.25 | -159.91 | -159.56 |
| Mean R per trade | -0.157 | -0.374 | -0.374 |
| Bootstrap 90% range of mean R | -0.231 to -0.082 | -0.448 to -0.298 | -0.447 to -0.298 |
| Largest drawdown (R) | 73.34 | 164.02 | 164.01 |
| Total without best 2 days | -76.42 | -167.44 | -166.89 |

| Split | n | Total R 5 bps | Mean R 5 bps |
|---|---|---|---|
| Nifty 50 | 266 | -117.61 | -0.442 |
| Extra (hindsight-picked) | 161 | -42.30 | -0.263 |
| Longs | 253 | -110.34 | -0.436 |
| Shorts | 174 | -49.57 | -0.285 |

| Exit | n | Total R 5 bps | Mean R 5 bps |
|---|---|---|---|
| VWAP_CROSS | 300 | -214.36 | -0.715 |
| TARGET_2R | 69 | +109.22 | +1.583 |
| STOP | 42 | -60.29 | -1.436 |
| SQUARE_OFF_15:15 | 10 | +8.04 | +0.804 |
| TIME_STOP_1:30 | 6 | -2.52 | -0.420 |

### Whole year (first + second half, for reference only; the test is the second half)

**Portfolio view, whole year**

| | 0 bps | 5 bps | 5 bps + realism |
|---|---|---|---|
| Trades | 639 | 639 | 639 |
| Win rate | 21% | 20% | 20% |
| Total R | -94.68 | -229.45 | -228.26 |
| Mean R per trade | -0.148 | -0.359 | -0.357 |
| Bootstrap 90% range of mean R | -0.217 to -0.079 | -0.429 to -0.289 | -0.427 to -0.287 |
| Largest drawdown (R) | 102.08 | 234.67 | 233.83 |
| Total without best 2 days | -105.46 | -238.83 | -237.46 |
| Net P&L (Rs) | -36,562 | -97,706 | -96,914 |

**Uncapped view, whole year**

| | 0 bps | 5 bps | 5 bps + realism |
|---|---|---|---|
| Trades | 860 | 860 | 860 |
| Win rate | 20% | 19% | 19% |
| Total R | -122.93 | -301.56 | -299.63 |
| Mean R per trade | -0.143 | -0.351 | -0.348 |
| Bootstrap 90% range of mean R | -0.199 to -0.085 | -0.407 to -0.292 | -0.404 to -0.290 |
| Largest drawdown (R) | 131.43 | 305.67 | 304.08 |
| Total without best 2 days | -134.52 | -311.46 | -309.23 |

| Split | n | Total R 5 bps | Mean R 5 bps |
|---|---|---|---|
| Nifty 50 | 539 | -218.21 | -0.405 |
| Extra (hindsight-picked) | 321 | -83.35 | -0.260 |
| Longs | 502 | -187.70 | -0.374 |
| Shorts | 358 | -113.86 | -0.318 |

| Exit | n | Total R 5 bps | Mean R 5 bps |
|---|---|---|---|
| VWAP_CROSS | 597 | -420.67 | -0.705 |
| TARGET_2R | 145 | +232.80 | +1.606 |
| STOP | 87 | -124.08 | -1.426 |
| SQUARE_OFF_15:15 | 20 | +14.98 | +0.749 |
| TIME_STOP_1:30 | 11 | -4.59 | -0.417 |

## Reviewer's H1 question: what happens to the former VWAP-cross trades

Former VWAP-cross trades in `trades_uncapped.csv` (Nifty 50, whole year: the reviewer's 115): 115 trades, -74.34R at 5 bps (4 winners). Without the VWAP exit they become:

| New exit | n | R 5 bps with VWAP exit | R 5 bps without | Difference (5 bps) | Difference (realism) |
|---|---|---|---|---|---|
| SQUARE_OFF_15:15 | 13 | -3.93 | +3.25 | +7.18 | +6.82 |
| STOP | 46 | -38.35 | -55.48 | -17.13 | -17.14 |
| TARGET_2R | 3 | -1.95 | +5.14 | +7.09 | +7.09 |
| TIME_STOP_1:30 | 53 | -30.11 | -29.97 | +0.14 | +0.24 |
| **All** | 115 | -74.34 | -77.06 | -2.72 | -2.98 |

Former VWAP-cross trades in `trades_uncapped_full.csv` (full universe, whole year): 184 trades, -120.04R at 5 bps (6 winners). Without the VWAP exit they become:

| New exit | n | R 5 bps with VWAP exit | R 5 bps without | Difference (5 bps) | Difference (realism) |
|---|---|---|---|---|---|
| SQUARE_OFF_15:15 | 20 | -5.75 | +6.88 | +12.64 | +12.28 |
| STOP | 70 | -59.45 | -83.38 | -23.93 | -23.94 |
| TARGET_2R | 4 | -2.41 | +6.94 | +9.35 | +9.35 |
| TIME_STOP_1:30 | 90 | -52.43 | -48.90 | +3.53 | +3.86 |
| **All** | 184 | -120.04 | -118.46 | +1.58 | +1.55 |
