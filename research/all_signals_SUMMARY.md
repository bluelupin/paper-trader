# All-signals replay: Setup A and Setup B, no caps (frozen engine)

Run date 5 Dec 2026 (IST). Source: `research/all_signals.py` (calls the frozen `engine.py` / `session.py`; no rule changed). Data: `research/all_signals.csv`, one row per signal. Cached Yahoo 1-minute bars only.

## Plain-language summary

- The engine fired **163 first-signals** (Setup A + Setup B) across **21 trading days replayed** (4 Nov to 4 Dec; 20 of them had at least one signal), with every limit switched off. Only **40 of them** were actually traded in the ledger.
- Taking *all* of them would have returned **-4.8R in total at 0 bps (-0.03R per signal)** and **-27.7R at 5 bps per leg (-0.17R per signal)**. 1R = the Rs1,000 planned risk of a trade; costs are in. Win rate 28% at 0 bps, 28% at 5 bps.
- Phase 2 signals (4-27 Nov): +0.9R at 0 bps, -16.9R at 5 bps over 121 signals. Phase 3 signals (30 Nov-4 Dec): -5.7R / -10.8R over 42 signals.
- Signals the ledger actually took: +2.3R at 0 bps (40 signals). Signals the caps left out: -7.1R (123 signals). So the cap/selection did beat taking everything on a per-signal basis (+0.06R vs -0.06R).
- Best-case reach: 31% of signals got to at least +1R in our favour at some point, 13% to +2R. 12 signals reached +1R and still finished flat or at a loss.
- Ledger check: **40 of 46** ledger fills since 4 Nov are reproduced exactly (same entry, stop, exit price and exit time) by the frozen engine. The 6 that are not are all 4-9 Nov (one legacy zone trade, four trades taken before the Nifty-VWAP filter was added to the close-out replay, and one 9 Nov trade whose fill is one candle earlier than the engine's earliest Setup A time); details below. Every fill from 11 Nov to 4 Dec (40 of 40) is reproduced exactly.
- Caveat: these signals are not a portfolio. Many fire on the same morning and are strongly correlated, so adding them up overstates how much could really be traded (the Rs1L position cap and Rs2.9L equity would have stopped it). Read the totals as 'how good is a signal', not 'what would we have made'. Nothing here changes a rule.

## Method and exactly what was kept / switched off

- **Frozen code**: `engine.setup_a_signal`, `engine.setup_b_signal`, `engine.simulate_exit`, `engine.relative_volume`, `engine.calc_costs`, `session.ledger_context`, `rmetrics.excursions`. Not modified.
- **Switched off**: daily trade cap (4), open-position cap (3), total-exposure cap, daily stop (-Rs2,000), news-window deferral (no window fell in this period), one-trade-per-stock for Setup B repeats.
- **Kept**: volume filter (9:16-9:45 volume >= 2x the 10-session average), Nifty-VWAP side filter (NIFTYBEES.NS VWAP, as `session.py` does), Setup A window 9:50-11:30, Setup B window 10:00-12:30, stop rules (4% cap, 0.4% minimum for B), target 2R, exits (stop/target by 1-minute order inside a 5-minute bar, stop preferred if the 5-minute H/L touches both; 5-minute VWAP-cross close; 1:30 PM time stop if not in profit; 15:15 square-off), costs (`calc_costs`), sizing (Rs1,000 risk, Rs1L cap per position) for all days, including Phase 2 days (the Phase 2 ledger used about half that size: ledger qty / replay qty is 0.46-1.0 on the 22 matched Phase 2 rows; R is unaffected except where the cap bites, but rupee figures here are on the Rs1,000-risk basis).
- **Fill convention**: entry at the close of the 5-minute signal candle (the engine's current convention). `entry`, `exit_price` are those.
- **Previous-day 5x rule: kept** as a base rule: a stock filled on the previous *ledger* trading day needs RV >= 5x. Signals that only this rule blocks are in the CSV with `prev_day_rule_blocked = True` and are **excluded from every headline number** below (they are shown in their own section). Note this rule depends on which trades the ledger took, so it is path-dependent, not purely a signal rule.
- **Setup A**: the engine returns the first A signal per stock-day (at most once, by definition). **Setup B**: first trigger = `signal_seq 1` (headline). If the first B trade exits, later B triggers on the same stock are found by calling `setup_b_signal` again with `not_before = exit time + 1 minute` (non-overlapping re-entry) and given `signal_seq` 2, 3, ... Those repeats are reported separately, not in the headline. A and B can both fire on one stock-day; both are rows (`also_other_setup_same_day`).
- **R**: `R_net = net P&L after full statutory costs / planned_risk_rs`, planned risk = qty x |entry - stop|. `R_net_0bps` uses the engine fill prices. `R_net_5bps` moves the entry and the exit price 5 bps against us (long: buy +5 bps, sell -5 bps; short mirrored) and recomputes costs on those prices, same as the realism re-run. Win = R_net > 0.
- **MFE_R / MAE_R**: best / worst price excursion from fill to exit in R of the planned stop distance, from 1-minute bars (`rmetrics.excursions`, same as the ledger columns). MAE_R = -1.0 on a stop-out.
- **or_width_pct** = (highest High - lowest Low of the 1-minute bars 9:15-9:45 inclusive) / ((High + Low)/2) x 100. Same range the engine uses for Setup A. Given for B rows too.
- **rel_volume** = engine relative volume (today's 9:16-9:45 volume / mean of the last up to 10 prior cached sessions); `rel_baseline_sessions` shows how many prior sessions were available. **nifty_side** = NIFTYBEES VWAP side at the signal candle's last minute (always equals `side` by construction).
- **taken_in_ledger**: True when `ledger.csv` has a fill the same day, same stock, side and setup (where the ledger names one) with entry within 1 paisa; `ledger_csv_row` is the line in ledger.csv; `ledger_match` says whether stop, exit price and exit time also match.

### Universe per day

Universe = the 50 Nifty 50 names in `session.N50` + every symbol fetched on that day (the close-out and live pickles) + every symbol written in that day's `plan-YYYY-MM-DD.md` that has cached bars (names known before the open; later watchlist additions are excluded to avoid hindsight). The complete per-day list with bar counts and source is in `research/all_signals_universe.csv`.

| date | symbols | of which with a signal |
|---|---|---|
| 2026-11-04 | 49 | 6 |
| 2026-11-05 | 55 | 25 |
| 2026-11-06 | 56 | 9 |
| 2026-11-09 | 53 | 3 |
| 2026-11-11 | 55 | 8 |
| 2026-11-12 | 56 | 5 |
| 2026-11-13 | 57 | 2 |
| 2026-11-16 | 59 | 4 |
| 2026-11-17 | 61 | 0 |
| 2026-11-18 | 70 | 2 |
| 2026-11-19 | 69 | 4 |
| 2026-11-20 | 51 | 7 |
| 2026-11-23 | 52 | 7 |
| 2026-11-25 | 52 | 10 |
| 2026-11-26 | 54 | 3 |
| 2026-11-27 | 55 | 5 |
| 2026-11-30 | 62 | 8 |
| 2026-12-01 | 63 | 12 |
| 2026-12-02 | 69 | 5 |
| 2026-12-03 | 76 | 3 |
| 2026-12-04 | 83 | 4 |

## Counts

### Headline set (signal_seq 1, not blocked by the previous-day rule)

| setup | side | signals | win% 0bps | total R 0bps | avg R 0bps | win% 5bps | total R 5bps | avg R 5bps |
|---|---|---|---|---|---|---|---|---|
| A | long | 53 | 25% | -6.4 | -0.12 | 25% | -11.3 | -0.21 |
| A | short | 38 | 45% | +7.9 | +0.21 | 45% | +4.8 | +0.13 |
| B | long | 45 | 20% | -5.8 | -0.13 | 18% | -15.2 | -0.34 |
| B | short | 27 | 26% | -0.5 | -0.02 | 26% | -6.0 | -0.22 |
| **all** | | 163 | 28% | -4.8 | -0.03 | 28% | -27.7 | -0.17 |


By phase (2 = 4-27 Nov, Rs1L paper; 3 = 30 Nov-4 Dec, Rs3L paper):

| phase | setup | signals | win% 0bps | total R 0bps | avg R 0bps | win% 5bps | total R 5bps | avg R 5bps |
|---|---|---|---|---|---|---|---|---|
| 2 | A | 67 | 34% | +3.7 | +0.06 | 34% | -2.1 | -0.03 |
| 2 | B | 54 | 24% | -2.8 | -0.05 | 22% | -14.7 | -0.27 |
| 3 | A | 24 | 29% | -2.2 | -0.09 | 29% | -4.4 | -0.18 |
| 3 | B | 18 | 17% | -3.5 | -0.19 | 17% | -6.4 | -0.36 |
| **all** | | 163 | 28% | -4.8 | -0.03 | 28% | -27.7 | -0.17 |


By phase and side:

| phase | side | signals | win% 0bps | total R 0bps | avg R 0bps | win% 5bps | total R 5bps | avg R 5bps |
|---|---|---|---|---|---|---|---|---|
| 2 | long | 83 | 24% | -8.0 | -0.10 | 23% | -20.9 | -0.25 |
| 2 | short | 38 | 42% | +8.9 | +0.24 | 42% | +4.0 | +0.10 |
| 3 | long | 15 | 13% | -4.1 | -0.28 | 13% | -5.6 | -0.38 |
| 3 | short | 27 | 30% | -1.5 | -0.06 | 30% | -5.1 | -0.19 |
| **all** | | 163 | 28% | -4.8 | -0.03 | 28% | -27.7 | -0.17 |


## R results (headline set)

### Totals

| all | signals | win% 0bps | total R 0bps | avg R 0bps | win% 5bps | total R 5bps | avg R 5bps |
|---|---|---|---|---|---|---|---|
| all signals | 163 | 28% | -4.8 | -0.03 | 28% | -27.7 | -0.17 |
| **all** | 163 | 28% | -4.8 | -0.03 | 28% | -27.7 | -0.17 |


In rupees (uncapped, Rs1,000 risk each, costs included): total -4,979 at 0 bps, -18,602 at 5 bps.

### R by exit reason

| exit_kind | signals | win% 0bps | total R 0bps | avg R 0bps | win% 5bps | total R 5bps | avg R 5bps |
|---|---|---|---|---|---|---|---|
| SQUARE_OFF_15:15 | 21 | 100% | +17.3 | +0.82 | 100% | +15.6 | +0.74 |
| STOP | 8 | 0% | -9.0 | -1.13 | 0% | -10.1 | -1.27 |
| TARGET_2R | 21 | 100% | +38.6 | +1.84 | 100% | +34.5 | +1.64 |
| TIME_STOP_1:30 | 17 | 0% | -3.2 | -0.19 | 0% | -4.3 | -0.26 |
| VWAP_CROSS | 96 | 4% | -48.5 | -0.50 | 3% | -63.3 | -0.66 |
| **all** | 163 | 28% | -4.8 | -0.03 | 28% | -27.7 | -0.17 |


### R by exit reason and setup

| setup | exit_kind | signals | win% 0bps | total R 0bps | avg R 0bps | win% 5bps | total R 5bps | avg R 5bps |
|---|---|---|---|---|---|---|---|---|
| A | SQUARE_OFF_15:15 | 19 | 100% | +14.9 | +0.79 | 100% | +13.5 | +0.71 |
| A | STOP | 4 | 0% | -4.4 | -1.09 | 0% | -4.7 | -1.18 |
| A | TARGET_2R | 8 | 100% | +15.1 | +1.88 | 100% | +14.1 | +1.76 |
| A | TIME_STOP_1:30 | 17 | 0% | -3.2 | -0.19 | 0% | -4.3 | -0.26 |
| A | VWAP_CROSS | 43 | 7% | -20.9 | -0.49 | 7% | -24.9 | -0.58 |
| B | SQUARE_OFF_15:15 | 2 | 100% | +2.4 | +1.19 | 100% | +2.1 | +1.06 |
| B | STOP | 4 | 0% | -4.6 | -1.16 | 0% | -5.4 | -1.35 |
| B | TARGET_2R | 13 | 100% | +23.5 | +1.81 | 100% | +20.5 | +1.57 |
| B | VWAP_CROSS | 53 | 2% | -27.5 | -0.52 | 0% | -38.4 | -0.72 |
| **all** | | 163 | 28% | -4.8 | -0.03 | 28% | -27.7 | -0.17 |


### R by opening-range width bucket (quartiles of or_width_pct over the headline set)

Quartile edges (% of mid): 0.68-1.31, 1.31-2.18, 2.18-2.79, 2.79-11.24

| or_bucket | signals | win% 0bps | total R 0bps | avg R 0bps | win% 5bps | total R 5bps | avg R 5bps |
|---|---|---|---|---|---|---|---|
| (0.679, 1.307] | 41 | 39% | +6.5 | +0.16 | 37% | -0.8 | -0.02 |
| (1.307, 2.18] | 41 | 24% | -2.2 | -0.05 | 24% | -8.9 | -0.22 |
| (2.18, 2.794] | 41 | 24% | -5.1 | -0.12 | 24% | -9.7 | -0.24 |
| (2.794, 11.244] | 40 | 25% | -4.0 | -0.10 | 25% | -8.3 | -0.21 |
| **all** | 163 | 28% | -4.8 | -0.03 | 28% | -27.7 | -0.17 |


By bucket and setup:

| setup | or_bucket | signals | win% 0bps | total R 0bps | avg R 0bps | win% 5bps | total R 5bps | avg R 5bps |
|---|---|---|---|---|---|---|---|---|
| A | (0.679, 1.307] | 23 | 43% | +4.5 | +0.19 | 43% | +1.1 | +0.05 |
| A | (1.307, 2.18] | 20 | 30% | +0.5 | +0.03 | 30% | -1.4 | -0.07 |
| A | (2.18, 2.794] | 26 | 31% | -1.3 | -0.05 | 31% | -3.0 | -0.12 |
| A | (2.794, 11.244] | 22 | 27% | -2.2 | -0.10 | 27% | -3.2 | -0.14 |
| B | (0.679, 1.307] | 18 | 33% | +2.0 | +0.11 | 28% | -1.9 | -0.11 |
| B | (1.307, 2.18] | 21 | 19% | -2.7 | -0.13 | 19% | -7.5 | -0.36 |
| B | (2.18, 2.794] | 15 | 13% | -3.8 | -0.25 | 13% | -6.6 | -0.44 |
| B | (2.794, 11.244] | 18 | 22% | -1.8 | -0.10 | 22% | -5.1 | -0.28 |
| **all** | | 163 | 28% | -4.8 | -0.03 | 28% | -27.7 | -0.17 |


### R by signal hour (IST, hour the signal candle closed in)

| hour | signals | win% 0bps | total R 0bps | avg R 0bps | win% 5bps | total R 5bps | avg R 5bps |
|---|---|---|---|---|---|---|---|
| 09:00 | 25 | 32% | -0.2 | -0.01 | 32% | -2.3 | -0.09 |
| 10:00 | 97 | 25% | -9.3 | -0.10 | 24% | -23.7 | -0.24 |
| 11:00 | 38 | 34% | +4.4 | +0.11 | 34% | -1.6 | -0.04 |
| 12:00 | 3 | 33% | +0.4 | +0.13 | 33% | -0.0 | -0.01 |
| **all** | 163 | 28% | -4.8 | -0.03 | 28% | -27.7 | -0.17 |


### R by setup and signal hour

| setup | hour | signals | win% 0bps | total R 0bps | avg R 0bps | win% 5bps | total R 5bps | avg R 5bps |
|---|---|---|---|---|---|---|---|---|
| A | 09:00 | 25 | 32% | -0.2 | -0.01 | 32% | -2.3 | -0.09 |
| A | 10:00 | 50 | 30% | -1.1 | -0.02 | 30% | -5.4 | -0.11 |
| A | 11:00 | 16 | 44% | +2.9 | +0.18 | 44% | +1.2 | +0.08 |
| B | 10:00 | 47 | 19% | -8.2 | -0.17 | 17% | -18.3 | -0.39 |
| B | 11:00 | 22 | 27% | +1.5 | +0.07 | 27% | -2.8 | -0.13 |
| B | 12:00 | 3 | 33% | +0.4 | +0.13 | 33% | -0.0 | -0.01 |
| **all** | | 163 | 28% | -4.8 | -0.03 | 28% | -27.7 | -0.17 |


### R by day

| date | signals | win% 0bps | total R 0bps | avg R 0bps | win% 5bps | total R 5bps | avg R 5bps |
|---|---|---|---|---|---|---|---|
| 2026-11-04 | 6 | 0% | -2.4 | -0.40 | 0% | -3.1 | -0.51 |
| 2026-11-05 | 33 | 30% | -1.4 | -0.04 | 27% | -6.9 | -0.21 |
| 2026-11-06 | 14 | 21% | -2.8 | -0.20 | 21% | -5.0 | -0.35 |
| 2026-11-09 | 3 | 67% | +0.9 | +0.29 | 67% | +0.5 | +0.17 |
| 2026-11-11 | 9 | 22% | +0.2 | +0.02 | 22% | -1.2 | -0.13 |
| 2026-11-12 | 6 | 33% | +0.5 | +0.09 | 33% | -0.5 | -0.09 |
| 2026-11-13 | 3 | 33% | +0.8 | +0.27 | 33% | +0.3 | +0.11 |
| 2026-11-16 | 5 | 0% | -1.7 | -0.35 | 0% | -2.2 | -0.43 |
| 2026-11-18 | 3 | 67% | +3.5 | +1.18 | 67% | +3.1 | +1.05 |
| 2026-11-19 | 4 | 75% | +2.9 | +0.72 | 75% | +2.3 | +0.58 |
| 2026-11-20 | 9 | 11% | -2.7 | -0.30 | 11% | -4.1 | -0.46 |
| 2026-11-23 | 6 | 50% | +2.4 | +0.40 | 50% | +1.6 | +0.26 |
| 2026-11-25 | 12 | 42% | +1.5 | +0.13 | 42% | -0.2 | -0.01 |
| 2026-11-26 | 3 | 0% | -1.3 | -0.44 | 0% | -1.5 | -0.51 |
| 2026-11-27 | 5 | 40% | +0.5 | +0.09 | 40% | -0.2 | -0.03 |
| 2026-11-30 | 11 | 27% | -1.8 | -0.16 | 27% | -3.0 | -0.28 |
| 2026-12-01 | 13 | 8% | -4.5 | -0.34 | 8% | -6.0 | -0.46 |
| 2026-12-02 | 8 | 62% | +3.6 | +0.46 | 62% | +2.6 | +0.32 |
| 2026-12-03 | 4 | 25% | -0.7 | -0.18 | 25% | -1.3 | -0.32 |
| 2026-12-04 | 6 | 0% | -2.3 | -0.39 | 0% | -3.0 | -0.50 |
| **all** | 163 | 28% | -4.8 | -0.03 | 28% | -27.7 | -0.17 |


## MFE / MAE headline (headline set)

| metric | all | winners (R_net_0bps>0) | losers |
|---|---|---|---|
| mean MFE_R | +0.74 | +1.60 | +0.40 |
| median MFE_R | +0.51 | +1.91 | +0.26 |
| mean MAE_R | -0.45 | -0.27 | -0.53 |
| median MAE_R | -0.43 | -0.20 | -0.51 |
| share with MFE >= +1R | 31% | 83% | 10% |
| share with MFE >= +2R | 13% | 46% | 0% |
| share with MAE <= -0.5R | 43% | 17% | 53% |

- 12 of 163 signals (7%) reached +1R and still finished at or below zero (0 bps). Stops hit: 8; targets hit: 21.
- MFE/MAE use full High/Low of each 1-minute bar, so the within-bar order is unknown (same convention as the ledger columns).

## Other sets (kept out of the headline)

### Setup B repeat signals (signal_seq >= 2): 51 rows

| signal_seq | signals | win% 0bps | total R 0bps | avg R 0bps | win% 5bps | total R 5bps | avg R 5bps |
|---|---|---|---|---|---|---|---|
| 2 | 33 | 18% | -5.8 | -0.18 | 18% | -12.9 | -0.39 |
| 3 | 11 | 36% | +4.9 | +0.44 | 36% | +2.7 | +0.25 |
| 4 | 5 | 40% | +2.0 | +0.39 | 40% | +0.9 | +0.18 |
| 5 | 2 | 50% | +0.1 | +0.04 | 50% | -0.3 | -0.13 |
| **all** | 51 | 25% | +1.1 | +0.02 | 25% | -9.5 | -0.19 |


### Signals blocked only by the previous-day 5x rule: 8 rows

| setup | signals | win% 0bps | total R 0bps | avg R 0bps | win% 5bps | total R 5bps | avg R 5bps |
|---|---|---|---|---|---|---|---|
| A | 4 | 75% | +4.3 | +1.08 | 75% | +3.9 | +0.98 |
| B | 4 | 50% | +1.8 | +0.44 | 50% | +0.8 | +0.19 |
| **all** | 8 | 62% | +6.1 | +0.76 | 62% | +4.7 | +0.59 |


| date | symbol | setup | side | signal_time | rel_volume | R_net_0bps | R_net_5bps |
|---|---|---|---|---|---|---|---|
| 2026-11-05 | POWERGRID | A | short | 10:35 | 4.98 | -0.234 | -0.292 |
| 2026-11-11 | ICICIBANK | A | short | 10:10 | 2.38 | 1.856 | 1.683 |
| 2026-11-19 | POLYCAB | A | long | 10:20 | 4.22 | 1.92 | 1.829 |
| 2026-11-20 | MARUTI | A | long | 10:45 | 2.46 | 0.793 | 0.709 |
| 2026-11-20 | MARUTI | B | long | 10:10 | 2.46 | -0.466 | -0.716 |
| 2026-11-20 | MARUTI | B | long | 10:20 | 2.46 | 1.788 | 1.537 |
| 2026-11-23 | APOLLOHOSP | B | short | 12:15 | 2.97 | -0.632 | -0.882 |
| 2026-11-23 | APOLLOHOSP | B | short | 12:25 | 2.97 | 1.074 | 0.824 |


## Ledger reproduction check (fills since 4 Nov)

- Ledger fills since 4 Nov (excluding UNFILLED rows): **46**. Reproduced exactly inside the signal set (entry, stop, exit price and exit time all identical): **40**. Rows flagged `taken_in_ledger` in the CSV: 40.
- Taken but not an exact match: 0.
- Not reproduced, with the reason found by re-running the frozen engine on the stock/day:

| date | symbol | setup | diagnosis |
|---|---|---|---|
| 2026-11-04 | POWERGRID | legacy | RV=1.34x (FAILS 2x, 10 baseline sessions); legacy zone-entry trade (pre-setup rules, no engine signal exists); ledger: short @ 257.3 |
| 2026-11-05 | DABUR | A | RV=4.73x (passes 2x, 10 baseline sessions); engine (with Nifty filter) signal: 10:45 short @ 385.40; with Nifty filter forced open: 09:55 short @ 385.20; ledger: short @ 385.2 |
| 2026-11-05 | PIIND | A | RV=48.75x (passes 2x, 10 baseline sessions); engine (with Nifty filter) signal: 10:45 short @ 1856.30; with Nifty filter forced open: 10:05 short @ 1858.90; ledger: short @ 1858.9 |
| 2026-11-06 | BHARTIARTL | A | RV=2.36x (passes 2x, 10 baseline sessions); engine (with Nifty filter) signal: none; with Nifty filter forced open: 10:05 short @ 2060.30; ledger: short @ 2060.3 |
| 2026-11-06 | PIIND | A | RV=2.36x (passes 2x, 10 baseline sessions); engine (with Nifty filter) signal: none; with Nifty filter forced open: 11:25 short @ 1728.00; ledger: short @ 1728.0 |
| 2026-11-09 | SBIN | A | RV=3.43x (passes 2x, 10 baseline sessions); engine (with Nifty filter) signal: none; with Nifty filter forced open: 09:55 long @ 1045.00; ledger: long @ 1045.85 |

Remaining dependence on the ledger: the previous-day 5x rule uses the real ledger fills, so a row can differ if the ledger path differed. Quantities differ on Phase 2 rows (the ledger used about half the size); R is compared, not rupees.

Reading of the six: POWERGRID (4 Nov) was a legacy zone trade and fails the 2x volume filter today. DABUR and PIIND (5 Nov) and BHARTIARTL and PIIND (6 Nov) reproduce at the ledger's exact entry price only when the Nifty-VWAP filter is forced open: the close-out replay scripts of 5-6 Nov (`replay_2026-11-06.py`) did not apply that filter, which was added from 9-11 Nov on. With the filter on, DABUR/PIIND move to a later signal (10:45) and the 6 Nov trades disappear, so those four ledger trades are not in the filtered signal set. SBIN (9 Nov) was filled at 09:50 at 1045.85, one 5-minute candle earlier than the engine's earliest Setup A decision time (09:55, 1045.00); the window and fill timing on that day were evidently an earlier variant. This is not resolved beyond that; I did not try to change the engine to match it.

## Missing data and caveats

| date | symbol | issue |
|---|---|---|
| 2026-11-05 | LICI.NS | no cached bars on this day (plan-named) |
| 2026-11-06 | DABUR.NS | no cached bars on this day (plan-named) |
| 2026-11-18 | PAGEIND.NS | no cached bars on this day (plan-named) |
| 2026-11-25 | INDUSINDBK.NS | no cached bars on this day (plan-named) |

- Days with no cached bars at all (market holidays): 10 Nov, 24 Nov. No signal can exist on them.
- `ledger.csv` rows from 4 Nov (POWERGRID) and the pre-5 Nov rows are legacy zone entries; they have no engine signal.
- Bars come from several Yahoo fetches over time. Per (symbol, day) the most complete cached frame was used. For 4-9 Nov most Nifty 50 names exist only because a later fetch reached back; the 10-session volume baseline for those days therefore has fewer prior sessions for some stocks (`rel_baseline_sessions`).
- 5 rows (flag `day_open_at_end`) are square-offs where the last cached bar is 15:14, not 15:15 (the 15:15 bar was absent in Yahoo for that stock-day); the engine exits at the last available close, exactly as the ledger would.
- The frozen engine always applies the Nifty-VWAP filter; the 5-6 Nov trades in the ledger were taken without it (see the reproduction section).
- Costs: `calc_costs` (Rs40 brokerage + statutory) for every row, including 4-9 Nov, where the ledger itself used the same cost model from 5 Nov.

## Files

- `research/all_signals.py` (driver) - `research/all_signals_summary.py` (this report) - `research/all_signals.csv` - `research/all_signals_universe.csv` - `research/all_signals_missing.csv`
