# Automatic NSE Daily Price Pipeline

This tool downloads **daily** NSE equity prices, corporate actions, and Nifty 50 index closes automatically — with **no broker login, no API key, and no manual daily token**. It replaces the manual Kite daily download (`tools/kite_download/`) for the swing-trading research in `handshake/reviews/2026-12-06.md`.

Raw data stays out of the repo: it is written to `/home/box/paper-trader/data/nse_daily/`, outside the git checkout (`nse_daily/` is also gitignored).

---

## Why NSE bhavcopies instead of Kite daily

1. **Fully automatic:** public read-only files on `nsearchives.nseindia.com` and `www.nseindia.com`, fetched with a plain Python `requests` client, an honest User-Agent (`paper-trader-nse-download/1.0`) and polite pacing (at least 0.3 s, default 0.5 s between requests). No browser impersonation (review 2026-12-23). If NSE answers 401/403 or a block page, the run stops with exit code 3 and reports the URL; it does not work around the refusal. No browser login, no expiring token, ₹0 cost.
2. **Fixes survivorship bias:** NSE bhavcopies contain every stock that traded on that day, including all **25 delisted/merged Nifty 100 names** (HDFC, CAIRN, RANBAXY, MINDTREE, IDFC, TATAMTRDVR, etc.) that Kite marks `MISSING`.
3. **Resumable & incremental:** skips already-downloaded files and caches market-holiday 404s so daily updates take only a few seconds.

---

## What it downloads (`nse_download.py`)

| Component | Source | Coverage |
|---|---|---|
| Equity bhavcopies | `nsearchives.nseindia.com` — old format (`cmDDMMMYYYYbhav.csv.zip`) through `2024-07-05`, UDiFF (`BhavCopy_NSE_CM_0_0_0_YYYYMMDD_F_0000.csv.zip`) from `2024-07-08` | 2009-01-01 to present (all NSE EQ stocks + NIFTYBEES) |
| Nifty 50 index (NSE) | `nsearchives.nseindia.com/content/indices/ind_close_all_DDMMYYYY.csv` (handles `S&P CNX Nifty`, `CNX Nifty`, `Nifty 50`) | 2012-03-01 to present |
| Nifty 50 index (Yahoo fallback) | Yahoo Finance `^NSEI` via `yfinance` | 2009-01-01 to present (fills 2009–2011 and cross-checks 2012+) |
| Corporate actions | `https://www.nseindia.com/api/corporates-corporateActions?index=equities&symbol=...` | All 219 canonical symbols in `research/swing/membership_nifty100.csv` (with `pr_symbol` fallback and all 25 delisted names) |

---

## How price adjustment & validation work (`adjust_and_validate.py`)

NSE bhavcopy prices are **unadjusted** (even `PREVCLOSE` on a split/bonus ex-date is unadjusted). `adjust_and_validate.py` builds clean, continuous, adjusted daily CSVs:

1. **Symbol renames:** Maps historical symbols to each company's canonical symbol from `research/swing/membership_nifty100.csv` (e.g. `ZOMATO -> ETERNAL`, `LTI/LTIM -> LTM`, `TATAMOTORS -> TMPV`, `GMRINFRA -> GMRAIRPORT`, `ICICIPRULI -> ICICILIFE`, `SESAGOA/SSLT -> VEDL`). Raw symbols are preserved in the `raw_symbol` column.
2. **Splits & bonuses:** Parsed from NSE corporate actions JSONs. For every bar strictly before `ex_date`, OHLC is multiplied by `factor` (`new_fv / old_fv` for splits; `B / (A + B)` for an `A:B` bonus) and volume is divided by `factor`. Dividends are **not** adjusted (price-only adjustment, matching Kite and Yahoo `Close` with `auto_adjust=False`).
3. **NIFTYBEES 10:1 split:** NSE's equity corporate-actions endpoint returns 0 rows for ETFs. The NIFTYBEES 10:1 unit split on `2019-12-19` (verified directly from raw bhavcopies: 1292.54 on 18 Dec -> 130.20 on 19 Dec) is applied explicitly via `MANUAL_ACTIONS`.
4. **Demergers (never silently misadjusted):** NSE corporate actions list demerger ex-dates without a numeric ratio. Every demerger is logged in `reports/demergers_report.csv`. By default, the script derives the exact demerger price factor from Yahoo Finance `Close` (`auto_adjust=False`) across the adjacent pre-ex and ex-date closes:
   `factor = (yf_pre / yf_ex) / (nse_raw_pre / nse_raw_ex)`.
   Any demerger where adjacent dates or Yahoo data are unavailable (e.g., delisted names or sparse sample runs) stays `flagged_unadjusted` in `demergers_report.csv`.
5. **Survivorship / missing-data audit:** Checks every downloaded trading date against `research/swing/membership_nifty100.csv` and writes `reports/missing_member_days.csv` (per the 2026-12-11 reviewer requirement).
6. **Yahoo Finance cross-check:** Compares adjusted NSE closes against Yahoo `Close` (`auto_adjust=False`) on active stocks and writes `reports/yahoo_crosscheck.csv`.

---

## Usage

### 1. Sample test (fast, ~15 seconds)
```bash
python3 tools/nse_download/nse_download.py \
  --dates 2009-01-12,2010-08-17,2010-08-18,2015-06-15,2019-12-18,2019-12-19,2023-07-19,2023-07-20,2024-07-05,2024-07-08,2026-12-18 \
  --symbols RELIANCE,HDFCBANK,INFY,HDFC,ITC,TCS,ICICIBANK,SBIN,NIFTYBEES,CAIRN,RANBAXY,MINDTREE \
  --out /home/box/paper-trader/data/nse_daily_sample

python3 tools/nse_download/adjust_and_validate.py --in /home/box/paper-trader/data/nse_daily_sample
```

### 2. Full historical backfill (2009-01-01 to present; ~25–35 minutes, resumable)
```bash
python3 tools/nse_download/nse_download.py --start 2009-01-01 --end 2026-12-22 --out /home/box/paper-trader/data/nse_daily
python3 tools/nse_download/adjust_and_validate.py --in /home/box/paper-trader/data/nse_daily
```

### 3. Daily incremental update (after market close; review 2026-12-23 gate 6)
```bash
python3 tools/nse_download/daily_update.py
```
Runs, in order: incremental bhavcopy/index/Yahoo download, corporate-action refresh, NIFTY 50 TRI update (`tri_download.py --incremental`), and `adjust_and_validate.py --skip-crosscheck`. Each step is retried up to 3 times (`--attempts`, `--backoff`); an NSE refusal (exit 3) is not retried. Every run appends to `/home/box/paper-trader/data/nse_daily/logs/daily_update.log`.

### 4. Unit tests
```bash
python3 -m unittest discover -s tools/nse_download -p 'test_*.py' -v
```
