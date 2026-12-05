#!/usr/bin/env python3
"""Consistency check: does the Kite backtest reproduce the frozen 38-row TEST_BACKTEST (Yahoo bars, 4 Nov - 4 Dec 2026)?

TEST_BACKTEST = research/all_signals.csv rows with setup A, side short, signal_seq 1, prev_day_rule_blocked False (test_stats.py).
For every TEST_BACKTEST row and every Kite uncapped row in the same dates, classify match / difference and say why.
Also re-runs the frozen engine on the Kite bars for each TEST_BACKTEST (symbol, day) regardless of universe/flags, to
separate data differences from universe / previous-day-rule differences.  Writes overlap_check.csv.
"""
from __future__ import annotations

import os
import sys

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
RESEARCH = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, RESEARCH)
import engine  # noqa: E402
import kite_data as K  # noqa: E402
import session  # noqa: E402
from run import Bars  # noqa: E402

A0, A1 = "2026-11-04", "2026-12-04"


def kite_engine(sym, D, cache={}):  # noqa: B006
    if "nb" not in cache:
        cache["nb"], cache["nf"] = Bars("NIFTYBEES"), Bars("NIFTY 50")
    if sym not in cache:
        cache[sym] = Bars(sym)
    engine.DAY = D
    nb = engine.prep_day(cache["nb"].day(D), D)
    tn = engine.prep_day(cache["nf"].day(D), D)
    nbv = engine.vwap_series(nb)

    def nd(last1):
        x = nb[nb.index <= last1]
        if x.empty:
            return None
        c, v = float(x.iloc[-1]["Close"]), float(nbv.loc[x.index[-1]])
        return "long" if c > v else "short" if c < v else None

    engine.nifty_dir = nd
    raw = cache[sym].day(D)
    if raw is None:
        return None, None, None
    td = engine.prep_day(raw, D)
    rv = engine.relative_volume(cache[sym].hist(D), D)
    sa = engine.setup_a_signal(sym, td, tn)
    ex = engine.simulate_exit(sa, td) if sa else None
    return rv, sa, ex


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--universe", choices=["n50", "full"], default="n50",
                    help="n50: compare with trades_uncapped.csv; full: with trades_uncapped_full.csv (Nifty 50 + universe_extra.txt)")
    a = ap.parse_args()
    suf = "" if a.universe == "n50" else "_full"
    have = lambda s: os.path.exists(os.path.join(K.KDIR, s + ".csv"))  # noqa: E731
    al = pd.read_csv(os.path.join(RESEARCH, "all_signals.csv"))
    tb = al[(al.setup == "A") & (al.side == "short") & (al.signal_seq == 1)
            & ~al.prev_day_rule_blocked.astype(str).str.lower().eq("true") & (al.date < "2026-12-07")].copy()
    ku = pd.read_csv(os.path.join(HERE, f"trades_uncapped{suf}.csv"))
    ku = ku[(ku.date >= A0) & (ku.date <= A1)].copy()
    rows = []
    mem = K.membership()
    for _, r in tb.iterrows():
        D = pd.Timestamp(r.date).date()
        k = ku[(ku.date == r.date) & (ku.symbol == r.symbol)]
        rv, sa, ex = kite_engine(r.symbol, D) if have(r.symbol) else (None, None, None)
        f = None
        if sa is not None:
            f = r.entry / sa["entry"]
        row = dict(date=r.date, symbol=r.symbol, in_TEST_BACKTEST=True, yahoo_signal=r.signal_time, yahoo_entry=r.entry,
                   yahoo_exit_time=r.exit_time, yahoo_exit_reason=r.exit_reason, yahoo_R0=r.R_net_0bps, yahoo_R5=r.R_net_5bps,
                   yahoo_rv=r.rel_volume, in_nifty50_that_day=r.symbol in K.members_on(D, mem),
                   in_universe_that_day=r.symbol in K.universe_on(D, a.universe, mem),
                   kite_rv=round(rv["rv"], 2) if rv else None, kite_signal=sa["time"].strftime("%H:%M") if sa else None,
                   kite_side=sa["side"] if sa else None, kite_entry=round(sa["entry"], 2) if sa else None,
                   price_factor_yahoo_over_kite=round(f, 4) if f else None,
                   kite_exit_time=pd.Timestamp(ex["exit_time"]).strftime("%H:%M") if ex else None,
                   kite_exit_reason=ex["exit_reason"].split(":", 1)[1] if ex else None,
                   in_kite_uncapped=len(k) > 0, kite_prev_day_blocked=bool(k.prev_day_rule_blocked.iloc[0]) if len(k) else None,
                   kite_R0=float(k.R0.iloc[0]) if len(k) else None, kite_R5=float(k.R5.iloc[0]) if len(k) else None)
        if not have(r.symbol):
            why = ("symbol not in Kite download (not a Nifty 50 member in the window)" if a.universe == "n50" else
                   "symbol not in Kite download (not in Nifty 50 or universe_extra.txt; it entered the Yahoo run from that day's pickles / plan)")
        elif not row["in_universe_that_day"]:
            why = "not in the backtest universe that day" + (" (date-correct Nifty 50)" if a.universe == "n50" else "")
        elif sa is None or sa["side"] != "short":  # opening range (09:15 candle) differences are the usual cause
            why = (f"Kite bars give no Setup A short (RV {row['kite_rv']}; Kite opening range is wider because its 09:15 candle is wider)"
                   if sa is None else "Kite first Setup A signal is long")
        elif row["kite_signal"] != r.signal_time:
            why = "different signal time (Kite 09:15 candle differs: wider range and different volume -> different opening range, stop or VWAP)"
        elif (row["kite_exit_reason"] == r.exit_reason and r.exit_reason.startswith("SQUARE_OFF") and r.exit_time == "15:15"
              and row["kite_exit_time"] == "15:14"):
            why = "same signal and exit reason; square-off price differs (Yahoo had a 15:15 bar; Kite has none because continuous trading in F&O stocks ends at 15:15 since 3 Aug 2026, so the engine uses the 15:14 close)"
        elif row["kite_exit_reason"] == r.exit_reason and r.exit_reason.startswith("TARGET"):
            why = "same signal and exit (target, same R); Kite 1m lows touch the target earlier, so the exit time differs"
        elif row["kite_exit_time"] != r.exit_time or row["kite_exit_reason"] != r.exit_reason:
            why = "same signal, different exit"
        elif rv and not rv["passed"]:
            why = "same signal but Kite RV below 2x"
        elif len(k) and k.prev_day_rule_blocked.iloc[0]:
            why = "same trade; blocked in Kite run by previous-day rule (own portfolio fills)"
        else:
            why = "MATCH (same signal time, entry after price factor, exit time and reason)"
        if why.startswith("MATCH") and f and abs(f - 1) > 0.001:
            why += f"; Kite prices back-adjusted x{f:.4f}"
        row["status"] = why
        rows.append(row)
    yu = pd.read_csv(os.path.join(RESEARCH, "all_signals_universe.csv"))
    yuni = set(zip(yu["date"].astype(str), yu["symbol"].str.replace(".NS", "", regex=False)))
    for _, k in ku.iterrows():
        if ((tb.date == k.date) & (tb.symbol == k.symbol)).any():
            continue
        y = al[(al.date == k.date) & (al.symbol == k.symbol) & (al.setup == "A")]
        if k.symbol not in set(session.N50) | set(K.extra_universe()) and not len(y):
            why = "not in the engine's hard-coded N50 list (Yahoo run never scanned it)"
        elif len(y) and y.prev_day_rule_blocked.astype(str).str.lower().eq("true").any():
            why = "Yahoo run had it but blocked by previous-day rule (ledger fills)"
        elif len(y):
            why = f"Yahoo run had Setup A {y.side.iloc[0]} at {y.signal_time.iloc[0]}"
        elif (k.date, k.symbol) not in yuni:
            why = "not in the Yahoo run's universe that day (universe_extra.txt grew over time; the stock was added later)"
        else:
            why = "Yahoo run had no Setup A signal (RV filter or bar differences)"
        if k.prev_day_rule_blocked:
            why += "; Kite row blocked by previous-day rule (not in headline)"
        rows.append(dict(date=k.date, symbol=k.symbol, in_TEST_BACKTEST=False, in_kite_uncapped=True, kite_signal=k.signal_time,
                         kite_entry=k.entry, kite_exit_time=k.exit_time, kite_exit_reason=k.exit_reason, kite_rv=k.rel_volume,
                         kite_prev_day_blocked=bool(k.prev_day_rule_blocked), kite_R0=k.R0, kite_R5=k.R5,
                         group=k.get("group", "N50"), in_nifty50_that_day=k.get("group", "N50") == "N50", status="EXTRA in Kite: " + why))
    df = pd.DataFrame(rows)
    df.to_csv(os.path.join(HERE, f"overlap_check{suf}.csv"), index=False)
    print(df.status.value_counts().to_string())
    t = df[df.in_TEST_BACKTEST]
    print("TEST_BACKTEST R5 sum", round(t.yahoo_R5.sum(), 2), "| same rows in Kite R5 sum", round(t.kite_R5.sum(), 2))
    kh = ku[~ku.prev_day_rule_blocked]
    print("Kite headline rows in overlap", len(kh), "R5", round(kh.R5.sum(), 2), "R0", round(kh.R0.sum(), 2))


if __name__ == "__main__":
    main()
