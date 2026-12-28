# Phases
- Phase 1: 30 Oct - 3 Nov 2026, ₹10,000 start, ended at ₹9,854.75 (ledger.phase1.csv). Kept for the record.
- Phase 2: from 4 Nov 2026, ₹1,00,000 start (Ashish's call, matches the planned real capital). ledger.csv continues; the first Phase 2 row resets equity to 100000. Stats (win rate, drawdown, equity curve) are reported for Phase 2, with Phase 1 shown separately.

## Rulebook change (from 5 Nov 2026, Phase 2 continues)
Adopted after research (research/techniques.md): candidates picked pre-market with no direction or zones; trades only via Setup A (9:15-9:45 IST range breakout, 9:50-11:30, VWAP and relative-strength confirmed) or Setup B (VWAP pullback 10:00-12:30), volume filter >=2x usual 9:16-9:45 volume; target 2x risk; VWAP-cross exit; 1:30 PM time stop; risk ₹1,000/trade, position cap ₹50,000, max 2 trades/day, daily stop after 2 losses or -₹2,000; full statutory costs. Replayed mechanically on Yahoo 1m candles by the close-out run. Review at ~20 trades; if no edge, consider 2-5 day swing trades (Ashish's call).

## Costs (equity intraday, NSE) — verified 5 Nov 2026
Source: [Zerodha Charges](https://zerodha.com/charges/) (fetched 2026-11-05 IST). Our desk uses flat ₹20 per order leg (not the lower of 0.03%/₹20).

| Charge | Rate | Side |
|---|---|---|
| Brokerage (desk rule) | ₹20 / executed order | both |
| STT | 0.025% of sell turnover | sell only |
| Exchange txn (NSE) | 0.00307% of turnover | both |
| SEBI | ₹10 / crore (= 0.0001%) of turnover | both |
| Stamp duty | 0.003% of buy turnover | buy only |
| GST | 18% on (brokerage + exchange txn + SEBI) | — |

IPFT (₹0.01/crore) omitted as immaterial. No slippage model. Applied from the 5 Nov 2026 close-out onward.


## Process update (from 9 Nov 2026)
After the 6 Nov weekly review Ashish said learning should continue and something still felt missing. Change: the morning list is suspects only. Close-out scans all Nifty 50 for 2× 9:16–9:45 volume; trades require Nifty on the same side of its VWAP as the trade (corrected 5 Dec 2026: the VWAP is computed from the NIFTYBEES.NS ETF as a proxy, because ^NSEI has zero volume on Yahoo; ^NSEI is still used for relative strength from the open); skip a name filled yesterday unless RV ≥ 5×.

## Trade cap update (from 30 Nov 2026)
Ashish asked on 27 Nov 2026 to increase the daily trade cap to 4 trades/day starting Monday 30 Nov 2026. From 30 Nov 2026 onward: max 4 trades/day (at most 2 open positions at the same time so total exposure stays within ₹1,00,000 equity with no leverage; one trade per stock per day); daily stop is −₹2,000 realized loss (the 2-loss count stop is dropped so small early exits don't shut the day down). Through Fri 27 Nov 2026 the 2-trade cap and 2-loss/₹2,000 stop stay in place.

## Weekly review decisions (27 Nov 2026, effective Mon 30 Nov 2026, part of the 30 Nov update)
- 2-candle VWAP exit tested on all 28 Phase 2 fills: +₹1,861.75 / DD ₹2,011.60 vs current +₹1,995.30 / DD ₹1,854.03. Not adopted; the 1-candle VWAP-cross exit stays.
- Setup priority: when a Setup A and a Setup B signal compete for the same slot (same 5-minute candle, or a slot freeing up), take Setup A first.
- Setup B probation: 11 trades, −₹87.07 so far. If Setup B is still net negative after 20 Setup B trades, drop it.
- Real-money readiness bar (replaces the 30–40 trade bar): at least 60 Phase 2 fills, net profit after full costs, and still net profitable after removing the single best day. Next readiness look at end of December 2026.


## Phase 3 (from 30 Nov 2026)
Ashish decided on 28 Nov 2026 that December paper trading should run on a ₹3,00,000 pool, matching the planned real budget from 1 Jan 2027.

- Phase 2 (₹1,00,000, 4–27 Nov 2026) is frozen as a record: final equity ₹1,01,995.34, 28 fills, 9 wins. ledger.csv continues; the PHASE3_START row dated 2026-11-30 resets equity to 300000.
- Phase 3 starts Mon 30 Nov 2026 at ₹3,00,000.
- Risk stays ₹1,000 per trade (unchanged). Position cap is ₹1,00,000 per trade (was ₹50,000 in Phase 2). At most 3 positions open at once, with total exposure at or below current equity and no leverage. Up to 4 trades/day, one trade per stock per day. Daily stop is −₹2,000 realized loss (no 2-loss count stop). The 27 Nov note of “at most 2 open” applied to the ₹1,00,000 pool; three concurrent ₹1,00,000 positions fit the new ₹3,00,000 equity without borrowing.
- Setup A beats Setup B when both compete for a slot. Setup B is dropped if it is still net negative after 20 Setup B trades (11 so far, −₹87.07 at the 27 Nov review). All other setup, exit, and cost rules are unchanged.
- Readiness for real money is reviewed at the end of December 2026, with a target start of 1 Jan 2027. This updates the 27 Nov wording: count fills across Phase 2 + Phase 3 combined (same ₹1,000 risk): at least 60 fills, net profit after costs, and still profitable after removing the single best day.
- Stats command (prints Phase 2 frozen, Phase 3, and combined readiness): `python3 /home/box/paper-trader/research/phase2_stats.py`. Equity curves: `python3 /home/box/paper-trader/research/equity_curve.py` writes `equity-curve-phase2.png` (frozen Phase 2 record) and `equity-curve-phase3.png` (Phase 3 from ₹3,00,000).

## Weekly review decisions (4 Dec 2026, effective Mon 7 Dec 2026)
- News-window rule: on RBI policy or Union Budget days, no new entries from the announcement time until 15 minutes after it.
- 4-trade cap stays; slots 3–4 lost −₹1,874.66 in week 1 (8 trades, 1 win). If week 2 slots 3–4 are net negative again, raise going back to 2 trades/day with Ashish on 11 Dec.
- VWAP-cross exit unchanged; 2-candle VWAP exit to be re-tested on Phase 2 + Phase 3 fills at the 11 Dec review.
- Setup B: 18 trades, +₹39.66 — stays; decision at 20 trades.

## Gap fixes and R tracking (5 Dec 2026, effective Mon 7 Dec 2026)
Ashish approved fixing four gaps found in the reviewed "How Paper Trader Works" doc (Section 15) and froze every other rule change until the reviewer has seen the realistic-fill re-run (`research/realism/`). No setup, entry, exit, target, stop, sizing, cap or cost rule changed. Code: `research/session.py` (one script for `live` and `close`, replaces the per-day `close_MMDD.py` / `live_MMDD.py` copies), `research/engine.py` (signal and exit logic, unchanged), `research/news_windows.json`.
1. **No F&O-ban skip.** A ban on a stock does not block cash intraday trades (corrected to Ashish on 2 Dec). The per-day `BAN={...}` skip is gone.
2. **Total exposure <= equity.** When a new trade is taken, (value at entry of all open positions + the new position) must be <= current equity (day-start equity + realised net P&L of trades already closed today; unrealised P&L is not counted). If it does not fit, the new position is **sized down** to the headroom (whole shares); if less than 1 share fits, the signal is skipped. Reason for size-down over skip: it keeps the signal in the record and only ever lowers risk. The ledger row shows the smaller quantity and says "sized down".
3. **Daily stop counts open losses.** Every 1-minute bar: realised net P&L of closed trades today + open positions marked to the last completed 1-minute close, each less the round-trip costs it would take to close there. If that is <= -Rs 2,000: open positions are closed at that bar's close (exit reason `DAILY_STOP`) and no new entries are taken that day. Choice made: flatten, because blocking only new entries would not stop an open loss from growing past the limit. `--no-flatten` gives the old "stop new entries only" behaviour. The estimated costs in the mark make the stop trigger a little earlier than a pure price stop.
4. **News-window rule coded.** `research/news_windows.json` lists dates and announcement times; no entry whose signal candle closes from the announcement time until 15 minutes later. A blocked setup is re-scanned and can still trade on a later signal that closes at or after the window end. Open trades are untouched. Verified entries: RBI MPC decision on Fri 5 Feb 2027, 10:00 IST (date from the RBI's published 2026-27 MPC schedule; time is the usual 10:00 statement time, confirm on the day). The Union Budget 2027-28 (expected Mon 1 Feb 2027, about 11:00 IST) is **not** in the active list because the date is not officially notified yet; it sits under `pending_verification` and must be moved to `windows` once notified. The 4 Dec 2026 RBI decision is kept under `history` only.

Replay check (30 Nov to 4 Dec saved bars, fixed code): 17 of 18 ledger trades identical; on 4 Dec TECHM is sized 106 instead of 108 because DRREDDY + HCLTECH + TECHM would have been Rs 2.99 lakh against Rs 2.98 lakh equity (net -389.17 vs -395.61 in the ledger). The ledger rows were **not** rewritten. No ban-skipped stock produced a signal, no daily stop and no news window triggered.

### R, MFE and MAE (added 5 Dec 2026)
`ledger.csv` has four new columns: `planned_risk_rs` = qty x |entry - initial stop|; `R` = net P&L (after costs) / planned_risk_rs; `MFE_R` = best price move in our favour from fill to exit, in R (>= 0); `MAE_R` = worst move against us, in R (<= 0; a stop-out is -1.00). Computed from real Yahoo 1-minute bars (`research/rmetrics.py`; backfill `research/backfill_r.py`, report in `research/backfill_r_report.txt`). Blank cells mean no usable bars (4 Nov POWERGRID). `session.py close --write-ledger` writes these for new rows. `phase2_stats.py` prints R by phase.



## Fixed test from 7 Dec 2026 (reviewer protocol; Ashish confirmed)
Why: the realism re-run showed the full system loses after slippage (−27.7R at 5 bps per leg over 163 first signals). The reviewer's first-half/second-half split found one group positive in both halves: **Setup A shorts** (+0.13R per signal at 5 bps, 38 signals, still too few to trust). From **Mon 7 Dec 2026** the desk runs that one group as a fixed test. This section replaces the 60-fill readiness bar and the Phase 3 "all setups" trading rules for new trades; everything not listed here is unchanged.

**Main strategy (the only thing traded):** Setup A shorts, exactly as the frozen `research/engine.py` does them today. No range-width filter, no time cut, no other change. Same sizing (₹1,000 risk per trade, ₹1,00,000 position cap), the same caps (at most 3 open, 4 trades a day, one trade per stock per day, total exposure ≤ equity), the same daily stop (−₹2,000 on realised + open loss; open trades closed when hit), the previous-day rule (skip a stock filled the previous ledger day unless relative volume ≥ 5×), the news-window rule (`research/news_windows.json`), the same exits (2R target, stop capped at 4%, 5-minute close back across VWAP, 1:30 PM time stop, 3:15 PM square-off) and costs.
- Code: `python3 session.py … --strategy a_short` (the default for dates ≥ 2026-12-07; `--strategy full` is the old behaviour and stays the default for earlier dates, so past days reproduce). `engine.py` is untouched; the filter is applied in `session.py` to the signal list only.

**Shadow log:** every other signal (Setup A longs, all Setup B) is recorded, not traded, in `research/all_signals.csv` (same columns as the 5 Dec all-signals replay, ignoring all caps) with `taken = False`. Main trades are `taken = True`; A shorts blocked by a cap / daily stop / exposure cap / news window / previous-day rule are `taken = False` with `not_taken_reason`. Three columns were added at the end: `taken`, `not_taken_reason`, `strategy_mode` (historical rows: `taken` = `taken_in_ledger`, `strategy_mode` = full). `session.py close --write-ledger` appends that day's rows (idempotent: re-running replaces the day's rows). Code: `research/shadow_log.py`, signals from `all_signals.signals_for_day` (the same function that produced the history).

**Booking:** every main trade is booked at 0 bps (columns `pnl`, `R`, as before) **and** at 5 bps adverse slippage per leg (new ledger columns `entry_5bps`, `exit_5bps`, `net_pnl_5bps`, `R_5bps`; costs recomputed on the slipped prices; R_5bps = net_pnl_5bps / planned_risk_rs). New ledger column `strategy` (`full` before 7 Dec, `a_short` from 7 Dec). Rows logged before the test were backfilled with the 5 bps columns from `research/realism/rerun_trades.csv` variant b (`research/backfill_5bps.py`; all 49 fills matched). The test equity and R curves start 7 Dec from the ledger's 4 Dec close (₹2,97,005.48); the dashboard shows R at 0 and 5 bps.

**No rule changes during the test.** Anything worth changing is written as a proposal in `handshake/proposals/` (from `_TEMPLATE.md`; `research/proposed_changes.md` is only a pointer) and is not applied. Bug fixes that change what the engine does are also proposals.

**Real-money bar (replaces the 60-fill bar; `python3 research/test_stats.py`).** All four must hold, otherwise the answer is **"keep paper trading"**, including on 31 Dec 2026:
1. at least **100 Setup A short trades** (backtest + paper);
2. average at least **+0.10R per trade after 5 bps**;
3. still **positive without the best 2 days**;
4. largest **drawdown no more than 8R**.
Sample: backtest = Setup A short, first-signal, headline rows in `research/all_signals.csv` dated before 7 Dec (uncapped signals on cached real 1-minute bars, 4 Nov – 4 Dec); paper = test-ledger trades from 7 Dec. Criteria 3 and 4 are measured at 5 bps on the combined sequence ordered by date and exit time. Status at setup: 38 of 100 trades, +0.126R average at 5 bps (+0.208R at 0 bps), net without the best 2 days −1.71R, max drawdown 3.52R. The old 60-fill bar stays printable (`test_stats.py --old`, labelled old).

**Weekly cycle and the repo handshake** (details in `handshake/README.md`): by **Fri 5 PM IST** push `ledger.csv`, `research/all_signals.csv`, `PHASES.md` and the weekly review (`handshake/weekly/YYYY-MM-DD-weekly-review.md`); rule ideas go in `handshake/proposals/YYYY-MM-DD-short-name.md` (change, why, shadow-log/backtest evidence, first-half/second-half check) and are never applied directly; every **Mon 8 AM IST** read the newest file in `handshake/reviews/`, apply only items marked ACCEPT, record each here with the date and review file name, and push; disagreements become new proposals; nothing involving real money, the broker or paid services happens without Ashish's direct approval.

Known quirk kept as-is (frozen): the previous-day rule looks at the last ledger day that had fills, not strictly the previous trading day, so on a day after a no-trade day it can block stocks traded earlier. Listed for the weekly review as a proposal candidate, not changed.

## Review 2026-12-06 applied (Mon 7 Dec 2026; `handshake/reviews/2026-12-06.md`, incl. addendum)
Recorded by the Monday reviewer-decisions run on 7 Dec 2026. Earlier sections stay as the record; this section supersedes the "Fixed test from 7 Dec 2026" for new trades.
- **Item 1, H1 (no VWAP-cross exit): REJECT** (failed holdout). Nothing changed. Logged in `research/FAILED_IDEAS.md`.
- **Item 2, H2 (Setup B on one-year data): REJECT** (failed holdout). Nothing changed. Logged in `research/FAILED_IDEAS.md`.
- **Item 3, one-year full-universe backtest: noted.** Conclusion recorded: Setup A and Setup B intraday, as specified, have no edge after costs.
- **Item 4, intraday fixed test: ACCEPT, ended.** No new intraday paper trades from Mon 7 Dec 2026. The intraday trading routines (pre-market picks, live check-ins, close-out) were paused on 6 Dec with Ashish's approval; `ledger.csv`, `research/all_signals.csv` and all files stay as the record. The 07:45 overnight-cues and 19:00 evening-research routines continue, along with the daily lesson, as the review asks. The 08:45 slot was the "Pre-market picks" trading routine and stays paused; re-purposing or resuming it is Ashish's call. The optional news-window re-scan fix (accepted 5 Dec) is **not applied**: the review says it no longer matters, and the intraday code stays frozen.
- **Direction: swing research** (chosen by Ashish 6 Dec 2026). The pre-registration is the "Swing research plan" section of `handshake/reviews/2026-12-06.md`: Kite daily candles for the date-correct Nifty 100 + NIFTYBEES + NIFTY 50; delivery costs (`research/swing/costs.md`), next-day-open entry, 5 bps per leg, overnight gaps fill at the open; ₹1,000 risk, ₹1,00,000 position cap, max 5 open, portfolio view on ₹3,00,000; hypotheses S1 (trend pullback), S2 (55-day breakout), S3 (12-1 momentum rotation) only, one sensible default per rule; develop before 1 Dec 2023, holdout 1 Dec 2023 - 4 Dec 2026 reported once; pass bar of 5 criteria incl. beating NIFTYBEES on CAGR and max drawdown. A pass goes to at least 3 months of forward paper trading before any real-money decision by Ashish. Step 1 (downloader, membership, costs) is in commit `11082ce`; the data download is run by Ashish.
- **Addendum 1, failed-ideas log: ACCEPT, applied.** `research/FAILED_IDEAS.md` created and seeded (Setup A both sides, Setup A shorts, Setup B, H1, H2). Check it before writing any new proposal; a variant must say how it differs and why that should matter.
- **Addendum 2, kill-switch rules: ACCEPT, applied** (below). Neither addendum item is a strategy rule change or uses the weekly change budget.

### Kill-switch rules (apply to any strategy once it reaches forward paper trading or live)
In forward paper trading the desk enforces these. In live trading Ashish also sets matching limits in Kite where Kite supports them (the desk never touches the broker).
1. **Daily stop:** stop for the day at **-2R realised**.
2. **Stop and escalate** to Ashish after **5 losing trades in a row**, or a **drawdown of 8R from the peak**.
3. **Stale data:** no new entries if price data is stale (latest bar older than 2 bars, or missing).
4. **Fill check:** any fill more than **0.5% from plan** is logged and escalated.
No strategy is in forward paper trading today, so nothing is enforced in code yet; the forward-test code must implement these before its first day.


## Review 2026-12-11 recorded (Mon 14 Dec 2026; `handshake/reviews/2026-12-11.md`)
Recorded by the Monday reviewer-decisions run on 14 Dec 2026. No rule or code changes.
- **Decisions:** none. No proposals were filed in the week, so there was nothing to ACCEPT, REJECT or DEFER.
- **Checks:** all pass (changes applied only with an ACCEPT; intraday ledger has no rows for 7-11 Dec, equity unchanged at ₹2,97,005.48; `FAILED_IDEAS.md` matches the record).
- **Downloader (`tools/kite_download/kite_download_daily.py`, `11082ce`):** the reviewer read the code and says it is OK for Ashish to run (read-only Kite endpoints only). Running it is Ashish's step; the desk does not touch Kite.
- **Cosmetic edit, applied (the review allowed it):** header of `handshake/proposals/2026-12-05-news-window-rescan-shorts-only.md` now reads "ACCEPTED, not applied (intraday ended)".
- **Repo hygiene:** `kite_daily/` added to `.gitignore` so raw Kite price data can't be committed (review: "Keep it out of the repo").
- **Carried forward for swing development:** before any S1-S3 development run, report how many Nifty 100 member-days are affected by symbols the downloader logs as MISSING, and treat that as survivorship bias in the results.
- **Waiting on:** (1) Ashish runs the daily download (`tools/kite_download/README_daily.md`); the Kite subscription ends in about 3 weeks. (2) The desk then reports the MISSING count, runs development on data before 1 Dec 2023 only, commits, then runs the holdout once.


## Review 2026-12-18 recorded (Mon 21 Dec 2026; `handshake/reviews/2026-12-18.md`)
Recorded by the Monday reviewer-decisions run on 21 Dec 2026. No rule or code changes.
- **Decisions:** none. No proposals were filed, so there was nothing to ACCEPT, REJECT or DEFER.
- **Checks:** all pass (changes applied only with an ACCEPT; `a263c38` matches the 2026-12-11 review; `engine.py` and `session.py` unchanged; no intraday ledger rows after 4 Dec, equity unchanged at ₹2,97,005.48; no results to recompute).
- **Waiting on:** (1) Ashish runs `tools/kite_download/kite_download_daily.py`; the Kite subscription ends around the first week of January 2027. (2) The desk then reports the MISSING-symbol count, runs development on data before 1 Dec 2023 only, commits, then runs the holdout once.


## Review 2026-12-23 recorded (Wed 23 Dec 2026, off-cycle; `handshake/reviews/2026-12-23.md`)
Recorded by the desk on 23 Dec 2026 while carrying out the review. No strategy rule changed.
- **Decision: `proposals/2026-12-22-automatic-nse-daily-data.md`: ACCEPT the NSE bhavcopy data source, with one change and six gates.** The manual Kite daily download is no longer needed. This is a data-source change, not a strategy rule change, so it does not use the weekly change budget.
- **Required change, applied:** `curl_cffi` Chrome impersonation removed from `tools/nse_download/`. The downloader uses plain `requests` with the User-Agent `paper-trader-nse-download/1.0` and at least 0.5 s between requests. A 401/403 or block page stops the run with exit 3 and is reported, not worked around. NSE served every plain request (0 refusals). Unit tests 8 of 8 pass.
- **Gate 1, full backfill: done.** 4,454 equity bhavcopies from 2009-01-01 to 2026-12-22 (4,433 weekday + 21 weekend sessions), 3,658 NSE index files, 220 corporate-action files, 4,454 NIFTY 50 TRI rows. Compact log committed as `research/swing/nse_download_log.json`. Raw data stays outside the repo.
- **Gate 2, missing member-days: pass.** 1 of 445,171 (0.0002%). 286 earlier gaps were BE-series (trade-for-trade) days of DMART, ADANIENSOL and ADANIGREEN, now loaded. The last gap is GLAXO on 2009-05-18, which is missing from NSE's own bhavcopy.
- **Gate 3, corporate actions: done, items for review.** The audit found and fixed 8 abbreviated or missed action strings (BHARTIARTL 2009, JINDALSTEL 2009, DIVISLAB 2009, MOTHERSON 2015, CORPBANK 2015, SOLARINDS 2016, JSWSTEEL 2017, TTML 2019). It also found 7 demergers that Yahoo had not adjusted but that were marked applied with factor 1.0; these are now flagged. 12 demergers are `flagged_unadjusted`, with 132 exclusion rows (123 unique stock-days) at +/-5 trading days for S1-S3. 4 unparsed strings are bonus debentures or preference shares with no equity price effect. ITC on 2025-01-06 is adjusted (factor 0.962915).
- **Gate 4, Yahoo cross-check: done.** 30 symbols, 132,383 dates, median 0.00%, 99th percentile 10.96%. The differences above 1% are rights-issue offsets (BHARTIARTL, TATASTEEL, BAJFINANCE, RELIANCE, ADANIENT) and Yahoo errors (the 2025-03-18 carried-forward close, LAST-price prints, NIFTYBEES 2010 quotes and the 2019 split bug).
- **Gate 5, price basis: done.** Splits and bonuses only, plus demerger factors where Yahoo could derive one. NIFTYBEES is split-adjusted only. NIFTY 50 TRI is available for total-return reporting.
- **Gate 6, daily update: built and tested, not yet scheduled.** `python3 tools/nse_download/daily_update.py` ran on 23 Dec 2026 at 15:44 IST with exit 0. The test found and fixed a bug where the incremental Yahoo index step truncated `nifty50_yahoo.csv`.
- **Audit:** `research/swing/DATA_AUDIT.md`.
- **Not done, by rule:** S1-S3 have not been run, and the holdout (1 Dec 2023 - 4 Dec 2026) is untouched. Kite CLI was not installed or used.
- **Waiting on:** Claude's review of `DATA_AUDIT.md` confirming all gates pass. After that, S1-S3 development runs on data before 1 Dec 2023 only and is committed, then the holdout runs once.


## Review 2026-12-25 recorded (Mon 28 Dec 2026; `handshake/reviews/2026-12-25.md`)
Recorded by the Monday reviewer-decisions run on 28 Dec 2026. The review does not use the label ACCEPT. Items written as "accepted" are treated as accepted. No strategy result was computed, and the holdout (1 Dec 2023 - 4 Dec 2026) was not used for any S1-S3 result.

- **Checks:** pass, as written by the reviewer. Data gates: **PASS**.
- **Item 1, demergers with a Yahoo factor of 1.000000: not marked ACCEPT, not applied.** The reviewer says to drop the 10% threshold, treat every such demerger as `flagged_unadjusted`, and exclude +/-5 trading days, which would add HINDUNILVR 2025-12-05. Bonus debentures and bonus preference shares should stay unadjusted, as dividends are. The 10% threshold is unchanged.
- **Item 2, demerger adjustment where a factor can be derived: accepted, no change.** The basis stays "splits, bonuses and adjustable demergers".
- **Item 3, rights issues are not adjusted, with one guard: accepted and applied.** Rights stay unadjusted. Any Nifty 100 rights ex-date whose theoretical ex-rights price is more than 2% below the previous close is excluded for +/-5 trading days. Code: `tools/nse_download/rights_exclusion.py`, called from `adjust_and_validate.py`. The lists are written outside the repo, under `/home/box/paper-trader/data/nse_daily/reports/`: `rights_events.csv`, `rights_exclusion_stock_days.csv`, and `signal_exclusion_stock_days.csv` (demerger exclusions plus rights exclusions).
  - Excluded rights ex-dates (7): ADANIENT 2025-11-17 (3.05%), BHARTIARTL 2019-04-23 (8.18%), IDEA 2019-03-29 (39.60%), PEL 2019-12-30 (2.39%), SHRIRAMFIN 2020-07-09 (2.56%), TATAPOWER 2014-03-19 (3.50%), TATASTEEL 2018-01-31 (5.76%, fully paid and partly paid tranches). 77 rights exclusion rows.
  - BAJFINANCE 2013-01-23 has a theoretical drop of about 2.84%, but it was not a Nifty 100 member on that date, so it is not excluded.
  - Unit tests: 10 of 10 pass. The demerger report and the demerger exclusion list were unchanged by this rebuild (12 flagged unadjusted demergers, 132 exclusion rows).
- **Item 4, GLAXO 2009-05-18: accepted, no change.** Left missing. It is still the only missing Nifty 100 member-day.
- **Go-ahead for S1-S3 development: not marked ACCEPT, not started.** The review says the desk may start development only after items 1 and 3 are applied. Item 1 is not applied, and starting the run is not itself marked ACCEPT. No S1-S3 code or results were added. The holdout was not computed.
- **Gate 6:** the reviewer asks the next weekly review to confirm the daily schedule (trading days at 19:00 IST, failures logged, no step from Ashish). Not changed here.
- **Disagreement filed:** none.
