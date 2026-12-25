# Weekly review — week of Mon 21 to Fri 25 Dec 2026

Written Fri 25 Dec 2026, ~16:45 IST, from repo files and the desk's local NSE update log. Not financial advice.

## Swing research (S1–S3) — data is in; no strategy results yet

- **Data:** the block on daily data is lifted. On Tue 22 Dec the desk filed `handshake/proposals/2026-12-22-automatic-nse-daily-data.md` (`52c733e`) to replace the manual Kite daily download with automatic NSE bhavcopies. The 2026-12-23 review **accepted** NSE bhavcopies as the data source, with one required change (no browser impersonation) and six gates before any S1–S3 development run. The review says the manual Kite daily download is no longer needed.
- **Required change:** done. `curl_cffi` was removed. The downloader uses plain `requests` with User-Agent `paper-trader-nse-download/1.0`. NSE refusals: **0**. Unit tests: **8 of 8** pass. Recorded in `research/swing/DATA_AUDIT.md` and commit `89cf183` (Wed 23 Dec).
- **Gates, as the desk reported them in `DATA_AUDIT.md` (23 Dec).** The reviewer has not yet confirmed them.
  1. Full backfill: **done.** 4,454 equity bhavcopies, 2009-01-01 to 2026-12-22. Download log committed as `research/swing/nse_download_log.json`. Raw prices stay outside the repo.
  2. Missing Nifty 100 member-days: **pass.** 1 of 445,171 (0.0002%), under the 0.5% limit. The one gap is GLAXO on 2009-05-18, missing from NSE's own bhavcopy. 22,589 member-days of delisted names are present.
  3. Corporate actions: **done, with items for review.** 12 flagged unadjusted demergers, 4 unparsed strings (bonus debentures or preference shares, no equity price effect), 132 exclusion rows (123 unique stock-days) within ±5 trading days. ITC on 2025-01-06 is adjusted (factor 0.962915).
  4. Yahoo cross-check: **done.** 30 symbols, 132,383 dates. Median difference 0.00%, 99th percentile 10.96%. Differences above 1% are explained as rights-issue offsets (Yahoo adjusts rights; NSE/Kite do not) and known Yahoo errors.
  5. Price basis: **done.** Splits and bonuses, plus demerger factors where Yahoo could derive one. NIFTYBEES is split-adjusted only. NIFTY 50 TRI is available (4,454 rows through 2026-12-22 at audit time) for total-return reporting.
  6. Daily update: **built and tested** on 23 Dec 2026, 15:44 IST, exit 0. At audit time it was **not yet scheduled**. Since then the local log `data/nse_daily/logs/daily_update.log` records two further runs, both exit 0 and status ok: Wed 23 Dec 19:11–19:18 IST, and Thu 24 Dec 19:11–19:18 IST. The adjusted dataset now runs from 2009-01-01 to **2026-12-24**. Missing member-days are still **1 of 445,371 (0.0002%)**, still only GLAXO on 2009-05-18. Flagged unadjusted demergers are still 12.
- **Pre-registration:** unchanged. S1 (trend pullback), S2 (55-day breakout), S3 (12-1 momentum rotation), as written in the "Swing research plan" of `handshake/reviews/2026-12-06.md`. Membership file `research/swing/membership_nifty100.csv` and costs `research/swing/costs.md` are unchanged. The data source changed from Kite daily to NSE bhavcopies; the hypotheses did not.
- **Development (before 1 Dec 2023):** not started. `DATA_AUDIT.md` says no S1–S3 run has been made. The desk is waiting for the reviewer's confirmation that the gates pass.
- **Holdout (1 Dec 2023 – 4 Dec 2026):** not run. Untouched.
- **Results vs the 5-item pass bar (at 5 bps and at full costs):** none. No S1–S3 numbers exist yet, so there is nothing to compare with NIFTYBEES on CAGR or drawdown.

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
- Test ended per the 2026-12-06 review. `ledger.csv` has **no rows after 4 Dec 2026**; final equity stays **₹2,97,005.48**.
- The overnight-cues and evening-research routines kept adding notes. `research/journal.md` gained 8 entries (Sun 20 Dec evening through Thu 24 Dec overnight cues). `research/watchlist.md` is now the Thu 24 Dec overnight list. Notes only; no trades booked. Both are synced into this push.

## Proposals and review decisions
- **New proposals this week:** one, `handshake/proposals/2026-12-22-automatic-nse-daily-data.md`. Decided: **ACCEPT the data source, with one change and gates** (`handshake/reviews/2026-12-23.md`). The file's own status line still reads PROPOSED; the decision is in the review.
- **New reviews this week:** `handshake/reviews/2026-12-18.md` (recorded Mon 21 Dec, `58a3f59`: no decisions; then still blocked on daily data) and `handshake/reviews/2026-12-23.md` (off-cycle, recorded Wed 23 Dec).
- **Open for the reviewer**, listed in `DATA_AUDIT.md`, not filed as proposals, and not applied:
  1. Confirm the 10% threshold for treating a Yahoo demerger factor of 1.000000 as unadjusted, and whether HINDUNILVR 2025-12-05 (−5.0%) should also be excluded.
  2. Confirm that adjusting demergers where a factor can be derived is acceptable under "splits and bonuses only".
  3. Rights issues are not adjusted, so prices before a rights ex-date differ from Yahoo. This affects BHARTIARTL, TATASTEEL, BAJFINANCE and RELIANCE.
  4. GLAXO 2009-05-18 is missing from NSE's own bhavcopy.
- **Older proposals:** unchanged. H1 and H2 rejected (2026-12-06). The 1-year backtest count accepted as D (2026-12-05). The news-window re-scan accepted but not applied, because the intraday test ended.
- No new rule or strategy idea is filed in this review. Nothing was applied.

## Waiting on
1. The reviewer confirms `research/swing/DATA_AUDIT.md` and the four items above.
2. Then the desk runs S1–S3 development on data before 1 Dec 2023 only, commits that, and runs the holdout once.
