# Changes since "Snapshot as reviewed"

Ashish froze every other rule until the reviewer sees `research/realism/REPORT.md`. Only the four gaps from Section 15 of the how-it-works doc were fixed. No setup, entry, exit, target, stop, sizing, cap or cost rule changed.

| Fix | Where | Behaviour |
|---|---|---|
| F&O-ban skip removed | `session.py` | No per-day `BAN` set; a ban does not block cash intraday trades. |
| Total exposure <= equity | `session.py` `simulate_day` | Open position value at entry + new position <= day-start equity + realised P&L of closed trades. Otherwise the new position is sized down to the headroom (skipped if < 1 share). |
| Daily stop counts open losses | `session.py` `simulate_day` | Every 1-minute bar: realised + open mark-to-market (less round-trip costs) <= -2,000 closes open positions at that bar's close (`DAILY_STOP`) and blocks new entries. `--no-flatten` keeps entries-only. |
| News-window rule | `news_windows.json`, `session.py`, `engine.py` (`not_before`) | No entry whose signal candle closes inside the window; the setup is re-scanned for a later signal. |

Replay of 30 Nov to 4 Dec on the saved bars: 17 of 18 trades identical; 4 Dec TECHM sized 106 instead of 108 by the exposure cap (-389.17 vs -395.61). Ledger P&L was not rewritten.

Also: `ledger.csv` gains `planned_risk_rs`, `R`, `MFE_R`, `MAE_R` (backfilled from real 1-minute bars; `research/backfill_r_report.txt`), `phase2_stats.py` prints R by phase, `PHASES.md` and `lessons.md` updated (Nifty VWAP source corrected to the NIFTYBEES.NS proxy), `docs/dashboard.canvas.tsx` is the dashboard page source.


# Fixed test setup (from Mon 7 Dec 2026)

Reviewer protocol: run Setup A shorts only as a fixed test. No signal, exit, sizing, cap or cost rule changed; `engine.py` is untouched.

| Change | Where | Behaviour |
|---|---|---|
| Strategy switch | `session.py` `--strategy {full,a_short}` | `a_short` (default for dates >= 2026-12-07) drops Setup A longs and all Setup B from the traded signal list before the portfolio loop; everything else (caps, daily stop, exposure, news window, previous-day rule) is unchanged. `full` reproduces the old ledger (checked 30 Nov - 4 Dec: identical to the pre-change output). |
| Shadow log | `shadow_log.py`, `all_signals.signals_for_day` | `close --write-ledger` appends the day's uncapped signals to `research/all_signals.csv` with `taken`, `not_taken_reason`, `strategy_mode`; idempotent. `all_signals.py` was refactored into `signals_for_day` + `main`; regenerated history is byte-identical. |
| 5 bps booking | `session.py` `pnl_slipped`, `write_ledger` | New ledger columns `strategy`, `entry_5bps`, `exit_5bps`, `net_pnl_5bps`, `R_5bps`; 49 older fills backfilled from `realism/rerun_trades.csv` variant b (`backfill_5bps.py`). |
| New bar | `test_stats.py` | 100 Setup A short trades, avg >= +0.10R after 5 bps, positive without best 2 days, max drawdown <= 8R. `phase2_stats.py` labels the 60-fill bar OLD. |
| Handshake | `handshake/` | Weekly review, proposals and review files via the repo; `research/proposed_changes.md` is a pointer. |
| Dashboard | `docs/dashboard.canvas.tsx` | New top section; earlier phases unchanged. |
