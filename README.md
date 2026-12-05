# paper-trader

Ashish's intraday paper-trading desk for NSE equities. Virtual money only: nothing here places real orders or touches a broker.

Commit 1 (`Snapshot as reviewed`) is the state at the close of Fri 4 Dec 2026 IST that the reviewer read. Commit 2 shows the 5 Dec fixes and the R/MFE/MAE columns as a diff, and adds the realism re-run. See `CHANGES.md`.

## Layout
- `ledger.csv` - every trade, Phases 1 (see `ledger.phase1.csv`), 2 and 3, losers included. Phase 3 starts at the `PHASE3_START` row.
- `PHASES.md` - rulebook and every rule change, with dates.
- `docs/how-it-works.md` - the document the reviewer read (Section 15 lists known gaps).
- `research/techniques.md` - research behind the setups.
- `research/session.py` - **current** single script for `live` and `close` (use this). `research/engine.py` - signal and exit logic it uses. `research/news_windows.json` - RBI/Budget entry blocks. `research/rmetrics.py`, `research/backfill_r.py` - R, MFE, MAE. `research/realism/` - the reviewer's realistic-fill re-run (REPORT.md first).
- `research/replay_2026-11-06.py` - original base engine (fetch, VWAP, Setup A/B signals, exits, costs, ledger writer). Later per-day scripts load it and patch it by find-and-replace.
- `research/close_MMDD.py` / `live_MMDD.py` - the old per-day copies (kept as the record; they still contain the F&O-ban skip, so do not reuse them). `eve_/ovn_/run_/hyp_` - evening/overnight research and one-off tests.
- `research/phase2_stats.py` - stats and readiness. `research/equity_curve.py` - charts.
- `research/plan-*.md`, `live-*.md`, `replay-*.md`, `lessons.md`, `journal.md`, `watchlist.md` - daily notes.

## Not included
Raw Yahoo 1-minute data pickles (about 1 GB), ledger backups, virtualenv. Scripts expect to run from `research/` with a `yfinance` install and `/home/box/paper-trader` as root.
No credentials are stored in this repo.
