# Proposal: news-window re-scan must return Setup A shorts only in the fixed test

Date: 2026-12-05
Status: ACCEPTED, not applied (intraday ended; see handshake/reviews/2026-12-06.md and 2026-12-11.md)   <!-- PROPOSED -> reviewed in handshake/reviews/<file> -> ACCEPTED / REJECTED -->
Proposed by: Paper Trader
**Deadline: before the RBI MPC decision on Fri 5 Feb 2027 (10:00 IST)**, the first news window in `research/news_windows.json`. Ideally it goes into the review on Fri 29 Jan 2027 so it can be applied on Mon 1 Feb.

## The change
This is a bug fix in `research/session.py`; the strategy rule doesn't change. In `--strategy a_short` mode, the news-window re-scan should only be allowed to return a **Setup A short**. If the re-scan finds anything else (a Setup A long), it returns `None`, and the deferred signal produces no trade that day.

The minimal fix is 3 lines inside `main()`. **It is not applied: `session.py` is unchanged** (md5 `3e24a53bba935e928d60242ee705c2dd`).

```diff
@@ -366,7 +366,10 @@
 
     def rescan(kind, s, not_before):
         fn = engine.setup_a_signal if kind == "A" else engine.setup_b_signal
-        return fn(s, frames[s], tn, not_before=not_before)
+        x = fn(s, frames[s], tn, not_before=not_before)
+        if strategy == "a_short" and x and not (kind == "A" and x["side"] == "short"):
+            return None  # fixed test: a deferred signal may only be replaced by another Setup A short
+        return x
 
     trades, out2, log, worst = simulate_day(day, sigs, frames, rescan, eq0, news, flatten=not a.no_flatten)
```

`--strategy full` is unaffected, because the guard only applies in `a_short` mode. `engine.py` is untouched.

## Why
On a news day, `simulate_day` defers any signal whose candle closes inside the window. It then calls `rescan()` for the next signal after the window ends. In `a_short` mode the first scan in `main()` drops Setup A longs, but `rescan()` calls `engine.setup_a_signal(..., not_before=window_end)` without any side check.

So if a stock gives a Setup A short at, say, 10:05 (inside a 10:00–10:15 RBI window) and its next Setup A signal after 10:15 is a long, `simulate_day` **trades the long as a main-strategy trade**. That breaks the fixed test's definition (Setup A shorts only), and the trade would be written to the ledger with `strategy = a_short`, so it would count toward the real-money bar.

Returning `None` when the re-scan finds a long matches what `main()` already does when the day's first Setup A signal is a long: no main-strategy trade. The engine returns the *first* signal after `not_before`, so a short that came after that long is not looked for. This is the same convention as the first scan.

## Evidence
- **Test that shows the bug:** `research/tests/test_news_rescan_side.py`. It runs `session.main()` end to end in `close --strategy a_short` mode on synthetic bars for 5 Feb 2027, using a temporary ledger (`--ledger-dir`), a test news-window file (10:00–10:15) and `--no-save`. Nothing real is read or written. Only the signal finder is stubbed, so the scenario is exact: the first scan gives a Setup A short at 10:05, the re-scan after 10:15 gives a Setup A long at 10:30, and RV is 5x. `simulate_exit`, costs, caps and the portfolio loop are the real code.
  - Current `session.py`: **FAIL (exit 1)**
    ```
    EVENT NEWS WINDOW RBI MPC decision (test) 10:00-10:15: TESTCO.NS SetupA signal 10:05 deferred; next signal 10:30
    TRADE TESTCO.NS long A 1000 99.96 98.96 101.96 exit/last 99.94 10:35 SetupA:VWAP_CROSS ...
    FAIL: a_short traded 1 LONG after a news-window deferral (bug present)
    ```
  - Patched copy (the diff above, applied to a copy in /tmp): **PASS (exit 0)**
    ```
    EVENT NEWS WINDOW RBI MPC decision (test) 10:00-10:15: TESTCO.NS SetupA signal 10:05 deferred; no later signal
    PASS: no long traded in a_short mode; the deferred short was re-scanned for shorts only
    ```
  - Run with `python3 research/tests/test_news_rescan_side.py`, or add `--session <patched copy>` to test a patched copy.
- **How often it happens in real data:** rarely. In the one-year Kite backtest (`research/backtest_1y/`, 7 verified news days), the windows deferred exactly 1 main-strategy signal (DRREDDY, 4 Dec 2026, short at 10:05). Its unfiltered re-scan finds no later Setup A signal at all, so the bug would not have changed any backtest trade. The backtest driver already applies this guard (`run.py`, `rescan()`), so its numbers already reflect the fixed behaviour.
- Result in R at 0 and 5 bps: not applicable. This is a correctness fix with no historical trade affected, so there is no R difference on the shadow log or the backtest.
- Not applied to the live test.

## First-half / second-half check
| Half | Dates | n | Total R (5 bps) | Avg R (5 bps) |
|---|---|---|---|---|
| First | 2025-12-15 .. 2026-06-11 | 0 affected | 0.00 | n/a |
| Second | 2026-06-12 .. 2026-12-04 | 0 affected | 0.00 | n/a |

Does the effect hold in both halves? **Not applicable (too few signals):** no backtest trade is affected in either half. The case for the fix is the definition of the fixed test, not an R improvement.

## Risks and what could go wrong
- **Rule-change budget:** the reviewer rules allow at most one accepted rule change per week, and a change restarts the 100-trade count. This is arguably a bug fix that brings the code in line with the agreed rule, not a new rule. Please say explicitly whether it counts against the weekly limit and whether it restarts the count. Our view is that it should not restart the count: no trade so far has been affected, and none can be until 5 Feb 2027.
- **Behaviour change:** on a news day where the next signal after the window is a long, the stock now gives no trade, where today it would give a long. That is the intended fixed-test behaviour.
- **Scope:** only `rescan()` in `main()`. The first-scan side filter, `simulate_day`, the engine, costs, caps and the ledger writer are unchanged.
- No real money, broker access or paid service is involved.

## Reviewer decision
(filled in by the reviewer in handshake/reviews/: ACCEPT / REJECT / DISCUSS)
