# H1 / H2 — first half (development) results

Trading days 2025-12-15 to 2026-06-11 only. No second-half number had been computed when this was written. Universe: the full live universe (date-correct Nifty 50 + `universe_extra.txt`). The extra names were picked in Nov–Dec 2026, partly from recent moves, so their rows carry hindsight bias.

## Summary (portfolio view = deciding view)

| Candidate | Trades | Mean R 0 bps | **Mean R 5 bps** | Mean R realism | Total R 5 bps | Bootstrap 90% (5 bps) | Max DD | Without best 2 | Carry forward? |
|---|---|---|---|---|---|---|---|---|---|
| C1 H1 both sides (Setup A, no VWAP-cross exit) | 308 | -0.104 | **-0.190** | -0.193 | -58.51 | -0.280 to -0.100 | 65.47 | -68.39 | no — failed in development |
| C2 H1 shorts only (Setup A, no VWAP-cross exit) | 175 | -0.057 | **-0.147** | -0.155 | -25.73 | -0.270 to -0.022 | 35.81 | -33.31 | no — failed in development |
| C3 H2 Setup B (engine unchanged) | 303 | -0.133 | **-0.337** | -0.334 | -102.14 | -0.444 to -0.227 | 102.15 | -111.22 | no — failed in development |

Carry-forward rule (pre-registered): first-half portfolio mean R at 5 bps > 0; for H1, the better of C1/C2 if both qualify.

## C1: H1 both sides (Setup A, no VWAP-cross exit)

**Portfolio view (3 open, 4/day, daily stop, exposure cap, news windows), from Rs 3,00,000**

| | 0 bps | 5 bps | 5 bps + realism |
|---|---|---|---|
| Trades | 308 | 308 | 308 |
| Win rate | 31% | 30% | 29% |
| Total R | -32.16 | -58.51 | -59.51 |
| Mean R per trade | -0.104 | -0.190 | -0.193 |
| Bootstrap 90% range of mean R | -0.195 to -0.013 | -0.280 to -0.100 | -0.282 to -0.102 |
| Largest drawdown (R) | 43.52 | 65.47 | 66.84 |
| Total without best 2 days | -42.68 | -68.39 | -69.42 |
| Net P&L (Rs) | -30,199 | -52,547 | -53,286 |

Portfolio splits and exits:

| Split | n | Total R 5 bps | Mean R 5 bps |
|---|---|---|---|
| Nifty 50 | 181 | -37.03 | -0.205 |
| Extra (hindsight-picked) | 127 | -21.48 | -0.169 |
| Longs | 179 | -36.94 | -0.206 |
| Shorts | 129 | -21.57 | -0.167 |

| Exit | n | Total R 5 bps | Mean R 5 bps |
|---|---|---|---|
| TIME_STOP_1:30 | 111 | -48.15 | -0.434 |
| STOP | 59 | -70.38 | -1.193 |
| SQUARE_OFF_15:15 | 57 | +33.56 | +0.589 |
| DAILY_STOP | 49 | -30.47 | -0.622 |
| TARGET_2R | 32 | +56.93 | +1.779 |

**Uncapped view (every signal; reference only)**

| | 0 bps | 5 bps | 5 bps + realism |
|---|---|---|---|
| Trades | 524 | 524 | 524 |
| Win rate | 30% | 30% | 29% |
| Total R | -51.34 | -95.88 | -95.26 |
| Mean R per trade | -0.098 | -0.183 | -0.182 |
| Bootstrap 90% range of mean R | -0.170 to -0.024 | -0.254 to -0.109 | -0.255 to -0.106 |
| Largest drawdown (R) | 63.63 | 101.20 | 100.98 |
| Total without best 2 days | -65.07 | -107.26 | -107.65 |

| Split | n | Total R 5 bps | Mean R 5 bps |
|---|---|---|---|
| Nifty 50 | 320 | -63.59 | -0.199 |
| Extra (hindsight-picked) | 204 | -32.29 | -0.158 |
| Longs | 295 | -51.77 | -0.175 |
| Shorts | 229 | -44.11 | -0.193 |

| Exit | n | Total R 5 bps | Mean R 5 bps |
|---|---|---|---|
| TIME_STOP_1:30 | 240 | -101.93 | -0.425 |
| STOP | 123 | -146.22 | -1.189 |
| SQUARE_OFF_15:15 | 115 | +70.28 | +0.611 |
| TARGET_2R | 46 | +81.99 | +1.782 |

## C2: H1 shorts only (Setup A, no VWAP-cross exit)

**Portfolio view (3 open, 4/day, daily stop, exposure cap, news windows), from Rs 3,00,000**

| | 0 bps | 5 bps | 5 bps + realism |
|---|---|---|---|
| Trades | 175 | 175 | 175 |
| Win rate | 33% | 31% | 31% |
| Total R | -10.03 | -25.73 | -27.06 |
| Mean R per trade | -0.057 | -0.147 | -0.155 |
| Bootstrap 90% range of mean R | -0.182 to +0.069 | -0.270 to -0.022 | -0.279 to -0.027 |
| Largest drawdown (R) | 25.62 | 35.81 | 37.22 |
| Total without best 2 days | -17.96 | -33.31 | -34.71 |
| Net P&L (Rs) | -12,310 | -25,337 | -26,400 |

Portfolio splits and exits:

| Split | n | Total R 5 bps | Mean R 5 bps |
|---|---|---|---|
| Nifty 50 | 107 | -18.68 | -0.175 |
| Extra (hindsight-picked) | 68 | -7.05 | -0.104 |
| Shorts | 175 | -25.73 | -0.147 |

| Exit | n | Total R 5 bps | Mean R 5 bps |
|---|---|---|---|
| TIME_STOP_1:30 | 68 | -27.55 | -0.405 |
| SQUARE_OFF_15:15 | 41 | +28.40 | +0.693 |
| STOP | 39 | -46.40 | -1.190 |
| TARGET_2R | 16 | +27.67 | +1.729 |
| DAILY_STOP | 11 | -7.85 | -0.714 |

**Uncapped view (every signal; reference only)**

| | 0 bps | 5 bps | 5 bps + realism |
|---|---|---|---|
| Trades | 235 | 235 | 235 |
| Win rate | 31% | 31% | 30% |
| Total R | -22.03 | -42.12 | -43.60 |
| Mean R per trade | -0.094 | -0.179 | -0.186 |
| Bootstrap 90% range of mean R | -0.201 to +0.026 | -0.285 to -0.061 | -0.290 to -0.068 |
| Largest drawdown (R) | 39.96 | 54.71 | 55.31 |
| Total without best 2 days | -31.74 | -51.18 | -52.70 |

| Split | n | Total R 5 bps | Mean R 5 bps |
|---|---|---|---|
| Nifty 50 | 145 | -27.91 | -0.192 |
| Extra (hindsight-picked) | 90 | -14.21 | -0.158 |
| Shorts | 235 | -42.12 | -0.179 |

| Exit | n | Total R 5 bps | Mean R 5 bps |
|---|---|---|---|
| TIME_STOP_1:30 | 103 | -42.65 | -0.414 |
| STOP | 58 | -68.64 | -1.183 |
| SQUARE_OFF_15:15 | 54 | +34.29 | +0.635 |
| TARGET_2R | 20 | +34.88 | +1.744 |

## C3: H2 Setup B (engine unchanged)

**Portfolio view (3 open, 4/day, daily stop, exposure cap, news windows), from Rs 3,00,000**

| | 0 bps | 5 bps | 5 bps + realism |
|---|---|---|---|
| Trades | 303 | 303 | 303 |
| Win rate | 22% | 21% | 21% |
| Total R | -40.24 | -102.14 | -101.08 |
| Mean R per trade | -0.133 | -0.337 | -0.334 |
| Bootstrap 90% range of mean R | -0.239 to -0.024 | -0.444 to -0.227 | -0.441 to -0.223 |
| Largest drawdown (R) | 48.88 | 102.15 | 101.08 |
| Total without best 2 days | -50.81 | -111.22 | -110.08 |
| Net P&L (Rs) | -14,423 | -43,578 | -42,984 |

Portfolio splits and exits:

| Split | n | Total R 5 bps | Mean R 5 bps |
|---|---|---|---|
| Nifty 50 | 187 | -70.76 | -0.378 |
| Extra (hindsight-picked) | 116 | -31.38 | -0.271 |
| Longs | 174 | -64.20 | -0.369 |
| Shorts | 129 | -37.95 | -0.294 |

| Exit | n | Total R 5 bps | Mean R 5 bps |
|---|---|---|---|
| VWAP_CROSS | 204 | -145.87 | -0.715 |
| TARGET_2R | 58 | +94.13 | +1.623 |
| STOP | 31 | -44.04 | -1.421 |
| SQUARE_OFF_15:15 | 5 | +3.18 | +0.637 |
| TIME_STOP_1:30 | 3 | -1.23 | -0.410 |
| DAILY_STOP | 2 | -8.32 | -4.161 |

**Uncapped view (every signal; reference only)**

| | 0 bps | 5 bps | 5 bps + realism |
|---|---|---|---|
| Trades | 433 | 433 | 433 |
| Win rate | 21% | 21% | 20% |
| Total R | -55.68 | -141.65 | -140.07 |
| Mean R per trade | -0.129 | -0.327 | -0.323 |
| Bootstrap 90% range of mean R | -0.212 to -0.039 | -0.412 to -0.236 | -0.406 to -0.233 |
| Largest drawdown (R) | 68.99 | 141.65 | 140.07 |
| Total without best 2 days | -67.27 | -151.11 | -149.33 |

| Split | n | Total R 5 bps | Mean R 5 bps |
|---|---|---|---|
| Nifty 50 | 273 | -100.60 | -0.369 |
| Extra (hindsight-picked) | 160 | -41.05 | -0.257 |
| Longs | 249 | -77.36 | -0.311 |
| Shorts | 184 | -64.29 | -0.349 |

| Exit | n | Total R 5 bps | Mean R 5 bps |
|---|---|---|---|
| VWAP_CROSS | 297 | -206.31 | -0.695 |
| TARGET_2R | 76 | +123.58 | +1.626 |
| STOP | 45 | -63.79 | -1.418 |
| SQUARE_OFF_15:15 | 10 | +6.94 | +0.694 |
| TIME_STOP_1:30 | 5 | -2.07 | -0.413 |

## Reviewer's H1 question, first-half part

Former VWAP-cross trades in `trades_uncapped.csv` (Nifty 50, first half only): 68 trades, -44.64R at 5 bps (1 winners). Without the VWAP exit they become:

| New exit | n | R 5 bps with VWAP exit | R 5 bps without | Difference (5 bps) | Difference (realism) |
|---|---|---|---|---|---|
| SQUARE_OFF_15:15 | 6 | -2.47 | +1.52 | +3.99 | +4.21 |
| STOP | 32 | -26.30 | -37.64 | -11.34 | -11.34 |
| TARGET_2R | 1 | -0.87 | +1.68 | +2.55 | +2.55 |
| TIME_STOP_1:30 | 29 | -15.00 | -16.30 | -1.30 | -1.30 |
| **All** | 68 | -44.64 | -50.75 | -6.11 | -5.89 |

Former VWAP-cross trades in `trades_uncapped_full.csv` (full universe, first half only): 111 trades, -72.99R at 5 bps (2 winners). Without the VWAP exit they become:

| New exit | n | R 5 bps with VWAP exit | R 5 bps without | Difference (5 bps) | Difference (realism) |
|---|---|---|---|---|---|
| SQUARE_OFF_15:15 | 9 | -3.53 | +3.15 | +6.68 | +6.90 |
| STOP | 47 | -39.50 | -55.01 | -15.51 | -15.51 |
| TARGET_2R | 2 | -1.32 | +3.48 | +4.80 | +4.80 |
| TIME_STOP_1:30 | 53 | -28.64 | -29.05 | -0.41 | -0.29 |
| **All** | 111 | -72.99 | -77.43 | -4.44 | -4.11 |
