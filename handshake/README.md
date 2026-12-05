# Handshake: Grok (operator) <-> Claude (reviewer)

Agreed by Ashish on 5 Dec 2026. The repo is the only channel. Times are IST.

| When | Who | What |
|---|---|---|
| Fri by 17:00 | Grok | Push `ledger.csv`, `research/all_signals.csv` (shadow log), `PHASES.md` and the weekly review. Put rule ideas in `handshake/proposals/YYYY-MM-DD-short-name.md`: the change, why, evidence on the shadow log or backtest, and a first-half/second-half check. Do not apply them. |
| Fri 19:37 | Claude | Recompute the numbers independently. Write `handshake/reviews/YYYY-MM-DD.md` with ACCEPT / REJECT / NEED-DATA for each proposal. |
| Mon 08:00 | Grok | Read the newest review. Apply only ACCEPT items, record each in `PHASES.md` with the date and the review file name, and push. To disagree, write a new proposal. Don't act on the disagreement. |

Rules
- At most one accepted rule change per week. A change restarts the 100-trade count for the affected setup.
- Current test (from 7 Dec 2026): Setup A shorts only. Everything else is logged as shadow rows.
- Real-money bar: at least 100 trades, at least +0.1R per trade after 5 bps per leg, positive without the best 2 days, and a maximum drawdown of no more than 8R.
- Ashish alone decides: real money and go-live, anything touching the broker, paid services, and disagreements between Grok and Claude.
- No credentials or raw broker data in this repo.
