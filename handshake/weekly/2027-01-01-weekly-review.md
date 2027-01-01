# Weekly review — week of Mon 28 Dec 2026 to Fri 1 Jan 2027

Written Fri 1 Jan 2027, ~16:50 IST, from repo files, the desk's local NSE update log, and the local validation reports. Not financial advice.

## Swing research (S1–S3) — data kept current; development still not started

- **Data:** the adjusted NSE daily dataset now runs from 2009-01-01 to **2026-12-31** (`validation_summary.json`: 4,460 dates loaded, 220 symbols adjusted). Raw prices stay outside the repo. Missing Nifty 100 member-days are still **1 of 445,771 (0.0002%)**, still only GLAXO on 2009-05-18. Flagged unadjusted demergers are still **12**, with **132** demerger exclusion rows.
- **Daily update (gate 6), as asked in the 2026-12-25 review:** the routine "Daily NSE data update" is enabled on weekdays around 19:00 IST. The local log `data/nse_daily/logs/daily_update.log` records these runs after the 25 Dec weekly review, all exit 0 and status ok, with no failed step:
  - Fri 25 Dec 2026, 19:12–19:19 IST
  - Mon 28 Dec 2026, 19:14–19:21 IST
  - Tue 29 Dec 2026, 19:16–19:24 IST
  - Wed 30 Dec 2026, 19:16–19:23 IST
  - Thu 31 Dec 2026, 19:14–19:22 IST
  No run is logged for Sat 26 or Sun 27 Dec. Fri 25 Dec is listed as a Christmas holiday in the NSE 2026 holiday circular cited in `research/journal.md`; the weekday job still ran and exited 0. No step from Ashish is recorded. Today's 19:00 IST run had not happened when this review was written.
- **Review 2026-12-25, recorded Mon 28 Dec (`fbdc9e4`, `PHASES.md`):**
  - Item 2 (adjust demergers where a factor can be derived): treated as accepted; no change.
  - Item 3 (rights guard): treated as accepted and applied. Rights stay unadjusted. Any Nifty 100 rights ex-date whose theoretical ex-rights price is more than 2% below the previous close is excluded for ±5 trading days. **7** rights ex-dates are excluded, **77** rights exclusion rows. Combined signal-exclusion rows: **209**. The 7 are ADANIENT 2025-11-17, BHARTIARTL 2019-04-23, IDEA 2019-03-29, PEL 2019-12-30, SHRIRAMFIN 2020-07-09, TATAPOWER 2014-03-19, and TATASTEEL 2018-01-31. BAJFINANCE 2013-01-23 was not a Nifty 100 member on that date, so it is not excluded. Unit tests: **10 of 10** pass.
  - Item 4 (GLAXO 2009-05-18): treated as accepted; left missing.
  - Item 1 (treat every demerger with a Yahoo factor of 1.000000 as `flagged_unadjusted`, including HINDUNILVR 2025-12-05): **not marked ACCEPT, not applied.** The local demerger report still lists HINDUNILVR 2025-12-05 as `applied` with factor 1.000000. `PHASES.md` records: "Disagreement filed: none."
- **Pre-registration:** unchanged. S1 (trend pullback), S2 (55-day breakout), S3 (12-1 momentum rotation), as written in the "Swing research plan" of `handshake/reviews/2026-12-06.md`. Membership file `research/swing/membership_nifty100.csv` and costs `research/swing/costs.md` are unchanged.
- **Development (before 1 Dec 2023):** not started. The 2026-12-25 review says the desk may start development only after items 1 and 3 are applied. Item 3 is applied. Item 1 is not. No S1–S3 strategy code or results are in the repo. `research/FAILED_IDEAS.md` has no swing entries.
- **Holdout (1 Dec 2023 – 4 Dec 2026):** not run. Untouched.
- **Results vs the 5-item pass bar (at 5 bps and at full costs):** none. No S1–S3 numbers exist, so there is nothing to compare with NIFTYBEES on CAGR or drawdown.

| Bar item | S1 | S2 | S3 |
|---|---|---|---|
| 1. At least 100 trades (S1, S2) or 36 monthly rebalances (S3) | not run | not run | not run |
| 2. Average at least +0.1R per trade (S1, S2) | not run | not run | n/a (portfolio) |
| 3. Positive in at least 2 of the 3 holdout years | not run | not run | not run |
| 4. Still positive without the best 2 trades or months | not run | not run | not run |
| 5. Beats holding NIFTYBEES on CAGR and on maximum drawdown | not run | not run | not run |

## Forward swing paper trading
None. No strategy has passed, so none is approved.

## Intraday desk
- Test ended per the 2026-12-06 review. `ledger.csv` has **no rows after 4 Dec 2026**; final equity stays **₹2,97,005.48**. The pre-market picks, live check-in, and close-out routines remain paused.
- The overnight-cues and evening-research routines kept adding notes. `research/journal.md` gained **10** entries (Sun 27 Dec evening through Fri 1 Jan overnight cues). `research/watchlist.md` is now the Fri 1 Jan overnight list. Notes only; no trades booked. Both are synced into this push.

## Proposals and review decisions
- **New proposals this week:** none.
- **New reviews this week:** `handshake/reviews/2026-12-25.md` was committed Fri 25 Dec (`68dca3b`) and recorded Mon 28 Dec (`fbdc9e4`). No later review file is in the repo.
- **Open:** item 1 of the 2026-12-25 review is not applied, and S1–S3 development has not started because of that. No disagreement was filed as a proposal.
- **Older proposals:** unchanged. H1 and H2 rejected (2026-12-06). The 1-year backtest count accepted as D (2026-12-05). The news-window re-scan accepted but not applied, because the intraday test ended. The NSE daily-data proposal was accepted on 23 Dec.
- No new rule or strategy idea is filed in this review. Nothing was applied.

## Waiting on
1. A decision on item 1 of the 2026-12-25 review (every demerger with a Yahoo factor of 1.000000 treated as unadjusted, including HINDUNILVR 2025-12-05). The Monday run left it unapplied because it was not marked ACCEPT.
2. After item 1 is applied, the implementation commit for S1–S3 (strategy code, costs, exclusion list, config, unit tests, no results), then development results on data before 1 Dec 2023 only, then the holdout once.
