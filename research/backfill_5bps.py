#!/usr/bin/env python3
"""Backfill the 5 bps booking columns of ledger.csv for rows logged before the fixed test (5 Dec 2026).

Source: research/realism/rerun_trades.csv, variant b (5 bps adverse slippage per leg, everything else as logged).
New ledger columns:  strategy, entry_5bps, exit_5bps, net_pnl_5bps, R_5bps
  strategy = "full" for every row before 7 Dec (all setups, both sides); rows without a fill (PHASE*_START, UNFILLED) stay blank.
  R_5bps   = net_pnl_5bps / planned_risk_rs (same denominator as R).
Matching key: date + symbol + qty + entry (signal_entry) - no row is matched twice. Rows that cannot be matched are
LEFT BLANK and listed (nothing is invented).  Idempotent; writes ledger.bak.<date>-5bps once.
"""
import shutil
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
led_path = ROOT / "ledger.csv"
rr = pd.read_csv(ROOT / "research/realism/rerun_trades.csv")
led = pd.read_csv(led_path)
bak = ROOT / "ledger.bak.20261205-5bps"
if not bak.exists():
    shutil.copy2(led_path, bak)
for c in ["strategy", "entry_5bps", "exit_5bps", "net_pnl_5bps", "R_5bps"]:
    if c not in led.columns:
        led[c] = None
used, missing, filled = set(), [], 0
fill_mask = led["exit"].notna() & ~led["exit_reason"].astype(str).str.startswith("UNFILLED") & ~led["symbol"].astype(str).str.endswith("_START")
for i, r in led[fill_mask].iterrows():
    if pd.notna(r.get("net_pnl_5bps")):
        filled += 1
        continue
    c = rr[(rr["date"].astype(str) == str(r["date"])) & (rr["symbol"] == r["symbol"]) & (rr["qty"].astype(float) == float(r["qty"]))
           & ((rr["signal_entry"].astype(float) - float(r["entry"])).abs() < 0.011)]
    c = c[[j not in used for j in c.index]]
    if c.empty or pd.isna(c.iloc[0]["b_slip5bps__net"]):
        missing.append((r["date"], r["symbol"]))
        continue
    j = c.index[0]
    used.add(j)
    x = c.iloc[0]
    led.at[i, "entry_5bps"] = round(float(x["b_slip5bps__entry"]), 4)
    led.at[i, "exit_5bps"] = round(float(x["b_slip5bps__exit"]), 4)
    led.at[i, "net_pnl_5bps"] = round(float(x["b_slip5bps__net"]), 2)
    risk = r["planned_risk_rs"]
    led.at[i, "R_5bps"] = round(float(x["b_slip5bps__net"]) / float(risk), 2) if pd.notna(risk) and risk else None
    filled += 1
    led.at[i, "strategy"] = "full"
led.loc[fill_mask & led["strategy"].isna(), "strategy"] = "full"
led.to_csv(led_path, index=False)
print(f"fills {int(fill_mask.sum())}; 5 bps booked {int((led.loc[fill_mask,'net_pnl_5bps'].notna()).sum())}; unmatched {missing}")
