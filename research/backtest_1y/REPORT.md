# One-year backtest: Setup A shorts (fixed-test main strategy), Kite 1-minute bars

Date: 2026-12-05 (Sat). Prepared by Paper Trader for the reviewer. Paper backtest only; not advice. **No rule, ledger, dashboard or test-bar input was changed.** `TEST_BACKTEST` (the 38 rows in `test_stats.py`) stays frozen; whether this backtest counts toward the bar is up to the reviewer (see `handshake/proposals/2026-12-05-count-1y-backtest.md`).

## Update 5 Dec 2026 (evening): full live test universe (Nifty 50 + `universe_extra.txt`)

Ashish downloaded a second Kite batch with 32 extra-universe stocks. With the original 54 files that makes 86 price files in `data/kite_1m/`. The 54 originals in the second zip are byte-identical to the first batch. `download_log.csv` now combines both batches, and `download_log_batch1.csv` / `download_log_batch2.csv` keep the two originals. The engine is frozen and no rule changed. The universe matches what `session.py --strategy a_short` scans, with one difference: the Nifty 50 part is date-correct. The three groups are:

- **(a) Nifty 50 only:** the date-correct members (the run above, re-run unchanged and byte-identical).
- **(b) Extra stocks only:** `universe_extra.txt` names that are not in that day's Nifty 50. That's 33 names up to 29 Sep 2026 (BSE counts as an extra until it joined the index on 30 Sep) and 32 after. HPCL is treated as HINDPETRO, since the file lists both; the ledger maps HPCL to HINDPETRO and Kite uses HINDPETRO.
- **(c) Full universe:** (a) + (b), 83 names a day.

Each group is its own run with its own portfolio, so caps and the previous-day rule act within that group. Run with `run.py --universe extra|full`; tables come from `report_universe.py`.

### Plain-language summary

- **The extra stocks don't rescue the setup.** Over the year, extra-stock Setup A shorts total **−15.4R at 5 bps (167 trades, −0.09R each)** uncapped, and **−11.7R (155 trades, about −₹11,000)** as a capped portfolio. That is less bad than the Nifty 50 (−32.9R), but still a loss, and still far from the +0.10R per trade the bar needs.
- **The full live universe loses more in total:** **−48.3R at 5 bps over 421 uncapped signals (−0.115R each)**, and **−34.9R over 332 capped portfolio trades, about −₹31,400 on ₹3,00,000** (−₹6,600 at 0 bps). With realism it's −50.0R and −36.6R.
- **The extra stocks' "edge" is only recent.** First half (15 Dec–11 Jun): **−15.9R** over 90 signals (−0.18R each). Second half (12 Jun–4 Dec): **+0.5R** over 77 (+0.006R each). In the last quarter (Oct–4 Dec) they made +5.6R over 31 signals (+0.18R each). The rest of the year lost.
- **That is what selection bias looks like.** `universe_extra.txt` was built in Nov–Dec 2026, partly from names that had just made big moves. A full-year test of that list has look-ahead built in: it looks best in exactly the weeks the names were picked from, and loses before that. The extra-stock result should be read as an upper bound, not an estimate.
- **The real-money bar fails for every group in both views:** the average is negative, it is negative without the best 2 days, and drawdowns run 25–59R (the limit is 8R). Only the trade count passes.
- **Nov–Dec overlap:** the 19 non-Nifty TEST_BACKTEST rows made +5.70R at 5 bps on Yahoo. Kite can price 11 of them, and those total +2.97R (vs Yahoo's +2.25R for the same 11 rows). The other 8: 5 names (DABUR, PIIND, NATCOPHARM, POLYCAB, PRESTIGE) were never in `universe_extra.txt`, and 3 give no Kite signal because of the wider 09:15 candle. On Kite, the full universe's 19 extra-stock headline rows in the same dates make +1.72R at 5 bps. So the recent extra-stock gains are real in the data; they just don't persist across the year.

### Side by side (5 bps unless marked; R = planned-risk units)

| Group | View | Trades | Win % | R 0 bps | **R 5 bps** | R 5 bps + realism | Avg R | Max DD | Without best 2 days | 1st half | 2nd half | Bar |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| (a) Nifty 50 | uncapped | 254 | 31% | −7.96 | **−32.87** | −33.43 | −0.129 | 36.35 | −39.53 | −21.80 (145) | −11.07 (109) | not met |
| (a) Nifty 50 | portfolio | 222 | 33% | −3.68 | **−25.96** | −26.77 | −0.117 | 30.13 | −32.79 | −15.93 (122) | −10.04 (100) | not met |
| (b) Extra only | uncapped | 167 | 31% | −2.74 | **−15.41** | −16.56 | −0.092 | 25.61 | −22.90 | −15.87 (90) | +0.47 (77) | not met |
| (b) Extra only | portfolio | 155 | 32% | +0.28 | **−11.67** | −12.74 | −0.075 | 25.27 | −19.16 | −12.70 (81) | +1.03 (74) | not met |
| (c) Full universe | uncapped | 421 | 31% | −10.70 | **−48.28** | −49.99 | −0.115 | 59.02 | −58.92 | −37.68 (235) | −10.60 (186) | not met |
| (c) Full universe | portfolio | 332 | 32% | −4.63 | **−34.92** | −36.62 | −0.105 | 46.66 | −43.42 | −28.38 (179) | −6.55 (153) | not met |

Portfolio rupees from ₹3,00,000 (0 / 5 bps / 5 bps + realism): (a) −₹4,445 / −₹22,221 / −₹22,920; (b) −₹429 / −₹11,025 / −₹11,743; (c) −₹6,579 / −₹31,401 / −₹32,748. In the full portfolio, the caps skipped 80 signals and the daily stop skipped 8 more. The daily stop fired on 6 days, 5 trades were sized down by the exposure cap, and 3 signals were deferred by news windows. The worst intraday P&L was −₹2,303.

The VWAP-cross exit again does the damage (full universe, uncapped, 5 bps): 184 trades for −120.0R with 6 winners. Square-offs (96, +59.7R) and 2R targets (34, +59.8R) carry all the gains. By quarter at 5 bps (full, uncapped): 2026 Q1 −23.6R, Q2 −15.2R, Q3 −12.5R, Q4 +3.6R. In the full portfolio, Q4 is +7.8R (+0.13R per trade over 59) and every other quarter is negative.

![R curve, three groups](r_curve_universe.png)

### Non-F&O names that trade to 15:29

Five extra stocks are not in F&O, so they have no closing auction and their Kite bars run to **15:29** every day, including after 3 Aug 2026 (85 of 85 days with a 15:15 bar): **WELCORP, TATACHEM, KEC, POONAWALLA, IGIL** (`data_check_session_end_extra.csv`). Square-off handles them the same way as before 3 Aug for everyone: `engine.prep_day` drops bars after 15:15 and `simulate_exit` uses the **15:15 bar's close**. The 27 F&O extra stocks end at 15:14 from 3 Aug and square off at the 15:14 close. In the extra-stock run, the 5 names produced 35 signals, and all 11 square-offs among them closed at 15:15. Either way, the square-off price is the last price at or before 15:15.

### Data checks on the 32 new stocks

- Kite vs Yahoo, Oct 15–Dec 4 overlap (691 symbol-days, 249,930 shared minutes): the close is within 0.05% on 96.5% of minutes, and all of O, H, L, C on 89.5%. The lower figure comes from the same wider Kite 09:15 candle, plus Yahoo's extra post-15:15 prints for non-F&O names. There is no label offset (96.5% at 0 vs 59–60% at ±1 minute) and no back-adjustment factor in the overlap. Window volume ratio p10/p50/p90 is 0.9998 / 1.0000 / 1.0003.
- There are no split or bonus jumps. The large overnight gaps are news days on heavy volume: TATACHEM +19.5% on 15 Sep 2026; APLAPOLLO −7% and −9% on 23 and 25 Nov; KAYNES around −10% on 14 May, 10 Aug and 16 Nov; LICI −7.6% on 4 Aug; MCX −8.6% on the 1 Feb Budget Sunday; and several stocks on 3 Feb and 8 Apr (`data_check_gaps_volume_extra.csv`).
- All 32 have complete days from 1 Dec 2025 to 4 Dec 2026. No missing or incomplete days were found in the backtest window (`missing_bars_full.csv` only lists KWIL's listing day).

### Consistency with the 19 non-Nifty TEST_BACKTEST rows (`overlap_check_full.csv`)

| Outcome | Rows |
|---|---|
| Never in `universe_extra.txt`, so no Kite data (DABUR, PIIND, NATCOPHARM, POLYCAB, PRESTIGE) | 5 |
| Exact match (ABB 16 Nov, BPCL 30 Nov, APLAPOLLO 2 Dec, KEC 30 Nov) | 4 |
| Same trade, square-off at 15:14 in Kite vs a Yahoo 15:15 bar (IOC, TATAPOWER, BPCL 2 Dec) | 3 |
| Same trade and target, target touched earlier in Kite (APLAPOLLO 23 Nov) | 1 |
| Same signal, different exit (ADANIGREEN 1 Dec, ABCAPITAL 2 Dec target vs square-off, PAYTM 2 Dec) | 3 |
| No Kite signal (BPCL 12 Nov, ABCAPITAL 1 Dec, WELCORP 2 Dec: wider 09:15 candle → different opening range) | 3 |

In the other direction, Kite's full universe adds 8 extra-stock rows in those dates. 7 are names that were not yet in the Yahoo run's universe that day: `universe_extra.txt` grew over the month, so for example LUPIN, IGIL, MANAPPURAM, ANGELONE and POONAWALLA were added later. The 8th (LICI, 5 Nov) is a signal the Yahoo run didn't find. This is the selection effect in miniature: names were added to the universe after they had moved.

## Original run (Nifty 50 only): plain-language summary

- **On a full year of Nifty 50 data, Setup A shorts lose money after realistic costs.** From 15 Dec 2025 to 4 Dec 2026 (240 sessions) the frozen engine fired **254 first Setup A shorts** (uncapped). They total **−32.9R at 5 bps per leg** (average **−0.13R** per trade, 31% winners). With no slippage they still lose (−8.0R). The realism variant (next-minute entry, gap-through stops, 1-minute ordering) is about the same: **−33.4R**.
- **With the live caps** (3 open, 4 a day, one per stock, exposure ≤ equity, −₹2,000 daily stop, news windows) the portfolio took **222 trades: −26.0R at 5 bps (−0.12R each), about −₹22,200 on ₹3,00,000** (−₹4,400 at 0 bps).
- **Both halves lose** at 5 bps: first half (15 Dec–11 Jun) −21.8R over 145 signals, second half (12 Jun–4 Dec) −11.1R over 109. Every calendar quarter of 2026 is negative at 5 bps. Only 2 of 13 months are positive (uncapped).
- **The new real-money bar fails on the backtest alone**, on 3 of 4 tests: trades 254 (pass), average −0.13R (needs ≥ +0.10R), −39.5R without the best 2 days (needs > 0), largest drawdown 36.4R (needs ≤ 8R). The portfolio view fails the same three.
- **The pattern from November repeats:** the VWAP-cross exit closes 115 of 254 trades for −74R at 5 bps (4 winners); trades that are held to 15:15 or reach the 2R target make +71R. Only 21 of 254 ever got 2R in our favour.
- **Why the 38-row TEST_BACKTEST looked positive:** half of its rows (19) were names outside the Nifty 50 (the live universe adds ~35 extra names). Those 19 made +5.7R at 5 bps; its 19 Nifty 50 rows made −0.9R. This backtest covers the Nifty 50 only, so it does **not** test the extra names the fixed test also trades. A Kite download of those names would answer that (the subscription is paid for 30 days; downloading more is Ashish's call).
- **Data:** the Kite bars agree with the cached Yahoo bars minute by minute (close within 0.05% on 98.3% of 601,577 shared minutes once Kite's back-adjustment is undone; no label offset). Three things differ and are explained below: the stocks' 15:14 last bar (NSE's closing auction since 3 Aug 2026), Kite's back-adjusted prices (TECHM ×2, ONGC, INFY, COALINDIA dividends), and a wider 09:15 opening candle in Kite.

My plain reading: on a year of data, this setup on Nifty 50 stocks does not have an edge that survives costs. The fixed test can keep running as the reviewer planned, but this backtest is evidence against it, not for it.

## Headline numbers

| View | Trades | Win rate (5 bps) | Total R 0 bps | Total R 5 bps | Avg R 5 bps | 5 bps + realism | Max DD (5 bps) | Without best 2 days (5 bps) |
|---|---|---|---|---|---|---|---|---|
| 1. Uncapped signals | 254 | 31% | −7.96 | **−32.87** | −0.129 | −33.43 | 36.35R | −39.53 |
| 2. Portfolio with caps | 222 | 33% | −3.68 | **−25.96** | −0.117 | −26.77 | 30.13R | −32.79 |

Portfolio rupees: −₹4,445 (0 bps), −₹22,221 (5 bps), −₹22,920 (5 bps + realism), starting from ₹3,00,000. The worst intraday portfolio P&L was −₹2,129. The daily stop fired on 2 days (3 trades flattened). 31 signals were skipped by the caps. 1 trade was sized down by the exposure cap. 2 signals were deferred by news windows. Without news windows the portfolio has 223 trades and −26.32R at 5 bps.

Full metrics (by month, quarter, exit reason, halves, streaks, bar tests) are in the generated section at the end. The R curve is in `r_curve.png`.

![R curve](r_curve.png)

## What exactly was run

- **Engine:** `research/engine.py` and `research/session.py` were imported, not edited. The driver `run.py` calls the same functions in the same order as `all_signals.signals_for_day` and `session.py --strategy a_short`. These are `engine.relative_volume` (09:16–09:45 volume vs the 10 prior sessions, ≥ 2x), `engine.setup_a_signal` (the first Setup A signal of the day, Nifty-VWAP filter through NIFTYBEES, kept only if it is a **short**: a long first signal means no main-strategy trade that day, as in `session.py`), `engine.simulate_exit`, `engine.calc_costs` and `engine.size_qty` (₹1,000 risk, ₹1 lakh cap). The fill is the close of the signal candle.
- **Bars:** Kite Connect 1-minute candles for 52 stocks plus NIFTYBEES and NIFTY 50, 1 Dec 2025–4 Dec 2026, downloaded by Ashish on 5 Dec 2026. They are not committed to the repo (`data/` is in `.gitignore`), because the files are large and Zerodha's terms may restrict redistribution. The 8 Nov 2026 Muhurat session (starts 14:20, absent from Yahoo) is excluded. The first 10 sessions only build the volume baseline, so the backtest runs from 15 Dec 2025 (240 sessions).
- **Universe:** each date uses only that day's Nifty 50 members (`nifty50_membership.csv`, with sources). WIPRO is in until 29 Sep 2026, BSE from 30 Sep 2026, and KWIL 16–23 Feb 2026. MAXHEALTH and INDIGO are included all year. Note that the live `session.N50` list differs: it still has WIPRO and lacks BSE and MAXHEALTH, which was already filed as a proposal.
- **Previous-day 5x rule:** in this backtest, a stock **filled on the previous trading day in this backtest's own portfolio view** needs RV ≥ 5x. In the uncapped view the 8 rows it blocks are kept, flagged `prev_day_rule_blocked=True`, and left out of the headline (same convention as TEST_BACKTEST, whose flag came from the ledger instead).
- **Portfolio view:** this is `session.simulate_day` itself, with 3 open, 4 per day, one per stock, exposure ≤ current equity with size-down, and the daily stop on realised plus open MTM at −₹2,000, flattening at that minute. Equity starts at ₹3,00,000 and compounds with 0 bps net P&L. The news-window rescan is restricted to shorts (see Issues).
- **News windows (portfolio only):** these are the verified official dates, 15 minutes from 10:00 for RBI MPC decisions and from 11:00 for the Budget. They are 1 Feb 2026 (Budget, Sunday live session: NSE circular NSE/CMTR/72349; PIB 1 Feb 2026), 6 Feb, 8 Apr, 5 Jun, 5 Aug, 7 Oct and 4 Dec 2026 (RBI MPC schedules: press releases prid=60062 for 2025-26 and prid=62422 for 2026-27). The URLs are in `news_windows_used.csv`. The 10:00 time is the rule's standard policy-statement time, not a per-date verified timestamp.
- **Bookings:** R0 is 0 bps. R5 adds 5 bps of adverse slippage per leg, with costs recomputed (`session.pnl_slipped`). R5_real is the realism variant at 5 bps from `research/realism/rerun.simulate(a, b, c)`: entry at the next 1-minute bar's open, stops that gap through fill at the bar's open, and stop vs target decided by 1-minute order. For the 3 portfolio trades flattened by the daily stop, the realism booking keeps the flatten price and changes only the entry and slippage. The R denominator is always the planned risk, qty × |entry − stop|.
- **Halves:** split by trading days (120 + 120).

## Data-quality findings

1. **15:14 vs 15:29 last bar: this is real, not a script or timezone bug.** Up to 31 Jul 2026 every stock has bars to 15:29 (375 a day). From **3 Aug 2026**, all 51 F&O stocks end at **15:14** (360 a day, 0 days with a 15:15 bar), while NIFTYBEES, the NIFTY 50 index and KWIL (not in F&O) still run to 15:29. This matches NSE's **Closing Auction Session**, live from 3 Aug 2026: continuous trading in stocks with derivatives ends at 15:15, and 15:15–15:35 is the auction (NSE press release 3 Aug 2026, https://nsearchives.nseindia.com/web/pressrelease/2026-08/PR_cc_03082026_20260803232411.pdf; NSE CAS FAQ: non-F&O securities keep trading to 15:30). The Kite labels are candle-start minutes, so the 15:14 candle covers 15:14:00–15:14:59, the last continuous minute. The cached Yahoo bars agree: their last continuous stock bar is also 15:14. Yahoo adds a lone 15:28/15:29 print (the auction close) on most days and a 15:15 bar on 53 symbol-days. **Effect on the engine:** after 3 Aug the 15:15 square-off uses the 15:14 close (the engine's own fallback, the last bar), which is the last price you could actually trade at. In the Nov overlap this changed 3 square-off prices relative to Yahoo (see the consistency check).
2. **Kite vs Yahoo minute match (Oct 15–Dec 4 2026 overlap, 1,670 symbol-days, 601,577 shared minutes):** close within 0.05% on 94.3% of minutes as downloaded, **98.3% after undoing Kite's back-adjustment** (all four of O, H, L and C within 0.05%: 95.0%). Volume is identical (median per-minute ratio 1.000, 09:16–09:45 window volume ratio 0.9997–1.0003 for 80% of symbol-days). **Label offset: none.** Agreement is 94.3% at offset 0 vs 62% at ±1 minute and 50% at ±2 minutes (`data_check_label_offset.csv`). The remaining mismatches are a few ticks on individual minutes.
3. **Kite prices are back-adjusted for corporate actions; Yahoo's cached bars are not.** In the overlap, the Yahoo/Kite price ratio is a constant ×2.000 for TECHM up to 27 Nov 2026 (volume ×0.5, which looks like a 1:1 bonus or 2-for-1 split effective 30 Nov), ×1.0353 for ONGC up to 11 Nov, ×1.0229 for INFY up to 2 Nov and ×1.0258 for COALINDIA up to 3 Nov (price only, volume unchanged, consistent with dividend adjustments). The ratio is then 1.000 after. **Effect on the engine:** within a day every price is scaled by the same factor, so opening range, VWAP, relative strength, signals, exits and R are unchanged. Only the share count and the ₹1 lakh position-cap check see the scaled price, which is a small effect on R through costs. Rupee prices in the trade CSVs before those dates are adjusted prices, not the prices printed that day.
4. **HUL and the Kwality Wall's demerger:** Kite shows no overnight gap at the 5 Dec 2025 record date (HUL closed 2,417.0 on 4 Dec and opened 2,440.0 on 5 Dec). This is consistent with back-adjustment, but I can't independently check it because the cached Yahoo bars start in Oct 2026. Day-level signals are unaffected either way, since the engine uses intraday prices only, and the volume baseline is unaffected because the share count didn't change. KWIL is present from its 16 Feb 2026 listing (the first day has only 320 bars and it isn't tradable in the backtest because it has no baseline yet). In the Kite file, KWIL keeps trading to 15:29 (it is not in F&O).
5. **Splits and bonuses:** no unadjusted split or bonus gap exists. The largest overnight gaps in the year are 7–9% news moves on heavy volume (`data_check_gaps_volume.csv`): ADANIENT, AXISBANK and ETERNAL on 3 Feb 2026 (the day after the Budget), BSE on 16 Feb, HDFCBANK on 19 Mar, INDIGO on 8 Apr, and TRENT on 7 Jul and 6 Oct. None is a 2:1 or 3:1 style jump.
6. **TMPV / TMCV naming:** Kite's `TMPV` covers the whole window (Tata Motors Passenger Vehicles, the renamed listed entity after the Oct 2025 demerger), and it matches Yahoo `TMPV.NS` at a ratio of 1.000 with no adjustment. TMCV (commercial vehicles) is not in the membership file, so it is not traded. The membership file shows no TMCV Nifty 50 membership inside the window.
7. **The 09:15 opening candle differs.** Kite's 09:15 candle is wider than Yahoo's on 98.6% of symbol-days (median high +7.8 bp, low −8.4 bp). Yahoo's 09:15 candle often has little or no volume, so it seems to miss the opening trades. As a result, the 09:15–09:45 opening range agrees within 0.05% on only 33% of symbol-days. Every other minute agrees on 98%. This is the main reason some signals differ from the Yahoo run (next section). The volume filter is not affected because it starts at 09:16.
8. **Gaps in the files:** NIFTYBEES has 372 bars on 15 Dec 2025, and HINDUNILVR has two short days (345 and 373 bars). Otherwise every session is complete (`missing_bars.csv`: only KWIL's listing day is flagged).

## Consistency check: Nov–Dec 2026 overlap vs the frozen 38-row TEST_BACKTEST

The details are in `overlap_check.csv`, produced by `overlap.py`.

| Outcome | Rows | Why |
|---|---|---|
| Not reproducible here | 19 | The symbol isn't a Nifty 50 member (in `overlap_check.csv` after the second download these show as 14 "not in the backtest universe that day" plus 5 "not in Kite download"; the full-universe comparison is above) (ABB, ABCAPITAL, ADANIGREEN, APLAPOLLO, BPCL, DABUR, IOC, KEC, NATCOPHARM, PAYTM, PIIND, POLYCAB, PRESTIGE, TATAPOWER, WELCORP). TEST_BACKTEST used the live universe (Nifty 50 plus extras and plan-named names), so these weren't downloaded. |
| Exact match | 10 | Same signal time, entry, exit time and reason. R differs by ≤ 0.06 (small opening-range differences move the stop, and so the planned risk and qty). |
| Same trade, square-off price differs | 3 | Yahoo used a 15:15 bar, while Kite has none after 3 Aug (closing auction), so the engine squares off at the 15:14 close. R moved by −0.04 to +0.10. |
| Same trade, target hit earlier | 1 | TATASTEEL 23 Nov: same target and same R. Kite's 1-minute lows touch the target 25 minutes earlier. |
| Different signal time | 4 | HDFCBANK 5 Nov, SBILIFE 11 Nov, SHRIRAMFIN 27 Nov, DRREDDY 4 Dec. Kite's wider 09:15 candle changes the opening range (and so the breakout level, stop and VWAP). |
| No Kite signal | 1 | ADANIENT 27 Nov. Kite's opening-range low is 2,660.0 vs Yahoo's 2,664.1, so the breakout never closes below it in the window. |
| Extra in Kite | 2 | POWERGRID 5 Nov and ICICIBANK 11 Nov. Yahoo found the same signal but blocked it with the ledger-based previous-day rule; in this backtest's own portfolio those names weren't filled the day before. |

In R at 5 bps, the 19 Nifty 50 rows of TEST_BACKTEST total −0.90R on Yahoo, and the same 18 that Kite can price total −1.91R. The 10 exact matches agree to within 0.02R in total (−2.88 vs −2.86). **TEST_BACKTEST's positive total (+4.81R at 5 bps) comes from its 19 non-Nifty-50 rows (+5.70R).** The Kite backtest's own headline rows in the same dates (19 Nifty 50 shorts) total −1.17R at 5 bps.

## Issues found (not fixed: rules are frozen)

1. **The `session.py` news-window rescan can return a Setup A *long* in `a_short` mode.** `rescan()` calls `engine.setup_a_signal(..., not_before=window end)` without a side check, so on a news day a deferred short could be replaced by a later long signal, and that long would be traded as a main-strategy trade. The backtest restricts the rescan to shorts, which is what the fixed test intends. The first live day this could matter is 5 Feb 2027 (RBI). This needs a reviewer decision before then and should be filed as a separate proposal.
2. **The live universe is not the Nifty 50.** The fixed test trades `session.N50` plus `universe_extra.txt` (~35 extra names, many added after they had moved). This backtest can't speak for those names, and building a date-correct extras list is not possible without hindsight.
3. **Kite back-adjustment means rupee prices before an ex-date are not the prices printed that day.** R is unaffected. Rupee P&L moves only through position-cap and cost rounding.
4. **The 15:14 close since 3 Aug** is the engine's own fallback. The live code behaves the same way with Yahoo bars, apart from the stray Yahoo 15:15 bar on some days. If the reviewer wants square-off "at 15:15" to mean "the last continuous price" for every day, that already holds from 3 Aug; before 3 Aug the engine uses the 15:15 bar close, as it always did.

## Files

- `run.py`: the driver (frozen engine on Kite bars) → `trades_uncapped.csv`, `trades_portfolio.csv`, `portfolio_not_taken.csv`, `days.csv`, `missing_bars.csv`, `news_windows_used.csv`; `--no-news` writes `*_nonews.csv`
- `report.py`: metrics (`metrics.md`, `metrics.json`) and `r_curve.png`
- `overlap.py`: TEST_BACKTEST consistency check → `overlap_check.csv`
- `data_check.py`: session-end, Kite-vs-Yahoo, label-offset, gap and volume checks → `data_check_*.csv`
- `report_universe.py`: three-group comparison → `metrics_universe.md`, `metrics_universe.json`, `universe_comparison.csv`, `r_curve_universe.png`; full-universe run outputs are `trades_uncapped_full.csv`, `trades_portfolio_full.csv`, `days_full.csv`, `portfolio_not_taken_full.csv`, and the same with `_extra`; `overlap.py --universe full` → `overlap_check_full.csv`; `data_check.py --extra` → `data_check_*_extra.csv`
- `kite_data.py`: Kite CSV loader and date-correct Nifty 50 membership (`nifty50_membership.csv`, a copy with sources)
- To reproduce: put the Kite CSVs in `data/kite_1m/` (not in the repo), then run `python3 research/backtest_1y/run.py && python3 research/backtest_1y/run.py --no-news && python3 research/backtest_1y/report.py && python3 research/backtest_1y/overlap.py`. `data_check.py` also needs the cached Yahoo pickles (`research/raw_1m_*.pkl`, not in the repo).

## Metrics (generated by report.py)

### View 1 - uncapped signal set (254 headline rows; 8 more blocked by the previous-day rule, excluded)

| | 0 bps | 5 bps | 5 bps + realism |
|---|---|---|---|
| Trades | 254 | 254 | 254 |
| Wins (win rate) | 86 (34%) | 80 (31%) | 80 (31%) |
| Total R | -7.96 | -32.87 | -33.43 |
| Average R per trade | -0.031 | -0.129 | -0.132 |
| R per month (21 sessions) | -0.70 | -2.88 | -2.92 |
| First half total / avg | -8.58 / -0.059 (145) | -21.80 / -0.150 (145) | -23.10 / -0.159 (145) |
| Second half total / avg | +0.62 / +0.006 (109) | -11.07 / -0.102 (109) | -10.33 / -0.095 (109) |
| Largest drawdown (R) | 16.45 | 36.35 | 37.20 |
| Best 2 days | 2026-09-15 +4.35, 2026-11-23 +2.83 | 2026-09-15 +3.97, 2026-11-23 +2.69 | 2026-09-15 +3.96, 2026-11-23 +2.70 |
| Total without best 2 days | -15.13 | -39.53 | -40.08 |
| Longest losing streak (trades) | 15 | 16 | 16 |

First half = trading days 2025-12-15..2026-06-11; second half = 2026-06-12..2026-12-04 (equal numbers of trading days).

Quarterly (n / total R):

| Quarter | 0 bps | 5 bps | 5 bps + realism |
|---|---|---|---|
| 2025Q4 | 8 / +1.77 | 8 / +0.56 | 8 / +0.58 |
| 2026Q1 | 100 / -11.33 | 100 / -20.16 | 100 / -19.36 |
| 2026Q2 | 42 / +1.40 | 42 / -2.46 | 42 / -4.38 |
| 2026Q3 | 58 / -1.87 | 58 / -8.78 | 58 / -8.62 |
| 2026Q4 | 46 / +2.07 | 46 / -2.02 | 46 / -1.65 |

By month:

| Month | Trades | Wins (5 bps) | R 0 bps | R 5 bps | R 5 bps + realism |
|---|---|---|---|---|---|
| 2025-12 | 8 | 3 | +1.77 | +0.56 | +0.58 |
| 2026-01 | 32 | 12 | -0.96 | -3.88 | -3.76 |
| 2026-02 | 21 | 6 | -0.69 | -2.40 | -2.24 |
| 2026-03 | 47 | 8 | -9.68 | -13.88 | -13.35 |
| 2026-04 | 16 | 6 | +1.24 | -0.06 | -1.99 |
| 2026-05 | 11 | 3 | -0.13 | -1.14 | -1.24 |
| 2026-06 | 15 | 5 | +0.29 | -1.27 | -1.15 |
| 2026-07 | 16 | 4 | -0.83 | -2.39 | -2.31 |
| 2026-08 | 21 | 7 | -2.24 | -5.22 | -5.29 |
| 2026-09 | 21 | 9 | +1.21 | -1.17 | -1.02 |
| 2026-10 | 27 | 11 | +1.67 | -0.85 | -0.78 |
| 2026-11 | 13 | 5 | +1.97 | +0.97 | +1.07 |
| 2026-12 | 6 | 1 | -1.57 | -2.14 | -1.94 |

By exit reason (engine exits; realism exits differ slightly):

| Exit | Trades | Wins (5 bps) | R 0 bps | R 5 bps | Avg R 5 bps |
|---|---|---|---|---|---|
| VWAP_CROSS | 115 | 4 | -63.14 | -74.34 | -0.646 |
| SQUARE_OFF_15:15 | 57 | 55 | +39.54 | +34.95 | +0.613 |
| TIME_STOP_1:30 | 49 | 0 | -10.32 | -14.71 | -0.300 |
| TARGET_2R | 21 | 21 | +39.40 | +36.36 | +1.731 |
| STOP | 12 | 0 | -13.43 | -15.12 | -1.260 |

Real-money bar on this view alone (5 bps / 5 bps + realism):

1. >= 100 trades: 254 [PASS]
2. average >= +0.10R after 5 bps: -0.129 / -0.132 [FAIL / FAIL]
3. positive without best 2 days: -39.53 / -40.08 [FAIL / FAIL]
4. largest drawdown <= 8R: 36.35 / 37.20 [FAIL / FAIL]
**Bar NOT MET at 5 bps; NOT MET at 5 bps + realism.**

### View 2 - portfolio with caps (222 trades, start equity Rs 3,00,000)

| | 0 bps | 5 bps | 5 bps + realism |
|---|---|---|---|
| Trades | 222 | 222 | 222 |
| Wins (win rate) | 79 (36%) | 73 (33%) | 73 (33%) |
| Total R | -3.68 | -25.96 | -26.77 |
| Average R per trade | -0.017 | -0.117 | -0.121 |
| R per month (21 sessions) | -0.32 | -2.27 | -2.34 |
| First half total / avg | -4.39 / -0.036 (122) | -15.93 / -0.131 (122) | -17.31 / -0.142 (122) |
| Second half total / avg | +0.71 / +0.007 (100) | -10.04 / -0.100 (100) | -9.46 / -0.095 (100) |
| Largest drawdown (R) | 13.34 | 30.13 | 31.14 |
| Best 2 days | 2026-09-15 +4.43, 2026-11-23 +2.83 | 2026-09-15 +4.13, 2026-11-23 +2.69 | 2026-09-15 +4.08, 2026-11-23 +2.70 |
| Total without best 2 days | -10.94 | -32.79 | -33.55 |
| Longest losing streak (trades) | 8 | 9 | 8 |
| Net P&L (Rs) | -4,445 | -22,221 | -22,920 |

First half = trading days 2025-12-15..2026-06-11; second half = 2026-06-12..2026-12-04 (equal numbers of trading days).

Quarterly (n / total R):

| Quarter | 0 bps | 5 bps | 5 bps + realism |
|---|---|---|---|
| 2025Q4 | 8 / +1.77 | 8 / +0.56 | 8 / +0.58 |
| 2026Q1 | 78 / -8.22 | 78 / -15.44 | 78 / -14.70 |
| 2026Q2 | 41 / +2.47 | 41 / -1.30 | 41 / -3.24 |
| 2026Q3 | 56 / -2.97 | 56 / -9.61 | 56 / -9.49 |
| 2026Q4 | 39 / +3.26 | 39 / -0.16 | 39 / +0.08 |

By month:

| Month | Trades | Wins (5 bps) | R 0 bps | R 5 bps | R 5 bps + realism |
|---|---|---|---|---|---|
| 2025-12 | 8 | 3 | +1.77 | +0.56 | +0.58 |
| 2026-01 | 31 | 12 | -0.22 | -3.05 | -2.96 |
| 2026-02 | 17 | 5 | +0.34 | -1.13 | -0.99 |
| 2026-03 | 30 | 4 | -8.33 | -11.26 | -10.75 |
| 2026-04 | 16 | 6 | +1.24 | -0.06 | -1.99 |
| 2026-05 | 11 | 3 | -0.13 | -1.14 | -1.24 |
| 2026-06 | 14 | 5 | +1.36 | -0.10 | -0.01 |
| 2026-07 | 15 | 3 | -2.01 | -3.38 | -3.29 |
| 2026-08 | 21 | 7 | -2.24 | -5.22 | -5.29 |
| 2026-09 | 20 | 9 | +1.29 | -1.01 | -0.90 |
| 2026-10 | 22 | 10 | +2.38 | +0.31 | +0.36 |
| 2026-11 | 13 | 5 | +1.97 | +0.97 | +1.07 |
| 2026-12 | 4 | 1 | -1.09 | -1.45 | -1.34 |

By exit reason (engine exits; realism exits differ slightly):

| Exit | Trades | Wins (5 bps) | R 0 bps | R 5 bps | Avg R 5 bps |
|---|---|---|---|---|---|
| VWAP_CROSS | 95 | 4 | -51.44 | -61.04 | -0.643 |
| SQUARE_OFF_15:15 | 52 | 50 | +36.22 | +32.06 | +0.616 |
| TIME_STOP_1:30 | 42 | 0 | -9.30 | -13.12 | -0.312 |
| TARGET_2R | 19 | 19 | +35.59 | +32.76 | +1.724 |
| STOP | 11 | 0 | -12.36 | -13.96 | -1.269 |
| DAILY_STOP | 3 | 0 | -2.39 | -2.67 | -0.889 |

Real-money bar on this view alone (5 bps / 5 bps + realism):

1. >= 100 trades: 222 [PASS]
2. average >= +0.10R after 5 bps: -0.117 / -0.121 [FAIL / FAIL]
3. positive without best 2 days: -32.79 / -33.55 [FAIL / FAIL]
4. largest drawdown <= 8R: 30.13 / 31.14 [FAIL / FAIL]
**Bar NOT MET at 5 bps; NOT MET at 5 bps + realism.**

Sensitivity: portfolio WITHOUT news windows: 223 trades, total -26.32R at 5 bps (avg -0.118R), vs 222 trades / -25.96R with them.

## Full live universe: metrics (generated by report_universe.py)

### Side by side

| Group | View | Trades | Win % (5 bps) | R 0 bps | R 5 bps | R 5 bps + realism | Avg R 5 bps | Max DD 5 bps | Without best 2 days (5 bps) | 1st half R 5 bps (n) | 2nd half R 5 bps (n) | Bar |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| (a) Nifty 50 only | uncapped | 254 | 32% | -7.96 | -32.87 | -33.43 | -0.129 | 36.35 | -39.53 | -21.80 (145) | -11.07 (109) | not met |
| (a) Nifty 50 only | portfolio | 222 | 33% | -3.68 | -25.96 | -26.77 | -0.117 | 30.13 | -32.79 | -15.93 (122) | -10.04 (100) | not met |
| (b) Extra stocks only | uncapped | 167 | 31% | -2.74 | -15.41 | -16.56 | -0.092 | 25.61 | -22.90 | -15.87 (90) | +0.47 (77) | not met |
| (b) Extra stocks only | portfolio | 155 | 32% | +0.28 | -11.67 | -12.74 | -0.075 | 25.27 | -19.16 | -12.70 (81) | +1.03 (74) | not met |
| (c) Full universe | uncapped | 421 | 31% | -10.70 | -48.28 | -49.99 | -0.115 | 59.02 | -58.92 | -37.68 (235) | -10.60 (186) | not met |
| (c) Full universe | portfolio | 332 | 32% | -4.63 | -34.92 | -36.62 | -0.105 | 46.66 | -43.42 | -28.38 (179) | -6.55 (153) | not met |

- (a) Nifty 50 only portfolio rupees from Rs 3,00,000: -4,445 (0 bps), -22,221 (5 bps), -22,920 (5 bps + realism)
- (b) Extra stocks only portfolio rupees from Rs 3,00,000: -429 (0 bps), -11,025 (5 bps), -11,743 (5 bps + realism)
- (c) Full universe portfolio rupees from Rs 3,00,000: -6,579 (0 bps), -31,401 (5 bps), -32,748 (5 bps + realism)

Inside the full-universe run, by stock group (5 bps):

| View | Group | Trades | Total R | Avg R | 1st half R | 2nd half R |
|---|---|---|---|---|---|---|
| uncapped | N50 | 254 | -32.87 | -0.129 | -21.80 | -11.07 |
| uncapped | extra | 167 | -15.41 | -0.092 | -15.87 | +0.47 |
| portfolio | N50 | 194 | -23.32 | -0.120 | -16.20 | -7.12 |
| portfolio | extra | 138 | -11.60 | -0.084 | -12.18 | +0.57 |

Non-F&O names (WELCORP, TATACHEM, KEC, POONAWALLA, IGIL): 35 uncapped extra-group signals, 11 squared off; square-off times 15:15 x11.

### (a) Nifty 50 only - uncapped (254 headline rows)

| | 0 bps | 5 bps | 5 bps + realism |
|---|---|---|---|
| Trades | 254 | 254 | 254 |
| Wins (win rate) | 86 (34%) | 80 (31%) | 80 (31%) |
| Total R | -7.96 | -32.87 | -33.43 |
| Average R per trade | -0.031 | -0.129 | -0.132 |
| R per month (21 sessions) | -0.70 | -2.88 | -2.92 |
| First half total / avg | -8.58 / -0.059 (145) | -21.80 / -0.150 (145) | -23.10 / -0.159 (145) |
| Second half total / avg | +0.62 / +0.006 (109) | -11.07 / -0.102 (109) | -10.33 / -0.095 (109) |
| Largest drawdown (R) | 16.45 | 36.35 | 37.20 |
| Best 2 days | 2026-09-15 +4.35, 2026-11-23 +2.83 | 2026-09-15 +3.97, 2026-11-23 +2.69 | 2026-09-15 +3.96, 2026-11-23 +2.70 |
| Total without best 2 days | -15.13 | -39.53 | -40.08 |
| Longest losing streak (trades) | 15 | 16 | 16 |

First half = trading days 2025-12-15..2026-06-11; second half = 2026-06-12..2026-12-04 (equal numbers of trading days).

Quarterly (n / total R):

| Quarter | 0 bps | 5 bps | 5 bps + realism |
|---|---|---|---|
| 2025Q4 | 8 / +1.77 | 8 / +0.55 | 8 / +0.58 |
| 2026Q1 | 100 / -11.33 | 100 / -20.16 | 100 / -19.36 |
| 2026Q2 | 42 / +1.40 | 42 / -2.46 | 42 / -4.38 |
| 2026Q3 | 58 / -1.87 | 58 / -8.78 | 58 / -8.62 |
| 2026Q4 | 46 / +2.07 | 46 / -2.02 | 46 / -1.65 |

By month:

| Month | Trades | Wins (5 bps) | R 0 bps | R 5 bps | R 5 bps + realism |
|---|---|---|---|---|---|
| 2025-12 | 8 | 3 | +1.77 | +0.55 | +0.58 |
| 2026-01 | 32 | 12 | -0.96 | -3.88 | -3.76 |
| 2026-02 | 21 | 6 | -0.69 | -2.40 | -2.24 |
| 2026-03 | 47 | 8 | -9.68 | -13.88 | -13.35 |
| 2026-04 | 16 | 6 | +1.24 | -0.06 | -1.99 |
| 2026-05 | 11 | 3 | -0.13 | -1.14 | -1.24 |
| 2026-06 | 15 | 5 | +0.29 | -1.26 | -1.15 |
| 2026-07 | 16 | 4 | -0.83 | -2.39 | -2.31 |
| 2026-08 | 21 | 7 | -2.25 | -5.22 | -5.29 |
| 2026-09 | 21 | 9 | +1.21 | -1.17 | -1.02 |
| 2026-10 | 27 | 11 | +1.67 | -0.85 | -0.78 |
| 2026-11 | 13 | 5 | +1.97 | +0.97 | +1.07 |
| 2026-12 | 6 | 1 | -1.57 | -2.14 | -1.94 |

By exit reason (engine exits; realism exits differ slightly):

| Exit | Trades | Wins (5 bps) | R 0 bps | R 5 bps | Avg R 5 bps |
|---|---|---|---|---|---|
| VWAP_CROSS | 115 | 4 | -63.14 | -74.34 | -0.646 |
| SQUARE_OFF_15:15 | 57 | 55 | +39.54 | +34.95 | +0.613 |
| TIME_STOP_1:30 | 49 | 0 | -10.32 | -14.71 | -0.300 |
| TARGET_2R | 21 | 21 | +39.40 | +36.36 | +1.731 |
| STOP | 12 | 0 | -13.43 | -15.12 | -1.260 |

Real-money bar on this view alone (5 bps / 5 bps + realism):

1. >= 100 trades: 254 [PASS]
2. average >= +0.10R after 5 bps: -0.129 / -0.132 [FAIL / FAIL]
3. positive without best 2 days: -39.53 / -40.08 [FAIL / FAIL]
4. largest drawdown <= 8R: 36.35 / 37.20 [FAIL / FAIL]
**Bar NOT MET at 5 bps; NOT MET at 5 bps + realism.**

### (a) Nifty 50 only - portfolio with caps (222 trades)

| | 0 bps | 5 bps | 5 bps + realism |
|---|---|---|---|
| Trades | 222 | 222 | 222 |
| Wins (win rate) | 79 (36%) | 73 (33%) | 73 (33%) |
| Total R | -3.68 | -25.96 | -26.77 |
| Average R per trade | -0.017 | -0.117 | -0.121 |
| R per month (21 sessions) | -0.32 | -2.27 | -2.34 |
| First half total / avg | -4.39 / -0.036 (122) | -15.93 / -0.131 (122) | -17.31 / -0.142 (122) |
| Second half total / avg | +0.71 / +0.007 (100) | -10.04 / -0.100 (100) | -9.46 / -0.095 (100) |
| Largest drawdown (R) | 13.34 | 30.13 | 31.14 |
| Best 2 days | 2026-09-15 +4.43, 2026-11-23 +2.83 | 2026-09-15 +4.13, 2026-11-23 +2.69 | 2026-09-15 +4.08, 2026-11-23 +2.70 |
| Total without best 2 days | -10.94 | -32.79 | -33.55 |
| Longest losing streak (trades) | 8 | 9 | 8 |
| Net P&L (Rs) | -4,445 | -22,221 | -22,920 |

First half = trading days 2025-12-15..2026-06-11; second half = 2026-06-12..2026-12-04 (equal numbers of trading days).

Quarterly (n / total R):

| Quarter | 0 bps | 5 bps | 5 bps + realism |
|---|---|---|---|
| 2025Q4 | 8 / +1.77 | 8 / +0.55 | 8 / +0.58 |
| 2026Q1 | 78 / -8.22 | 78 / -15.44 | 78 / -14.70 |
| 2026Q2 | 41 / +2.47 | 41 / -1.30 | 41 / -3.24 |
| 2026Q3 | 56 / -2.97 | 56 / -9.61 | 56 / -9.48 |
| 2026Q4 | 39 / +3.26 | 39 / -0.16 | 39 / +0.08 |

By month:

| Month | Trades | Wins (5 bps) | R 0 bps | R 5 bps | R 5 bps + realism |
|---|---|---|---|---|---|
| 2025-12 | 8 | 3 | +1.77 | +0.55 | +0.58 |
| 2026-01 | 31 | 12 | -0.22 | -3.05 | -2.96 |
| 2026-02 | 17 | 5 | +0.34 | -1.13 | -0.99 |
| 2026-03 | 30 | 4 | -8.33 | -11.26 | -10.75 |
| 2026-04 | 16 | 6 | +1.24 | -0.06 | -1.99 |
| 2026-05 | 11 | 3 | -0.13 | -1.14 | -1.24 |
| 2026-06 | 14 | 5 | +1.36 | -0.10 | -0.01 |
| 2026-07 | 15 | 3 | -2.01 | -3.38 | -3.29 |
| 2026-08 | 21 | 7 | -2.25 | -5.22 | -5.29 |
| 2026-09 | 20 | 9 | +1.29 | -1.01 | -0.90 |
| 2026-10 | 22 | 10 | +2.38 | +0.32 | +0.36 |
| 2026-11 | 13 | 5 | +1.97 | +0.97 | +1.07 |
| 2026-12 | 4 | 1 | -1.09 | -1.45 | -1.34 |

By exit reason (engine exits; realism exits differ slightly):

| Exit | Trades | Wins (5 bps) | R 0 bps | R 5 bps | Avg R 5 bps |
|---|---|---|---|---|---|
| VWAP_CROSS | 95 | 4 | -51.44 | -61.04 | -0.643 |
| SQUARE_OFF_15:15 | 52 | 50 | +36.22 | +32.06 | +0.616 |
| TIME_STOP_1:30 | 42 | 0 | -9.30 | -13.12 | -0.312 |
| TARGET_2R | 19 | 19 | +35.59 | +32.76 | +1.724 |
| STOP | 11 | 0 | -12.36 | -13.96 | -1.269 |
| DAILY_STOP | 3 | 0 | -2.39 | -2.67 | -0.889 |

Real-money bar on this view alone (5 bps / 5 bps + realism):

1. >= 100 trades: 222 [PASS]
2. average >= +0.10R after 5 bps: -0.117 / -0.121 [FAIL / FAIL]
3. positive without best 2 days: -32.79 / -33.55 [FAIL / FAIL]
4. largest drawdown <= 8R: 30.13 / 31.14 [FAIL / FAIL]
**Bar NOT MET at 5 bps; NOT MET at 5 bps + realism.**

### (b) Extra stocks only - uncapped (167 headline rows)

| | 0 bps | 5 bps | 5 bps + realism |
|---|---|---|---|
| Trades | 167 | 167 | 167 |
| Wins (win rate) | 53 (32%) | 52 (31%) | 50 (30%) |
| Total R | -2.74 | -15.41 | -16.56 |
| Average R per trade | -0.016 | -0.092 | -0.099 |
| R per month (21 sessions) | -0.24 | -1.35 | -1.45 |
| First half total / avg | -9.02 / -0.100 (90) | -15.87 / -0.176 (90) | -16.40 / -0.182 (90) |
| Second half total / avg | +6.27 / +0.081 (77) | +0.47 / +0.006 (77) | -0.16 / -0.002 (77) |
| Largest drawdown (R) | 18.67 | 25.61 | 25.04 |
| Best 2 days | 2026-01-08 +3.98, 2026-01-23 +3.86 | 2026-01-08 +3.75, 2026-01-23 +3.74 | 2026-01-23 +3.75, 2026-01-08 +3.72 |
| Total without best 2 days | -10.58 | -22.90 | -24.02 |
| Longest losing streak (trades) | 10 | 10 | 10 |

First half = trading days 2025-12-15..2026-06-11; second half = 2026-06-12..2026-12-04 (equal numbers of trading days).

Quarterly (n / total R):

| Quarter | 0 bps | 5 bps | 5 bps + realism |
|---|---|---|---|
| 2025Q4 | 5 / -0.61 | 5 / -1.18 | 5 / -0.93 |
| 2026Q1 | 57 / +0.67 | 57 / -3.46 | 57 / -4.26 |
| 2026Q2 | 33 / -10.18 | 33 / -12.71 | 33 / -12.76 |
| 2026Q3 | 41 / -0.37 | 41 / -3.70 | 41 / -3.46 |
| 2026Q4 | 31 / +7.74 | 31 / +5.64 | 31 / +4.86 |

By month:

| Month | Trades | Wins (5 bps) | R 0 bps | R 5 bps | R 5 bps + realism |
|---|---|---|---|---|---|
| 2025-12 | 5 | 1 | -0.61 | -1.18 | -0.93 |
| 2026-01 | 23 | 10 | +7.28 | +5.40 | +4.21 |
| 2026-02 | 15 | 3 | -4.21 | -5.20 | -4.72 |
| 2026-03 | 19 | 5 | -2.40 | -3.67 | -3.75 |
| 2026-04 | 5 | 0 | -2.46 | -2.85 | -2.70 |
| 2026-05 | 20 | 2 | -6.65 | -7.97 | -8.08 |
| 2026-06 | 8 | 2 | -1.08 | -1.89 | -1.98 |
| 2026-07 | 5 | 1 | -0.36 | -0.63 | -0.65 |
| 2026-08 | 19 | 8 | +1.87 | +0.37 | +0.73 |
| 2026-09 | 17 | 5 | -1.88 | -3.44 | -3.54 |
| 2026-10 | 12 | 7 | +4.79 | +3.92 | +3.97 |
| 2026-11 | 13 | 6 | +3.12 | +2.26 | +1.46 |
| 2026-12 | 6 | 2 | -0.17 | -0.55 | -0.58 |

By exit reason (engine exits; realism exits differ slightly):

| Exit | Trades | Wins (5 bps) | R 0 bps | R 5 bps | Avg R 5 bps |
|---|---|---|---|---|---|
| VWAP_CROSS | 69 | 2 | -40.45 | -45.71 | -0.662 |
| TIME_STOP_1:30 | 40 | 0 | -7.98 | -10.60 | -0.265 |
| SQUARE_OFF_15:15 | 39 | 37 | +27.53 | +24.71 | +0.633 |
| TARGET_2R | 13 | 13 | +24.78 | +23.47 | +1.806 |
| STOP | 6 | 0 | -6.62 | -7.29 | -1.214 |

Real-money bar on this view alone (5 bps / 5 bps + realism):

1. >= 100 trades: 167 [PASS]
2. average >= +0.10R after 5 bps: -0.092 / -0.099 [FAIL / FAIL]
3. positive without best 2 days: -22.90 / -24.02 [FAIL / FAIL]
4. largest drawdown <= 8R: 25.61 / 25.04 [FAIL / FAIL]
**Bar NOT MET at 5 bps; NOT MET at 5 bps + realism.**

### (b) Extra stocks only - portfolio with caps (155 trades)

| | 0 bps | 5 bps | 5 bps + realism |
|---|---|---|---|
| Trades | 155 | 155 | 155 |
| Wins (win rate) | 50 (32%) | 49 (32%) | 47 (30%) |
| Total R | +0.28 | -11.67 | -12.74 |
| Average R per trade | +0.002 | -0.075 | -0.082 |
| R per month (21 sessions) | +0.02 | -1.02 | -1.11 |
| First half total / avg | -6.35 / -0.078 (81) | -12.70 / -0.157 (81) | -13.10 / -0.162 (81) |
| Second half total / avg | +6.63 / +0.090 (74) | +1.03 / +0.014 (74) | +0.37 / +0.005 (74) |
| Largest drawdown (R) | 18.72 | 25.27 | 24.66 |
| Best 2 days | 2026-01-08 +3.98, 2026-01-23 +3.86 | 2026-01-08 +3.75, 2026-01-23 +3.74 | 2026-01-23 +3.75, 2026-01-08 +3.72 |
| Total without best 2 days | -7.55 | -19.16 | -20.20 |
| Longest losing streak (trades) | 11 | 11 | 11 |
| Net P&L (Rs) | -429 | -11,025 | -11,743 |

First half = trading days 2025-12-15..2026-06-11; second half = 2026-06-12..2026-12-04 (equal numbers of trading days).

Quarterly (n / total R):

| Quarter | 0 bps | 5 bps | 5 bps + realism |
|---|---|---|---|
| 2025Q4 | 5 / -0.61 | 5 / -1.18 | 5 / -0.93 |
| 2026Q1 | 51 / +2.13 | 51 / -1.61 | 51 / -2.38 |
| 2026Q2 | 30 / -8.97 | 30 / -11.38 | 30 / -11.35 |
| 2026Q3 | 40 / -0.47 | 40 / -3.71 | 40 / -3.51 |
| 2026Q4 | 29 / +8.20 | 29 / +6.22 | 29 / +5.43 |

By month:

| Month | Trades | Wins (5 bps) | R 0 bps | R 5 bps | R 5 bps + realism |
|---|---|---|---|---|---|
| 2025-12 | 5 | 1 | -0.61 | -1.18 | -0.93 |
| 2026-01 | 19 | 10 | +9.81 | +8.23 | +7.08 |
| 2026-02 | 15 | 3 | -4.21 | -5.20 | -4.72 |
| 2026-03 | 17 | 3 | -3.47 | -4.64 | -4.74 |
| 2026-04 | 5 | 0 | -2.46 | -2.85 | -2.70 |
| 2026-05 | 17 | 2 | -5.44 | -6.65 | -6.67 |
| 2026-06 | 8 | 2 | -1.08 | -1.89 | -1.98 |
| 2026-07 | 5 | 1 | -0.36 | -0.63 | -0.65 |
| 2026-08 | 19 | 8 | +1.69 | +0.19 | +0.55 |
| 2026-09 | 16 | 5 | -1.80 | -3.27 | -3.41 |
| 2026-10 | 12 | 7 | +4.79 | +3.92 | +3.97 |
| 2026-11 | 13 | 6 | +3.12 | +2.26 | +1.46 |
| 2026-12 | 4 | 1 | +0.30 | +0.03 | -0.01 |

By exit reason (engine exits; realism exits differ slightly):

| Exit | Trades | Wins (5 bps) | R 0 bps | R 5 bps | Avg R 5 bps |
|---|---|---|---|---|---|
| VWAP_CROSS | 60 | 2 | -35.64 | -40.22 | -0.670 |
| SQUARE_OFF_15:15 | 36 | 34 | +25.88 | +23.25 | +0.646 |
| TIME_STOP_1:30 | 36 | 0 | -6.71 | -9.09 | -0.253 |
| TARGET_2R | 13 | 13 | +24.78 | +23.47 | +1.806 |
| STOP | 6 | 0 | -6.62 | -7.29 | -1.214 |
| DAILY_STOP | 4 | 0 | -1.41 | -1.79 | -0.447 |

Real-money bar on this view alone (5 bps / 5 bps + realism):

1. >= 100 trades: 155 [PASS]
2. average >= +0.10R after 5 bps: -0.075 / -0.082 [FAIL / FAIL]
3. positive without best 2 days: -19.16 / -20.20 [FAIL / FAIL]
4. largest drawdown <= 8R: 25.27 / 24.66 [FAIL / FAIL]
**Bar NOT MET at 5 bps; NOT MET at 5 bps + realism.**

### (c) Full universe - uncapped (421 headline rows)

| | 0 bps | 5 bps | 5 bps + realism |
|---|---|---|---|
| Trades | 421 | 421 | 421 |
| Wins (win rate) | 139 (33%) | 132 (31%) | 130 (31%) |
| Total R | -10.70 | -48.28 | -49.99 |
| Average R per trade | -0.025 | -0.115 | -0.119 |
| R per month (21 sessions) | -0.94 | -4.22 | -4.37 |
| First half total / avg | -17.59 / -0.075 (235) | -37.68 / -0.160 (235) | -39.50 / -0.168 (235) |
| Second half total / avg | +6.89 / +0.037 (186) | -10.60 / -0.057 (186) | -10.49 / -0.056 (186) |
| Largest drawdown (R) | 31.28 | 59.02 | 59.55 |
| Best 2 days | 2026-09-15 +6.39, 2026-01-08 +5.34 | 2026-09-15 +5.71, 2026-01-08 +4.93 | 2026-09-15 +5.71, 2026-01-08 +4.90 |
| Total without best 2 days | -22.43 | -58.92 | -60.60 |
| Longest losing streak (trades) | 19 | 23 | 23 |

First half = trading days 2025-12-15..2026-06-11; second half = 2026-06-12..2026-12-04 (equal numbers of trading days).

Quarterly (n / total R):

| Quarter | 0 bps | 5 bps | 5 bps + realism |
|---|---|---|---|
| 2025Q4 | 13 / +1.16 | 13 / -0.63 | 13 / -0.35 |
| 2026Q1 | 157 / -10.65 | 157 / -23.62 | 157 / -23.62 |
| 2026Q2 | 75 / -8.78 | 75 / -15.17 | 75 / -17.14 |
| 2026Q3 | 99 / -2.24 | 99 / -12.48 | 99 / -12.08 |
| 2026Q4 | 77 / +9.81 | 77 / +3.62 | 77 / +3.21 |

By month:

| Month | Trades | Wins (5 bps) | R 0 bps | R 5 bps | R 5 bps + realism |
|---|---|---|---|---|---|
| 2025-12 | 13 | 4 | +1.16 | -0.63 | -0.35 |
| 2026-01 | 55 | 22 | +6.32 | +1.53 | +0.45 |
| 2026-02 | 36 | 9 | -4.90 | -7.59 | -6.96 |
| 2026-03 | 66 | 13 | -12.07 | -17.55 | -17.10 |
| 2026-04 | 21 | 6 | -1.22 | -2.91 | -4.69 |
| 2026-05 | 31 | 5 | -6.77 | -9.11 | -9.32 |
| 2026-06 | 23 | 7 | -0.79 | -3.15 | -3.13 |
| 2026-07 | 21 | 5 | -1.19 | -3.03 | -2.96 |
| 2026-08 | 40 | 15 | -0.37 | -4.85 | -4.56 |
| 2026-09 | 38 | 14 | -0.67 | -4.61 | -4.56 |
| 2026-10 | 39 | 18 | +6.46 | +3.07 | +3.19 |
| 2026-11 | 26 | 11 | +5.09 | +3.23 | +2.53 |
| 2026-12 | 12 | 3 | -1.74 | -2.69 | -2.51 |

By exit reason (engine exits; realism exits differ slightly):

| Exit | Trades | Wins (5 bps) | R 0 bps | R 5 bps | Avg R 5 bps |
|---|---|---|---|---|---|
| VWAP_CROSS | 184 | 6 | -103.59 | -120.04 | -0.652 |
| SQUARE_OFF_15:15 | 96 | 92 | +67.07 | +59.65 | +0.621 |
| TIME_STOP_1:30 | 89 | 0 | -18.30 | -25.31 | -0.284 |
| TARGET_2R | 34 | 34 | +64.18 | +59.83 | +1.760 |
| STOP | 18 | 0 | -20.05 | -22.41 | -1.245 |

Real-money bar on this view alone (5 bps / 5 bps + realism):

1. >= 100 trades: 421 [PASS]
2. average >= +0.10R after 5 bps: -0.115 / -0.119 [FAIL / FAIL]
3. positive without best 2 days: -58.92 / -60.60 [FAIL / FAIL]
4. largest drawdown <= 8R: 59.02 / 59.55 [FAIL / FAIL]
**Bar NOT MET at 5 bps; NOT MET at 5 bps + realism.**

### (c) Full universe - portfolio with caps (332 trades)

| | 0 bps | 5 bps | 5 bps + realism |
|---|---|---|---|
| Trades | 332 | 332 | 332 |
| Wins (win rate) | 114 (34%) | 107 (32%) | 106 (32%) |
| Total R | -4.63 | -34.92 | -36.62 |
| Average R per trade | -0.014 | -0.105 | -0.110 |
| R per month (21 sessions) | -0.41 | -3.06 | -3.20 |
| First half total / avg | -12.39 / -0.069 (179) | -28.38 / -0.159 (179) | -29.96 / -0.167 (179) |
| Second half total / avg | +7.76 / +0.051 (153) | -6.55 / -0.043 (153) | -6.66 / -0.044 (153) |
| Largest drawdown (R) | 25.49 | 46.66 | 48.04 |
| Best 2 days | 2026-11-23 +4.77, 2026-08-26 +4.31 | 2026-11-23 +4.61, 2026-08-26 +3.89 | 2026-11-23 +4.62, 2026-03-30 +3.90 |
| Total without best 2 days | -13.71 | -43.42 | -45.14 |
| Longest losing streak (trades) | 10 | 11 | 10 |
| Net P&L (Rs) | -6,579 | -31,401 | -32,748 |

First half = trading days 2025-12-15..2026-06-11; second half = 2026-06-12..2026-12-04 (equal numbers of trading days).

Quarterly (n / total R):

| Quarter | 0 bps | 5 bps | 5 bps + realism |
|---|---|---|---|
| 2025Q4 | 13 / +1.16 | 13 / -0.63 | 13 / -0.35 |
| 2026Q1 | 108 / -6.36 | 108 / -15.70 | 108 / -15.52 |
| 2026Q2 | 68 / -7.88 | 68 / -13.79 | 68 / -15.71 |
| 2026Q3 | 84 / -3.90 | 84 / -12.58 | 84 / -12.24 |
| 2026Q4 | 59 / +12.34 | 59 / +7.77 | 59 / +7.20 |

By month:

| Month | Trades | Wins (5 bps) | R 0 bps | R 5 bps | R 5 bps + realism |
|---|---|---|---|---|---|
| 2025-12 | 13 | 4 | +1.16 | -0.63 | -0.35 |
| 2026-01 | 41 | 16 | +5.85 | +2.21 | +2.10 |
| 2026-02 | 27 | 9 | -2.73 | -4.92 | -4.70 |
| 2026-03 | 40 | 6 | -9.48 | -12.98 | -12.93 |
| 2026-04 | 21 | 6 | -1.22 | -2.91 | -4.69 |
| 2026-05 | 25 | 4 | -6.94 | -8.89 | -9.01 |
| 2026-06 | 22 | 7 | +0.28 | -1.99 | -2.00 |
| 2026-07 | 20 | 4 | -2.38 | -4.01 | -3.95 |
| 2026-08 | 36 | 14 | +0.41 | -3.61 | -3.41 |
| 2026-09 | 28 | 10 | -1.93 | -4.95 | -4.89 |
| 2026-10 | 28 | 14 | +6.35 | +3.97 | +4.08 |
| 2026-11 | 24 | 11 | +6.46 | +4.81 | +4.09 |
| 2026-12 | 7 | 2 | -0.47 | -1.01 | -0.97 |

By exit reason (engine exits; realism exits differ slightly):

| Exit | Trades | Wins (5 bps) | R 0 bps | R 5 bps | Avg R 5 bps |
|---|---|---|---|---|---|
| VWAP_CROSS | 140 | 6 | -78.72 | -91.44 | -0.653 |
| SQUARE_OFF_15:15 | 77 | 73 | +56.66 | +50.68 | +0.658 |
| TIME_STOP_1:30 | 64 | 0 | -12.79 | -18.01 | -0.281 |
| TARGET_2R | 27 | 27 | +50.80 | +47.16 | +1.747 |
| STOP | 15 | 0 | -16.77 | -18.78 | -1.252 |
| DAILY_STOP | 9 | 1 | -3.82 | -4.52 | -0.502 |

Real-money bar on this view alone (5 bps / 5 bps + realism):

1. >= 100 trades: 332 [PASS]
2. average >= +0.10R after 5 bps: -0.105 / -0.110 [FAIL / FAIL]
3. positive without best 2 days: -43.42 / -45.14 [FAIL / FAIL]
4. largest drawdown <= 8R: 46.66 / 48.04 [FAIL / FAIL]
**Bar NOT MET at 5 bps; NOT MET at 5 bps + realism.**
