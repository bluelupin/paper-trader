#!/usr/bin/env python3
"""Backfill planned_risk_rs, R, MFE_R, MAE_R into ledger.csv from real saved Yahoo 1-minute bars.

Run once (idempotent: recomputes the four columns). New rows get the same columns from session.py.
Fill/exit bar times are taken from the ledger text and then CHECKED against the bars (the fill price must equal
the close of the signal candle, or the first print for 9:15 fills; the exit price must equal the bar close it
claims). Rows whose bars are missing or do not reconcile are left blank and listed in backfill_r_report.txt.
"""
from __future__ import annotations

import glob
import pickle
import re
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
import rmetrics  # noqa: E402

TZ = "Asia/Calcutta"
M = pd.Timedelta(minutes=1)
_cache: dict = {}


def load(fn):
    if fn not in _cache:
        _cache.clear()
        _cache[fn] = pickle.load(open(fn, "rb"))
    return _cache[fn]


def bars(sym, day):
    key = f"{sym}.NS"
    files = sorted(glob.glob(str(HERE / f"raw_1m_{day}*.pkl")))
    files += sorted((f for f in glob.glob(str(HERE / "raw_1m_*.pkl")) if f not in files), reverse=True)
    for fn in files:
        raw = load(fn)
        if key in raw:
            b = raw[key]
            b = b[b.index.date == pd.Timestamp(day).date()]
            b = b[b.index.time <= pd.Timestamp("15:15").time()]
            if len(b) > 300:
                return b, Path(fn).name
    return None, None


def at(b, ts):
    return b.loc[ts] if ts in b.index else None


def tstamp(day, hhmm):
    return pd.Timestamp(f"{day} {hhmm}", tz=TZ)


def main():
    path = ROOT / "ledger.csv"
    led = pd.read_csv(path)
    for c in ["planned_risk_rs", "R", "MFE_R", "MAE_R"]:
        led[c] = pd.NA
    report, ok = [], 0
    for i, r in led.iterrows():
        sym = str(r["symbol"])
        if sym.endswith("_START") or pd.isna(r["exit"]) or str(r["exit_reason"]).startswith("UNFILLED"):
            continue
        risk = rmetrics.planned_risk(r["qty"], r["entry"], r["stop"])
        led.at[i, "planned_risk_rs"] = round(risk, 2)
        led.at[i, "R"] = round(float(r["pnl"]) / risk, 2)
        day, side, entry, stop, tgt, ex = r["date"], r["side"], float(r["entry"]), float(r["stop"]), float(r["target"]), float(r["exit"])
        tag = f"{day} {sym}"
        b, src = bars(sym, day)
        if b is None:
            report.append(f"MISSING BARS  {tag}: no saved 1-minute bars (R filled, MFE/MAE blank)")
            continue
        m = re.search(r"filled (\d\d:\d\d)", str(r["exit_reason"]))
        T = tstamp(day, m.group(1)) if m else None
        kind = rmetrics.reason_kind(r["exit_reason"])
        fill_t, how = None, ""
        if T is not None:
            for cand, lab in ((T, "5m close"), (T + 5 * M, "5m start label")):
                bb = at(b, cand - M)
                if bb is not None and abs(float(bb["Close"]) - entry) < 0.0051:
                    fill_t, how = cand, lab
                    break
            if fill_t is None:
                bb = at(b, T)
                if bb is not None and abs(float(bb["Open"]) - entry) < 0.0051:
                    fill_t, how = T, "first print (open)"
        if fill_t is None:
            report.append(f"NO RECONCILE  {tag}: fill {m.group(1) if m else '?'} at {entry} does not match a bar in {src}; left blank")
            continue
        E = tstamp(day, str(r["exit_time"]))
        if kind in ("STOP", "TARGET"):
            exit_t = E
        elif kind == "SQUARE_OFF":
            exit_t = E
        else:
            exit_t = None
            for cand in (E, E + 5 * M):
                bb = at(b, cand - M)
                if bb is not None and abs(float(bb["Close"]) - ex) < 0.0051:
                    exit_t = cand
                    break
            if exit_t is None:
                report.append(f"NO RECONCILE  {tag}: exit {ex} at {r['exit_time']} does not match a bar close in {src}; left blank")
                continue
        res = rmetrics.excursions(side, entry, stop, tgt, b, fill_t, exit_t, kind, ex)
        if res is None or not res["verified"]:
            report.append(f"NO RECONCILE  {tag}: {res['note'] if res else 'no bars in window'}; left blank")
            continue
        led.at[i, "MFE_R"], led.at[i, "MAE_R"] = res["MFE_R"], res["MAE_R"]
        ok += 1
        extra = f" [{res['note']}]" if res["note"] else ""
        report.append(f"ok            {tag}: fill read as {how} {fill_t:%H:%M}, bars {res['n_bars']} ({src}){extra}")
    led.to_csv(path, index=False)
    (HERE / "backfill_r_report.txt").write_text("\n".join(report) + f"\n\nMFE/MAE filled for {ok} rows\n")
    print("\n".join(l for l in report if not l.startswith("ok")), f"\nMFE/MAE filled for {ok} rows")


if __name__ == "__main__":
    main()
