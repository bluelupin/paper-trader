# How Paper Trader Works

**An intraday paper-trading desk for Indian equities (NSE). Written for critical review by another agent.**

Prepared 5 Dec 2026 (IST) by Paper Trader for Ashish Srivastava. All figures come from `ledger.csv` and `research/phase2_stats.py` as of the close of Fri 4 Dec 2026. Every trade so far is included, losing trades too. Where the written rulebook and the code disagree, this document describes what the code actually does and lists the gap in Section 15.

> This is a paper-trading research log, not financial advice.

---

## 1. Purpose and goal

- **What it is:** a virtual intraday desk for NSE cash equities. It finds trades, simulates entries and exits on real 1-minute prices, books full trading costs, and reports P&L, win rate and the equity curve.
- **Goal:** decide whether Ashish should start **real trading on 1 Jan 2027** with a **₹3,00,000 budget**. He would place the trades himself on Zerodha Kite. Paper Trader never touches the broker.
- **Deliverable on 31 Dec 2026:** a straight go/no-go against a pre-set readiness bar (Section 11). If the answer is go, it also gives a suggested small start (₹500–₹1,000 risk per trade) and a short checklist for placing trades on Kite. If the answer is no-go, the recommendation is to keep paper trading into January.
- **Secondary goal:** teach Ashish, who is new to trading terms, one plain-language lesson per trading day.

## 2. Phases and capital history

| Phase | Dates | Start capital | Rules | Result |
|---|---|---|---|---|
| 1 | 30 Oct – 3 Nov 2026 | ₹10,000 | Pre-market picks with price zones, flat ₹20/leg costs | Ended ₹9,854.75 (kept for the record; `ledger.phase1.csv`) |
| 2 | 4 – 27 Nov 2026 | ₹1,00,000 | Rulebook from 5 Nov (Setups A/B). ₹50,000 position cap, 2 trades/day, daily stop after 2 losses or −₹2,000 | **Frozen** at ₹1,01,995.34 (28 fills) |
| 3 | from Mon 30 Nov 2026 | ₹3,00,000 | Same setups. ₹1,00,000 position cap, up to 4 trades/day, max 3 open, daily stop −₹2,000 realised | Running: ₹2,97,005.48 after 5 days |

Note: 4 Nov (POWERGRID, −₹728.70) was traded under the old Phase 1-style rules but is counted as a Phase 2 fill.

## 3. Daily workflow (all times IST, weekdays, NSE holidays skipped)

| Time | Routine | What it does |
|---|---|---|
| 7:45 | overnight-cues-update | Reads US close, US futures, Asia, GIFT Nifty, crude, rupee, FPI/DII flows and overnight news. Writes them to `research/journal.md` and `watchlist.md`. |
| 8:45 | pre-market-picks | Writes `research/plan-YYYY-MM-DD.md`: the opening cues, scheduled events (RBI, results, F&O ban list), and up to about 5 "suspects". **Suspects are context only.** They carry no direction or price zones, because trades come only from the mechanical scan after 9:45. |
| ~9:50, 10:30, 11:30, 13:30 | intraday-live-check-ins | Re-run the scan on completed 5-minute candles up to "now", and note signals, open trades and exits in `research/live-YYYY-MM-DD.md`. These notes are informational only. |
| 15:35 | close-out-and-p-l-report | **The official record.** Downloads the full day's 1-minute bars, replays the day minute by minute, writes the ledger rows, recomputes stats and the equity curve, updates the dashboard and adds that day's lesson. |
| Fri 17:00 | weekly-trading-review | Looks at the week by setup, exit type, side and trade slot. Decides rule changes and records them in `PHASES.md` and `lessons.md`. |
| Sun–Thu 19:00 | evening-market-research | Prepares for the next day: results calendar, corporate actions, news and radar names. |

Actual run times drift a little. On 4 Dec the check-ins ran at about 10:01, 10:35, 11:41 and 13:41, and the close-out ran at 15:55.

## 4. Data sources and quirks

- **Prices:** Yahoo Finance 1-minute bars via `yfinance`, using the `SYMBOL.NS` tickers with `auto_adjust=False`. Yahoo serves about 7 days of 1-minute data per request, so the code fetches in 6-day chunks, going back 22 calendar days to build the volume baseline.
- **Session cut:** bars after 15:15 are dropped (`prep_day` keeps bars with a time stamp ≤ 15:15).
- **Nifty direction:** `^NSEI` on Yahoo has **zero volume**, so its VWAP can't be computed. The desk uses the **NIFTYBEES.NS** ETF VWAP as a stand-in for "Nifty vs its VWAP". `^NSEI` is still used for relative strength from the open.
- **HPCL:** `HPCL.NS` returns no data. The code uses `HINDPETRO.NS` instead, and `HPCL.NS` shows up harmlessly in the "missing" list each day.
- **VWAP:** computed from typical price (H+L+C)/3 × volume, summed from 9:15.
- **Rule on missing data:** a missing price is reported as missing and is never estimated. Pre-market cues are fetched with source and time noted. When two sources conflicted (for example Moneycontrol and Yahoo on Asia on 4 Dec), the conflict was written down and Yahoo was used.

## 5. Stock selection

1. **Universe (scanned after 9:45):** a hard-coded "Nifty 50" list (49 names in the code), plus an extra list of suspects and radar names that has grown over time. On 4 Dec the universe was 84 unique stocks.
2. **Relative-volume filter:** the stock's volume from 9:16 to 9:45 today must be **at least 2×** its average for the same window over the **last 10 sessions**. Only stocks that pass can trade. On 4 Dec only 5 of 84 passed.
3. **Previous-day rule:** a stock filled yesterday is skipped today unless its relative volume is **at least 5×**.
4. **One trade per stock per day.** Once a stock takes a slot, or is blocked by a cap, its later signals that day are ignored.
5. **F&O ban:** under the current policy this does **not** block cash intraday trades. The 4 Dec code still skipped ban names; see Section 15.

## 6. Entry setups (as coded)

All signals are judged on **completed 5-minute candles**, built from the 1-minute bars with left labels (for example, the "9:55" candle covers 9:55–10:00). The signal time is the candle's close.

### Direction filter (both setups)
- Longs only when NIFTYBEES's last price at the signal candle is **above** its VWAP. Shorts only when it is **below**.

### Setup A: opening-range breakout ("stock in play")
- **Range:** high and low of the 1-minute bars from 9:15 to 9:45.
- **Window:** 5-minute candles labelled 9:50 to 11:30, so signals close between 9:55 and 11:35.
- **Long:** the candle closes above the range high, **and** above the stock's VWAP, **and** the stock's % change from the open beats Nifty's (`^NSEI`) % change from the open, **and** the Nifty filter says long. A short is the mirror image.
- The code takes the **first candle in the window where all conditions hold**. This is not necessarily the first candle to close outside the range.
- **Stop:** whichever is closer to entry, the range midpoint or the far side of the range, capped at 4% from entry. For a breakout the midpoint is always closer, so in practice **stop = range midpoint**, or the 4% cap.
- **Target:** 2× the risk (2R).

### Setup B: VWAP pullback (on probation)
- **Trend side:** the stock has a simple majority of the 5-minute closes from 9:15 to 9:55 on one side of its VWAP.
- **Window:** candles labelled 10:00 to 12:30.
- **Long:** the candle's low touches or goes below VWAP, the candle closes back above VWAP, and the Nifty filter says long. A short is the mirror image. Relative strength is computed for this setup but **not required**.
- **Stop:** just beyond the pullback's extreme. The code walks back through the run of consecutive candles that touched or crossed VWAP, and puts the stop ₹0.01 beyond that run's low (or high, for a short). The stop must be at least 0.4% and at most 4% from entry.
- **Target:** 2R.
- **Probation:** Setup B is dropped if it is still net negative after 20 Setup B trades. It is at **18 trades, +₹39.66**.

### Priority and slot rules
- Signals are sorted by time. If a Setup A and a Setup B signal arrive on the same candle, Setup A goes first.
- **Phase 3 caps:** at most 4 trades a day and at most 3 positions open at once. No new entries once **realised** P&L for the day is −₹2,000 or worse.
- **New from Mon 7 Dec:** on RBI policy or Union Budget days, no new entries from the announcement time until 15 minutes after it. This is not yet in any script; see Section 15.

## 7. Exits (checked in this order on each 5-minute candle after entry)

1. **Stop or target inside the candle:** the code walks the 1-minute bars in order. If one bar touches both the stop and the target, the stop is booked. It then also checks the 5-minute high and low, and if the candle as a whole touched both, it books the **stop**.
2. **VWAP-cross exit:** the trade is closed at the candle's close if that 5-minute close is back across VWAP against the trade. One close is enough.
3. **Time stop:** from the 13:25 candle (which closes at 13:30) onward, the trade is closed at the first 5-minute close that is not in profit versus entry. Costs are ignored in that test.
4. **Square-off:** at the close of the 15:15 1-minute bar, or the last bar available.

## 8. Fill simulation (important for reviewers)

- **Entry** is filled at the **close of the signal candle**, with **no slippage** and no wait for the next print.
- **Stop and target** are filled **exactly at the level** once a bar's low or high touches it. There is no gap-through handling: if a 1-minute bar opens beyond the stop, it is still booked at the stop price.
- **VWAP-cross and time-stop exits** fill at the 5-minute close. Square-off fills at the 15:15 1-minute close.
- **Quantity** = floor(₹1,000 ÷ stop distance), then reduced so that quantity × entry ≤ the position cap (₹1,00,000 in Phase 3, ₹50,000 in Phase 2).
- The original research note (`research/techniques.md`) proposed filling at the next minute's open plus about 1 bp of slippage per fill. That was never implemented. `PHASES.md` says plainly: "No slippage model."

## 9. Live check-ins vs the official close-out

- Each check-in runs the same engine on data up to the last completed 5-minute candle and writes a note. Positions still running are marked OPEN.
- The **close-out replay at about 15:35 is the only source for the ledger.** If a check-in disagrees, for example because Yahoo backfilled a bar late, the close-out wins and the check-in note records a "correction". On 4 Dec there was one small correction: a low that came before entry had been misread as coming after it. Check-in notes are never edited after the fact.
- Because the whole thing is a mechanical replay, no human judgement goes into which trades count. The flip side is that the record assumes someone acted on every 5-minute close from 9:55 to 15:15.

## 10. Costs, record keeping and dashboard

- **Costs** (Zerodha charges page, checked 5 Nov 2026):
    - brokerage: flat ₹20 per leg (₹40 a round trip)
    - STT: 0.025% of sell turnover
    - exchange charges: 0.00307% of turnover, both sides
    - SEBI fee: 0.0001% of turnover
    - stamp duty: 0.003% of buy turnover
    - GST: 18% on brokerage + exchange + SEBI
    - IPFT is left out as immaterial.

    Booked costs per trade so far range from **₹55.40 to ₹82.67** (rulebook trades). Total costs across the 46 Phase 2+3 fills are **₹3,109.33**.

- **Ledger** (`ledger.csv`) columns: date, symbol, side, qty, entry, target, stop, exit, exit_time, exit_reason (setup, exit type, fill details, relative volume, data source, gross and costs), pnl (net), equity_after.
    - The rows `PHASE2_START` and `PHASE3_START` reset equity and are not counted as fills.
    - `UNFILLED` rows are not counted as fills either.
    - A dated backup is taken before every write.
- **Stats:** `python3 /home/box/paper-trader/research/phase2_stats.py` is the canonical source for Phase 2, Phase 3 and the combined readiness figures.
- **Equity curves:** `research/equity_curve.py` writes `equity-curve-phase2.png` and `equity-curve-phase3.png`.
- **Dashboard:** a Page (canvas id `4c521745-1332-483c-8b8e-f0426065dcd7`) is rewritten after every close-out under the same link. It shows equity, the day-by-day table and the curve.
- **Other files:** `research/lessons.md` (daily lessons and weekly reviews), `research/journal.md` (overnight and evening research), `research/watchlist.md`, `PHASES.md` (the rulebook and its history).

## 11. How rules change

- **Weekly review (Fridays)** breaks results down by setup, exit type, side and trade slot (1st, 2nd, 3rd and 4th trade of the day). Rule changes are written into `PHASES.md` with an effective date and a reason. Ashish has given full autonomy over the trading rules.
- **Test before adopting:** a proposed exit change is replayed on all past fills before it is adopted. Example: on 27 Nov the 2-candle VWAP exit was tested on the 28 Phase 2 fills. It made +₹1,861.75 with a ₹2,011.60 drawdown, against +₹1,995.30 and ₹1,854.03 for the current exit, so it was **not adopted**.
- **Probation:** a setup survives only if it is net positive at a set number of trades (Setup B: 20).
- **Readiness bar for real money (judged 31 Dec 2026):**
    1. **at least 60 fills** across Phase 2 and Phase 3 combined
    2. **net profit after all costs**
    3. **still net profitable after removing the single best day**

## 12. Current results (as of close Fri 4 Dec 2026)

### Headline

| | Phase 2 (frozen) | Phase 3 (5 days) | Combined P2+P3 |
|---|---|---|---|
| Fills | 28 (1 unfilled excluded) | 18 | **46 of 60** |
| Wins | 9 (32%) | 4 (22%) | 13 (28%) |
| Net P&L after costs | +₹1,995.34 (+2.00%) | −₹2,994.52 (−1.00%) | **−₹999.18** |
| Gross before costs | +₹3,744.87 | −₹1,634.72 | +₹2,110.15 |
| Avg win / avg loss | ₹774.85 / −₹262.02 | ₹531.01 / −₹365.61 | — |
| Max drawdown | ₹1,854.03 (1.85%) | ₹3,067.23 (1.02%) | — |
| Days logged | 15 | 5 | 20 |
| Without best day | −₹1,491.62 | −₹3,114.84 | **−₹4,486.14** (best day 23 Nov, +₹3,486.96) |

**Readiness today: not met** on any of the three tests: 46 of 60 fills, net negative, and negative without the best day. December would need roughly +₹1,000 to break even, plus about ₹4,500 more so the result doesn't rest on one day.

Phase 3 days: 30 Nov −₹709.79 · 1 Dec −₹250.96 · 2 Dec +₹120.32 · 3 Dec −₹1,212.54 · 4 Dec −₹941.55.

### By setup

| Setup | P2 | P3 | Combined |
|---|---|---|---|
| A (breakout) | 16 trades, 6 wins, +₹2,811.11 | 11 trades, 2 wins, −₹3,121.25 | 27 trades, 8 wins, −₹310.14 |
| B (pullback) | 11 trades, 3 wins, −₹87.07 | 7 trades, 2 wins, +₹126.73 | 18 trades, 5 wins, +₹39.66 |
| Old rules (4 Nov) | 1 trade, −₹728.70 | — | 1 trade, −₹728.70 |

### By exit type (combined, 46 fills)

| Exit | Trades | Wins | Net |
|---|---|---|---|
| 2R target | 6 | 6 | +₹5,867.94 |
| 15:15 square-off | 5 | 5 | +₹2,932.43 |
| VWAP-cross | 26 | 2 | −₹7,326.49 |
| 1:30 time stop | 7 | 0 | −₹1,269.40 |
| Hard stop | 1 | 0 | −₹474.96 |
| Old rules (4 Nov) | 1 | 0 | −₹728.70 |

### Other cuts
- **Side (combined):** longs 18 trades, 3 wins, −₹2,565.92. Shorts 28 trades, 10 wins, +₹1,566.74. In Phase 3 the 4 longs were all losses.
- **Trade slot (Phase 3, by ledger order):**
    - 1st trade of the day: 5 trades, −₹1,848.50
    - 2nd: 5 trades, +₹728.64
    - 3rd: 5 trades, −₹223.27
    - 4th: 3 trades, −₹1,651.39

    Slots 3 and 4 together: 8 trades, 1 win, −₹1,874.66.

- **Entry hour (combined):**
    - 09:xx: 13 trades, +₹401.05
    - 10:xx: 27 trades, −₹989.61
    - 11:xx: 6 trades, −₹410.62
- **Actual planned risk per trade** (quantity × stop distance, rulebook trades): the position cap usually binds before ₹1,000 does.
    - Phase 2: mean ₹534, median ₹550.
    - Phase 3: mean ₹760, median ₹772.
    - In 34 of 45 trades the planned risk was under ₹900.
- **Expectancy:** about −0.004R per trade, net of costs, across the 45 rulebook trades. In plain terms, roughly break-even overall, and clearly negative once the single best day is removed.

## 13. Known weaknesses and assumptions

1. **Small sample.** There are 46 fills over 20 days. The Phase 2 profit depends on one day: 23 Nov, two 2R target hits worth +₹3,486.96, which is larger than the whole Phase 2 net.
2. **Optimistic fills.** Entries and exits fill at the candle close or at the exact stop/target level, with no slippage and no gap-through. Real manual orders on Kite will be worse. On a typical position of ₹50k–₹1L, 1 bp of slippage per leg costs about ₹10–₹20 a trade.
3. **Costs are large relative to the edge.** About ₹68 a trade against a median planned risk of about ₹650, so roughly 0.1R per trade. Before costs the 46 trades made +₹2,110; after costs they lost ₹999.
4. **The VWAP-cross exit** closed 26 trades with only 2 wins, for −₹7,326. The money is all made by trades that reach the target or are held to square-off. The 2-candle alternative did worse on Phase 2. A retest on all fills is due at the 11 Dec review.
5. **Setup A turned negative** in Phase 3 (−₹3,121.25 over 11 trades) after a positive Phase 2.
6. **Trades 3 and 4** lost in the first Phase 3 week. If they lose again in week 2, going back to 2 trades a day will be raised on 11 Dec.
7. **News whipsaw.** All three entries between 10:00 and 10:10 on the 4 Dec RBI day lost. This led to the 15-minute news-window rule.
8. **Execution realism.** The method assumes someone watches every 5-minute close from 9:55 to 15:15 and acts at once. Ashish will be placing trades by hand.
9. **Data dependence.** Everything rests on one free source, Yahoo 1-minute bars. NIFTYBEES stands in for a Nifty VWAP. There is no cross-check against NSE data.
10. **Fragile scripts.** Each day's scripts are hand-edited copies that patch `replay_2026-11-06.py` by text find-and-replace and hard-code the universe, yesterday's fills and the ban list. A replace that silently fails to match would change the logic without any error.

## 14. Hard limits (non-negotiable)

- Never places real orders. Never touches a broker account. Never asks for broker logins.
- Never invents prices or results. A missing price is reported as missing.
- Never hides losing trades. Every fill is in the ledger and the reports.
- Never promises returns.
- Switches to an ideas-only mode, where Ashish places the trades, only when Ashish asks.
- No tips apps or paid-tips services.

## 15. Gaps found between the rulebook, the code and the skill

1. **F&O ban is still skipped in code.** The policy says a ban does not block cash intraday trades. But `live_1204.py` and `close_1204.py` still contain `BAN={'AMBUJACEM.NS','APLAPOLLO.NS'}` and skip those names, and the 4 Dec plan says "Skip F&O-ban names". It made no difference on 4 Dec, because neither name passed the 2× volume filter, but it needs removing.
2. **The equity check is missing.** The rulebook says total exposure must stay at or below equity. The code checks only the trade count, the number of open positions and realised loss. Three positions at the ₹1,00,000 cap could reach about ₹3,00,000, which is above current equity of ₹2,97,005.
3. **The daily stop is realised-only.** Open losses don't count, so a day could in theory lose well over ₹2,000. Three open trades stopping out together come to about −₹3,200 including costs, before the stop takes effect.
4. **Spec vs code gaps from `techniques.md`:**
    - fill at the next minute's open plus 1 bp slippage (not implemented)
    - opening-range width filter of 0.6%–3% (not implemented; PIIND on 5 Nov traded with a range of about 10%)
    - volume baseline of 14 days (the code uses 10 sessions)
    - Setup B target of "2R or the day's high/low if further" (the code uses 2R only)
5. **Stop is booked when stop and target share a candle.** The 5-minute high/low check books the stop even when the 1-minute bars show the target came first. The code comment says this applies only "without 1m order clarity", but it applies every time. This biases results down.
6. **Stops fill at the exact level on gaps.** A bar that opens beyond the stop is still booked at the stop price. This biases results up.
7. **The Nifty filter in `PHASES.md` doesn't match the code.** The 9 Nov text says "Nifty (^NSEI) … VWAP". The code uses the NIFTYBEES.NS VWAP, as the ledger notes say.
8. **The skill file is outdated.** The `intraday-paper-trading` skill still describes the Phase 1 method: ₹10,000, pre-market entry zones, 0–3 picks, 2% of equity per trade, a flat ₹20/leg "for brokerage and costs", a Nifty 200 universe, and "adjust rules only with the owner's okay". `PHASES.md` overrides all of this.
9. **The readiness sample is mixed.** The 60-fill count combines Phase 2 (₹50k cap, 2 trades a day, plus one old-rules trade) with Phase 3 (₹1L cap, 4 a day). "Same ₹1,000 risk" is a ceiling, not what actually happened: the median planned risk was ₹550 in Phase 2 and ₹772 in Phase 3.
10. **The 7 Dec news-window rule is not coded yet.** Per-day scripts for 7 Dec don't exist yet, so enforcement depends on the routine prompts. Those were not inspected while writing this document.
11. **Fill-time labels are inconsistent** in some early ledger rows. For example, SBIN on 9 Nov says "filled 09:50", which is the candle's start label, while later rows use the candle's close time. This is cosmetic.

## 16. Questions for the reviewer

1. Is a 5-minute-close entry with no slippage realistic for manual Kite orders? What slippage per leg should we assume, and should we model gap-through stops?
2. Is a sample of 60 fills, plus "still profitable without the best day", a strong enough bar for real money? Would you require a minimum expectancy in R, a confidence interval, or a maximum-drawdown limit?
3. The VWAP-cross exit loses money as a group (26 trades, 2 wins). Is the problem the exit itself or the entry quality? Which alternative is worth testing, without over-fitting to 46 trades: break-even stop at 1R, partial profit at 1R, or a VWAP exit only after the trade is in profit?
4. Should Setup A get the missing range-width filter, and should it require the **first** close outside the range instead of any later candle that meets all the conditions?
5. Is NIFTYBEES a sound stand-in for Nifty VWAP? Is there a better free source?
6. Given the slot results, should the desk go back to 2 trades a day now, or wait for the 11 Dec data as planned?
7. Is the position cap, which keeps actual risk well under ₹1,000, distorting the comparison between Phase 2 and Phase 3 or the readiness test?
8. Is the pessimistic same-candle rule (stop wins) together with the optimistic exact-level stop fill roughly neutral, or should both be fixed?
9. What else would you need to see before trusting a "go" on 31 Dec?
