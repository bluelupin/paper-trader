# Proposal: Replace manual Kite daily download with automatic NSE bhavcopy pipeline

Date: 2026-12-22
Status: PROPOSED   <!-- PROPOSED -> reviewed in handshake/reviews/<file> -> ACCEPTED / REJECTED -->
Proposed by: Paper Trader (approved to draft and file by Ashish on 2026-12-22)

## The change
Replace the manual Zerodha Kite daily download specified in `handshake/reviews/2026-12-06.md` (`tools/kite_download/kite_download_daily.py`) with an automatic, read-only public NSE daily pipeline under `tools/nse_download/`:
- **Equities & NIFTYBEES:** official NSE equity bhavcopies from `nsearchives.nseindia.com` (old format `cmDDMMMYYYYbhav.csv.zip` through `2024-07-05`; UDiFF `BhavCopy_NSE_CM_0_0_0_YYYYMMDD_F_0000.csv.zip` from `2024-07-08`), fetched via `curl_cffi` Chrome impersonation with no login or credentials.
- **Corporate actions:** NSE public equity corporate-actions API (`https://www.nseindia.com/api/corporates-corporateActions?index=equities&symbol=...`) for all 219 canonical symbols in `research/swing/membership_nifty100.csv` (with `pr_symbol` fallback and all 25 delisted names), plus explicit manual entry for the NIFTYBEES 10:1 unit split on `2019-12-19`.
- **Nifty 50 index:** NSE `ind_close_all_DDMMYYYY.csv` from `2012-03-01` onward (matching `S&P CNX Nifty`, `CNX Nifty`, `Nifty 50`) combined with Yahoo Finance `^NSEI` for `2009-01-01` to `2012-02-29` (and cross-checking 2012+).
- **Demergers & cross-check:** Yahoo Finance `Close` (`auto_adjust=False`, price-only adjustment) used to derive demerger adjustment ratios across adjacent pre-ex/ex-date closes and to cross-check adjusted NSE closes.

No backtests (S1–S3) and no full 2009–2026 backfill have been run yet. Holdout (`2023-12-01` to `2026-12-04`) remains untouched.

## Why
1. **Fully automatic, zero login, ₹0 cost:** Kite Connect requires daily manual browser login and a paid developer subscription (which expires in early January 2027). Ashish asked on 21 Dec 2026 for a fully automatic daily-price source. NSE bhavcopies run unattended for both the 2009–present backfill and daily post-close incremental updates.
2. **Fixes the 25-stock survivorship gap:** Kite only serves symbols currently listed on NSE, so all 25 delisted/merged historical Nifty 100 members (HDFC, CAIRN, RANBAXY, MINDTREE, IDFC, TATAMTRDVR, SATYAMCOMP, RPL, RNRL, etc.) would be `MISSING` in Kite. NSE bhavcopies contain every stock that traded on each historical date, recovering those delisted member-days with real exchange prices.
3. **Cleaner than Yahoo Finance alone:** Yahoo Finance returns empty for all 25 delisted Indian tickers and has concrete data glitches on active names (e.g. `NIFTYBEES.NS` is 10x too low on `2019-12-19` and `2019-12-20` at `13.02` vs NSE `130.20`, and returned `NaN` on `2026-12-18` vs NSE `294.23`).

## How adjustments and edge cases are handled
- **Unadjusted raw source:** NSE bhavcopies (including `PREVCLOSE` on ex-dates) are unadjusted. Raw zips stay under `nse_daily/` (gitignored).
- **Splits & bonuses:** Parsed from NSE corporate actions JSONs. For every bar strictly before `ex_date`, OHLC is multiplied by `factor` (`new_fv / old_fv` for splits; `B / (A + B)` for an `A:B` bonus) and volume is divided by `factor`. Dividends are **not** adjusted (price-only adjustment, matching Kite and Yahoo `Close` with `auto_adjust=False`).
- **Symbol renames:** Mapped to the canonical company symbol in `research/swing/membership_nifty100.csv` via `RENAME_MAP` in `tools/nse_download/common.py` (including `ZOMATO->ETERNAL`, `LTI/LTIM->LTM`, `TATAMOTORS->TMPV`, `GMRINFRA->GMRAIRPORT`, `ICICIPRULI->ICICILIFE`, `SESAGOA/SSLT->VEDL`, and pre-2012 renames `MUNDRAPORT->ADANIPORTS`, `HEROHONDA->HEROMOTOCO`, `INFOSYSTCH->INFY`). Raw symbols are preserved in `raw_symbol`.
- **NIFTYBEES:** NSE's equity corporate-actions API returns 0 rows for ETFs. The `2019-12-19` 10:1 split (verified directly from raw bhavcopies: `1292.54` on 18 Dec -> `130.20` on 19 Dec) is applied explicitly via `MANUAL_ACTIONS`.
- **Demergers:** NSE corporate actions list demerger ex-dates without a numeric ratio. Every demerger is logged in `reports/demergers_report.csv`. When adjacent pre-ex and ex-date NSE closes and Yahoo `Close` (`auto_adjust=False`) are available, the script derives the exact price factor `(yf_pre / yf_ex) / (nse_raw_pre / nse_raw_ex)` (market move and later splits/bonuses cancel out). Any demerger without adjacent dates or Yahoo coverage (e.g. delisted stocks) stays `flagged_unadjusted` in `reports/demergers_report.csv` so nothing is silently misadjusted.
- **Rights issues:** Logged in `reports/actions_parsed.csv` as `info_only` and not auto-adjusted (matching NSE/Kite convention; causes a small ~0.95% pre-2020 offset vs Yahoo on RELIANCE).
- **Survivorship / missing-data audit:** `adjust_and_validate.py` checks every downloaded trading date against `research/swing/membership_nifty100.csv` and writes `reports/missing_member_days.csv` (answering the 2026-12-11 reviewer requirement).

## Evidence (end-to-end sample test, 11 dates spanning 2009–2026)
Tested `tools/nse_download/nse_download.py` and `tools/nse_download/adjust_and_validate.py` on 11 dates spanning old format, UDiFF cutover (`2024-07-05` / `2024-07-08`), split/bonus/demerger ex-dates, and recent data:
`2009-01-12, 2010-08-17, 2010-08-18, 2015-06-15, 2019-12-18, 2019-12-19, 2023-07-19, 2023-07-20, 2024-07-05, 2024-07-08, 2026-12-18`.

- **Unit tests:** 6/6 passing (`python3 -m unittest discover -s tools/nse_download -p 'test_*.py' -v`).
- **Downloads:** 11/11 bhavcopies (0 errors), 8/8 post-2012 NSE `ind_close_all` CSVs + 3 pre-2012 skipped cleanly, 4,402 Yahoo `^NSEI` rows, 15/15 corporate-action queries (0 errors).
- **Survivorship audit:** **1,100 / 1,100** Nifty 100 member stock-days present (**0 missing, 0.00%**), including **57 delisted member stock-days** recovered with real NSE prices (e.g. on `2009-01-12`: `HDFC` 1616.80, `CAIRN` 165.05, `RANBAXY` 206.50, `SATYAMCOMP` 34.40, `RPL` 78.25, `RNRL` 52.25, `NIRMA` 100.40, `PATNI` 120.75, `STER` 259.90).
- **Delisted split continuity (`HDFC`, 5:1 split on `2010-08-18`):** `2010-08-17` raw `3008.95` -> adjusted `601.79` (`adj_factor=0.2`); `2010-08-18` raw `621.20` -> adjusted `621.20` (`adj_factor=1.0`).
- **NIFTY 50 index:** `2009-01-12` `2773.10` (`yahoo_nsei`), `2015-06-15` `8013.90` (`nse_ind_close_all`), `2024-07-08` `24320.55` (`nse_ind_close_all`), `2026-12-18` `25728.55` (`nse_ind_close_all`).

### Yahoo Finance cross-check (adjusted NSE Close vs Yahoo `Close`, `auto_adjust=False`)

| Symbol | Dates | Median |Abs Diff %| | Max |Abs Diff %| | Dates > 1% | Notes |
|---|---:|---:|---:|---:|---|
| `HDFCBANK` | 11 | 0.0000% | 0.0000% | 0 | 2 splits (2011, 2019) + 1 bonus (2025) |
| `INFY` | 11 | 0.0000% | 0.0000% | 0 | 3 bonuses + `INFOSYSTCH->INFY` rename |
| `TCS` | 11 | 0.0000% | 0.0000% | 0 | 2 bonuses |
| `ICICIBANK` | 11 | 0.0000% | 0.0000% | 0 | 5:1 split (2014) + 1:10 bonus (2017) |
| `SBIN` | 11 | 0.0000% | 0.0000% | 0 | 10:1 split (2014) |
| `RELIANCE` | 11 | 0.9479% | 0.9479% | 0 | 3 bonuses + Yahoo-derived `2023-07-20` JIOFIN demerger (`0.923000`, **0.0000%** diff post-2020); pre-2020 +0.95% is from 2020-05-13 Rights 1:15 |
| `ITC` | 11 | 3.8513% | 3.8513% | 10 | `2025-01-06` ITC Hotels demerger explicitly `flagged_unadjusted` because adjacent 2025-01-03/06 dates were not in the 11-date sample; full backfill will have adjacent dates and derive automatically |
| `NIFTYBEES` | 10 | 0.0000% | 900.0000% | 2 | **0.0000%** on 8/10 dates incl. `2019-12-18`; Yahoo bug on `2019-12-19` (`13.02` vs NSE `130.20`) and `NaN` on `2026-12-18` (NSE `294.23`); minor 2010 quote diff (+1.22% on `2010-08-17`) |

## Files added / updated
- `tools/nse_download/common.py` — URL builders, old/UDiFF bhavcopy & `ind_close_all` parsers, `RENAME_MAP`, `MANUAL_ACTIONS`
- `tools/nse_download/nse_download.py` — resumable automatic downloader (backfill + incremental)
- `tools/nse_download/adjust_and_validate.py` — split/bonus/demerger adjuster, survivorship auditor, Yahoo cross-checker
- `tools/nse_download/test_adjust.py` — unit tests (6/6 passing)
- `tools/nse_download/README.md` — usage and methodology
- `.gitignore` — ignores `nse_daily/` and `nse_daily_sample/` (raw data never committed)

## Risks and what could go wrong
- **Unmapped historical renames:** The full 2009–2026 backfill (~4,400 trading days) could uncover additional pre-2015 NSE symbol renames or temporary `BE`-series stints. `reports/missing_member_days.csv` will surface every single missing member-day before any strategy code runs.
- **Unusual corporate-action wording or delisted demergers:** Non-standard NSE subject strings or demergers on delisted names (where Yahoo has no data) will appear in `reports/actions_parsed.csv` and `reports/demergers_report.csv` for manual verification before S1–S3 development runs.
- **Rate limiting:** NSE archives can throttle aggressive crawlers; the downloader uses polite pacing (`--delay 0.35`), retries, and holiday 404 caching so a full backfill (~25–35 min) is safely resumable.
- **No real money / no broker credentials / no paid services touched.**

## Decision requested
**ACCEPT** replacing the manual Kite daily download with `tools/nse_download/` as the primary daily dataset for swing research (S1–S3), and authorize running the full `2009-01-01` to present backfill + full survivorship/demerger/Yahoo validation audit prior to S1–S3 development (pre-2023-12-01) and holdout (2023-12-01 to 2026-12-04).

## Reviewer decision
(filled in by the reviewer in `handshake/reviews/`: ACCEPT / REJECT / DISCUSS)
