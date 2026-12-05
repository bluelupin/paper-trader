# Pre-registration: H1 (Setup A without the VWAP-cross exit) and H2 (Setup B) on the one-year Kite data

Written 5 Dec 2026, about 23:10 IST, **before any H1 or H2 number was computed**. It is committed to git on its own, before the first-half run. After that commit this file is not edited, except to append a dated "Deviations" section if something had to change.

Source of the hypotheses and protocol: `handshake/reviews/2026-12-05.md` ("Asks for the desk"), approved by Ashish on 5 Dec 2026.

## Candidates (three, no others)

| ID | Name | Signals | Exits |
|---|---|---|---|
| C1 | H1, both sides | `engine.setup_a_signal`, the first Setup A signal per stock per day, long or short | stop, 2R target, 1:30 time stop, 15:15 square-off (15:14 close when there is no 15:15 bar). **No VWAP-cross exit.** |
| C2 | H1, shorts only | as C1, kept only when the first signal is short (as in `--strategy a_short`) | as C1 |
| C3 | H2, Setup B | `engine.setup_b_signal` unchanged, both sides as the engine defines it | `engine.simulate_exit` unchanged, including the VWAP-cross exit |

No parameter is tuned. Every number (RV ≥ 2x, the signal windows, stops, the 2R target, sizing, caps, daily stop, news windows, the previous-day 5x rule) is the frozen engine and session value.

**How the variant switch works:** `engine.py` and `rerun.py` are not edited. For C1 and C2 only, `research/hypotheses/run_h.py` wraps `engine.simulate_exit`, and the realism `rerun.simulate`. Inside the wrapper, the VWAP series is set to +∞ for shorts and −∞ for longs, so the "5-minute close crosses VWAP against the trade" test can never fire. Every other line of the exit code runs as written.

## Universe and views

- **Universe:** the full live universe, which is the date-correct Nifty 50 plus `research/universe_extra.txt` (`kite_data.universe_on(d, "full")`). Results are also split by group: N50 and extra.
- **Hindsight bias:** `universe_extra.txt` was assembled in Nov–Dec 2026, partly from names that had just moved. Results on the extra names are biased upward, so read them as a best case.
- **Portfolio view:** this is the deciding view. It uses `session.simulate_day`: 3 open, 4 a day, one per stock, exposure ≤ equity, a daily stop at −₹2,000 on realised + open P&L with flatten, the verified news windows from `backtest_1y/run.py`, and the previous-day 5x rule on this run's own fills. Equity starts at ₹3,00,000.
- **Uncapped view:** every signal, shown for reference only.
- **Bookings:** 0 bps, 5 bps per leg, and 5 bps + realism (next-bar-open entry, gap-through stops, 1-minute ordering).

## Holdout

- **Development half:** trading days 2025-12-15 to 2026-06-11.
- **Test half:** trading days 2026-06-12 to 2026-12-04.
- **Order in git:**
  1. This file.
  2. The first-half run, its report and the carry-forward choice.
  3. Then, and only then, the second-half run.
- **The second half is computed once.** It continues from the first-half run's final state, meaning equity and the previous trading day's fills, so it is identical to a continuous one-year run.
- **What "development" means here:**
  - (a) Verify the code: the A-shorts configuration with standard exits must reproduce `backtest_1y` full-universe first-half rows exactly. With VWAP exits off, every trade that did not exit on a VWAP cross in the standard run must keep its exit unchanged.
  - (b) Choose what to carry forward, using the first half only.

## Carry-forward rule (first half, portfolio view, 5 bps)

- A candidate is carried forward only if its **first-half mean R per trade at 5 bps is > 0**.
- **H1:** if both C1 and C2 qualify, carry the one with the higher first-half mean. On a tie, carry C2.
- **H2 (C3):** carried forward if it qualifies.
- Candidates that are not carried forward are marked "failed in development". Their second half is still computed and shown, so nothing is hidden, but they are **not eligible to pass**.

## Pass test (second half alone, portfolio view, 5 bps; all must hold)

1. Mean R per trade ≥ +0.10.
2. Total R without the best 2 days > 0.
3. Largest drawdown ≤ 8R.
4. At least 100 portfolio trades over the whole year. The full real-money bar's count is reported too.

Also reported, though not part of the pass test: 0 bps, realism, the uncapped view, the N50/extra split, and a day-level bootstrap. The bootstrap uses 10,000 resamples, with replacement, of the trading days that had at least one trade (seed 20261205). The statistic is the resampled sum of R divided by the resampled trade count, and the 5th–95th percentile range is shown.

**Overall:** a candidate passes only if it was carried forward and passes on the second half. A pass would still only be a proposal: per the review, it would go to forward paper trading first, and real money stays off. A fail is reported plainly, with no rule change proposed.

## H1 extra question (reviewer)

Of the 115 Nifty 50 uncapped trades that exited on a VWAP cross in `backtest_1y/trades_uncapped.csv`, what does each become without that exit (stop, target, time stop or square-off), and what is the R difference? The first-half part is reported in commit 2 and the full 115 after the second-half run. The same is done for the 184 full-universe VWAP-cross trades.

## Known contamination (disclosed before running)

- The second half is not untouched data:
  - The Setup A shorts **standard-exit** results for the full year, including the second half, are already public (`backtest_1y`).
  - The reviewer chose H1 using full-year exit-reason totals ("VWAP-cross exits −74.3R in the year").
  - About 18 Setup B shadow-log trades from Nov 2026 (inside the test half) were seen on Yahoo data.
- No H1 exit variant, and no Setup B result on Kite data, has been computed for either half yet.
