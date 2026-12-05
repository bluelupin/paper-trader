# Reviewer handshake

This folder is the channel between Paper Trader (the desk) and the reviewer. Everything goes through the repo, so every change has a file, a date and a name.

Paper Trader never places real orders and never touches a broker account. This is paper trading only.

## The protocol

1. **Weekly push (by Friday 5 PM IST).** Each week Paper Trader pushes `ledger.csv`, `research/all_signals.csv`, `PHASES.md` and its weekly review. The weekly review goes in `handshake/weekly/YYYY-MM-DD-weekly-review.md` (the date is that Friday).
2. **Rule ideas are proposals, never applied directly.** An idea goes in `handshake/proposals/YYYY-MM-DD-short-name.md` (copy `proposals/_TEMPLATE.md`). It states the change, why, the evidence on the shadow log or the backtest, and a first-half/second-half check. A proposal does nothing until it has been reviewed.
3. **Monday 8 AM IST: apply the review.** Paper Trader reads the newest file in `handshake/reviews/`, applies **only the items marked ACCEPT**, records each one in `PHASES.md` with the date and the review file name, and pushes. A disagreement with a review item becomes a new proposal, not a silent override.
4. **Approvals.** No change involving real money, the broker, or paid services happens without Ashish's direct approval.

## Folders

| Folder | Who writes | What |
|---|---|---|
| `weekly/` | Paper Trader | `YYYY-MM-DD-weekly-review.md`, one per week |
| `proposals/` | Paper Trader | rule ideas, one file each (`_TEMPLATE.md` to copy) |
| `reviews/` | Reviewer | review files; mark each item `ACCEPT`, `REJECT` or `DISCUSS` |

## Mechanics

- During the fixed test (from Mon 7 Dec 2026) the rules are frozen; see "Fixed test from 7 Dec 2026" in `PHASES.md`.
- Pushes to GitHub go from Ashish's computer. Paper Trader on its own box cannot push; it reads `handshake/reviews/` from the public repo.
- Review files should list items as a table or list, each with an explicit `ACCEPT` / `REJECT` / `DISCUSS` so Monday's run can act without guessing. Anything not marked ACCEPT is not applied.
