#!/usr/bin/env python3
"""Paper Trader signal + exit engine (Phase 3 parameters).

Extracted verbatim from replay_2026-11-06.py (the base) with the same patches
the per-day scripts applied by find-and-replace (replay_2026-11-19.py):
  * Nifty direction comes from NIFTYBEES.NS VWAP (set `nifty_dir` before use),
  * Setup A / Setup B use the nifty_dir() filter.
Only addition: optional `not_before` on the two signal functions, used by the
news-window rule (no entry before that timestamp; later signals still allowed).
No trading rule is changed here. Set `engine.DAY` before use.
"""
from __future__ import annotations

from datetime import date, datetime, time, timedelta

import numpy as np
import pandas as pd
import yfinance as yf

DAY = date(2026, 12, 4)  # overwritten by session.py
RISK_RS = 1000.0
POS_CAP = 100000.0  # Phase 3
nifty_dir = None  # session.py installs a NIFTYBEES-VWAP based function


def fetch_1m_chunked(sym: str, start: date, end: date) -> pd.DataFrame:
    """Yahoo allows ~7-8 days of 1m per request; chunk and concat."""
    pieces = []
    cur = start
    while cur <= end:
        chunk_end = min(cur + timedelta(days=6), end)
        # yfinance end is exclusive-ish; add 1 day
        df = yf.Ticker(sym).history(
            start=cur.isoformat(),
            end=(chunk_end + timedelta(days=1)).isoformat(),
            interval="1m",
            auto_adjust=False,
        )
        if not df.empty:
            pieces.append(df)
            print(f"    chunk {cur}→{chunk_end}: {len(df)} bars")
        else:
            print(f"    chunk {cur}→{chunk_end}: empty")
        cur = chunk_end + timedelta(days=1)
    if not pieces:
        return pd.DataFrame()
    df = pd.concat(pieces)
    df = df[~df.index.duplicated(keep="last")].sort_index()
    return df



def prep_day(df: pd.DataFrame, d: date) -> pd.DataFrame:
    """Session bars for date d, drop after 15:15 IST."""
    x = df[df.index.date == d].copy()
    x = x[x.index.time <= time(15, 15)]
    return x


def vwap_series(df1m: pd.DataFrame) -> pd.Series:
    tp = (df1m["High"] + df1m["Low"] + df1m["Close"]) / 3.0
    cum_pv = (tp * df1m["Volume"]).cumsum()
    cum_v = df1m["Volume"].cumsum().replace(0, np.nan)
    return cum_pv / cum_v


def to_5m(df1m: pd.DataFrame) -> pd.DataFrame:
    return (
        df1m.resample("5min", label="left", closed="left")
        .agg(Open=("Open", "first"), High=("High", "max"), Low=("Low", "min"),
             Close=("Close", "last"), Volume=("Volume", "sum"))
        .dropna(subset=["Open"])
    )


def last_bar_in_bucket(df1m: pd.DataFrame, lab: pd.Timestamp) -> pd.Timestamp:
    bucket = df1m[(df1m.index >= lab) & (df1m.index < lab + pd.Timedelta(minutes=5))]
    if bucket.empty:
        raise KeyError(lab)
    return bucket.index[-1]


# ---------------------------------------------------------------------------
# Volume filter
# ---------------------------------------------------------------------------

def window_vol(df: pd.DataFrame, d: date) -> float:
    s = df[(df.index.date == d) & (df.index.time >= time(9, 16)) & (df.index.time <= time(9, 45))]
    return float(s["Volume"].sum())


def relative_volume(df: pd.DataFrame, d: date) -> dict:
    # Drop post-15:15 for consistency; use all history for prior sessions
    df_use = df[df.index.time <= time(15, 15)]
    sessions = sorted({ts.date() for ts in df_use.index if ts.date() < d})
    # Prefer last 10 prior sessions
    prior = sessions[-10:]
    today_v = window_vol(df_use, d)
    vols = [window_vol(df_use, s) for s in prior]
    avg = float(np.mean(vols)) if vols else float("nan")
    rv = (today_v / avg) if avg and avg > 0 else float("nan")
    return {
        "today_v": today_v,
        "avg10": avg,
        "n_baseline": len(prior),
        "rv": rv,
        "passed": bool(rv >= 2.0) if rv == rv else False,
        "prior_sessions": prior,
    }


def calc_costs(side: str, qty: int, entry: float, exit_: float) -> dict:
    if side == "long":
        buy_to = qty * entry
        sell_to = qty * exit_
    else:
        sell_to = qty * entry
        buy_to = qty * exit_
    brokerage = 40.0
    stt = round(0.00025 * sell_to, 2)
    exchange = round(0.0000307 * (buy_to + sell_to), 2)
    sebi = round(0.000001 * (buy_to + sell_to), 4)
    stamp = round(0.00003 * buy_to, 2)
    gst = round(0.18 * (brokerage + exchange + sebi), 2)
    total = round(brokerage + stt + exchange + sebi + stamp + gst, 2)
    return {
        "brokerage": brokerage,
        "stt": stt,
        "exchange": exchange,
        "sebi": sebi,
        "stamp": stamp,
        "gst": gst,
        "total": total,
        "buy_turnover": buy_to,
        "sell_turnover": sell_to,
    }


def size_qty(entry: float, stop: float) -> int:
    dist = abs(entry - stop)
    if dist <= 0:
        return 0
    qty = int(np.floor(RISK_RS / dist))
    if qty < 1:
        return 0
    if qty * entry > POS_CAP:
        qty = int(np.floor(POS_CAP / entry))
    return max(qty, 0)


def opening_range(td: pd.DataFrame) -> tuple[float, float, float]:
    bars = td[(td.index.time >= time(9, 15)) & (td.index.time <= time(9, 45))]
    hi = float(bars["High"].max())
    lo = float(bars["Low"].min())
    return hi, lo, (hi + lo) / 2.0


def setup_a_signal(sym: str, td: pd.DataFrame, tn: pd.DataFrame, not_before: pd.Timestamp | None = None) -> dict | None:
    """First Setup A signal for the day, or None."""
    if td.empty or tn.empty:
        return None
    or_hi, or_lo, or_mid = opening_range(td)
    vw = vwap_series(td)
    f5 = to_5m(td)
    stock_open = float(td.iloc[0]["Open"])
    nif_open = float(tn.iloc[0]["Open"])

    labels = f5.between_time("09:50", "11:30").index
    for lab in labels:
        if not_before is not None and lab + pd.Timedelta(minutes=5) < not_before:
            continue  # news window: no entries before not_before
        try:
            last1 = last_bar_in_bucket(td, lab)
        except KeyError:
            continue
        row = f5.loc[lab]
        close = float(row["Close"])
        vwap_now = float(vw.loc[last1])
        if last1 in tn.index:
            nclose = float(tn.loc[last1, "Close"])
        else:
            nb = tn[tn.index <= last1]
            if nb.empty:
                continue
            nclose = float(nb.iloc[-1]["Close"])
        stock_pct = (close - stock_open) / stock_open
        nif_pct = (nclose - nif_open) / nif_open
        rs = stock_pct - nif_pct

        nd = nifty_dir(last1); long_ok = nd=="long" and close > or_hi and close > vwap_now and rs > 0
        short_ok = nd=="short" and close < or_lo and close < vwap_now and rs < 0
        if not (long_ok or short_ok):
            continue
        side = "long" if long_ok else "short"
        entry = close
        # Stop = mid or far side, whichever tighter to entry; cap 4%
        if side == "long":
            far = or_lo
            candidates = [or_mid, far]
            # tighter = closer to entry from below
            stop = max(c for c in candidates if c < entry) if any(c < entry for c in candidates) else or_mid
            # Actually: whichever is tighter (smaller distance)
            dist_mid = abs(entry - or_mid)
            dist_far = abs(entry - far)
            stop = or_mid if dist_mid <= dist_far else far
            stop_kind = "mid" if stop == or_mid else "far"
            # Cap: stop not more than 4% below entry
            floor = entry * 0.96
            if stop < floor:
                stop = floor
                stop_kind = "4%cap"
        else:
            far = or_hi
            dist_mid = abs(entry - or_mid)
            dist_far = abs(entry - far)
            stop = or_mid if dist_mid <= dist_far else far
            stop_kind = "mid" if stop == or_mid else "far"
            ceil = entry * 1.04
            if stop > ceil:
                stop = ceil
                stop_kind = "4%cap"

        risk = abs(entry - stop)
        if side == "long":
            target = entry + 2 * risk
        else:
            target = entry - 2 * risk
        qty = size_qty(entry, stop)
        if qty < 1:
            continue
        decision_t = lab + pd.Timedelta(minutes=5)
        return {
            "time": decision_t,
            "label": lab,
            "sym": sym,
            "side": side,
            "setup": "A",
            "entry": entry,
            "stop": stop,
            "target": target,
            "risk": risk,
            "stop_kind": stop_kind,
            "qty": qty,
            "vwap_at_entry": vwap_now,
            "rs": rs,
            "or_high": or_hi,
            "or_low": or_lo,
            "or_mid": or_mid,
        }
    return None


# ---------------------------------------------------------------------------
# Setup B
# ---------------------------------------------------------------------------

def trend_side_stock(td: pd.DataFrame, vw: pd.Series, f5: pd.DataFrame) -> tuple[str | None, tuple[int, int]]:
    """Majority of 5m closes 09:15–09:55 vs VWAP → 'long'/'short'/None."""
    pre = f5.between_time("09:15", "09:55")
    above = below = 0
    for lab, row in pre.iterrows():
        try:
            last1 = last_bar_in_bucket(td, lab)
        except KeyError:
            continue
        c = float(row["Close"])
        v = float(vw.loc[last1])
        if not np.isfinite(v):
            continue
        if c > v:
            above += 1
        elif c < v:
            below += 1
    if above > below:
        return "long", (above, below)
    if below > above:
        return "short", (above, below)
    return None, (above, below)


def trend_side_nifty(tn: pd.DataFrame) -> tuple[str | None, tuple[int, int]]:
    """Majority of 5m closes 09:15–09:55 vs Nifty open (no usable VWAP)."""
    n5 = to_5m(tn)
    pre = n5.between_time("09:15", "09:55")
    nif_open = float(tn.iloc[0]["Open"])
    up = down = 0
    for _, row in pre.iterrows():
        c = float(row["Close"])
        if c > nif_open:
            up += 1
        elif c < nif_open:
            down += 1
    if up > down:
        return "long", (up, down)
    if down > up:
        return "short", (up, down)
    return None, (up, down)


def setup_b_signal(sym: str, td: pd.DataFrame, tn: pd.DataFrame, not_before: pd.Timestamp | None = None) -> dict | None:
    if td.empty or tn.empty:
        return None
    vw = vwap_series(td)
    f5 = to_5m(td)
    stock_side, trend_counts = trend_side_stock(td, vw, f5)
    nif_side, _ = trend_side_nifty(tn)
    if stock_side is None:
        return None
    side = stock_side
    stock_open = float(td.iloc[0]["Open"])
    nif_open = float(tn.iloc[0]["Open"])

    # Precompute vwap at each 5m last bar for walk-back
    labels = list(f5.between_time("10:00", "12:30").index)
    all_labs = list(f5.between_time("09:15", "12:30").index)

    def candle_vwap(lab):
        last1 = last_bar_in_bucket(td, lab)
        return float(vw.loc[last1]), last1

    for lab in labels:
        if not_before is not None and lab + pd.Timedelta(minutes=5) < not_before:
            continue  # news window: no entries before not_before
        try:
            vwap_now, last1 = candle_vwap(lab)
        except KeyError:
            continue
        if not np.isfinite(vwap_now):
            continue
        row = f5.loc[lab]
        close = float(row["Close"])
        hi = float(row["High"])
        lo = float(row["Low"])

        if side == "short":
            touched = hi >= vwap_now
            closed_trend = close < vwap_now
        else:
            touched = lo <= vwap_now
            closed_trend = close > vwap_now
        if not (touched and closed_trend):
            continue
        if nifty_dir(last1) != side:
            continue

        # RS confirmation like Setup A (stock stronger for long / weaker for short)
        if last1 in tn.index:
            nclose = float(tn.loc[last1, "Close"])
        else:
            nb = tn[tn.index <= last1]
            nclose = float(nb.iloc[-1]["Close"])
        rs = (close - stock_open) / stock_open - (nclose - nif_open) / nif_open
        # Soft: don't require RS here beyond trend alignment (Nov5 IOC had slight negative rs)
        # Keep as informational

        # Dip extreme: walk back contiguous VWAP-touching / excursion candles
        dip = hi if side == "short" else lo
        idx = all_labs.index(lab) if lab in all_labs else -1
        j = idx - 1
        while j >= 0:
            plab = all_labs[j]
            try:
                pv, _ = candle_vwap(plab)
            except KeyError:
                break
            prow = f5.loc[plab]
            phi, plo, pc = float(prow["High"]), float(prow["Low"]), float(prow["Close"])
            if side == "short":
                # part of pullback excursion if touched VWAP or closed above
                if phi >= pv or pc >= pv:
                    dip = max(dip, phi)
                    j -= 1
                else:
                    break
            else:
                if plo <= pv or pc <= pv:
                    dip = min(dip, plo)
                    j -= 1
                else:
                    break

        entry = close
        if side == "short":
            raw_stop = dip + 0.01
            # min 0.4% / max 4%
            min_stop = entry * 1.004
            max_stop = entry * 1.04
            stop = max(raw_stop, min_stop)
            if stop > max_stop:
                stop = max_stop
            stop_kind = "dip"
            if raw_stop < min_stop:
                stop_kind = "0.4%min"
            if stop == max_stop and raw_stop > max_stop:
                stop_kind = "4%cap"
            risk = stop - entry
            target = entry - 2 * risk
        else:
            raw_stop = dip - 0.01
            min_stop = entry * 0.996
            max_stop = entry * 0.96
            stop = min(raw_stop, min_stop)  # stop below entry; ensure at least 0.4%
            # min distance 0.4% → stop <= entry*0.996
            if raw_stop > min_stop:  # raw too tight
                stop = min_stop
                stop_kind = "0.4%min"
            else:
                stop = raw_stop
                stop_kind = "dip"
            if stop < max_stop:  # farther than 4%
                stop = max_stop
                stop_kind = "4%cap"
            risk = entry - stop
            target = entry + 2 * risk

        qty = size_qty(entry, stop)
        if qty < 1:
            continue
        decision_t = lab + pd.Timedelta(minutes=5)
        return {
            "time": decision_t,
            "label": lab,
            "sym": sym,
            "side": side,
            "setup": "B",
            "entry": entry,
            "stop": stop,
            "target": target,
            "risk": risk,
            "stop_kind": stop_kind,
            "qty": qty,
            "vwap_at_entry": vwap_now,
            "dip_extreme": dip,
            "trend_counts": trend_counts,
            "rs": rs,
        }
    return None




def simulate_exit(sig: dict, td: pd.DataFrame) -> dict:
    vw = vwap_series(td)
    f5 = to_5m(td)
    side = sig["side"]
    entry = sig["entry"]
    stop = sig["stop"]
    target = sig["target"]
    lab0 = sig["label"]
    setup = sig["setup"]
    prefix = f"Setup{setup}:"

    after = f5[f5.index > lab0]
    for lab, row in after.iterrows():
        try:
            last1 = last_bar_in_bucket(td, lab)
        except KeyError:
            continue
        decision_t = lab + pd.Timedelta(minutes=5)
        hi = float(row["High"])
        lo = float(row["Low"])
        c = float(row["Close"])
        v = float(vw.loc[last1])

        # Intrabar stop/target on 1m within bucket (and 5m H/L)
        bucket = td[(td.index >= lab) & (td.index < lab + pd.Timedelta(minutes=5))]
        hit_stop = hit_tgt = False
        stop_px = tgt_px = None
        for _, b in bucket.iterrows():
            bh, bl = float(b["High"]), float(b["Low"])
            if side == "long":
                if bl <= stop:
                    hit_stop = True
                    stop_px = stop
                    break
                if bh >= target:
                    hit_tgt = True
                    tgt_px = target
                    break
            else:
                if bh >= stop:
                    hit_stop = True
                    stop_px = stop
                    break
                if bl <= target:
                    hit_tgt = True
                    tgt_px = target
                    break
        # Also if both in same 5m via H/L without 1m order clarity — prefer stop
        if side == "long":
            if lo <= stop and hi >= target:
                hit_stop, hit_tgt = True, False
                stop_px = stop
            elif lo <= stop:
                hit_stop, stop_px = True, stop
            elif hi >= target:
                hit_tgt, tgt_px = True, target
        else:
            if hi >= stop and lo <= target:
                hit_stop, hit_tgt = True, False
                stop_px = stop
            elif hi >= stop:
                hit_stop, stop_px = True, stop
            elif lo <= target:
                hit_tgt, tgt_px = True, target

        if hit_stop:
            return {
                "exit": float(stop_px),
                "exit_time": last1 if last1 is not None else decision_t,
                "exit_reason": prefix + "STOP",
            }
        if hit_tgt:
            return {
                "exit": float(tgt_px),
                "exit_time": last1 if last1 is not None else decision_t,
                "exit_reason": prefix + "TARGET_2R",
            }

        # VWAP cross against trade on 5m close
        if side == "long" and c < v:
            return {
                "exit": c,
                "exit_time": decision_t,
                "exit_reason": prefix + "VWAP_CROSS",
            }
        if side == "short" and c > v:
            return {
                "exit": c,
                "exit_time": decision_t,
                "exit_reason": prefix + "VWAP_CROSS",
            }

        # 1:30 time stop if not in profit
        if decision_t.time() >= time(13, 30):
            # mark at this 5m close (13:25 candle → 13:30)
            in_profit = (c > entry) if side == "long" else (c < entry)
            if not in_profit:
                return {
                    "exit": c,
                    "exit_time": decision_t,
                    "exit_reason": prefix + "TIME_STOP_1:30",
                }
            # else hold

        # 15:15 square-off — last candle label 15:10 closes 15:15
        if decision_t.time() >= time(15, 15) or lab.time() >= time(15, 10):
            # use 15:15 1m close if present
            t1515 = pd.Timestamp(datetime.combine(DAY, time(15, 15)), tz="Asia/Calcutta")
            if t1515 in td.index:
                px = float(td.loc[t1515, "Close"])
                et = t1515
            else:
                px = float(td.iloc[-1]["Close"])
                et = td.index[-1]
            return {
                "exit": px,
                "exit_time": et,
                "exit_reason": prefix + "SQUARE_OFF_15:15",
            }

    # Fallback: last bar
    px = float(td.iloc[-1]["Close"])
    return {
        "exit": px,
        "exit_time": td.index[-1],
        "exit_reason": prefix + "SQUARE_OFF_15:15",
    }
