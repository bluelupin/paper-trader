#!/usr/bin/env python3
"""R-multiple, MFE and MAE for one trade, from real 1-minute bars.

planned_risk_rs = qty x |entry - initial stop|
R               = net P&L (after costs) / planned_risk_rs
MFE_R           = best price move in our favour between fill and exit, in R (>= 0)
MAE_R           = worst price move against us between fill and exit, in R (<= 0)
                  (a trade stopped at its stop shows MAE_R = -1.00)

Bar window (1-minute bars labelled by their start minute; the fill is at the close of
the signal candle, so the first bar after entry is the one labelled fill_t):
  * STOP exit    : bars from fill_t to the first bar that touches the stop. That bar adds
                   only its Open and the stop itself (its High is not counted: we were out).
  * TARGET exit  : same, mirrored (that bar adds its Open and the target, not its Low).
  * square-off   : bars with label fill_t .. exit_t inclusive (15:15 bar).
  * all others   : (VWAP_CROSS, TIME_STOP, DAILY_STOP; exit stamped at the decision time)
                   bars with label fill_t .. exit_t - 1 minute.
Same-bar ordering of High and Low is unknowable from 1-minute bars; inside the window
each bar's full High/Low counts. Real data only: if the bars are missing the result is None.
"""
from __future__ import annotations

import re

import pandas as pd

TOL = 0.0051


def reason_kind(reason: str) -> str:
    r = str(reason).upper().split(" ")[0]  # leading tag only, e.g. SETUPA:TIME_STOP_1:30:
    if "DAILY_STOP" in r:
        return "DAILY_STOP"
    if "TIME_STOP" in r:
        return "TIME_STOP"
    if "TARGET" in r:
        return "TARGET"
    if re.search(r"(^|:)STOP", r):
        return "STOP"
    if "SQUARE" in r:
        return "SQUARE_OFF"
    if "VWAP" in r:
        return "VWAP_CROSS"
    return "OTHER"


def planned_risk(qty, entry, stop) -> float:
    return float(qty) * abs(float(entry) - float(stop))


def excursions(side: str, entry: float, stop: float, target: float | None, bars: pd.DataFrame,
               fill_t: pd.Timestamp, exit_t: pd.Timestamp, kind: str, exit_px: float):
    """Return dict(MFE_R, MAE_R, n_bars, verified, note) or None if bars are missing."""
    risk = abs(entry - stop)
    if risk <= 0 or bars is None or bars.empty:
        return None
    one = pd.Timedelta(minutes=1)
    long_ = side == "long"
    w = bars[(bars.index >= fill_t)]
    note = ""
    hit_bar = None
    if kind in ("STOP", "TARGET"):
        level = stop if kind == "STOP" else target
        win = w[w.index <= exit_t]
        for ts, b in win.iterrows():
            lo, hi = float(b["Low"]), float(b["High"])
            if kind == "STOP":
                touched = lo <= level if long_ else hi >= level
            else:
                touched = hi >= level if long_ else lo <= level
            if touched:
                hit_bar = ts
                break
        if hit_bar is None:
            note = "hit bar not found; used stamped exit bar"
            hit_bar = win.index[-1] if len(win) else None
        if hit_bar is None:
            return None
        pre = w[w.index < hit_bar]
        hb = w.loc[hit_bar]
        highs = list(pre["High"]) + [float(hb["Open"])]
        lows = list(pre["Low"]) + [float(hb["Open"])]
        if kind == "STOP":
            (lows if long_ else highs).append(exit_px)
        else:
            (highs if long_ else lows).append(exit_px)
        used = len(pre) + 1
        verified = True
    else:
        if kind == "SQUARE_OFF":
            win = w[w.index <= exit_t]
        else:
            win = w[w.index < exit_t]
        if win.empty:
            return None
        highs, lows = list(win["High"]), list(win["Low"])
        used = len(win)
        verified = abs(float(win.iloc[-1]["Close"]) - exit_px) <= TOL
        if not verified:
            note = f"exit price {exit_px} != last bar close {float(win.iloc[-1]['Close'])}"
    hi, lo = max(highs + [entry]), min(lows + [entry])
    if long_:
        mfe, mae = (hi - entry) / risk, (lo - entry) / risk
    else:
        mfe, mae = (entry - lo) / risk, (entry - hi) / risk
    return {"MFE_R": round(max(mfe, 0.0), 2) + 0.0, "MAE_R": round(min(mae, 0.0), 2) + 0.0,
            "n_bars": used, "verified": verified, "note": note}
