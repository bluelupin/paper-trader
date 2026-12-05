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

