# Kite daily price download: how to run it

This script downloads **daily** price candles (one row per trading day) from Zerodha for every stock that was in the Nifty 50 or the Nifty Next 50 since January 2009, plus NIFTYBEES and the NIFTY 50 index. It's step 1 of the swing-trading research in `handshake/reviews/2026-12-06.md`. No hypothesis has been run yet; the reviewer checks this script first.

**You run it yourself, on your Mac.** It works the same way as the 1-minute script (`README.md`). Your API key, secret and login stay on your Mac, in memory only. The script never saves them to a file, never puts them in the output, and logs the session out when it finishes. It uses only two read-only Kite calls, `instruments` and `historical_data`. It has no code that places, changes or cancels orders.

> **Never paste your API key, API secret, request token or access token into any chat, including with Paper Trader.** Type them only into the script's own prompts in Terminal.

---

## What it downloads

- **220 stocks.** That's every company that was in the Nifty 50 or the Nifty Next 50 (called "CNX Nifty Junior" before 2015) at any time from 12 Jan 2009 to 4 Dec 2026, including the ones that left. The dates and the NSE Indices press release behind each change are in `research/swing/membership_nifty100.csv` in the repo. Using only today's list would make the backtest look better than it really was. KWIL (Kwality Wall's, in the Nifty 50 for one week in Feb 2026) is also included.
- **NIFTYBEES** (the Nifty ETF, used as the benchmark to beat) and **the NIFTY 50 index**. An index has no volume, so its volume column is 0.
- **Dates:** from 1 Jan 2000 (or the first day Kite has, if later) to 4 Dec 2026. Kite allows about 2,000 days per request, so each symbol takes 5 requests.

That's 222 symbols in total, listed in `symbols_daily.txt`. You can add or remove lines there; lines starting with `#` are ignored.

**Output**: a folder `kite_daily/` with one file per symbol, for example `kite_daily/RELIANCE.csv`, `kite_daily/NIFTY50.csv`, `kite_daily/M&M.csv`:

| date | open | high | low | close | volume |
|---|---|---|---|---|---|
| 2009-01-12 | … | … | … | … | … |

`kite_daily/download_log.csv` shows, for each symbol, the Kite symbol and instrument number it matched, a status (OK, MISSING, EMPTY, ERRORS or STOPPED), how many requests worked, the row count, the first and last date, and any errors.

### Known gap: companies that no longer exist (survivorship bias)

Kite finds stocks through today's list of listed instruments. Companies that merged into another company or were delisted aren't on that list, so **the script can't download them**. It logs them as **MISSING** and carries on. These 25 symbols are expected to come back MISSING (checked against NSE's current equity list on 6 Dec 2026):

| Symbol | What happened | Was in |
|---|---|---|
| HDFC | merged into HDFC Bank, 2023 | Nifty 50 |
| SATYAMCOMP | merged into Tech Mahindra, 2013 | Nifty 50 |
| RPL | merged into Reliance, 2009 | Nifty 50 |
| STER | merged into Sesa Goa (now Vedanta), 2013 | Nifty 50 |
| RANBAXY | merged into Sun Pharma, 2015 | Nifty 50 |
| CAIRN | merged into Vedanta, 2017 | Nifty 50, Next 50 |
| IDFC | merged into IDFC First Bank, 2024 | Nifty 50, Next 50 |
| RELCAPITAL | insolvency, delisted | Nifty 50, Next 50 |
| JPASSOCIAT | insolvency | Nifty 50, Next 50 |
| TATAMTRDVR | Tata Motors "DVR" shares, cancelled 2024 | Nifty 50 |
| INGVYSYABK | merged into Kotak Mahindra Bank, 2015 | Next 50 |
| MINDTREE | merged into LTIMindtree, 2022 | Next 50 |
| GSKCONS | merged into Hindustan Unilever, 2020 | Next 50 |
| ABIRLANUVO | merged into Grasim, 2017 | Next 50 |
| RNRL | merged into Reliance Power, 2010 | Next 50 |
| PATNI | delisted, 2012 | Next 50 |
| CORPBANK, ANDHRABANK, SYNDIBANK, VIJAYABANK | public-sector bank mergers, 2019–2020 | Next 50 |
| IBREALEST | merged, 2025 | Next 50 |
| PEL | merged into Piramal Finance (new listing, PIRAMALFIN), 2025 | Next 50 |
| MOSERBAER, NIRMA, PUNJLLOYD | delisted or suspended | Next 50 |

Most of these left the indices early, and several were big losers on the way out (Satyam, Reliance Capital, Jaiprakash, the merged PSU banks). Leaving them out tends to make a strategy look **better** than it really was. The research must report how many index-member stock-days are missing because of this, and test whether the result survives it.

**Renamed companies are fine.** The list uses today's symbol, and Kite's history follows the company across the rename. For example: ZOMATO is now ETERNAL, LTI/LTIM is now LTM, TATAMOTORS is now TMPV, MCDOWELL-N is now UNITDSPR, INFRATEL is now INDUSTOWER, SRTRANSFIN is now SHRIRAMFIN, CADILAHC is now ZYDUSLIFE, SESAGOA/SSLT is now VEDL, ICICIPRULI is now ICICILIFE, and GMRINFRA is now GMRAIRPORT. The membership file keeps both the old and the new symbol.

**Prices are adjusted.** Kite adjusts old prices for splits and bonuses. Paper Trader will check for jumps around corporate actions, and spot-check against a second source, before using the data.

---

## Before you start

If you already set up the 1-minute download, you're ready: same Kite Connect app, same Python environment. If not, follow "Before you start" in `README.md`: a paid Kite Connect app (check the current price yourself; paying is your decision), Python 3, and `zip`.

---

## Running it (copy these lines into Terminal one at a time)

Unzip `kite_download_daily.zip` into the same `kite_download` folder you used before (or any folder), then:

```bash
# 1. Go to the folder (change the path if you unzipped it somewhere else)
cd ~/Downloads/kite_download

# 2. First time only: make a private Python environment and install the two libraries.
#    If you did this for the 1-minute download, just run the "source" line.
python3 -m venv .venv
source .venv/bin/activate
pip install kiteconnect pandas

# 3. Optional: see the plan (symbols, number of requests, time estimate). No login needed.
python3 kite_download_daily.py --plan

# 4. Run it
python3 kite_download_daily.py
```

Login works exactly like the 1-minute script. It asks for your API key and secret (typing is hidden), opens the Kite login page, and asks you to paste the whole `https://127.0.0.1/?...request_token=...` address from the browser. Do that promptly, because the token works once and expires within minutes.

---

## How long it takes

- 222 symbols × 5 requests = **1,110 requests**.
- The script waits at least 0.35 seconds between requests to stay under Kite's limit of 3 per second. That's about **6.5 minutes** of waiting alone.
- Adding Kite's response time, expect roughly **13–23 minutes** in total.
- `kite_daily/` will be roughly **50–60 MB**, or about **15–20 MB zipped**. These are estimates.

**If something goes wrong** (Wi-Fi drops, the Mac sleeps, you press Ctrl-C), run the same command again. Finished pieces are kept in `kite_daily_parts/` and aren't downloaded twice. You'll have to log in again. A failing or missing symbol doesn't stop the run.

---

## Sending it back

When the summary prints, run this from the same folder:

```bash
zip -r kite_daily.zip kite_daily
```

Then **drag `kite_daily.zip` into the chat** with Paper Trader. It contains only price CSVs and `download_log.csv`: no keys, no tokens, no account details. Don't send `kite_daily_parts/` (a cache) or `.venv/`.

---

## Files

| File | What it is |
|---|---|
| `kite_download_daily.py` | The daily download script. Credentials are read only while it runs and never saved. |
| `symbols_daily.txt` | The 222 symbols to download. You can edit it. |
| `README_daily.md` | This guide. |
