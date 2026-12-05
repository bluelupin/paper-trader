#!/usr/bin/env python3
"""Data-quality checks on the Kite 1-minute download (reviewer request, 5 Dec 2026). Reads only; writes data_check_*.csv here.

1. Session end per day: last 1-minute label per symbol-day (15:14 vs 15:29) and the date it changes.
2. Kite vs cached Yahoo 1m bars (research/raw_1m_*.pkl, Oct 21 - Dec 4 2026): per-minute OHLCV match, and a +-1/2 minute
   label-offset test (which shift maximises close agreement).
3. Overnight gaps and volume-level shifts (corporate actions: HUL / Kwality Wall's demerger, splits, bonuses).
"""
from __future__ import annotations

import glob
import os
import pickle
import sys
from datetime import time

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
RESEARCH = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import kite_data as K  # noqa: E402

TZ = K.TZ


def session_ends(syms=None):
    rows = []
    for s in (syms or K.stock_symbols() + ["NIFTYBEES", "NIFTY 50"]):
        df = K.load(s)
        g = df.groupby(df.index.date)
        last = g.apply(lambda x: x.index[-1].strftime("%H:%M"))
        has1515 = g.apply(lambda x: (x.index.time == time(15, 15)).any())
        pre = last[last.index < pd.Timestamp("2026-08-03").date()]
        post = last[last.index >= pd.Timestamp("2026-08-03").date()]
        rows.append(dict(symbol=s, days=len(last), days_before_3Aug=len(pre), last_bar_before_3Aug=",".join(sorted(pre.unique())),
                         days_from_3Aug=len(post), last_bar_from_3Aug=",".join(sorted(post.unique())),
                         days_with_1515_bar_from_3Aug=int(has1515[has1515.index >= pd.Timestamp("2026-08-03").date()].sum()),
                         bars_per_day_mode=int(g.size().mode().iloc[0])))
    return pd.DataFrame(rows)


def yahoo_store():
    best = {}
    for f in sorted(glob.glob(os.path.join(RESEARCH, "raw_1m_2026-*.pkl"))):
        try:
            data = pickle.load(open(f, "rb"))
        except Exception:  # noqa: BLE001
            continue
        for s, df in data.items():
            if df is None or len(df) == 0 or not s.endswith(".NS"):
                continue
            df = df.copy()
            df.index = df.index.tz_convert(TZ) if df.index.tz is not None else df.index.tz_localize("UTC").tz_convert(TZ)
            for d, g in df.groupby(df.index.date):
                k = (s[:-3], d)
                if k not in best or len(g) > len(best[k]):
                    best[k] = g[~g.index.duplicated(keep="last")].sort_index()
    return best


def compare(best, syms=None):
    stocks = set(syms) if syms else set(K.stock_symbols()) | {"NIFTYBEES"}
    rows = []
    shift_tot = {sh: [0, 0] for sh in (-2, -1, 0, 1, 2)}
    for (s, d), y in sorted(best.items()):
        if s not in stocks:
            continue
        k = K.load(s)
        k = k[k.index.date == d]
        if k.empty:
            rows.append(dict(symbol=s, date=d, yahoo_bars=len(y), kite_bars=0))
            continue
        y = y[y.index.time <= time(15, 29)]
        common = y.index.intersection(k.index)
        yy, kk = y.loc[common], k.loc[common]
        rel = lambda a, b: (a - b).abs() / b  # noqa: E731
        ok_c = rel(yy["Close"], kk["Close"]) <= 5e-4
        ok_all = ok_c & (rel(yy["Open"], kk["Open"]) <= 5e-4) & (rel(yy["High"], kk["High"]) <= 5e-4) & (rel(yy["Low"], kk["Low"]) <= 5e-4)
        exact = ((yy["Close"] - kk["Close"]).abs() <= 0.0051)
        factor = float((yy["Close"] / kk["Close"]).median()) if len(common) else np.nan
        adjusted = bool(abs(factor - 1) > 0.001) if factor == factor else False
        ok_scaled = rel(yy["Close"], kk["Close"] * factor) <= 5e-4
        ok_all_scaled = ok_scaled & (rel(yy["Open"], kk["Open"] * factor) <= 5e-4) & (rel(yy["High"], kk["High"] * factor) <= 5e-4) & (rel(yy["Low"], kk["Low"] * factor) <= 5e-4)
        vr = (yy["Volume"] / kk["Volume"].replace(0, np.nan)).replace([np.inf], np.nan)
        win = (common.time >= time(9, 16)) & (common.time <= time(9, 45))
        vwin_y, vwin_k = float(yy.loc[win, "Volume"].sum()), float(kk.loc[win, "Volume"].sum())
        for sh in shift_tot:
            ks = k.copy()
            ks.index = ks.index + pd.Timedelta(minutes=sh)
            cm = y.index.intersection(ks.index)
            if len(cm):
                shift_tot[sh][0] += int((rel(y.loc[cm, "Close"], ks.loc[cm, "Close"]) <= 5e-4).sum())
                shift_tot[sh][1] += len(cm)
        rows.append(dict(symbol=s, date=d, yahoo_bars=len(y), kite_bars=len(k), common=len(common),
                         only_yahoo=len(y.index.difference(k.index)), only_kite=len(k.index.difference(y.index)),
                         close_match_5bp=float(ok_c.mean()) if len(common) else np.nan,
                         ohlc_match_5bp=float(ok_all.mean()) if len(common) else np.nan,
                         close_exact_2dp=float(exact.mean()) if len(common) else np.nan,
                         yahoo_over_kite_price_factor=round(factor, 5), kite_back_adjusted=adjusted,
                         close_match_5bp_after_factor=float(ok_scaled.mean()) if len(common) else np.nan,
                         ohlc_match_5bp_after_factor=float(ok_all_scaled.mean()) if len(common) else np.nan,
                         vol_ratio_median=float(vr.median()) if len(common) else np.nan,
                         vol_0916_0945_yahoo_over_kite=vwin_y / vwin_k if vwin_k else np.nan,
                         yahoo_last=y.index[-1].strftime("%H:%M"), kite_last=k.index[-1].strftime("%H:%M")))
    shifts = pd.DataFrame([dict(kite_shift_min=sh, matched=v[0], compared=v[1], close_match_rate=v[0] / v[1] if v[1] else np.nan)
                           for sh, v in shift_tot.items()])
    return pd.DataFrame(rows), shifts


def gaps_and_volume(syms=None):
    rows = []
    for s in (syms or K.stock_symbols()):
        df = K.load(s)
        g = df.groupby(df.index.date)
        o, c = g["Open"].first(), g["Close"].last()
        w = df[(df.index.time >= time(9, 16)) & (df.index.time <= time(9, 45))].groupby(lambda t: t.date())["Volume"].sum()
        gap = (o / c.shift(1) - 1)
        base = w.shift(1).rolling(10).mean()
        lvl_after = w.rolling(20).median().shift(-19)  # median of the next 20 sessions incl. today
        lvl_before = w.rolling(20).median().shift(1)
        for d in gap.index:
            gp = gap.get(d)
            shift = (lvl_after.get(d) / lvl_before.get(d)) if lvl_before.get(d) else np.nan
            if (gp == gp and abs(gp) >= 0.07) or (shift == shift and (shift >= 2.5 or shift <= 0.4)):
                rows.append(dict(symbol=s, date=d, prev_close=c.shift(1).get(d), open=o.get(d), gap_pct=round(gp * 100, 2) if gp == gp else None,
                                 window_vol_level_after_over_before=round(shift, 2) if shift == shift else None,
                                 rv_that_day=round(w.get(d) / base.get(d), 2) if base.get(d) else None))
    return pd.DataFrame(rows)


def main_extra():
    """Same checks for the universe_extra.txt names that are not in the Nifty 50 file (second Kite batch)."""
    syms = [s for s in K.extra_universe() if s not in K.stock_symbols()]
    se = session_ends(syms)
    se.to_csv(os.path.join(HERE, "data_check_session_end_extra.csv"), index=False)
    print(se.to_string())
    best = yahoo_store()
    cmp_, shifts = compare(best, syms)
    cmp_.to_csv(os.path.join(HERE, "data_check_kite_vs_yahoo_extra.csv"), index=False)
    shifts.to_csv(os.path.join(HERE, "data_check_label_offset_extra.csv"), index=False)
    print(shifts.to_string())
    c = cmp_.dropna(subset=["common"])
    tot = c["common"].sum()
    print("symbol-days", len(c), "symbols", c["symbol"].nunique(), "common minutes", int(tot))
    for col in ["close_match_5bp", "ohlc_match_5bp", "close_match_5bp_after_factor", "ohlc_match_5bp_after_factor"]:
        print(col, round(float((c[col] * c["common"]).sum() / tot), 4))
    adj = c[c["kite_back_adjusted"]]
    print("back-adjusted:", adj.groupby("symbol")["date"].agg(["min", "max", "count"]).to_dict("index"),
          adj.groupby("symbol")["yahoo_over_kite_price_factor"].median().to_dict())
    print("vol window ratio p10/p50/p90", c["vol_0916_0945_yahoo_over_kite"].quantile([.1, .5, .9]).round(4).tolist())
    gv = gaps_and_volume(syms)
    gv.to_csv(os.path.join(HERE, "data_check_gaps_volume_extra.csv"), index=False)
    print(gv[gv["gap_pct"].abs() >= 7].to_string())


def main():
    if "--extra" in sys.argv:
        return main_extra()
    se = session_ends()
    se.to_csv(os.path.join(HERE, "data_check_session_end.csv"), index=False)
    print(se.to_string())
    best = yahoo_store()
    cmp_, shifts = compare(best)
    cmp_.to_csv(os.path.join(HERE, "data_check_kite_vs_yahoo.csv"), index=False)
    shifts.to_csv(os.path.join(HERE, "data_check_label_offset.csv"), index=False)
    print(shifts.to_string())
    c = cmp_.dropna(subset=["common"])
    tot = c["common"].sum()
    print("symbol-days", len(c), "common minutes", int(tot))
    print("back-adjusted symbol-days:", c[c["kite_back_adjusted"]].groupby("symbol")["date"].agg(["min", "max", "count"]).to_dict("index"),
          c[c["kite_back_adjusted"]].groupby("symbol")["yahoo_over_kite_price_factor"].median().to_dict())
    for col in ["close_match_5bp", "ohlc_match_5bp", "close_exact_2dp", "close_match_5bp_after_factor", "ohlc_match_5bp_after_factor"]:
        print(col, round(float((c[col] * c["common"]).sum() / tot), 4))
    print("vol ratio median of medians", c["vol_ratio_median"].median(), "window vol ratio median", c["vol_0916_0945_yahoo_over_kite"].median(),
          "p10/p90", c["vol_0916_0945_yahoo_over_kite"].quantile([.1, .9]).tolist())
    print("only_yahoo", int(c["only_yahoo"].sum()), "only_kite", int(c["only_kite"].sum()))
    print("yahoo_last x kite_last", c.groupby(["yahoo_last", "kite_last"]).size().to_dict())
    ua = c[~c["kite_back_adjusted"]]
    print("unadjusted symbol-days only:", len(ua), {col: round(float((ua[col] * ua["common"]).sum() / ua["common"].sum()), 4)
          for col in ["close_match_5bp", "ohlc_match_5bp", "close_exact_2dp"]})
    print("volume exact-match share (unadjusted days):", round(float((ua["vol_ratio_median"] == 1).mean()), 3))
    bad = c[c["close_match_5bp_after_factor"] < 0.95]
    print("symbol-days with close match < 95%:", len(bad))
    print(bad.head(30).to_string())
    gv = gaps_and_volume()
    gv.to_csv(os.path.join(HERE, "data_check_gaps_volume.csv"), index=False)
    print(gv.to_string())


if __name__ == "__main__":
    main()
