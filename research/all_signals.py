#!/usr/bin/env python3
"""All-signals replay (reviewer request, 5 Dec 2026).  NO RULE IS CHANGED.

Imports the frozen engine.py / session.py and calls their own functions
(engine.setup_a_signal, engine.setup_b_signal, engine.simulate_exit, engine.relative_volume,
engine.calc_costs, session.ledger_context, rmetrics.excursions).  Nothing in engine.py / session.py is edited.

What is switched OFF (and only this): daily trade cap (4), open-position cap (3), total-exposure cap, daily stop,
one-trade-per-stock-per-day for Setup B repeats, news-window deferral (none of the days since 4 Nov had a window anyway).
What is KEPT unchanged: volume filter (>=2x), Nifty-VWAP filter (NIFTYBEES.NS), setup windows, stop/target rules,
exits (target 2R, stop, 5m VWAP cross, 1:30 time stop, 15:15 square-off), costs, sizing (Rs1,000 risk, Rs1L cap),
fill = close of the signal candle, previous-day 5x rule (kept as a base rule; the signals it alone blocks are
produced as extra rows flagged prev_day_rule_blocked=True and kept out of the headline numbers).

Setup A: engine returns the FIRST signal per stock per day (by definition) -> at most one A row per stock-day.
Setup B: engine returns the first trigger; further triggers are produced by calling engine.setup_b_signal again with
         not_before = (previous B trade's exit time + 1 minute), i.e. re-entry only after the earlier B trade has exited
         (non-overlapping). signal_seq = 1,2,3...  Headline numbers use signal_seq == 1 only (the engine's natural signal).
A and B can both fire on the same stock-day; both are recorded (also_other_setup_same_day flag).

Bars: cached Yahoo 1m bars only (research/raw_1m_*.pkl), per (symbol, day) the most complete cached frame
(ties: the day's own close-out pickle, then non-live, then latest).  Nothing is fetched or invented.

Run:  python3 research/all_signals.py
Writes research/all_signals.csv, research/all_signals_missing.csv, research/all_signals_universe.csv
"""
from __future__ import annotations

import glob
import os
import pickle
import re
import sys
from datetime import date, time

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import engine  # noqa: E402
import rmetrics  # noqa: E402
import session  # noqa: E402

TZ = "Asia/Calcutta"
START, END = date(2026, 11, 4), date(2026, 12, 4)
SLIP = 5e-4
SKIP = ("^NSEI", "NIFTYBEES.NS")
PHASE3_START = date(2026, 11, 30)
MIN_BARS = 350  # of 361 possible 09:15..15:15 bars; below this a (symbol, day) is listed as incomplete


# ------------------------------------------------------------------ data store
def build_store():
    """best[(sym, day)] = dict(n, own, live, file, df)   +   extras_by_day[day] = set of symbols in that day's pickles."""
    best, extras_by_day, files = {}, {}, sorted(glob.glob(os.path.join(HERE, "raw_1m_2026-*.pkl")))
    for f in files:
        base = os.path.basename(f)
        m = re.match(r"raw_1m_(\d{4}-\d{2}-\d{2})(.*)\.pkl$", base)
        fday = date.fromisoformat(m.group(1))
        live = "live" in base
        try:
            data = pickle.load(open(f, "rb"))
        except Exception as e:  # noqa: BLE001
            print("cannot read", base, e)
            continue
        for s, df in data.items():
            if df is None or len(df) == 0:
                continue
            if df.index.tz is None:
                df.index = df.index.tz_localize("UTC").tz_convert(TZ)
            else:
                df.index = df.index.tz_convert(TZ)
            if s not in SKIP:
                extras_by_day.setdefault(fday, set()).add(s)
            x = df[df.index.time <= time(15, 15)]
            for d, g in x.groupby(x.index.date):
                key = (s, d)
                own = (d == fday and not live)
                cand = dict(n=len(g), own=own, live=live, file=base, df=g[~g.index.duplicated(keep="last")].sort_index())
                cur = best.get(key)
                rank = lambda c: (c["n"], c["own"], not c["live"])  # noqa: E731
                if cur is None or rank(cand) >= rank(cur):
                    best[key] = cand
    return best, extras_by_day


def merged_frame(best, sym, upto):
    parts = [v["df"] for (s, d), v in best.items() if s == sym and d <= upto]
    if not parts:
        return pd.DataFrame()
    df = pd.concat(parts)
    return df[~df.index.duplicated(keep="last")].sort_index()


# ------------------------------------------------------------------ helpers
def net_pnl(side, qty, entry, exit_, slip=0.0):
    sgn = 1 if side == "long" else -1
    e = entry * (1 + sgn * slip)
    x = exit_ * (1 - sgn * slip)
    g = (x - e) * qty * sgn
    c = engine.calc_costs(side, qty, e, x)["total"]
    return g - c, g, c


def ledger_fills():
    led = pd.read_csv(os.path.join(os.path.dirname(HERE), "ledger.csv"))
    led = led[(~led["symbol"].astype(str).str.endswith("_START")) & led["exit"].notna()
              & (~led["exit_reason"].astype(str).str.startswith("UNFILLED"))].copy()
    led["setup"] = led["exit_reason"].astype(str).str.extract(r"^Setup([AB]):")[0]
    ymap = {"HPCL": "HINDPETRO"}
    led["sym"] = led["symbol"].map(lambda s: ymap.get(s, s)) + ".NS"
    led["row"] = led.index + 2  # csv line number
    return led


def signals_for_day(D, nb_raw, ns_raw, items, filled_y):
    """Every Setup A / Setup B signal for one day, ignoring all caps (frozen engine functions).

    items[sym] = dict(day=<that day's 1m bars (<=15:15)>, hist=<all bars up to D for the relative-volume baseline>,
                      n=<bar count>, file=<label of the bar source>, source=<universe source label>)
    nb_raw / ns_raw = NIFTYBEES.NS / ^NSEI frames containing day D.
    Returns the list of row dicts (the ledger-match columns are left blank).  Used by main() below (history) and by
    session.py close (daily shadow log), so both come from the same code.
    """
    rows = []
    engine.DAY = D
    nb, tn = engine.prep_day(nb_raw, D), engine.prep_day(ns_raw, D)
    nbv = engine.vwap_series(nb)

    def nifty_dir(last1, nb=nb, nbv=nbv):  # identical to session.py's definition
        x = nb[nb.index <= last1]
        if x.empty:
            return None
        c, v = float(x.iloc[-1]["Close"]), float(nbv.loc[x.index[-1]])
        return "long" if c > v else "short" if c < v else None

    engine.nifty_dir = nifty_dir
    for s in sorted(items):
        it = items[s]
        td = engine.prep_day(it["day"], D)
        if td.empty:
            continue
        df = it["hist"]
        rv = engine.relative_volume(df, D)
        if not rv["passed"]:
            continue
        blocked = (s in filled_y) and rv["rv"] < 5
        sigs = []
        sa = engine.setup_a_signal(s, td, tn)
        if sa:
            sigs.append((sa, 1))
        sb = engine.setup_b_signal(s, td, tn)
        seq = 1
        while sb:
            sigs.append((sb, seq))
            ex = engine.simulate_exit(sb, td)
            seq += 1
            sb = engine.setup_b_signal(s, td, tn, not_before=pd.Timestamp(ex["exit_time"]) + pd.Timedelta(minutes=1))
        has = {x["setup"] for x, q in sigs}
        hi, lo, mid = engine.opening_range(td)
        for x, q in sigs:
            ex = engine.simulate_exit(x, td)
            qty, side = x["qty"], x["side"]
            risk = rmetrics.planned_risk(qty, x["entry"], x["stop"])
            n0, g0, c0 = net_pnl(side, qty, x["entry"], ex["exit"])
            n5, g5, c5 = net_pnl(side, qty, x["entry"], ex["exit"], SLIP)
            xt = pd.Timestamp(ex["exit_time"])
            kind = rmetrics.reason_kind(ex["exit_reason"])
            m = rmetrics.excursions(side, x["entry"], x["stop"], x["target"], td, x["time"], xt, kind, ex["exit"])
            last1 = engine.last_bar_in_bucket(td, x["label"])
            still_open = kind == "SQUARE_OFF" and td.index[-1].time() < time(15, 15)
            rows.append(dict(
                date=D.isoformat(), phase=3 if D >= PHASE3_START else 2, symbol=s[:-3], setup=x["setup"], side=side,
                signal_seq=q, signal_time=x["time"].strftime("%H:%M"), entry=round(x["entry"], 2), stop=round(x["stop"], 2),
                target=round(x["target"], 2), exit_price=round(ex["exit"], 2), exit_time=xt.strftime("%H:%M"),
                exit_reason=ex["exit_reason"].split(":", 1)[1], qty=qty, planned_risk_rs=round(risk, 2),
                gross_pnl_0bps=round(g0, 2), costs_0bps=round(c0, 2), net_pnl_0bps=round(n0, 2),
                net_pnl_5bps=round(n5, 2),
                R_net_0bps=round(n0 / risk, 3), R_net_5bps=round(n5 / risk, 3),
                MFE_R=m["MFE_R"] if m else None, MAE_R=m["MAE_R"] if m else None,
                or_width_pct=round((hi - lo) / mid * 100, 3), rel_volume=round(rv["rv"], 2),
                nifty_side=nifty_dir(last1), stop_kind=x["stop_kind"], rel_baseline_sessions=rv["n_baseline"],
                prev_day_rule_blocked=bool(blocked), also_other_setup_same_day=len(has) > 1,
                universe_source=it["source"], bar_file=it["file"], day_open_at_end=bool(still_open),
                taken_in_ledger="", ledger_csv_row="", ledger_match=""))
    return rows


def main():
    best, extras_by_day = build_store()
    days = sorted({d for (s, d) in best if s == "NIFTYBEES.NS" and START <= d <= END})
    led = ledger_fills()
    rows, missing, uni_rows = [], [], []
    for D in days:
        nbf, nsf = best.get(("NIFTYBEES.NS", D)), best.get(("^NSEI", D))
        if nbf is None or nsf is None:
            missing.append(dict(date=D, symbol="NIFTYBEES.NS/^NSEI", issue="Nifty proxy bars missing - day skipped"))
            continue
        eq0, filled_y, fy_date = session.ledger_context(D)
        extras = {s for s in extras_by_day.get(D, set())}  # symbols fetched that day (close-out + live pickles)
        n50 = {x + ".NS" for x in session.N50}
        known = {s for (s, d) in best if s.endswith(".NS")}
        plan_named = set()
        pp = os.path.join(HERE, f"plan-{D}.md")
        if os.path.exists(pp):  # names written in that day's pre-market plan (known at the time, no hindsight)
            toks = set(re.findall(r"\b[A-Z][A-Z&\-]{2,}\b", open(pp).read()))
            plan_named = {t + ".NS" for t in toks if (t + ".NS") in known and (t + ".NS") not in SKIP}
        universe = sorted(n50 | extras | plan_named)
        items = {}
        for s in universe:
            srcl = "+".join(k for k, v in (("N50", s in n50), ("day-pickle", s in extras), ("plan-named", s in plan_named)) if v)
            b = best.get((s, D))
            uni_rows.append(dict(date=D, symbol=s, source=srcl, bars=b["n"] if b else 0, bar_file=b["file"] if b else ""))
            if b is None:
                missing.append(dict(date=D, symbol=s, issue=f"no cached bars on this day ({srcl})"))
                continue
            if b["n"] < MIN_BARS:
                missing.append(dict(date=D, symbol=s, issue=f"incomplete day: {b['n']} of 361 bars (09:15-15:15)"))
            items[s] = dict(day=b["df"], hist=merged_frame(best, s, D), n=b["n"], file=b["file"], source=srcl)
        rows += signals_for_day(D, nbf["df"], nsf["df"], items, filled_y)
    df = pd.DataFrame(rows)
    df["taken_in_ledger"] = False
    df["ledger_csv_row"] = pd.Series([None] * len(df), dtype="object")
    df["ledger_match"] = pd.Series([""] * len(df), dtype="object")
    # ---- ledger match
    for i, r in df.iterrows():
        cand = led[(led["date"] == r["date"]) & (led["sym"] == r["symbol"] + ".NS") & (led["side"] == r["side"])]
        if cand.empty:
            df.at[i, "taken_in_ledger"] = False
            continue
        cand = cand[(cand["setup"].isna()) | (cand["setup"] == r["setup"])]
        hit = None
        for _, c in cand.iterrows():
            if abs(c["entry"] - r["entry"]) <= 0.011:
                hit = c
        if hit is None:
            df.at[i, "taken_in_ledger"] = False
            continue
        df.at[i, "taken_in_ledger"] = True
        df.at[i, "ledger_csv_row"] = int(hit["row"])
        same_exit = abs(hit["exit"] - r["exit_price"]) <= 0.011 and str(hit["exit_time"]) == r["exit_time"]
        same_stop = abs(hit["stop"] - r["stop"]) <= 0.011
        df.at[i, "ledger_match"] = "exact (entry, stop, exit price+time)" if same_exit and same_stop else \
            "entry same; stop differs" if not same_stop else "entry+stop same; exit differs"
    df.to_csv(os.path.join(HERE, "all_signals.csv"), index=False)
    pd.DataFrame(missing).to_csv(os.path.join(HERE, "all_signals_missing.csv"), index=False)
    pd.DataFrame(uni_rows).to_csv(os.path.join(HERE, "all_signals_universe.csv"), index=False)
    print("days", len(days), "rows", len(df), "missing items", len(missing))


if __name__ == "__main__":
    main()
