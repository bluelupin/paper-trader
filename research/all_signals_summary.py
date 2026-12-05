#!/usr/bin/env python3
"""Builds research/all_signals_SUMMARY.md from research/all_signals.csv (written by all_signals.py).
Also diagnoses any ledger fill since 4 Nov that the frozen engine does not reproduce.  No rule is changed."""
from __future__ import annotations

import os
import sys
from datetime import date

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import all_signals as A  # noqa: E402
import engine  # noqa: E402
import session  # noqa: E402

d = pd.read_csv(os.path.join(HERE, "all_signals.csv"), dtype={"ledger_csv_row": "string"})
miss = pd.read_csv(os.path.join(HERE, "all_signals_missing.csv"))
uni = pd.read_csv(os.path.join(HERE, "all_signals_universe.csv"))
head = d[(~d.prev_day_rule_blocked) & (d.signal_seq == 1)].copy()
rep = d[(~d.prev_day_rule_blocked) & (d.signal_seq > 1)].copy()
blk = d[d.prev_day_rule_blocked].copy()
for x in (d, head, rep, blk):
    x["win0"] = x.R_net_0bps > 0
    x["win5"] = x.R_net_5bps > 0


def stats(g):
    if len(g) == 0:
        return dict(n=0, win_pct0="", sumR0="", avgR0="", win_pct5="", sumR5="", avgR5="")
    return dict(n=len(g), win_pct0=f"{100*g.win0.mean():.0f}%", sumR0=f"{g.R_net_0bps.sum():+.1f}", avgR0=f"{g.R_net_0bps.mean():+.2f}",
                win_pct5=f"{100*g.win5.mean():.0f}%", sumR5=f"{g.R_net_5bps.sum():+.1f}", avgR5=f"{g.R_net_5bps.mean():+.2f}")


def table(g, by, label=None):
    rows = []
    for k, gg in g.groupby(by, sort=True, observed=True):
        k = k if isinstance(k, tuple) else (k,)
        rows.append((k, stats(gg)))
    cols = ["n", "win_pct0", "sumR0", "avgR0", "win_pct5", "sumR5", "avgR5"]
    names = by if isinstance(by, list) else [by]
    out = "| " + " | ".join(names + ["signals", "win% 0bps", "total R 0bps", "avg R 0bps", "win% 5bps", "total R 5bps", "avg R 5bps"]) + " |\n"
    out += "|" + "---|" * (len(names) + 7) + "\n"
    for k, s in rows:
        out += "| " + " | ".join([str(x) for x in k] + [str(s[c]) for c in cols]) + " |\n"
    tot = stats(g)
    out += "| **all** " + "| " * (len(names) - 1) + "| " + " | ".join(str(tot[c]) for c in cols) + " |\n"
    return out


def md_table(df):
    df = df.astype(str)
    out = "| " + " | ".join(df.columns) + " |\n|" + "---|" * len(df.columns) + "\n"
    for _, r in df.iterrows():
        out += "| " + " | ".join(r) + " |\n"
    return out


for x in (d, head, rep, blk):
    x["exit_kind"] = x.exit_reason.map(lambda s: "VWAP_CROSS" if s.startswith("VWAP") else "TIME_STOP_1:30" if s.startswith("TIME") else "TARGET_2R" if s.startswith("TARGET") else "STOP" if s.startswith("STOP") else "SQUARE_OFF_15:15" if s.startswith("SQUARE") else s)
    x["hour"] = x.signal_time.str[:2] + ":00"
head["or_bucket"] = pd.qcut(head.or_width_pct, 4, duplicates="drop")
edges = head["or_bucket"].cat.categories
head["or_bucket"] = head["or_bucket"].astype(str)

# ---------------------------------------------------------------- ledger reproduction
led = A.ledger_fills()
led = led[led.date >= "2026-11-04"].copy()
matched_rows = set(d.ledger_csv_row.dropna().astype(int))
led["reproduced"] = led.row.isin(matched_rows)
unmatched = led[~led.reproduced]
best, extras_by_day = A.build_store()
diag = []
for _, r in unmatched.iterrows():
    D = date.fromisoformat(r.date)
    engine.DAY = D
    nb, tn = engine.prep_day(best[("NIFTYBEES.NS", D)]["df"], D), engine.prep_day(best[("^NSEI", D)]["df"], D)
    nbv = engine.vwap_series(nb)

    def real(last1):
        x = nb[nb.index <= last1]
        c, v = float(x.iloc[-1]["Close"]), float(nbv.loc[x.index[-1]])
        return "long" if c > v else "short" if c < v else None

    s = r.sym
    b = best.get((s, D))
    if b is None:
        diag.append((r.date, r.symbol, r.setup, "no cached bars for this symbol/day"))
        continue
    td = engine.prep_day(b["df"], D)
    rv = engine.relative_volume(A.merged_frame(best, s, D), D)
    msgs = [f"RV={rv['rv']:.2f}x ({'passes' if rv['passed'] else 'FAILS'} 2x, {rv['n_baseline']} baseline sessions)"]
    fn = engine.setup_a_signal if r.setup == "A" else engine.setup_b_signal if r.setup == "B" else None
    if fn is None:
        msgs.append("legacy zone-entry trade (pre-setup rules, no engine signal exists)")
    else:
        engine.nifty_dir = real
        sg = fn(s, td, tn)
        msgs.append("engine (with Nifty filter) signal: " + (f"{sg['time']:%H:%M} {sg['side']} @ {sg['entry']:.2f}" if sg else "none"))
        engine.nifty_dir = lambda t, side=r.side: side
        sg2 = fn(s, td, tn)
        msgs.append("with Nifty filter forced open: " + (f"{sg2['time']:%H:%M} {sg2['side']} @ {sg2['entry']:.2f}" if sg2 else "none"))
    msgs.append(f"ledger: {r.side} @ {r.entry}")
    diag.append((r.date, r.symbol, r.setup if isinstance(r.setup, str) else "legacy", "; ".join(msgs)))

# ---------------------------------------------------------------- numbers
H, N = stats(head), len(head)
sumR0, sumR5 = head.R_net_0bps.sum(), head.R_net_5bps.sum()
days = d.date.nunique()
A_days = sorted(uni.date.unique())
ph = {p: g for p, g in head.groupby("phase")}
taken, notaken = head[head.taken_in_ledger], head[~head.taken_in_ledger]
ledger_rows_n = len(led)
reproduced = int(led.reproduced.sum())
mfe1 = (head.MFE_R >= 1).mean() * 100
mfe2 = (head.MFE_R >= 2).mean() * 100
lose_after_1R = ((head.MFE_R >= 1) & (head.R_net_0bps <= 0)).sum()
hit_stop = (head.exit_kind == "STOP").sum()

md = []
md.append("# All-signals replay: Setup A and Setup B, no caps (frozen engine)\n")
md.append("Run date 5 Dec 2026 (IST). Source: `research/all_signals.py` (calls the frozen `engine.py` / `session.py`; no rule changed). Data: `research/all_signals.csv`, one row per signal. Cached Yahoo 1-minute bars only.\n")
md.append("## Plain-language summary\n")
md.append(f"- The engine fired **{N} first-signals** (Setup A + Setup B) across **{len(A_days)} trading days replayed** (4 Nov to 4 Dec; {days} of them had at least one signal), with every limit switched off. Only **{int(head.taken_in_ledger.sum())} of them** were actually traded in the ledger.")
md.append(f"- Taking *all* of them would have returned **{sumR0:+.1f}R in total at 0 bps ({head.R_net_0bps.mean():+.2f}R per signal)** and **{sumR5:+.1f}R at 5 bps per leg ({head.R_net_5bps.mean():+.2f}R per signal)**. 1R = the Rs1,000 planned risk of a trade; costs are in. Win rate {H['win_pct0']} at 0 bps, {H['win_pct5']} at 5 bps.")
md.append(f"- Phase 2 signals (4-27 Nov): {stats(ph[2])['sumR0']}R at 0 bps, {stats(ph[2])['sumR5']}R at 5 bps over {len(ph[2])} signals. Phase 3 signals (30 Nov-4 Dec): {stats(ph[3])['sumR0']}R / {stats(ph[3])['sumR5']}R over {len(ph[3])} signals.")
md.append(f"- Signals the ledger actually took: {stats(taken)['sumR0']}R at 0 bps ({len(taken)} signals). Signals the caps left out: {stats(notaken)['sumR0']}R ({len(notaken)} signals). So the cap/selection did {'not ' if taken.R_net_0bps.mean() <= notaken.R_net_0bps.mean() else ''}beat taking everything on a per-signal basis ({taken.R_net_0bps.mean():+.2f}R vs {notaken.R_net_0bps.mean():+.2f}R).")
md.append(f"- Best-case reach: {mfe1:.0f}% of signals got to at least +1R in our favour at some point, {mfe2:.0f}% to +2R. {lose_after_1R} signals reached +1R and still finished flat or at a loss.")
md.append(f"- Ledger check: **{reproduced} of {ledger_rows_n}** ledger fills since 4 Nov are reproduced exactly (same entry, stop, exit price and exit time) by the frozen engine. The {ledger_rows_n - reproduced} that are not are all 4-9 Nov (one legacy zone trade, four trades taken before the Nifty-VWAP filter was added to the close-out replay, and one 9 Nov trade whose fill is one candle earlier than the engine's earliest Setup A time); details below. Every fill from 11 Nov to 4 Dec (40 of 40) is reproduced exactly.")
md.append("- Caveat: these signals are not a portfolio. Many fire on the same morning and are strongly correlated, so adding them up overstates how much could really be traded (the Rs1L position cap and Rs2.9L equity would have stopped it). Read the totals as 'how good is a signal', not 'what would we have made'. Nothing here changes a rule.\n")

md.append("## Method and exactly what was kept / switched off\n")
md.append("""- **Frozen code**: `engine.setup_a_signal`, `engine.setup_b_signal`, `engine.simulate_exit`, `engine.relative_volume`, `engine.calc_costs`, `session.ledger_context`, `rmetrics.excursions`. Not modified.
- **Switched off**: daily trade cap (4), open-position cap (3), total-exposure cap, daily stop (-Rs2,000), news-window deferral (no window fell in this period), one-trade-per-stock for Setup B repeats.
- **Kept**: volume filter (9:16-9:45 volume >= 2x the 10-session average), Nifty-VWAP side filter (NIFTYBEES.NS VWAP, as `session.py` does), Setup A window 9:50-11:30, Setup B window 10:00-12:30, stop rules (4% cap, 0.4% minimum for B), target 2R, exits (stop/target by 1-minute order inside a 5-minute bar, stop preferred if the 5-minute H/L touches both; 5-minute VWAP-cross close; 1:30 PM time stop if not in profit; 15:15 square-off), costs (`calc_costs`), sizing (Rs1,000 risk, Rs1L cap per position) for all days, including Phase 2 days (the Phase 2 ledger used about half that size: ledger qty / replay qty is 0.46-1.0 on the 22 matched Phase 2 rows; R is unaffected except where the cap bites, but rupee figures here are on the Rs1,000-risk basis).
- **Fill convention**: entry at the close of the 5-minute signal candle (the engine's current convention). `entry`, `exit_price` are those.
- **Previous-day 5x rule: kept** as a base rule: a stock filled on the previous *ledger* trading day needs RV >= 5x. Signals that only this rule blocks are in the CSV with `prev_day_rule_blocked = True` and are **excluded from every headline number** below (they are shown in their own section). Note this rule depends on which trades the ledger took, so it is path-dependent, not purely a signal rule.
- **Setup A**: the engine returns the first A signal per stock-day (at most once, by definition). **Setup B**: first trigger = `signal_seq 1` (headline). If the first B trade exits, later B triggers on the same stock are found by calling `setup_b_signal` again with `not_before = exit time + 1 minute` (non-overlapping re-entry) and given `signal_seq` 2, 3, ... Those repeats are reported separately, not in the headline. A and B can both fire on one stock-day; both are rows (`also_other_setup_same_day`).
- **R**: `R_net = net P&L after full statutory costs / planned_risk_rs`, planned risk = qty x |entry - stop|. `R_net_0bps` uses the engine fill prices. `R_net_5bps` moves the entry and the exit price 5 bps against us (long: buy +5 bps, sell -5 bps; short mirrored) and recomputes costs on those prices, same as the realism re-run. Win = R_net > 0.
- **MFE_R / MAE_R**: best / worst price excursion from fill to exit in R of the planned stop distance, from 1-minute bars (`rmetrics.excursions`, same as the ledger columns). MAE_R = -1.0 on a stop-out.
- **or_width_pct** = (highest High - lowest Low of the 1-minute bars 9:15-9:45 inclusive) / ((High + Low)/2) x 100. Same range the engine uses for Setup A. Given for B rows too.
- **rel_volume** = engine relative volume (today's 9:16-9:45 volume / mean of the last up to 10 prior cached sessions); `rel_baseline_sessions` shows how many prior sessions were available. **nifty_side** = NIFTYBEES VWAP side at the signal candle's last minute (always equals `side` by construction).
- **taken_in_ledger**: True when `ledger.csv` has a fill the same day, same stock, side and setup (where the ledger names one) with entry within 1 paisa; `ledger_csv_row` is the line in ledger.csv; `ledger_match` says whether stop, exit price and exit time also match.
""")
nu = uni.groupby("date").size()
md.append("### Universe per day\n")
md.append("Universe = the 50 Nifty 50 names in `session.N50` + every symbol fetched on that day (the close-out and live pickles) + every symbol written in that day's `plan-YYYY-MM-DD.md` that has cached bars (names known before the open; later watchlist additions are excluded to avoid hindsight). The complete per-day list with bar counts and source is in `research/all_signals_universe.csv`.\n")
md.append("| date | symbols | of which with a signal |\n|---|---|---|")
for D_, g in uni.groupby("date"):
    md.append(f"| {D_} | {len(g)} | {d[d.date == D_].symbol.nunique()} |")
md.append("")

md.append("## Counts\n")
md.append("### Headline set (signal_seq 1, not blocked by the previous-day rule)\n")
md.append(table(head, ["setup", "side"]))
md.append("\nBy phase (2 = 4-27 Nov, Rs1L paper; 3 = 30 Nov-4 Dec, Rs3L paper):\n")
md.append(table(head, ["phase", "setup"]))
md.append("\nBy phase and side:\n")
md.append(table(head, ["phase", "side"]))
md.append("\n## R results (headline set)\n")
md.append("### Totals\n")
md.append(table(head.assign(all="all signals"), ["all"]))
md.append(f"\nIn rupees (uncapped, Rs1,000 risk each, costs included): total {head.net_pnl_0bps.sum():+,.0f} at 0 bps, {head.net_pnl_5bps.sum():+,.0f} at 5 bps.\n")
md.append("### R by exit reason\n")
md.append(table(head, ["exit_kind"]))
md.append("\n### R by exit reason and setup\n")
md.append(table(head, ["setup", "exit_kind"]))
md.append("\n### R by opening-range width bucket (quartiles of or_width_pct over the headline set)\n")
md.append(f"Quartile edges (% of mid): {', '.join(f'{iv.left:.2f}-{iv.right:.2f}' for iv in edges)}\n")
md.append(table(head, ["or_bucket"]))
md.append("\nBy bucket and setup:\n")
md.append(table(head, ["setup", "or_bucket"]))
md.append("\n### R by signal hour (IST, hour the signal candle closed in)\n")
md.append(table(head, ["hour"]))
md.append("\n### R by setup and signal hour\n")
md.append(table(head, ["setup", "hour"]))
md.append("\n### R by day\n")
md.append(table(head, ["date"]))
md.append("\n## MFE / MAE headline (headline set)\n")
md.append("| metric | all | winners (R_net_0bps>0) | losers |\n|---|---|---|---|")
w, l = head[head.win0], head[~head.win0]
for nm, f in (("mean MFE_R", lambda g: g.MFE_R.mean()), ("median MFE_R", lambda g: g.MFE_R.median()), ("mean MAE_R", lambda g: g.MAE_R.mean()), ("median MAE_R", lambda g: g.MAE_R.median())):
    md.append(f"| {nm} | {f(head):+.2f} | {f(w):+.2f} | {f(l):+.2f} |")
md.append(f"| share with MFE >= +1R | {mfe1:.0f}% | {100*(w.MFE_R>=1).mean():.0f}% | {100*(l.MFE_R>=1).mean():.0f}% |")
md.append(f"| share with MFE >= +2R | {mfe2:.0f}% | {100*(w.MFE_R>=2).mean():.0f}% | {100*(l.MFE_R>=2).mean():.0f}% |")
md.append(f"| share with MAE <= -0.5R | {100*(head.MAE_R<=-0.5).mean():.0f}% | {100*(w.MAE_R<=-0.5).mean():.0f}% | {100*(l.MAE_R<=-0.5).mean():.0f}% |")
md.append(f"\n- {lose_after_1R} of {N} signals ({100*lose_after_1R/N:.0f}%) reached +1R and still finished at or below zero (0 bps). Stops hit: {hit_stop}; targets hit: {(head.exit_kind=='TARGET_2R').sum()}.")
md.append("- MFE/MAE use full High/Low of each 1-minute bar, so the within-bar order is unknown (same convention as the ledger columns).\n")

md.append("## Other sets (kept out of the headline)\n")
md.append(f"### Setup B repeat signals (signal_seq >= 2): {len(rep)} rows\n")
md.append(table(rep, ["signal_seq"]) if len(rep) else "none\n")
md.append(f"\n### Signals blocked only by the previous-day 5x rule: {len(blk)} rows\n")
md.append(table(blk, ["setup"]) if len(blk) else "none\n")
if len(blk):
    md.append("\n" + md_table(blk[["date", "symbol", "setup", "side", "signal_time", "rel_volume", "R_net_0bps", "R_net_5bps"]]) + "\n")

md.append("## Ledger reproduction check (fills since 4 Nov)\n")
md.append(f"- Ledger fills since 4 Nov (excluding UNFILLED rows): **{ledger_rows_n}**. Reproduced exactly inside the signal set (entry, stop, exit price and exit time all identical): **{reproduced}**. Rows flagged `taken_in_ledger` in the CSV: {int(d.taken_in_ledger.sum())}.")
mm = d[d.taken_in_ledger & (d.ledger_match != "exact (entry, stop, exit price+time)")]
md.append(f"- Taken but not an exact match: {len(mm)}.")
md.append("- Not reproduced, with the reason found by re-running the frozen engine on the stock/day:\n")
md.append("| date | symbol | setup | diagnosis |\n|---|---|---|---|")
for r in diag:
    md.append("| " + " | ".join(r) + " |")
md.append("\nRemaining dependence on the ledger: the previous-day 5x rule uses the real ledger fills, so a row can differ if the ledger path differed. Quantities differ on Phase 2 rows (the ledger used about half the size); R is compared, not rupees.\n")
md.append("Reading of the six: POWERGRID (4 Nov) was a legacy zone trade and fails the 2x volume filter today. DABUR and PIIND (5 Nov) and BHARTIARTL and PIIND (6 Nov) reproduce at the ledger's exact entry price only when the Nifty-VWAP filter is forced open: the close-out replay scripts of 5-6 Nov (`replay_2026-11-06.py`) did not apply that filter, which was added from 9-11 Nov on. With the filter on, DABUR/PIIND move to a later signal (10:45) and the 6 Nov trades disappear, so those four ledger trades are not in the filtered signal set. SBIN (9 Nov) was filled at 09:50 at 1045.85, one 5-minute candle earlier than the engine's earliest Setup A decision time (09:55, 1045.00); the window and fill timing on that day were evidently an earlier variant. This is not resolved beyond that; I did not try to change the engine to match it.\n")

md.append("## Missing data and caveats\n")
mm_ = miss[miss.issue.str.startswith(("no cached", "incomplete", "Nifty"))]
if len(mm_) == 0:
    md.append("- No universe symbol was missing bars on a replayed day, and no day was incomplete (all frames had at least 350 of 361 one-minute bars 9:15-15:15).")
else:
    md.append(md_table(mm_))
md.append("- Days with no cached bars at all (market holidays): 10 Nov, 24 Nov. No signal can exist on them.")
md.append("- `ledger.csv` rows from 4 Nov (POWERGRID) and the pre-5 Nov rows are legacy zone entries; they have no engine signal.")
md.append("- Bars come from several Yahoo fetches over time. Per (symbol, day) the most complete cached frame was used. For 4-9 Nov most Nifty 50 names exist only because a later fetch reached back; the 10-session volume baseline for those days therefore has fewer prior sessions for some stocks (`rel_baseline_sessions`).")
md.append(f"- {int(d.day_open_at_end.sum())} rows (flag `day_open_at_end`) are square-offs where the last cached bar is 15:14, not 15:15 (the 15:15 bar was absent in Yahoo for that stock-day); the engine exits at the last available close, exactly as the ledger would.")
md.append("- The frozen engine always applies the Nifty-VWAP filter; the 5-6 Nov trades in the ledger were taken without it (see the reproduction section).")
md.append("- Costs: `calc_costs` (Rs40 brokerage + statutory) for every row, including 4-9 Nov, where the ledger itself used the same cost model from 5 Nov.\n")
md.append("## Files\n")
md.append("- `research/all_signals.py` (driver) - `research/all_signals_summary.py` (this report) - `research/all_signals.csv` - `research/all_signals_universe.csv` - `research/all_signals_missing.csv`\n")
open(os.path.join(HERE, "all_signals_SUMMARY.md"), "w").write("\n".join(md))
print("written; headline", N, sumR0, sumR5, "reproduced", reproduced, ledger_rows_n)
