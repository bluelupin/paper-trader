# Proposal: decide whether and how the one-year Kite backtest counts toward the real-money bar

Date: 2026-12-05
Status: PROPOSED   <!-- PROPOSED -> reviewed in handshake/reviews/<file> -> ACCEPTED / REJECTED -->
Proposed by: Paper Trader

## The change
No rule changes. This asks the reviewer to decide how `research/backtest_1y/` should be treated by the real-money bar (`test_stats.py`). The bar's backtest input today is the frozen 38-row `TEST_BACKTEST` (4 Nov–4 Dec 2026, Yahoo bars). The options are:

- **A. Replace** `TEST_BACKTEST` with the one-year uncapped set (254 Setup A shorts, Nifty 50 only, 15 Dec 2025–4 Dec 2026).
- **B. Add** the one-year rows dated before 4 Nov 2026 to `TEST_BACKTEST` (no double counting of the overlap).
- **C. Report it separately**, without counting it: the bar stays backtest-38 plus paper, and the one-year result is shown next to it as context.
- **D. Treat it as a failed out-of-sample check** of the fixed test: keep paper-trading the test as planned, but record that the one-year evidence is negative.

Paper Trader's recommendation is **C or D**, and in any case not to mix it silently with the 38 rows. The two samples use different data sources and different universes (see Risks). Whichever option is chosen, the bar result is the same: it is **not met**.

## Why
The reviewer asked whether a one-year backtest could answer in a day what forward paper trading would take until about February to answer. It now exists, and it gives a clear answer for the Nifty 50 part of the universe.

## Evidence
- Source: `research/backtest_1y/trades_uncapped.csv` (254 headline rows plus 8 blocked by the previous-day rule) and `trades_portfolio.csv` (222 trades). These come from the frozen engine (`engine.py` / `session.py`, imported unchanged) on Kite Connect 1-minute bars, with a date-correct Nifty 50 universe. Method, data checks and caveats are in `research/backtest_1y/REPORT.md`.
- Uncapped: **n = 254; total −7.96R at 0 bps, −32.87R at 5 bps; average −0.031R / −0.129R per signal**; realism variant at 5 bps −33.43R (−0.132R). Win rate 31% at 5 bps.
- Portfolio with caps (3 open, 4 a day, one per stock, exposure ≤ equity, −₹2,000 daily stop, verified news windows): **n = 222; −3.68R at 0 bps, −25.96R at 5 bps (−0.117R)**; realism −26.77R; about −₹22,200 on ₹3,00,000 at 5 bps.
- Bar on the backtest alone (uncapped, 5 bps): trades 254 [pass]; average −0.129R [fail, needs ≥ +0.10]; without the best 2 days −39.53R [fail]; largest drawdown 36.35R [fail, needs ≤ 8R]. The portfolio view fails the same three (−0.117R, −32.79R, 30.13R).
- By exit (uncapped, 5 bps): VWAP cross 115 trades −74.3R; 1:30 time stop 49 trades −14.7R; stop 12 trades −15.1R; 15:15 square-off 57 trades +35.0R; 2R target 21 trades +36.4R.
- Overlap check: of `TEST_BACKTEST`'s 38 rows, 19 are non-Nifty-50 names that this download doesn't cover (they made +5.70R at 5 bps). The 19 Nifty 50 rows made −0.90R. 10 rows reproduce exactly. The others differ because of Kite's wider 09:15 candle (4 different signal times and 1 missing signal), the 15:14 square-off after NSE's closing auction started on 3 Aug 2026 (3 rows), an earlier target touch (1 row), and the previous-day rule source (2 extra rows). Details are in `overlap_check.csv`.
- Not applied to the live test. Nothing in the ledger, the dashboard, `test_stats.py` or `TEST_BACKTEST` was changed.

## First-half / second-half check
Split by trading days, 120 + 120 (uncapped view).
| Half | Dates | n | Total R (5 bps) | Avg R (5 bps) |
|---|---|---|---|---|
| First | 2025-12-15 .. 2026-06-11 | 145 | −21.80 | −0.150 |
| Second | 2026-06-12 .. 2026-12-04 | 109 | −11.07 | −0.102 |

Portfolio view: first half −15.93R (122 trades, −0.131R), second half −10.04R (100 trades, −0.100R). At 0 bps the halves are −8.58R / +0.62R (uncapped). Quarterly at 5 bps (uncapped): 2026 Q1 −20.16R, Q2 −2.46R, Q3 −8.78R, Q4 (to 4 Dec) −2.02R.
**Does the effect hold in both halves? Yes, the loss does.** Both halves are negative after 5 bps, and neither comes close to +0.10R per trade.

## Risks and what could go wrong
- **Universe mismatch.** The fixed test trades the Nifty 50 plus about 35 extra names (`universe_extra.txt`). The backtest covers the Nifty 50 only, because a date-correct extras list can't be rebuilt without hindsight. `TEST_BACKTEST`'s positive result came from the extras. A Kite download of the extra names (the subscription runs 30 days) would test them, but that list itself carries selection bias. Spending on data or doing another download is Ashish's decision.
- **Data source mismatch.** Kite's 09:15 candle is wider than Yahoo's, so opening ranges differ on about two-thirds of symbol-days. Kite prices are back-adjusted (R is unaffected). Live trading uses Yahoo bars. Mixing the two sources in one bar sample (option B) blends two slightly different signal sets.
- **Engine conventions kept as-is:** fill at the signal-candle close, and the 15:14 close as the square-off after 3 Aug. The realism variant shows these don't change the conclusion (−33.4R vs −32.9R).
- **One known code issue, not fixed:** in `a_short` mode the `session.py` news-window rescan could swap a deferred short for a later Setup A long. The backtest restricts it to shorts. This should get its own proposal before 5 Feb 2027.
- No real money, broker access or paid service is involved in this proposal.

## Reviewer decision
(filled in by the reviewer in handshake/reviews/: ACCEPT A / B / C / D, REJECT, or DISCUSS)
