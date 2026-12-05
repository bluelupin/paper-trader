#!/usr/bin/env python3
"""Mechanical close-out replay for Fri 6 Nov 2026 — Setup A then Setup B."""
from __future__ import annotations

import pickle
from datetime import date, datetime, time, timedelta
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import numpy as np
import pandas as pd
import yfinance as yf

ROOT = Path("/home/box/paper-trader")
RESEARCH = ROOT / "research"
DAY = date(2026, 11, 6)
DAY_TS = pd.Timestamp(DAY, tz="Asia/Calcutta")
CANDIDATES = ["INFY.NS", "TCS.NS", "BHARTIARTL.NS", "PIIND.NS", "ONGC.NS"]
NIFTY = "^NSEI"
START_EQUITY = 100042.83  # after 5 Nov PIIND
PHASE2_START = 100000.0
RISK_RS = 1000.0
POS_CAP = 50000.0
MAX_TRADES = 2
DAY_LOSS_STOP = -2000.0

# ---------------------------------------------------------------------------
# Data
# ---------------------------------------------------------------------------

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


def fetch_data() -> dict[str, pd.DataFrame]:
    symbols = CANDIDATES + [NIFTY]
    out: dict[str, pd.DataFrame] = {}
    # Need ~11 trading days for 10-session baseline → ~16 calendar days back
    end = DAY
    start = DAY - timedelta(days=22)
    for sym in symbols:
        print(f"Fetching {sym} ...")
        df = fetch_1m_chunked(sym, start, end)
        if df.empty:
            # last-resort single 7d pull
            df = yf.Ticker(sym).history(period="7d", interval="1m", auto_adjust=False)
        if df.empty:
            raise RuntimeError(f"No data for {sym}")
        if df.index.tz is None:
            df.index = df.index.tz_localize("UTC").tz_convert("Asia/Calcutta")
        else:
            df.index = df.index.tz_convert("Asia/Calcutta")
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = [c[0] for c in df.columns]
        out[sym] = df.sort_index()
        sessions = sorted({ts.date() for ts in out[sym].index})
        print(f"  {sym}: {len(out[sym])} bars, sessions={len(sessions)}, "
              f"{sessions[0]} → {sessions[-1]}")
    return out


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


# ---------------------------------------------------------------------------
# Costs
# ---------------------------------------------------------------------------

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


# ---------------------------------------------------------------------------
# Setup A
# ---------------------------------------------------------------------------

def opening_range(td: pd.DataFrame) -> tuple[float, float, float]:
    bars = td[(td.index.time >= time(9, 15)) & (td.index.time <= time(9, 45))]
    hi = float(bars["High"].max())
    lo = float(bars["Low"].min())
    return hi, lo, (hi + lo) / 2.0


def setup_a_signal(sym: str, td: pd.DataFrame, tn: pd.DataFrame) -> dict | None:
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

        long_ok = close > or_hi and close > vwap_now and rs > 0
        short_ok = close < or_lo and close < vwap_now and rs < 0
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


def setup_b_signal(sym: str, td: pd.DataFrame, tn: pd.DataFrame) -> dict | None:
    if td.empty or tn.empty:
        return None
    vw = vwap_series(td)
    f5 = to_5m(td)
    stock_side, trend_counts = trend_side_stock(td, vw, f5)
    nif_side, _ = trend_side_nifty(tn)
    if stock_side is None or nif_side is None or stock_side != nif_side:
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


# ---------------------------------------------------------------------------
# Exits
# ---------------------------------------------------------------------------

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


# ---------------------------------------------------------------------------
# Orchestrate
# ---------------------------------------------------------------------------

def run(raw: dict) -> dict:
    tn_full = raw[NIFTY]
    tn = prep_day(tn_full, DAY)
    if tn.empty:
        raise RuntimeError("No Nifty data for today")

    rel_vols = {}
    outcomes = {}
    setup_a_list = []
    setup_b_list = []
    day_frames = {}

    for sym in CANDIDATES:
        df = raw[sym]
        rv = relative_volume(df, DAY)
        rel_vols[sym] = rv
        td = prep_day(df, DAY)
        day_frames[sym] = td
        print(f"{sym}: RV={rv['rv']:.3f}x n_base={rv['n_baseline']} pass={rv['passed']} "
              f"today_v={rv['today_v']:.0f} avg={rv['avg10']:.1f}")
        if td.empty:
            outcomes[sym] = "NO DATA for today"
            continue
        if not rv["passed"]:
            outcomes[sym] = f"FILTERED OUT RV={rv['rv']:.3f}x (<2×)"
            continue
        sa = setup_a_signal(sym, td, tn)
        if sa:
            setup_a_list.append(sa)
            print(f"  SetupA {sa['side']} @ {sa['entry']:.2f} t={sa['time'].time()} stop={sa['stop']:.2f} ({sa['stop_kind']})")
        sb = setup_b_signal(sym, td, tn)
        if sb:
            setup_b_list.append(sb)
            print(f"  SetupB {sb['side']} @ {sb['entry']:.2f} t={sb['time'].time()} stop={sb['stop']:.2f} ({sb['stop_kind']})")
        if not sa and not sb:
            outcomes[sym] = "NO TRIGGER (passed filter)"

    # Merge chronologically; Setup A before Setup B at equal time.
    # Keep both A and B for a stock; first signal in time consumes the stock
    # (one trade per stock). This matches 5 Nov (IOC SetupB at 10:05 day-capped
    # ahead of its later SetupA at 10:45).
    all_sigs = []
    for s in setup_a_list:
        all_sigs.append(("A", s["time"], s))
    for s in setup_b_list:
        all_sigs.append(("B", s["time"], s))
    all_sigs.sort(key=lambda x: (x[1], 0 if x[0] == "A" else 1))

    trades = []
    equity = START_EQUITY
    n_losses = 0
    day_net = 0.0
    taken_syms = set()  # stock already traded OR already day-capped/recorded
    n_taken = 0
    stopped_day = False

    for kind, t, sig in all_sigs:
        sym = sig["sym"]
        if sym in taken_syms:
            continue
        if stopped_day or n_taken >= MAX_TRADES:
            outcomes[sym] = (
                f"SIGNAL but day cap (would be Setup{sig['setup']} {sig['side']} "
                f"@{sig['entry']:.2f} at {sig['time'].strftime('%H:%M')}); not taken"
            )
            taken_syms.add(sym)
            continue
        # Take trade
        td = day_frames[sym]
        ex = simulate_exit(sig, td)
        entry = sig["entry"]
        exit_px = ex["exit"]
        qty = sig["qty"]
        side = sig["side"]
        if side == "long":
            gross = round((exit_px - entry) * qty, 2)
        else:
            gross = round((entry - exit_px) * qty, 2)
        costs = calc_costs(side, qty, entry, exit_px)
        net = round(gross - costs["total"], 2)
        equity = round(equity + net, 2)
        day_net = round(day_net + net, 2)
        n_taken += 1
        taken_syms.add(sym)
        if net < 0:
            n_losses += 1
        trade = {**sig, **ex, "gross": gross, "costs": costs, "net": net, "equity_after": equity}
        trades.append(trade)
        outcomes[sym] = f"TRADED Setup{sig['setup']} {side} net={net:+.2f}"
        print(f"TRADE {sym} Setup{sig['setup']} {side} entry={entry:.2f} exit={exit_px:.2f} "
              f"net={net:+.2f} reason={ex['exit_reason']}")
        if n_losses >= 2 or day_net <= DAY_LOSS_STOP:
            stopped_day = True

    # Mark filter-passed with no signal that weren't set
    for sym in CANDIDATES:
        if sym not in outcomes:
            outcomes[sym] = "NO TRIGGER (passed filter)"

    return {
        "results": trades,
        "outcomes": outcomes,
        "rel_vols": rel_vols,
        "setup_a": setup_a_list,
        "setup_b": setup_b_list,
        "equity": equity,
        "day_net": day_net,
    }


# ---------------------------------------------------------------------------
# Ledger / lessons / report / equity curve
# ---------------------------------------------------------------------------

def write_ledger_final(trades: list[dict], rel_vols: dict) -> None:
    ledger_path = ROOT / "ledger.csv"
    bak = ROOT / "ledger.bak.20261106-squareoff"
    import shutil
    if not bak.exists():
        shutil.copy2(ledger_path, bak)
        print(f"Backup → {bak}")
    else:
        print(f"Backup already exists: {bak}")

    df = pd.read_csv(ledger_path)
    syms = [t["sym"].replace(".NS", "") for t in trades]
    if not df.empty and syms:
        mask = (df["date"].astype(str) == "2026-11-06") & (df["symbol"].isin(syms))
        if mask.any():
            print(f"Removing {int(mask.sum())} duplicate 2026-11-06 rows")
            df = df.loc[~mask].copy()

    new_rows = []
    for t in trades:
        sym = t["sym"].replace(".NS", "")
        rv = rel_vols[t["sym"]]["rv"]
        entry = t["entry"]
        fill_t = t["time"]
        fill_str = fill_t.strftime("%H:%M")
        lab = t["label"]
        lab2 = lab + pd.Timedelta(minutes=5)
        et = t["exit_time"]
        et_str = et.strftime("%H:%M") if isinstance(et, pd.Timestamp) else str(et)
        if t["setup"] == "A":
            reason = (
                f"{t['exit_reason']}: filled {fill_str} at {entry:.2f} "
                f"(5m close of {lab.strftime('%H:%M')}-{lab2.strftime('%H:%M')} candle; "
                f"OR {t['or_low']:.2f}-{t['or_high']:.2f}; stop {t['stop_kind']}; "
                f"RV={rv:.2f}x); Yahoo {t['sym']} 1m; "
                f"gross {t['gross']:+.2f} less {t['costs']['total']:.2f} full statutory costs"
            )
        else:
            reason = (
                f"{t['exit_reason']}: filled {fill_str} at {entry:.2f} "
                f"(5m close of {lab.strftime('%H:%M')}-{lab2.strftime('%H:%M')} candle; "
                f"stop {t['stop_kind']}; RV={rv:.2f}x); Yahoo {t['sym']} 1m; "
                f"gross {t['gross']:+.2f} less {t['costs']['total']:.2f} full statutory costs"
            )
        new_rows.append({
            "date": "2026-11-06",
            "symbol": sym,
            "side": t["side"],
            "qty": int(t["qty"]),
            "entry": f"{entry:.2f}",
            "target": f"{t['target']:.2f}",
            "stop": f"{t['stop']:.2f}",
            "exit": f"{t['exit']:.2f}",
            "exit_time": et_str,
            "exit_reason": reason,
            "pnl": t["net"],
            "equity_after": t["equity_after"],
        })
    add = pd.DataFrame(new_rows)
    out = pd.concat([df, add], ignore_index=True)
    out.to_csv(ledger_path, index=False)
    print(f"Wrote {len(new_rows)} ledger rows → {ledger_path}")


def append_lessons(trades: list[dict], outcomes: dict, rel_vols: dict, day_net: float) -> None:
    path = RESEARCH / "lessons.md"
    text = path.read_text()
    if "2026-11-06:" in text:
        print("Lessons for 2026-11-06 already present — skipping append")
        return

    n_pass = sum(1 for v in rel_vols.values() if v["passed"])
    n_fail = sum(1 for v in rel_vols.values() if not v["passed"])
    traded = [t for t in trades]
    capped = [s for s, o in outcomes.items() if "day cap" in o]

    lines = []
    # Lesson 1: volume / day character
    fail_names = [s.replace(".NS", "") for s, v in rel_vols.items() if not v["passed"]]
    pass_names = [s.replace(".NS", "") for s, v in rel_vols.items() if v["passed"]]
    if traded:
        tdesc = ", ".join(
            f"{t['sym'].replace('.NS','')} Setup {t['setup']} {t['side']} {t['net']:+.0f}"
            for t in traded
        )
        lines.append(
            f"- 2026-11-06: Soft Diwali-week Friday after the US tech wipeout: "
            f"{n_pass}/5 candidates cleared the 2× 9:16–9:45 volume filter"
            + (f" ({', '.join(fail_names)} did not)" if fail_names else "")
            + f". Taken: {tdesc}. Day net ₹{day_net:+.2f}."
        )
    else:
        lines.append(
            f"- 2026-11-06: Soft Diwali-week Friday: {n_pass}/5 cleared the 2× volume filter"
            + (f" ({', '.join(fail_names)} filtered)" if fail_names else "")
            + ". No Setup A/B trigger filled within the day cap — zero trades is a valid outcome on a soft open."
        )

    # Lesson 2: concrete from exits
    if traded:
        bits = []
        for t in traded:
            bits.append(
                f"{t['sym'].replace('.NS','')} {t['exit_reason'].split(':')[0]}→"
                f"{t['exit_reason'].split(':')[1] if ':' in t['exit_reason'] else t['exit_reason']} "
                f"net {t['net']:+.0f}"
            )
        if capped:
            bits.append(
                "day-cap skipped " + ", ".join(s.replace(".NS", "") for s in capped)
            )
        lines.append(
            "- 2026-11-06: "
            + "; ".join(bits)
            + ". Keep the 1:30 time stop for flat/losing trades and the 2-trade day cap."
        )

    with path.open("a") as f:
        f.write("\n" + "\n".join(lines) + "\n")
    print(f"Appended {len(lines)} lessons")


def phase2_stats(ledger_path: Path) -> dict:
    """Delegate to the canonical helper.

    Fills exclude the PHASE2_START row and UNFILLED rows. Use
    stats["n_filled"], not len(stats["p2"]). Average loss uses pnl < 0
    only. See research/phase2_stats.py.
    """
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "phase2_stats_lib", RESEARCH / "phase2_stats.py"
    )
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.phase2_stats(ledger_path)


def make_equity_curve(stats: dict) -> Path:
    # Canonical writer is research/equity_curve.py (also writes equity-curve-phase3.png).
    # This helper still draws the frozen Phase 2 curve for this historical replay.
    p2 = stats["p2"]
    # Build step path: Phase2 start 4 Nov → each filled trade equity_after, and day-end points
    points = []
    points.append((pd.Timestamp("2026-11-04"), PHASE2_START, "start"))
    for _, row in p2.iterrows():
        if str(row["symbol"]) == "PHASE2_START":
            continue
        d = pd.Timestamp(str(row["date"]))
        eq = pd.to_numeric(row["equity_after"], errors="coerce")
        if pd.isna(eq):
            continue
        reason = str(row.get("exit_reason", ""))
        label = str(row["symbol"])
        if reason.startswith("UNFILLED"):
            points.append((d, float(eq), f"{label} unfilled"))
        else:
            points.append((d, float(eq), f"{label} {row['side']}"))

    # Collapse to chronological; if multiple same day, keep each trade as sequential x-offset
    fig, ax = plt.subplots(figsize=(10.8, 6.0), dpi=100)
    xs = []
    ys = []
    annotations = []
    for i, (d, eq, lab) in enumerate(points):
        # slight intra-day offset for multiple trades
        same = sum(1 for j in range(i) if points[j][0] == d)
        x = d + pd.Timedelta(hours=9 + same * 2)
        xs.append(x)
        ys.append(eq)
        annotations.append(lab)

    ax.plot(xs, ys, marker="o", color="#1f77b4", linewidth=2, markersize=7)
    ax.axhline(PHASE2_START, color="#888", linestyle="--", linewidth=1, label="Phase 2 start ₹1,00,000")
    for x, y, lab in zip(xs, ys, annotations):
        if lab == "start":
            continue
        ax.annotate(lab, (x, y), textcoords="offset points", xytext=(0, 8),
                    ha="center", fontsize=7, color="#333")
    ax.set_title("Paper Trader — Phase 2 equity (from 4 Nov 2026)")
    ax.set_ylabel("Equity (₹)")
    ax.set_xlabel("Date (Asia/Calcutta)")
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%d-%b"))
    ax.grid(True, alpha=0.3)
    ax.legend(loc="best")
    fig.autofmt_xdate()
    out = ROOT / "equity-curve-phase2.png"
    fig.tight_layout()
    fig.savefig(out)
    plt.close(fig)
    print(f"Equity curve → {out}")
    return out


def write_replay_md(result: dict, stats: dict, baseline_note: str) -> None:
    rel = result["rel_vols"]
    outcomes = result["outcomes"]
    trades = result["results"]
    lines = []
    lines.append("# Close-out replay — Fri 6 Nov 2026")
    lines.append("")
    lines.append("## Volume filter (9:16–9:45 vs 10-session avg)")
    lines.append("")
    lines.append(f"{baseline_note}")
    lines.append("")
    lines.append("| Symbol | Today vol | 10-sess avg | RV | Pass |")
    lines.append("|---|---:|---:|---:|:---:|")
    for sym in CANDIDATES:
        v = rel[sym]
        tag = "YES" if v["passed"] else "NO"
        avg_s = f"{v['avg10']:.0f}" if v["avg10"] == v["avg10"] else "n/a"
        rv_s = f"{v['rv']:.3f}×" if v["rv"] == v["rv"] else "n/a"
        lines.append(
            f"| {sym.replace('.NS','')} | {v['today_v']:.0f} | {avg_s} | {rv_s} | {tag} |"
        )
    lines.append("")
    lines.append("## Candidate outcomes")
    lines.append("")
    for sym in CANDIDATES:
        lines.append(f"- **{sym.replace('.NS','')}**: {outcomes.get(sym, '?')}")
    lines.append("")
    lines.append("## Trades")
    lines.append("")
    if not trades:
        lines.append("_No trades triggered._")
        lines.append("")
    for t in trades:
        sym = t["sym"].replace(".NS", "")
        lines.append(f"### {sym} {t['side']} Setup {t['setup']}")
        fill_str = t["time"].strftime("%H:%M")
        et = t["exit_time"].strftime("%H:%M") if isinstance(t["exit_time"], pd.Timestamp) else t["exit_time"]
        stop_extra = f" ({t['stop_kind']})"
        lines.append(
            f"- Entry {t['entry']:.2f} @ {fill_str} IST (5m close); "
            f"stop {t['stop']:.2f}{stop_extra}; target {t['target']:.2f}; qty {t['qty']}"
        )
        lines.append(f"- Exit {t['exit']:.2f} @ {et} — {t['exit_reason']}")
        lines.append(
            f"- Gross {t['gross']:+.2f}; costs ₹{t['costs']['total']:.2f} {t['costs']}; "
            f"net **{t['net']:+.2f}**; equity_after ₹{t['equity_after']:.2f}"
        )
        lines.append("")
    lines.append(f"## Day net: **₹{result['day_net']:+.2f}**")
    lines.append("")
    lines.append("## Phase 2 stats")
    eq = stats["equity"]
    ret = (eq - PHASE2_START) / PHASE2_START * 100
    lines.append(f"- Equity: ₹{eq:,.2f} ({ret:+.4f}% from ₹1,00,000)")
    lines.append(
        f"- Win rate: {stats['n_wins']}/{stats['n_filled']} = {stats['win_rate']:.1f}% "
        f"({stats['n_wins']} wins, {stats['n_losses']} losses; "
        f"{stats['n_unfilled']} unfilled excluded)"
    )
    lines.append(
        f"- Avg win ₹{stats['avg_win']:.2f}; avg loss ₹{stats['avg_loss']:.2f}"
    )
    lines.append(f"- Net P&L: ₹{stats['net_pnl']:+.2f}")
    lines.append(
        f"- Max DD ₹{stats['max_dd']:.2f} ({stats['max_dd']/PHASE2_START*100:.2f}% from peak)"
    )
    lines.append(f"- Days logged: {stats['days_logged']}")
    lines.append("")
    lines.append("Cost source: zerodha.com/charges verified 2026-11-05.")
    path = RESEARCH / "replay-2026-11-06.md"
    path.write_text("\n".join(lines) + "\n")
    print(f"Wrote {path}")


def main():
    print("=== Fetch ===")
    raw = fetch_data()
    pkl_path = RESEARCH / "raw_1m_2026-11-06.pkl"
    with pkl_path.open("wb") as f:
        pickle.dump(raw, f)
    print(f"Saved {pkl_path}")

    print("=== Replay ===")
    result = run(raw)
    with (RESEARCH / "replay_results_2026-11-06.pkl").open("wb") as f:
        pickle.dump(result, f)

    # Baseline note
    ns = {sym: result["rel_vols"][sym]["n_baseline"] for sym in CANDIDATES}
    min_n = min(ns.values()) if ns else 0
    if min_n < 10:
        baseline_note = (
            f"_Note: Yahoo 1m history provided only {min_n} prior sessions for some symbols "
            f"(wanted 10). RV uses available prior sessions._"
        )
    else:
        baseline_note = f"_Baseline sessions available: {min_n} (target 10)._"

    print("=== Ledger ===")
    import shutil
    bak = ROOT / "ledger.bak.20261106-squareoff"
    shutil.copy2(ROOT / "ledger.csv", bak)
    write_ledger_final(result["results"], result["rel_vols"])

    print("=== Lessons ===")
    append_lessons(result["results"], result["outcomes"], result["rel_vols"], result["day_net"])

    print("=== Stats / curve / md ===")
    stats = phase2_stats(ROOT / "ledger.csv")
    curve = make_equity_curve(stats)
    write_replay_md(result, stats, baseline_note)

    # Print report for parent
    print("\n========== REPORT ==========")
    print(f"DAY_NET={result['day_net']}")
    print(f"EQUITY={stats['equity']}")
    print(f"CURVE={curve}")
    print("REL_VOLS", {k: round(v["rv"], 3) if v["rv"] == v["rv"] else None for k, v in result["rel_vols"].items()})
    print("OUTCOMES", result["outcomes"])
    for t in result["results"]:
        print(
            f"TRADE {t['sym']} {t['side']} Setup{t['setup']} qty={t['qty']} "
            f"entry={t['entry']:.2f} stop={t['stop']:.2f} target={t['target']:.2f} "
            f"exit={t['exit']:.2f} @{t['exit_time']} {t['exit_reason']} "
            f"gross={t['gross']} costs={t['costs']['total']} net={t['net']} eq={t['equity_after']}"
        )
    print(
        f"STATS win={stats['n_wins']}/{stats['n_filled']} losses={stats['n_losses']} "
        f"unfilled={stats['n_unfilled']} net={stats['net_pnl']:.2f} "
        f"avgW={stats['avg_win']:.2f} avgL={stats['avg_loss']:.2f} "
        f"maxDD={stats['max_dd']:.2f} days={stats['days_logged']}"
    )


if __name__ == "__main__":
    main()
