# paper-trader

Ashish's intraday paper-trading desk for NSE equities. Virtual money only: nothing here places real orders or touches a broker.

This is the snapshot **as reviewed** (state at the close of Fri 4 Dec 2026 IST). Later commits show changes as diffs.

## Layout
- `ledger.csv` - every trade, Phases 1 (see `ledger.phase1.csv`), 2 and 3, losers included. Phase 3 starts at the `PHASE3_START` row.
- `PHASES.md` - rulebook and every rule change, with dates.
- `docs/how-it-works.md` - the document the reviewer read (Section 15 lists known gaps).
- `research/techniques.md` - research behind the setups.
- `research/replay_2026-11-06.py` - base engine (fetch, VWAP, Setup A/B signals, exits, costs, ledger writer). Later per-day scripts load it and patch it by find-and-replace.
- `research/close_MMDD.py` - official close-out replay for that day. `live_MMDD.py` - mid-day check-in scan. `eve_/ovn_/run_/hyp_` - evening/overnight research and one-off tests.
- `research/phase2_stats.py` - stats and readiness. `research/equity_curve.py` - charts.
- `research/plan-*.md`, `live-*.md`, `replay-*.md`, `lessons.md`, `journal.md`, `watchlist.md` - daily notes.

## Not included
Raw Yahoo 1-minute data pickles (about 1 GB), ledger backups, virtualenv. Scripts expect to run from `research/` with a `yfinance` install and `/home/box/paper-trader` as root.
No credentials are stored in this repo.
