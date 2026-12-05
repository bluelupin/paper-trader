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
