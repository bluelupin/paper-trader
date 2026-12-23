# NSE daily data audit (review 2026-12-23)

Written by the desk on Wed 23 Dec 2026 (IST) for the weekly review (due Fri 25 Dec 2026, 17:00 IST).
Scope: the automatic NSE bhavcopy dataset for swing research S1-S3, checked against the six gates in
`handshake/reviews/2026-12-23.md`. **No S1-S3 run has been made. The holdout (1 Dec 2023 - 4 Dec 2026) has not been touched.**
Kite CLI was not installed or used. Raw price files stay outside the repo (`/home/box/paper-trader/data/nse_daily/`).

| Gate | Result |
|---|---|
| Required change: plain HTTP client, honest User-Agent | **Done.** `curl_cffi` removed; 0 refusals from NSE. |
| 1. Full backfill + download log | **Done.** 4,454 bhavcopies, 2009-01-01 to 2026-12-22. Log: `research/swing/nse_download_log.json`. |
| 2. Nifty 100 member-days missing < 0.5%, reason for each | **Pass.** 1 of 445,171 missing (0.0002%). |
| 3. Corporate actions | **Pass, with items for review.** 12 flagged unadjusted demergers, 4 unparsed strings, 132 exclusion rows (123 unique stock-days). ITC 2025-01-06 is adjusted (factor 0.962915). |
| 4. Yahoo cross-check, >= 20 symbols | **Done.** 30 symbols, 132,383 dates. Median 0.00%, 99th percentile 10.96%. Every difference > 1% explained below. |
| 5. Price basis + NIFTY 50 TRI | **Done.** Splits and bonuses only for NIFTYBEES; stocks also carry demerger factors where one could be derived (see gate 5). TRI: 4,454 rows. |
| 6. Daily update, no step from Ashish | **Done, not yet scheduled.** `tools/nse_download/daily_update.py` ran end to end with exit 0. |

## Required change: no browser impersonation

- `tools/nse_download/nse_download.py` now uses plain `requests`. `rg curl_cffi tools/` finds it only in `test_adjust.py`, which asserts it is absent.
- User-Agent: `paper-trader-nse-download/1.0`. It has no name or email. No cookie warm-up, no browser headers.
- Pacing: at least 0.3 s, default 0.5 s (x1.0-1.4) between requests. 429/5xx/timeouts are retried with backoff.
- A 401/403 or an HTML block page raises `AccessRefused`, and the run stops with exit code 3. Nothing works around it.
- Result: NSE and niftyindices.com served every plain request. Status counts for the backfill: 8,281 x 200 and 480 x 404 (non-trading days). **0 refusals.**
- Unit tests: `python3 -m unittest discover -s tools/nse_download -p 'test_*.py'` gives **8 of 8 OK** (the 7 earlier tests plus a new test for abbreviated action strings).

## Gate 1: full backfill and download log

| Item | Count | Range |
|---|---:|---|
| Equity bhavcopies | **4,454** = 4,433 weekday sessions + **21 weekend sessions** | 2009-01-01 .. 2026-12-22 |
| NSE `ind_close_all` index files | 3,658 | 2012-03-01 .. 2026-12-22 |
| Yahoo `^NSEI` rows | 4,409 | 2009-01-02 .. 2026-12-23 |
| NIFTY 50 TRI rows | 4,454 | 2009-01-01 .. 2026-12-22 (same calendar as the bhavcopies) |
| Corporate-action files | 220 (7 empty, see below) | 2009-01-01 .. |

- Weekend sessions (Budget Saturdays, special sessions, weekend Muhurat): 2009-10-17, 2010-02-06, 2012-01-07, 2012-03-03, 2012-04-28, 2012-09-08, 2013-05-11, 2013-11-03, 2014-03-22, 2015-02-28, 2016-10-30, 2019-10-27, 2020-02-01, 2020-11-14, 2023-11-12, 2024-01-20, 2024-03-02, 2024-05-18, 2025-02-01, 2026-02-01, 2026-11-08.
- Non-trading days cached as 404: 256 bhavcopy dates, 224 index dates.
- NSE has no `ind_close_all` file for 12 trading dates from 2013-10-09 to 2016-06-20 (listed in the log). Yahoo `^NSEI` fills those dates in `adjusted/NIFTY50.csv`.
- The 7 empty corporate-action files are BAJAJHFL, ETERNAL, IBREALEST, NIFTYBEES, PAYTM, RPL and SWIGGY. NSE returns no rows for them, and ZOMATO (ETERNAL's old symbol) is also empty. None of these series has a split- or bonus-sized price jump, except moves that match market events (for example PAYTM -20% on 2024-02-02). NIFTYBEES is covered by the manual 10:1 split entry.
- Committed log: `research/swing/nse_download_log.json`. It holds counts, the weekend dates, the final backfill manifest and the daily-update run record. No raw prices.

## Gate 2: missing Nifty 100 member-days

**1 missing of 445,171 expected member-days = 0.0002%** (limit 0.5%). 22,589 member-days of delisted names are present.

The first full run (`reports/` at 09:59 UTC) showed 287 missing. Those rows were checked one by one:

| Symbol | Dates | Rows | Cause | Fix |
|---|---|---:|---|---|
| DMART | 2020-03-04 .. 2020-05-26 | 53 | Traded in the **BE** (trade-for-trade) series, which the loader skipped (EQ only) | Loader now uses EQ, and BE/BZ on days with no EQ row |
| ADANIENSOL (as ADANITRANS) | 2021-06-09 .. 2022-02-11 | 168 | BE series | same |
| ADANIGREEN | 2021-06-09 .. 2021-09-09 | 65 | BE series | same |
| GLAXO | 2009-05-18 | 1 | See below | none possible |

After the fix, all 286 BE-series member-days are present. Example: DMART 2020-03-04 close 2198.45 and ADANIGREEN 2021-06-09 close 1239.15 are now in the adjusted files.

**The one remaining missing row: GLAXO on 2009-05-18.** That day's NSE bhavcopy lists 588 securities, against about 1,260 on the days around it, and it has no GLAXO row in any series. The other 99 Nifty 100 members are present. It is not a rename: GSKCONS, which is in the file, is GSK Consumer, a different company. So this is a gap in NSE's own file for that day, and no price was filled in.

No undiscovered symbol renames were found.

## Gate 3: corporate actions

Action rows classified: 5,064. Of these, 4,799 have no price effect, 261 were parsed and 4 are unparsed.

### Fixes made during the audit
The full backfill found abbreviated NSE strings that the parser missed. Four of them were classed as "no price effect", so they did not show up as unparsed. Each one left a split- or bonus-sized cliff in the adjusted series:

| Symbol | Ex-date | NSE string | Applied |
|---|---|---|---|
| BHARTIARTL | 2009-07-24 | `Agm/Div-Rs.2/Fv Rs10tors5` | split 0.5 |
| JINDALSTEL | 2009-09-14 | `Div-Rs.5.50 Pr Sh/Bon 5:1purpose Revised` | bonus 1/6 |
| SOLARINDS | 2016-07-13 | `Fv Splt Frm Rs 10 To Rs 2` | split 0.2 |
| JSWSTEEL | 2017-01-04 | `Fv Splt Frm Rs 10 To Re 1` | split 0.1 |
| DIVISLAB | 2009-07-30 | `Bonus-1:1` | bonus 0.5 |
| MOTHERSON | 2015-07-23 | `... / Bonus - 1:2` | bonus 2/3 |
| CORPBANK | 2015-01-22 | `Face Valus Split ... From Rs 10/- Per To Rs 2/- Per Share` | split 0.2 |
| TTML | 2019-07-11 | `De-Merger` | demerger, Yahoo-derived 0.956853 |

JSWSTEEL, BHARTIARTL, DIVISLAB and MOTHERSON were Nifty 100 members at or after these dates, so these fixes matter for S1-S3. After the fix, JSWSTEEL matches Yahoo with a median of 0.00%. A scan of every adjusted series for one-day moves below -30% or above +45% found no other missed split or bonus.

### Every unparsed action string (4)
| Symbol | Ex-date | String | Price effect |
|---|---|---|---|
| BRITANNIA | 2010-03-08 | `Sch Of Agmt- Bonus Deb1:1` | Bonus **debentures**. Raw close 1767.40 -> 1640.10 (-7%). No share-count change. |
| BRITANNIA | 2019-08-22 | `Scheme Of Arangement- Bonus - 1 Debenture For 1 Equity Share Held` | Bonus debentures. 2384.50 -> 2440.75. No cliff. |
| BRITANNIA | 2021-05-25 | `Scheme Of Arangement- Bonus - 1 Debenture For 1 Equity Share Held` | Bonus debentures. 3379.10 -> 3439.50. No cliff. |
| ZEEL | 2014-03-03 | `Bonus Preference Shares 21:1` | Bonus **preference** shares. 268.70 -> 267.30. No cliff. |

None of the four changes the equity share count, so no adjustment is needed.

### Every flagged_unadjusted demerger (12)
| Symbol | Ex-date | Raw close before -> ex-date | Why it is unadjusted |
|---|---|---|---|
| GRASIM | 2010-05-26 | 2319.00 -> 1838.80 (-20.7%) | Yahoo factor 1.000000: Yahoo did not adjust it |
| WIPRO | 2013-04-09 | 448.80 -> 393.70 (-12.3%) | Yahoo factor 1.000000: Yahoo did not adjust it |
| IDFC | 2015-09-29 | 140.50 -> 138.90 (-1.1%) | Delisted, Yahoo unavailable |
| IDFC | 2015-10-01 | 141.05 -> 60.35 (-57.2%) | Delisted, Yahoo unavailable |
| ABIRLANUVO | 2016-01-20 | 2065.55 -> 882.15 (-57.3%) | Delisted, Yahoo unavailable |
| RELCAPITAL | 2017-09-05 | 818.80 -> 750.45 (-8.3%) | Delisted, Yahoo unavailable |
| PEL | 2022-08-30 | 1926.50 -> 1063.55 (-44.8%) | Delisted, Yahoo unavailable |
| SANOFI | 2024-06-13 | 10072.65 -> 6513.05 (-35.3%) | Yahoo factor 1.000000: Yahoo did not adjust it |
| RAYMOND | 2024-07-11 | 3156.10 -> 2001.30 (-36.6%) | Yahoo factor 1.000000: Yahoo did not adjust it |
| RAYMOND | 2025-05-14 | 1564.30 -> 551.20 (-64.8%) | Yahoo factor 1.000000: Yahoo did not adjust it |
| TMPV | 2025-10-14 | 660.75 -> 395.45 (-40.2%) | Yahoo factor 1.000000: Yahoo did not adjust it |
| VEDL | 2026-04-30 | 773.60 -> 271.55 (-64.9%) | Yahoo factor 1.000000: Yahoo did not adjust it |

**Audit finding:** the first run marked seven demergers as "applied" with a Yahoo-derived factor of 1.000000 (GRASIM 2010, WIPRO 2013, SANOFI, RAYMOND x2, TMPV, VEDL). A factor of 1 means Yahoo's Close fell by the same amount as NSE, so Yahoo had not adjusted the demerger and the price cliff was still in the series. The code now marks such a demerger `flagged_unadjusted` when the raw close fell more than 10% into the ex-date, which puts it under the exclusion rule. **This 10% threshold is a desk choice for the reviewer to confirm.**

Factor 1.000000 with a drop of 10% or less, left as applied because there is no material cliff: DRREDDY 2011-03-17 (bonus debentures, -2.8%), NTPC 2015-03-20 (bonus debentures, -6.0%), TVSMOTOR 2025-08-25 (bonus NCRPS, -0.3%), HINDUNILVR 2025-12-05 (demerger, -5.0%). The reviewer may want HINDUNILVR excluded as well.

Demergers adjusted with a Yahoo-derived factor (22 applied in total, including the four factor-1 cases above): ABB 2019-12-20 (0.907859), ADANIENT 2015-06-03 (0.281290), 2018-04-05 (0.849257), 2018-09-06 (0.641621), CGPOWER 2016-03-15 (0.346452), GMRAIRPORT 2022-01-11 (0.900929), GRASIM 2017-07-19 (0.774583), ITC 2025-01-06 (0.962915), MARICO 2013-11-01 (0.990799), MOTHERSON 2022-01-14 (0.614738), NMDC 2022-10-27 (0.768642), RELIANCE 2023-07-20 (0.923000), SIEMENS 2025-04-07 (0.586999), SUNDARMFIN 2018-02-01 (0.817262), TATACHEM 2020-03-04 (0.440897), TATACOMM 2019-09-17 (0.620900), TTML 2019-07-11 (0.956853), ZEEL 2010-10-07 (0.937457). The demerger lookup now uses the BE-inclusive series and searches up to 7 days, so demergers with a trading halt around the ex-date (ABB, MARICO, RAYMOND, SANOFI, SUNDARMFIN, TATACOMM) are found where Yahoo can price them.

### Exclusion window
`reports/demerger_exclusion_stock_days.csv` (kept outside the repo with the data) lists every stock-day within **+/-5 trading days, inclusive** of each of the 12 flagged demergers: 132 rows, **123 unique stock-days** (the two IDFC windows overlap). **S1-S3 must drop these stock-days from signal generation.** The S1-S3 code does not exist yet, so this rule has to be built into it.

### ITC on 2025-01-06
**Adjusted.** Demerger factor **0.962915**, derived from Yahoo: NSE 481.60 -> 442.65, Yahoo 463.74 -> 442.65.
- 2025-01-03: raw close 481.60, adjusted close **463.7400** (adj_factor 0.962915)
- 2025-01-06: raw close 442.65, adjusted close **442.6500** (adj_factor 1.000000)
- The adjusted move is -4.5%, against -8.1% on raw prices.

## Gate 4: Yahoo cross-check (30 symbols, full period)

Adjusted NSE close vs Yahoo `Close` (`auto_adjust=False`), 2009-01-01 to 2026-12-22.

**All 30 symbols: 132,383 dates, median absolute difference 0.0000%, 99th percentile 10.9561%, 5,994 dates above 1%.**
The 99th percentile is high because BHARTIARTL (10.96% off on 3,133 dates) and TATASTEEL (4.96% off on 2,233 dates) are shifted by rights issues that Yahoo adjusts for and NSE/Kite do not. Without those structural rights offsets and the known Yahoo errors, the differences are isolated days.

| Symbol | Dates | Median % | 99th pct % | Max % | Dates > 1% |
|---|---:|---:|---:|---:|---:|
| RELIANCE | 4427 | 0.9479 | 0.9479 | 1.0818 | 1 |
| HDFCBANK | 4427 | 0.0000 | 0.0000 | 1.2746 | 1 |
| INFY | 4427 | 0.0000 | 0.0000 | 1.2138 | 1 |
| TCS | 4427 | 0.0000 | 0.0000 | 1.5653 | 1 |
| ICICIBANK | 4427 | 0.0000 | 0.0000 | 3.2191 | 1 |
| ITC | 4427 | 0.0000 | 0.0000 | 1.0400 | 1 |
| SBIN | 4427 | 0.0000 | 0.0000 | 1.8737 | 1 |
| NIFTYBEES | 4425 | 0.0000 | 0.7878 | 900.0000 | 18 |
| LT | 4427 | 0.0000 | 0.0000 | 3.0645 | 1 |
| AXISBANK | 4427 | 0.0000 | 0.0000 | 1.0733 | 1 |
| KOTAKBANK | 4427 | 0.0000 | 0.0000 | 2.0521 | 1 |
| HINDUNILVR | 4427 | 0.0000 | 0.0000 | 1.3886 | 1 |
| BHARTIARTL | 4427 | 10.9561 | 10.9561 | 10.9561 | 3133 |
| ASIANPAINT | 4427 | 0.0000 | 0.0000 | 5.2207 | 2 |
| MARUTI | 4427 | 0.0000 | 0.0000 | 1.3922 | 3 |
| M&M | 4427 | 0.0000 | 0.0000 | 3.9340 | 2 |
| WIPRO | 4427 | 0.0000 | 0.0000 | 0.5877 | 0 |
| HCLTECH | 4428 | 0.0000 | 0.0000 | 0.8770 | 0 |
| SUNPHARMA | 4427 | 0.0000 | 0.0000 | 2.5524 | 1 |
| TATASTEEL | 4427 | 4.9608 | 4.9608 | 5.2358 | 2234 |
| NTPC | 4427 | 0.0000 | 0.0000 | 1.7187 | 1 |
| ONGC | 4427 | 0.0000 | 0.0000 | 1.0360 | 1 |
| BAJFINANCE | 4001 | 0.0000 | 2.9250 | 2.9250 | 573 |
| TITAN | 4427 | 0.0000 | 0.0000 | 2.1327 | 1 |
| ULTRACEMCO | 4427 | 0.0000 | 0.0000 | 1.4317 | 1 |
| ADANIENT | 4427 | 0.0000 | 0.0000 | 3.1475 | 6 |
| JSWSTEEL | 4427 | 0.0000 | 0.0000 | 2.0919 | 4 |
| POWERGRID | 4427 | 0.0000 | 0.0000 | 1.2904 | 1 |
| VEDL | 4427 | 0.0000 | 0.0000 | 2.9198 | 1 |
| DRREDDY | 4427 | 0.0000 | 0.0000 | 1.1298 | 1 |

### Every difference above 1%
1. **Rights-issue offsets, where Yahoo adjusts and NSE/Kite do not** (structural, expected):
   - BHARTIARTL: +10.9561% from 2009-01-02 to 2019-04-22 (before the rights 19:67 on 2019-04-23), then +1.8775% to 2021-09-24 (before the rights 1:14 on 2021-09-27), then 0.
   - TATASTEEL: +4.9608% from 2009-01-02 to 2018-01-30, before the rights on 2018-01-31.
   - BAJFINANCE: +2.9250% from its first Yahoo date, 2010-09-29, to 2013-01-22, before the rights 3:19 on 2013-01-23.
   - RELIANCE: a steady +0.9479% before the rights 1:15 on 2020-05-13. It crosses 1% only on 2015-09-15 (+1.0818%), where Yahoo's one-day return differs from NSE's.
   - ADANIENT: +3.1475% on 2025-11-10 .. 2025-11-14 only, the five sessions before the rights 3:25 (ex 2025-11-17). Yahoo's series drops 3.0% on 2025-11-10 and comes back on the ex-date, while NSE shows no such move. This is a Yahoo quirk around the rights issue.
2. **Yahoo carried the previous close forward on 2025-03-18** for 25 of the 30 symbols (for example ICICIBANK: Yahoo 1269.00 = its 2025-03-17 close, NSE 1309.85). This is a known Yahoo error.
3. **Other single-day Yahoo errors.** On each date below, Yahoo matches a neighbouring day or a different NSE field, and NSE's own OHLC and PREVCLOSE chain is consistent:
   - Yahoo repeats the previous day's close on other dates too: MARUTI 2015-08-12, M&M 2025-09-08, JSWSTEEL 2011-08-18, 2015-08-12 and 2022-10-24.
   - Yahoo equals NSE's **LAST** traded price, not the close: ITC 2015-11-30 (LAST 346.15, close 342.55) and MARUTI 2015-11-30 (LAST 4555, close 4606.90).
   - Yahoo shows about the next day's close: ASIANPAINT 2009-06-16 (Yahoo 111.00 adjusted, next-day NSE 111.30).
   - RELIANCE 2015-09-15 (+1.0818%) is the steady +0.9479% rights offset plus a one-day Yahoo difference. Yahoo's return that day is +0.36%, against +0.50% on NSE.
4. **NIFTYBEES (18 dates):**
   - 2019-12-19 and 2019-12-20: Yahoo is 13.02 and 13.034, against NSE 130.20 and 130.34. This is a known Yahoo split error (+900%).
   - 14 dates in 2010 (2010-01-20, 01-25, 02-01, 02-02, 02-05, 02-10, 02-15, 02-23, 05-19, 05-25, 06-04, 07-26, 08-17, 10-06) and 2013-03-13: Yahoo differs by 1.0% to 18.1%. NSE's NIFTYBEES close stays near NIFTY 50 / 100 on every one of these dates (ratio 0.1000-0.1011), while Yahoo's does not (for example 0.1155 on 2010-02-05 and 0.0849 on 2010-10-06). So the Yahoo ETF quotes are wrong. The 18th date is 2025-03-18, the Yahoo carry-forward from item 2.
   - NIFTYBEES prices are thinly traded closes, so differences under 1% are common in 2010. They do not matter for the gate.

No difference above 1% points to a missed NSE adjustment after the fixes in gate 3.

## Gate 5: price basis and total return

- Stock prices are adjusted for **splits and bonuses**. Dividends and rights are not adjusted, which matches Kite and Yahoo `Close` with `auto_adjust=False`.
- **Demergers:** where a Yahoo-derived factor exists and is not 1, it is also applied (18 demergers). Where it cannot be derived, the demerger is flagged and excluded +/-5 days (gate 3). So the stock series is "splits, bonuses and adjustable demergers".
- **NIFTYBEES** has no demergers. It is adjusted only for its 10:1 split on 2019-12-19 (manual entry, checked against the raw bhavcopies: 1292.54 -> 130.20). It is on the same split/bonus basis.
- **Reviewer to confirm:** keeping the demerger adjustment for ITC and the other adjustable demergers, rather than leaving every demerger unadjusted and excluded. The ITC requirement suggests adjusted demergers are intended.
- **NIFTY 50 TRI:** `tri/nifty50_tri.csv` from `https://www.niftyindices.com/BackPage/getTotalReturnIndexString` (plain POST, same User-Agent). 4,454 rows, 2009-01-01 to 2026-12-22, no duplicates, and the dates match the bhavcopy calendar exactly. Columns: `tri` (total returns index) and `ntr` (net total return).
- Plan for reporting: S3 and the benchmark report **price return** (split/bonus-adjusted NIFTYBEES, and the NIFTY 50 price index) **and total return** (NIFTY 50 TRI) for CAGR. Stock strategies stay on price return, because dividends received are not modelled. TRI is an index, not tradeable.

## Gate 6: daily incremental update

Command, run from the repo root `/workspace/paper-trader-share-stage`:
```
python3 tools/nse_download/daily_update.py
```
Steps:
1. `nse_download.py --incremental`: new bhavcopies, index files and Yahoo `^NSEI`.
2. Refresh all 220 corporate-action files, so new splits, bonuses and demergers are picked up.
3. `tri_download.py --incremental`: re-fetch the current year's TRI and merge it.
4. `adjust_and_validate.py --skip-crosscheck`.

Each step is retried up to 3 times with backoff. A refusal (exit 3) is not retried. Every run appends to `/home/box/paper-trader/data/nse_daily/logs/daily_update.log`. No login and no step from Ashish.

Test run on 23 Dec 2026, 15:44-15:51 IST: **exit 0, status ok**, all 4 steps passed on the first attempt. Today's bhavcopy (23 Dec) was not yet published, so it was left uncached and the next run will retry it.

**Bug found and fixed by this test:** the incremental Yahoo step overwrote `nifty50_yahoo.csv` with only the new dates, which cut `adjusted/NIFTY50.csv` down to 3,659 rows. The Yahoo step now merges by date. The file was restored (4,409 rows), and NIFTY50 is back to 4,444 rows.

Suggested schedule: trading days at about 19:00 IST, after NSE publishes the bhavcopy. **Not scheduled yet.**

## Items for the reviewer
1. Confirm the 10% threshold for treating a Yahoo factor of 1.000000 as an unadjusted demerger, and whether HINDUNILVR 2025-12-05 (-5.0%) should also be excluded.
2. Confirm that demerger adjustment where derivable is acceptable under "splits and bonuses only".
3. Rights issues are not adjusted, so prices before a rights ex-date differ from Yahoo's rights-adjusted history. This affects BHARTIARTL, TATASTEEL, BAJFINANCE and RELIANCE, and it is the NSE/Kite convention.
4. GLAXO 2009-05-18 is missing from NSE's own bhavcopy.
