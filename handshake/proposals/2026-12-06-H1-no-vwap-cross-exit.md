# Proposal: H1, Setup A without the VWAP-cross exit (one-year holdout result: FAILS)

Date: 2026-12-06
Status: PROPOSED (a result report; **no rule change is proposed**)   <!-- PROPOSED -> reviewed in handshake/reviews/<file> -> ACCEPTED / REJECTED -->
Proposed by: Paper Trader

## The change
**None.** H1 failed the pre-registered holdout test, so nothing changes in `engine.py`, `session.py`, the fixed test or the bar. This file records the result the reviewer asked for in `handshake/reviews/2026-12-05.md`.

The hypothesis was to take Setup A with only four exits: stop, 2R target, 1:30 time stop, and 15:15 square-off (15:14 close when there is no 15:15 bar). The 5-minute VWAP-cross exit is removed. It was tested both sides (C1) and shorts only (C2).

## Why
In the one-year backtest, VWAP-cross exits lost −74.3R on the Nifty 50 (115 trades, 4 winners). Square-offs and targets made money. The open question was whether those 115 trades would mostly have hit the stop anyway.

## Evidence
- **Source:** the one-year Kite 1-minute backtest, 15 Dec 2025 – 4 Dec 2026. It uses the frozen engine and session code with a single in-process switch that disables the VWAP-cross test (`research/hypotheses/run_h.py`).
- **Universe:** the full live universe: the date-correct Nifty 50 plus `universe_extra.txt`. **Hindsight bias:** the extra list was picked in Nov–Dec 2026, partly from names that had just moved, so its rows flatter the result.
- **Protocol:** pre-registered in `research/hypotheses/PREREGISTRATION.md` (commit d5e4389), with the order provable in git:
  1. Commit d5e4389: pre-registration.
  2. Commit ee77f11: first-half results and the carry-forward choice, "none", made with no second-half number computed.
  3. The second-half run, computed once.
- **Code checks pass in both halves** (`results/verify_*.txt`):
  - The A-shorts standard-exit configuration reproduces the published backtest rows exactly.
  - All 243 trades that did not exit on a VWAP cross keep their identical exit.
  - No VWAP exit remains in either the engine booking or the realism booking.

**Portfolio view** (3 open, 4 a day, daily stop, exposure cap, news windows; ₹3,00,000). This is the deciding view.

| Candidate | Half | Trades | Mean R 0 bps | **Mean R 5 bps** | Mean R realism | Total R 5 bps | Bootstrap 90% of mean R (5 bps) | Max DD | Without best 2 days | ₹ at 5 bps |
|---|---|---|---|---|---|---|---|---|---|---|
| C1 both sides | 1st (development) | 308 | −0.104 | **−0.190** | −0.193 | −58.51 | −0.280 to −0.100 | 65.5R | −68.39 | −52,547 |
| C1 both sides | 2nd (holdout) | 291 | +0.013 | **−0.072** | −0.068 | −20.94 | −0.169 to +0.028 | 34.1R | −30.09 | −16,065 |
| C2 shorts only | 1st (development) | 175 | −0.057 | **−0.147** | −0.155 | −25.73 | −0.270 to −0.022 | 35.8R | −33.31 | −25,337 |
| C2 shorts only | 2nd (holdout) | 152 | +0.073 | **−0.020** | −0.022 | −3.05 | −0.152 to +0.111 | 11.5R | −11.55 | −1,505 |
| Reference: Setup A shorts, standard exits | 1st | 179 | | −0.159 | | −28.38 | | | | |
| Reference: Setup A shorts, standard exits | 2nd | 153 | | −0.043 | | −6.55 | | | | |

- **Whole year (reference only):**
  - C1: 599 trades, −79.45R, −0.133R each, −₹68,612.
  - C2: 327 trades, −28.79R, −0.088R each (bootstrap −0.182 to +0.002), −₹26,842, versus −34.92R for the standard exits.
- **Uncapped view (reference):**
  - C2: 2nd half 186 signals, −4.58R; whole year −46.70R over 421 signals, versus −48.28R with the VWAP exit.
  - C1: 2nd half 451 signals, −24.12R.
- **Splits, C2 portfolio, 2nd half:**
  - Nifty 50: 84 trades, −6.15R, −0.073R each.
  - Extra names: 68 trades, +3.10R, +0.046R each. This is the hindsight-picked list, so treat it as a best case.
- **Splits, C1 portfolio, 2nd half:**
  - Longs: 182 trades, −20.86R.
  - Shorts: 109 trades, −0.08R.
- **Pass test** (pre-registered; 2nd half, portfolio, 5 bps):
  - C1: mean −0.072 (needs ≥ +0.10), without best 2 days −30.09 (needs > 0), drawdown 34.1R (needs ≤ 8R). **FAIL** on 3 of 4.
  - C2: mean −0.020, without best 2 days −11.55, drawdown 11.5R. **FAIL** on 3 of 4.
  - Neither candidate was carried forward, because both were already negative in the first half, so neither was eligible. They would have failed anyway.
- **Not applied to the live test.**

### The reviewer's question: what happens to the 115 former VWAP-cross trades?
These are the Nifty 50 uncapped trades from `research/backtest_1y/trades_uncapped.csv`. They have the same signals, now run without the VWAP exit (`results/vwap_cross_115_without_vwap.csv`).

| They now end at | Trades | R 5 bps with the VWAP exit | R 5 bps without | Gained (+) / cost (−) at 5 bps | Same, with realism |
|---|---|---|---|---|---|
| Stop | 46 | −38.35 | −55.48 | **−17.13** | −17.14 |
| 1:30 time stop | 53 | −30.11 | −29.97 | +0.14 | +0.24 |
| 15:15 square-off | 13 | −3.93 | +3.25 | +7.18 | +6.82 |
| 2R target | 3 | −1.95 | +5.14 | +7.09 | +7.09 |
| **All 115** | 115 | **−74.34** | **−77.06** | **−2.72** | −2.98 |

**Plain answer:** yes, they were mostly bad trades either way. 99 of the 115 (86%) end at the stop or the 1:30 time stop, and only 16 recover into a square-off or target win. Without the VWAP exit the 115 lose slightly more, −77.1R vs −74.3R. On the full universe (184 former VWAP-cross trades) the change is +1.6R over the whole year: 70 stops (−23.9R), 90 time stops (+3.5R), 20 square-offs (+12.6R), 4 targets (+9.4R). So the VWAP exit was not throwing away winners. The entries themselves are weak.

## First-half / second-half check
| Half | Dates | n (C2 portfolio) | Total R (5 bps) | Avg R (5 bps) |
|---|---|---|---|---|
| First | 2025-12-15 – 2026-06-11 | 175 | −25.73 | −0.147 |
| Second | 2026-06-12 – 2026-12-04 | 152 | −3.05 | −0.020 |

Does the effect hold in both halves? **There is no positive effect to hold.** Both halves are negative after costs for C1 and C2. The second half is less bad, but the standard exits also improved by a similar amount, from −0.159 to −0.043, so that is the market and not the change.

## Risks and what could go wrong
- **Contamination, disclosed before running:** the standard-exit full-year results and the full-year exit totals that motivated H1 were already known. This makes a false pass more likely, not a false fail.
- **Hindsight in the extras:** the only positive slice, extras in the 2nd half, is in the hindsight-picked names.
- **The bar:** it fails on average R, on the best-2-days test and on drawdown in every view, and passes only on trade count.
- **Real money:** none involved. Real money stays off, per the review.

**Plain conclusion:** removing the VWAP-cross exit does not create an edge. Setup A, both sides or shorts only, loses money after costs with or without it. No rule change is proposed.

## Reviewer decision
(filled in by the reviewer in handshake/reviews/: ACCEPT / REJECT / DISCUSS)
