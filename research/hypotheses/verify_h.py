#!/usr/bin/env python3
"""Code checks for run_h.py (development step (a) in PREREGISTRATION.md).  Usage: verify_h.py TAG [END_DATE]"""
import os, sys
import pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); RES = os.path.join(HERE, "results"); BT = os.path.join(os.path.dirname(HERE), "backtest_1y")
tag = sys.argv[1]; d0, d1 = (sys.argv[2], sys.argv[3]) if len(sys.argv) > 3 else ("2025-12-15", "2026-06-11")
ok = True
def chk(name, cond, extra=""):
    global ok; ok &= bool(cond); print(("PASS " if cond else "FAIL ") + name + (f"  [{extra}]" if extra else ""))
KEY = ["date", "symbol", "signal_time", "entry", "stop", "target", "qty", "exit_price", "exit_time", "exit_reason", "R0", "R5", "R5_real", "prev_day_rule_blocked"]
for view in ("uncapped", "portfolio"):
    a0 = pd.read_csv(os.path.join(RES, f"A0_{tag}_{view}.csv"))
    bt = pd.read_csv(os.path.join(BT, f"trades_{view}_full.csv")); bt = bt[(bt.date >= d0) & (bt.date <= d1)]
    k = [c for c in KEY if c in a0.columns and c in bt.columns]
    x, y = a0[k].reset_index(drop=True), bt[k].reset_index(drop=True)
    chk(f"A0 {view} reproduces backtest_1y full-universe rows {d0}..{d1}", len(x) == len(y) and x.equals(y), f"{len(x)} vs {len(y)} rows")
a0 = pd.read_csv(os.path.join(RES, f"A0_{tag}_uncapped.csv")); c2 = pd.read_csv(os.path.join(RES, f"C2_{tag}_uncapped.csv"))
c1 = pd.read_csv(os.path.join(RES, f"C1_{tag}_uncapped.csv"))
sig = ["date", "symbol", "signal_time", "entry", "stop", "target", "qty"]
chk("C2 has exactly A0's signals", a0[sig].equals(c2[sig]), f"{len(a0)} vs {len(c2)}")
chk("C1 shorts == C2 signals", c1[c1.side == "short"][sig].reset_index(drop=True).equals(c2[sig].reset_index(drop=True)))
chk("no VWAP_CROSS exit in C1/C2 (engine or realism)", not any(d.exit_reason.str.contains("VWAP").any() or d.real_exit_reason.astype(str).str.contains("VWAP").any() for d in (c1, c2)))
m = a0.merge(c2, on=sig, suffixes=("_a", "_c"))
keep = m[m.exit_reason_a != "VWAP_CROSS"]
same = (keep.exit_reason_a == keep.exit_reason_c) & (keep.exit_time_a == keep.exit_time_c) & (keep.exit_price_a == keep.exit_price_c)
chk("every non-VWAP-cross A0 trade keeps the identical exit in C2", same.all(), f"{int(same.sum())}/{len(keep)}")
ch = m[m.exit_reason_a == "VWAP_CROSS"]
later = (pd.to_datetime(ch.exit_time_c, format="%H:%M") >= pd.to_datetime(ch.exit_time_a, format="%H:%M")).all()
chk("former VWAP-cross trades exit at the same time or later in C2", later)
c3 = pd.read_csv(os.path.join(RES, f"C3_{tag}_uncapped.csv"))
chk("C3 rows are all Setup B", (c3.setup == "B").all(), f"{len(c3)} rows, sides {c3.side.value_counts().to_dict()}")
print("ALL CHECKS PASS" if ok else "SOME CHECKS FAILED")
