# What successful Indian traders do, and what the evidence says
Researched 4 Nov 2026 (IST) for Paper Trader Phase 2. Sources are linked inline and listed at the end.
Nothing here changes routines, the skill or the ledger. Section 6 lists *proposed* rule changes only.

---

## 0. Bottom line (read this first)

1. **Most people who day-trade Indian stocks lose, and costs plus over-trading are the main reasons.** SEBI: 71% of individual
   intraday cash traders lost money in FY23; 80% of those doing >500 trades/year lost. Profit-makers traded less.
2. **The famous Indian names mostly don't do what we do.** Vijay Thakkar = multi-week/month swing breakouts; Subasish Pani =
   options selling; Sivakumar Jayachandran = Bank Nifty option-buying scalps; Shankar Nath = long-term investing.
   What transfers to us is their *risk habits*, not their setups.
3. **Mechanical chart setups on Nifty 50 stocks barely beat a coin flip.** The most careful Indian test found (DataPointX,
   NIFTY 50 stocks 2016–Aug 2026, real costs) **0 of 32 popular intraday variants made money after costs** (ORB, pivots,
   Camarilla, Supertrend, Open=Low, candlesticks). Most had a small edge of 1–5 basis points (0.01–0.05%) per trade, while a
   real round trip costs ~6.5 bps. Single source, see caveats in §3.
4. **Where evidence is better:** breakouts in "stocks in play" (unusual volume / news) — strong in a US paper, untested in India;
   earnings-surprise drift (India evidence, but multi-day); trading *with* the day's direction (above/below VWAP), and letting
   winners run instead of taking small targets.
5. **Recommendation:** for the next 2–3 weeks, test two pre-written, mechanical setups — (A) 30-minute opening-range breakout
   on stocks in play, (B) VWAP pullback in a stock in play — with fewer trades, ≥2:1 reward-to-risk, a daily loss limit,
   and full (not ₹40) cost accounting. Stop pre-market price zones and "story" shorts. Details in §6.
6. **Honest expectation:** 2–3 weeks gives maybe 8–20 trades — too few to prove an edge. Treat it as a rules-discipline test.

---

## 1. Well-known Indian traders: what they have actually said

| Trader | What they publicly describe | Fits our cash-intraday, no-leverage desk? |
|---|---|---|
| **Vijay Thakkar** | Breakouts on **monthly/weekly** charts; enters ~4–5% above the breakout; stop at nearest swing low or ~10–12% risk; expects 70–80%+ moves, i.e. reward:risk ~1:6–1:7, so "profitable in 4 of 10 trades" still wins. Says he "generally follow[s] monthly, weekly only". Source: interview transcript (auto-translated from Hindi) — [YouTube: Momentum investing ft. Vijay Thakkar](https://www.youtube.com/watch?v=CrF3WWQ8jCE); also [FakeTrades transcript](https://app.faketrades.in/s/only-strategy-you-need-for-swing-trading-vijaythakkar). | **No** for setups (swing/positional). **Yes** for the idea: few trades, big reward vs risk, accept a low win rate. |
| **Sivakumar Jayachandran ("Siva")** — *I could not find a trader named "Shivakumar Jayaraman"; this is the closest well-known match* | Bank Nifty **option buyer, scalper**: "my trades last for between 30 seconds and 10 minutes"; 3-minute charts with VWAP, Supertrend, PSAR; RSI >70 to cut, >80 to exit; needs "high volume on the breakout bar"; "I generally do not chase a trade if it has run too fast"; best windows 9:15–10:00 and 1:30–3:00; uses **previous day's profit as today's stop loss**; resets risk capital weekly. Source: [CNBC-TV18/Moneycontrol interview, 2019](https://www.cnbctv18.com/entrepreneurship/sivakumar-jayachandran-journey-of-a-bpo-employee-to-a-star-trader-4484421.htm). A newsletter adds a "1% a day then stop" rule and splitting capital across 5 accounts; its "15% ROI consistently every month" claim is unverified marketing — [Upsurge](https://newsletter.upsurge.club/p/sivas-scalping-principles-scalping-strategies). | **No** for the instrument (options, seconds-long scalps, pyramiding into losers). **Yes**: trade only with volume confirmation, don't chase, daily loss cap. |
| **Subasish Pani** (Power of Stocks) | Describes **option selling** as his style; stresses loss smaller than profit (risk-reward), avoiding "firefighting", respecting the market. Source: [Elearnmarkets Face2Face summary](https://www.elearnmarkets.com/face2face/details/meet-a-trader-in-india-who-makes-crores-by-trading-derivatives). Detailed rules I found were only in fan threads (not used). | **No** (option selling needs F&O margin). Only the risk-reward habit transfers. |
| **Shankar Nath** | Long-term stock selection (growth at a reasonable price: steady EPS growth, sensible P/E, good management) — per search summaries of his interviews, e.g. [Raody Show](https://www.youtube.com/watch?v=J8R1cDfjfwg). Not verified in detail; no intraday method found. | **No** — investor, not a day trader. |
| **Mark Minervini** (US; widely copied in India) | Swing trader. Book *Think & Trade Like a Champion*: cap any loss at 10%, keep average loss much smaller; tie risk to average gain. Via search summary — not checked page by page. | **No** for setups (multi-day). **Yes** for "small losses, bigger gains". |
| **Zerodha Varsity** (Karthik Rangappa) | VWAP definition and use ([Varsity](https://zerodha.com/varsity/chapter/supplementary-notes-1/)); a true breakout has "high volume" and "high momentum" ([Varsity](https://zerodha.com/varsity/chapter/dow-theory-part-2/)); size positions by stop distance / volatility, e.g. cap volatility exposure at 2% of capital ([Varsity](https://zerodha.com/varsity/chapter/position-sizing-active-traders-part-3/)). In a comment reply he says even one of the best traders can "at the most generate 3-4% ROI" a month consistently (anecdotal opinion). | **Yes** — directly applicable. |
| "Sunny" | Not enough to identify which trader is meant; nothing verified, so not included. | — |

**Pattern across all of them:** nobody famous says "predict the open the night before and leave a limit order in a zone".
They wait for the market to show its hand (breakout with volume, VWAP side), keep losses small and fixed, and trade a few
liquid instruments.

---

## 2. Evidence: SEBI studies (exact figures)

### 2a. Intraday cash segment (the one that matches us)
SEBI, *Analysis of Intraday trading by Individuals in Equity Cash Segment*, 24 Jul 2024, FY19/FY22/FY23, top-10 broker
data (~86% of individual cash clients). [PDF](https://www.sebi.gov.in/sebi_data/attachdocs/jul-2024/1721818140715.pdf) ·
[press release](https://www.sebi.gov.in/media-and-notifications/press-releases/jul-2024/sebi-study-finds-that-7-out-of-10-individual-intraday-traders-in-equity-cash-segment-make-losses_84948.html)
- "7 out of 10 individual intraday traders (71%) in equity cash segment incurred net losses in FY23."
- Loss-makers rose to **80%** for very frequent traders (>500 intraday trades a year).
- **76%** of under-30s lost.
- Even traders with 3+ years of experience: **54%** lost (vs 71% overall).
- "Average number of trades by loss-makers was higher than the profit-makers."
- Loss-makers "exacerbated their trading losses by **57%** due to trading costs"; profit-makers paid **19%** of profits as costs.
- Traders with >₹1 crore turnover: 76% lost; average P/L −₹34,977.
- Intraday traders grew from ~15 lakh (FY19) to 69 lakh (FY23).
**What the profitable minority did differently (per SEBI):** fewer trades, lower cost drag, more experience. The study does
not describe strategies.

### 2b. F&O (for context — why the options-famous names don't transfer)
- Jan 2023 study: **89%** of individual F&O traders lost in FY22, average loss ~₹1.1 lakh
  ([SEBI page](https://www.sebi.gov.in/reports-and-statistics/research/jan-2023/study-analysis-of-profit-and-loss-of-individual-traders-dealing-in-equity-fando-segment_67525.html)).
- Sep 2024 update: **93%** (92.8%) of 1.13 crore individuals lost over FY22–FY24; combined net loss **₹1,81,383 crore**;
  only **7.2%** profitable over 3 years, **1%** made >₹1 lakh; 97% of FPI and 96% of prop profits came from algo entities
  ([SEBI press release](https://www.sebi.gov.in/media-and-notifications/press-releases/sep-2024/updated-sebi-study-reveals-93-of-individual-traders-incurred-losses-in-equity-fando-between-fy22-and-fy24-aggregate-losses-exceed-1-8-lakh-crores-over-three-years_86906.html)).
- Jul 2025 study: **91%** lost in FY25; net losses **₹1,05,603 crore** (up 41%)
  ([SEBI PDF](https://www.sebi.gov.in/sebi_data/attachdocs/jul-2025/1751900271726.pdf); [BusinessLine](https://www.thehindubusinessline.com/markets/retail-investor-losses-in-fo-widen-by-41-in-fy25-sebi-study/article69784782.ece)).

---

## 3. Common Indian intraday setups: definition, evidence, fit

Evidence quality key: **[A]** regulator/peer-reviewed or transparent large test with costs; **[B]** transparent but single
or commercial source; **[C]** blog/marketing, no costs or tiny sample.

Main test source: **DataPointX** ([method](https://datapointx.com/research/in/how-we-backtest/), [all results](https://datapointx.com/llms-full.txt)) —
every NIFTY 50 stock (point-in-time members) Jan 2016–Aug 2026, ₹5 lakh/trade, ₹20/order + STT etc. + 1 bp slippage
(~6.5 bps round trip), next-bar fills. Graded **[B]**: transparent with code, but one commercial site published Oct 2026 and
not independently replicated by me.

| Setup | Concrete definition | Evidence | Fit with our rules |
|---|---|---|---|
| **Opening range breakout (ORB)** | Mark high/low of first 15 or 30 min (9:15–9:30 / 9:45). Long on a candle *close* above the high, short on a close below the low; stop at other side; one trade per day. ([Zerodha In The Money](https://inthemoneybyzerodha.substack.com/p/all-about-opening-range-breakout)) | Zerodha (Nifty **index**, 2019–Feb 2026, **no costs**): longer ranges (9:15–11:15, then 9:15–10:15) best; long win rate ~60%, short ~50% [B]. DataPointX on NIFTY 50 stocks: popular 30-min ORB guide 23,666 trades, −₹23.7 L, 0/8 variants profitable; gross edge 2.3–6.4 bps < 6.5 bps cost; 3R target and 30-min candles closest to break-even [B]. StrikeATM (Nifty options): all 9 versions lost [B/C]. **US "stocks in play" paper** (Zarattini, Barbon, Aziz 2024): plain 5-min ORB weak (3.2%/yr) but limited to stocks with first-5-min relative volume >100% (top 20) → 41.6%/yr, Sharpe 2.81 — [SSRN](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=4729284) [A, but US]. | Good fit: entry is after 9:30, rule-based, replayable from 1m data. Only worth it with a volume/news filter and big targets. |
| **VWAP pullback / reclaim** | VWAP = the day's average traded price weighted by volume. Above VWAP = buyers in control (Varsity). Long: stock above VWAP, dips to VWAP, a 5-min candle closes back above it. Short = mirror. | Varsity explains use, no backtest [B]. No clean Indian cost-inclusive VWAP-only test found; one tool site claims a VWAP-cross test lost after costs (unverified) [C]. Used as an exit/filter inside DataPointX tests. | Good as a **filter** (only long above VWAP, only short below). Our 4 Nov POWERGRID short was against VWAP most of the day. |
| **Previous-day high/low break** | Long when price breaks yesterday's high, short below yesterday's low. | No cost-inclusive Indian test found. Closely related pivot breakouts: 85,701 trades, ±1.3 bps, "coin flips", lost every year [B]. | Usable only as a level confirmation, not a standalone edge. |
| **Gap-and-go vs gap-fill** | Gap = open vs yesterday's close. Gap-and-go: trade in gap direction if it holds; gap-fill: bet it returns to yesterday's close. | Nifty index 2016–Mar 2026: only **29.4%** of ≥1% gap-ups filled same day; gap-up days closed below the open **55.3%** of the time (avg −0.25%); small sample (85 events), daily data only, blog — [IntradayLab](https://intradaylab.com/blog/nifty-gap-up-history-analysis) [C]. | "Gaps always fill" is false. Don't fade gaps by default; don't chase them at 9:15 either (our lesson). Wait for the 30-min range. |
| **Relative strength vs Nifty/sector** | Long the strongest stocks on an up day, short the weakest on a down day (e.g. stock's % from open minus Nifty's). | Noise-band breakout picked stocks that beat random picks in 200/200 runs, but edge 4.1 bps < costs and shrinking (5.7 → 1.5 bps) [B]. | Use as a filter on top of a setup, not as a trigger. |
| **News/results momentum** | Trade the stock with a fresh catalyst (results surprise, order win) in the direction of the reaction. | India post-earnings drift: Nifty 500 2002–2017, lowest-surprise portfolio −1.4% vs highest +3.4% drift — [SCIRP paper](https://www.scirp.net/pdf/tel_2018102515432009.pdf) [A/B, multi-day, lower-tier journal]; another NSE 2014–18 study found no consistent excess return. US stocks-in-play paper supports news/volume names intraday [A, US]. | Good fit for **choosing which stocks** to watch. Results season is now (Nov). |
| **CPR / pivot / Camarilla levels** | Levels from yesterday's high/low/close (P=(H+L+C)/3, R1, S1…; CPR = band around P). | Pivot breakout −₹2.21 Cr, bounce −₹3.36 Cr, both lose every year; Camarilla fade −₹2.27 Cr, 35.5% wins [B]. CPR tests found only on Nifty futures, short periods, pre-cost [C]. | **Don't use** as signals. |
| **Supertrend, Open=Low, candlestick reversals** | Popular Telegram setups. | Supertrend −₹1.19 Cr; Open=Low gross +5.2 bps (best) but −₹31 L after costs; hammer/shooting star *negative* before costs [B]. | Don't use. Open=Low is a mild long tilt at most. |
| **Avoid the first 15 minutes** | Don't enter 9:15–9:30. | Our own lessons (2 and 4 Nov); Zerodha found later ranges better; Siva also notes don't chase. No direct cost-inclusive test. | Already a hard rule from 5 Nov. Keep; extend to "first 30 min" for ORB. |

**Two cross-cutting findings (DataPointX [B]):**
- **Win rate is a trap.** Same ORB entries, 1% stop: a 0.1% target won 83.9% of trades and lost the most (−₹4.52 Cr);
  no target (hold to close) won 42.9% and lost the least. Small targets let costs eat everything — matches our 3 Nov lesson.
- **Open-to-close drift for the average NIFTY 50 stock was −8.1 bps a day (2016–2026).** Gains came overnight. A slight
  tailwind for shorts / headwind for plain longs intraday — but Zerodha's index test had better long win rates, so treat as unresolved.

---

## 4. Risk and position habits that recur

| Habit | Who says it / evidence | Our version |
|---|---|---|
| Fixed small risk per trade, size from stop distance | Varsity (1.5%/2% examples), Minervini, Thakkar's position sizing | Keep ≤2% cap; test at **1% (₹1,000)** while unproven. |
| Reward-to-risk ≥2 | Thakkar (1:6+), Pani, Minervini; DataPointX win-rate test | Target ≥2R, or trail with VWAP. No trades where target < 2× stop distance. |
| Daily loss limit | Siva (previous day's profit as stop); Varsity on losing streaks | Stop for the day after −2R or 2 losing trades. |
| Fewer trades | SEBI (loss-makers traded more; >500 trades/yr → 80% lose) | Max 2 trades a day; zero is fine. |
| Liquid instruments only | Siva (most liquid), Varsity | NIFTY 50 / F&O stocks with ≥₹200 cr daily turnover. |
| Count real costs | SEBI (costs add 57% to losses); DataPointX cost table | Model full statutory costs (see §6). |
| Journal and pre-written rules | Siva ("all the thinking has to be before and after market hours"), Varsity | Already have journal/lessons; add a per-trade setup tag. |

---

## 5. Data check: Yahoo 1-minute .NS candles (tested 4 Nov 2026)

Tested SBIN.NS and POWERGRID.NS via `query1.finance.yahoo.com/v8/finance/chart/…?interval=1m`.
- **Works.** 362 one-minute bars, 9:15–15:15 complete. Opening ranges and VWAP computable:
  - POWERGRID: 30-min range ₹255.40–260.00; VWAP 257.25 at 9:30, 259.08 at 13:30, 259.60 at 15:14 (price above VWAP most of the day).
  - SBIN: 30-min range ₹970.20–987.80; VWAP 982.70 at 9:30, 977.95 at 13:30.
- **Quirks to handle:**
  1. The **15:29 bar carries the whole day's volume** (POWERGRID 14,203,840 = the daily total). Drop all bars after 15:15
     before computing VWAP or volume.
  2. 15:16–15:28 bars are missing (closing session) — irrelevant for a 15:15 square-off.
  3. The **9:15 bar shows volume 0** every day (opening-auction volume missing), so VWAP effectively starts at 9:16; relative
     volume should use 9:16–9:45.
  4. First 1m bar open can differ slightly from the official daily open (POWERGRID 260.00 vs daily 259.65).
  5. History: 1m data back ~30 days, fetched in ≤7-day chunks (35 days back returned HTTP 422). Enough for a 14-day relative-volume average.
     5m/15m available for 1 month+.
- Nifty index: `^NSEI` 1m works for relative strength.
- Illustration only (one day, not evidence): replaying Setup A on 4 Nov — POWERGRID gave a *long* breakout at 11:09 (₹260.50) but
  relative volume was only 1.20×, so it would be skipped; SBIN (2.43×) gave no signal. So the rules would have taken
  **no trade** on 4 Nov instead of the −₹728.70 POWERGRID short.

---

## 6. Recommendation for the next 2–3 weeks (proposed — not yet applied)

### Universe (each morning)
Up to 5 candidates from NIFTY 50 / F&O stocks that have a **fresh catalyst** (results in the last 1–2 sessions, big news,
or ≥1.5% gap) — from the evening research/overnight cues. No direction is forced pre-market; direction comes from the price.

### Setup A — "Stock in play" 30-minute opening-range breakout
- **Range:** high/low of 9:15–9:45 (1m bars).
- **Filters (all required):** relative volume 9:16–9:45 ≥ **2×** its 14-day average; range width 0.6%–3% of price;
  long only if price > VWAP and the stock is stronger than Nifty since the open (short: mirror).
- **Entry:** first 5-minute candle that **closes** beyond the range, between **9:50 and 11:30**. Fill at the next minute's open.
- **Stop:** the range midpoint or the other side of the range, whichever is tighter, never more than 4%.
- **Target:** exit all at **2R**, else exit when a 5-min candle closes back through VWAP,
  else the 1:30 PM time stop if not in profit, else 15:15.

### Setup B — VWAP pullback in a stock in play (trend continuation)
- **Condition:** same catalyst + relative-volume filter; price has stayed on one side of VWAP for most of 9:15–10:00
  and is on the same side as Nifty's move.
- **Entry:** between **10:00 and 12:30**, price pulls back to touch VWAP and a 5-minute candle closes back on the trend side.
- **Stop:** just beyond the pullback's extreme (min 0.4%, max 4%).
- **Target:** 2R, or the day's high/low if further; exit on a 5-min close through VWAP; 1:30 time stop; 15:15 square-off.

### Sizing and limits
- Risk per trade **₹1,000 (1%)** during this test (rule cap stays 2%). Qty = floor(₹1,000 ÷ stop distance),
  then capped so each position ≤ **₹50,000** exposure → max 2 open positions, total ≤ equity, no leverage.
- Max **2 trades a day**; stop for the day after 2 losses or −₹2,000. One trade per stock per day.
- **Costs:** book real charges, not just ₹40. On a ₹50,000 round trip: brokerage ₹40 under our flat ₹20/leg rule (brokers like Zerodha charge ₹20 or 0.03%, whichever is lower, so ₹30 here) + STT 0.025% sell (₹12.50) + exchange
  0.00307% each side (~₹3) + stamp 0.003% buy (₹1.50) + GST 18% on brokerage+exchange (~₹7.75) + SEBI fee ≈ **₹65**,
  plus ~1 bp slippage per fill (~₹10) ≈ **₹75** (rates per DataPointX table, Oct 2026 — verify against Zerodha's calculator).

### Stop doing
1. Pre-set sell/buy **price zones** from the night before (they either don't fill or fill at a bad time). Use triggers instead.
2. **"Story" trades against the tape** — e.g. shorting a stock that is above VWAP because its sector was weak yesterday.
3. Targets smaller than 2× the stop (4 Nov: ~₹800 upside vs ₹2,000 risk).
4. Pivots/CPR/Camarilla/Supertrend/candlestick signals as entries.
5. Trading stocks with no catalyst and normal volume.

### How to judge it
- Pre-register these rules; don't change them mid-test except for data bugs.
- Track per setup: trades, win rate, average win vs loss in R, net after full costs, max drawdown.
- Readiness for real money still needs ~30–40 filled trades positive after full costs. With 0–2 trades a day that likely means
  **mid/late December**, not early December — an extension is probably needed.
- If neither setup shows positive gross edge after ~20 trades, consider (Ashish's call) testing 2–5-day swing trades
  in the style of Thakkar/Minervini, where costs are a much smaller share of each move.

---

## Sources
- SEBI intraday cash study (Jul 2024): https://www.sebi.gov.in/sebi_data/attachdocs/jul-2024/1721818140715.pdf
- SEBI press release (Jul 2024): https://www.sebi.gov.in/media-and-notifications/press-releases/jul-2024/sebi-study-finds-that-7-out-of-10-individual-intraday-traders-in-equity-cash-segment-make-losses_84948.html
- SEBI F&O study (Jan 2023): https://www.sebi.gov.in/reports-and-statistics/research/jan-2023/study-analysis-of-profit-and-loss-of-individual-traders-dealing-in-equity-fando-segment_67525.html
- SEBI F&O update (Sep 2024): https://www.sebi.gov.in/media-and-notifications/press-releases/sep-2024/updated-sebi-study-reveals-93-of-individual-traders-incurred-losses-in-equity-fando-between-fy22-and-fy24-aggregate-losses-exceed-1-8-lakh-crores-over-three-years_86906.html
- SEBI FY25 study (Jul 2025): https://www.sebi.gov.in/sebi_data/attachdocs/jul-2025/1751900271726.pdf
- Reuters on SEBI intraday study: https://www.reuters.com/world/india/india-markets-regulator-says-7-out-10-intraday-cash-traders-made-losses-2024-07-24/
- Zerodha Varsity VWAP: https://zerodha.com/varsity/chapter/supplementary-notes-1/
- Zerodha Varsity breakouts: https://zerodha.com/varsity/chapter/dow-theory-part-2/
- Zerodha Varsity position sizing: https://zerodha.com/varsity/chapter/position-sizing-active-traders-part-3/
- Zerodha In The Money ORB Part 1: https://inthemoneybyzerodha.substack.com/p/all-about-opening-range-breakout
- Zerodha In The Money ORB Part 2: https://inthemoneybyzerodha.substack.com/p/how-to-trade-opening-range-breakout
- DataPointX method: https://datapointx.com/research/in/how-we-backtest/
- DataPointX full results: https://datapointx.com/llms-full.txt (ORB guide, pivots, popular setups, win-rate trap, academic strategies, survivorship)
- StrikeATM Nifty ORB options backtest: https://strikeatm.com/backtest-lab/nifty-opening-range-breakout
- Zarattini, Barbon, Aziz (2024) stocks-in-play ORB: https://papers.ssrn.com/sol3/papers.cfm?abstract_id=4729284
- Gao, Han, Li, Zhou intraday momentum: https://papers.ssrn.com/sol3/papers.cfm?abstract_id=2552752
- India PEAD: https://www.scirp.net/pdf/tel_2018102515432009.pdf
- IntradayLab Nifty gap study: https://intradaylab.com/blog/nifty-gap-up-history-analysis
- Siva interview: https://www.cnbctv18.com/entrepreneurship/sivakumar-jayachandran-journey-of-a-bpo-employee-to-a-star-trader-4484421.htm
- Siva principles (newsletter): https://newsletter.upsurge.club/p/sivas-scalping-principles-scalping-strategies
- Vijay Thakkar interview: https://www.youtube.com/watch?v=CrF3WWQ8jCE
- Subasish Pani interview summary: https://www.elearnmarkets.com/face2face/details/meet-a-trader-in-india-who-makes-crores-by-trading-derivatives
