#!/usr/bin/env python3
"""H1 / H2 research runs on the one-year Kite data (see PREREGISTRATION.md). Research only: engine.py, session.py, rerun.py
are imported, never edited. Reuses backtest_1y/run.py helpers (Bars, net_pnl, news windows) and the same day loop.

  --cand C1  Setup A first signal, both sides, exits WITHOUT the VWAP cross
  --cand C2  Setup A first signal, shorts only, exits WITHOUT the VWAP cross
  --cand C3  Setup B (engine.setup_b_signal), both sides, engine exits unchanged
  --cand A0  Setup A shorts, engine exits unchanged (verification: must reproduce backtest_1y full-universe rows)
  --start/--end  trading-day window (inclusive).  --seed DIR_TAG: continue from that run's final equity + last-day fills.

The VWAP switch (C1/C2): engine.simulate_exit and rerun.simulate are wrapped so that the VWAP series they compute is
+inf for shorts / -inf for longs, i.e. the 5-minute "close crosses VWAP against the trade" test can never fire.
Every other exit line (stop, 2R target, 1:30 time stop, 15:15 square-off / 15:14 fallback) runs unchanged.
Outputs: research/hypotheses/results/{cand}_{tag}_{uncapped,portfolio,days}.csv
"""
from __future__ import annotations

import argparse
import os
import sys
from datetime import date

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
RESEARCH = os.path.dirname(HERE)
BT = os.path.join(RESEARCH, "backtest_1y")
for p in (BT, RESEARCH, os.path.join(RESEARCH, "realism")):
    sys.path.insert(0, p)
import engine  # noqa: E402
import kite_data as K  # noqa: E402
import rerun  # noqa: E402
import rmetrics  # noqa: E402
import run as BR  # noqa: E402  (backtest_1y/run.py)
import session  # noqa: E402

OUT = os.path.join(HERE, "results")  # not "out": the box wipes folders named out
ORIG_EXIT = engine.simulate_exit
ORIG_ENGINE_VWAP = engine.vwap_series
ORIG_RERUN_VWAP = rerun.vwap_series


def _blind(side):
    big = np.inf if side == "short" else -np.inf
    return lambda df: pd.Series(big, index=df.index, dtype=float)


def exit_no_vwap(sig, td):
    engine.vwap_series = _blind(sig["side"])
    try:
        return ORIG_EXIT(sig, td)
    finally:
        engine.vwap_series = ORIG_ENGINE_VWAP


def realism(sig, qty, td, no_vwap, exit_override=None):
    if exit_override is not None:
        return BR.realism(sig, qty, td, exit_override)
    if no_vwap:
        rerun.vwap_series = _blind(sig["side"])
    try:
        return BR.realism(sig, qty, td)
    finally:
        rerun.vwap_series = ORIG_RERUN_VWAP


CANDS = {  # setup, sides, no_vwap
    "C1": ("A", "both", True), "C2": ("A", "short", True), "C3": ("B", "both", False), "A0": ("A", "short", False)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cand", required=True, choices=list(CANDS))
    ap.add_argument("--start", default="2025-12-15")
    ap.add_argument("--end", default="2026-12-04")
    ap.add_argument("--tag", required=True)
    ap.add_argument("--seed", default=None, help="tag of a previous run of the same candidate to continue from")
    ap.add_argument("--universe", default="full", choices=["n50", "extra", "full"])
    a = ap.parse_args()
    setup, sides, no_vwap = CANDS[a.cand]
    engine.simulate_exit = exit_no_vwap if no_vwap else ORIG_EXIT  # session.simulate_day calls engine.simulate_exit
    sig_fn = engine.setup_a_signal if setup == "A" else engine.setup_b_signal
    os.makedirs(OUT, exist_ok=True)

    mem = K.membership()
    nbB, nfB = BR.Bars("NIFTYBEES"), BR.Bars("NIFTY 50")
    stock_bars = {s: BR.Bars(s) for s in (K.stock_symbols() if a.universe == "n50" else K.all_symbols())}
    alldays = nbB.days[10:]
    d0, d1 = date.fromisoformat(a.start), date.fromisoformat(a.end)
    days = [d for d in alldays if d0 <= d <= d1]
    eq, filled_prev = BR.START_EQUITY, set()
    if a.seed:
        pd_ = pd.read_csv(os.path.join(OUT, f"{a.cand}_{a.seed}_days.csv"))
        pp = pd.read_csv(os.path.join(OUT, f"{a.cand}_{a.seed}_portfolio.csv"))
        last = pd_.date.max()
        prev_needed = max(d for d in alldays if d < days[0]).isoformat()
        assert last == prev_needed, (last, prev_needed)
        eq = float(pd_[pd_.date == last].equity_after.iloc[0])
        filled_prev = set(pp[pp.date == last].symbol)
        print("seeded from", a.seed, "equity", eq, "prev-day fills", sorted(filled_prev))
    U, P, DAYS = [], [], []
    for D in days:
        engine.DAY = D
        nb, tn = engine.prep_day(nbB.day(D), D), engine.prep_day(nfB.day(D), D)
        nbv = engine.vwap_series(nb)

        def nifty_dir(last1, nb=nb, nbv=nbv):
            x = nb[nb.index <= last1]
            if x.empty:
                return None
            c, v = float(x.iloc[-1]["Close"]), float(nbv.loc[x.index[-1]])
            return "long" if c > v else "short" if c < v else None

        engine.nifty_dir = nifty_dir
        members = K.universe_on(D, a.universe, mem)
        n50_today = set(K.members_on(D, mem))
        frames, sigs, n_pass = {}, [], 0
        for s in members:
            raw = stock_bars[s].day(D)
            if raw is None or raw.empty:
                continue
            td = engine.prep_day(raw, D)
            frames[s] = td
            rv = engine.relative_volume(stock_bars[s].hist(D), D)
            if not rv["passed"]:
                continue
            n_pass += 1
            x = sig_fn(s, td, tn)
            if not x or (sides == "short" and x["side"] != "short"):
                continue
            side = x["side"]
            blocked = (s in filled_prev) and rv["rv"] < 5
            ex = engine.simulate_exit(x, td)
            qty = x["qty"]
            risk = rmetrics.planned_risk(qty, x["entry"], x["stop"])
            n0, n5 = BR.net_pnl(side, qty, x["entry"], ex["exit"]), BR.net_pnl(side, qty, x["entry"], ex["exit"], BR.SLIP)
            rn, rr, rt, ref = realism(x, qty, td, no_vwap)
            kind = rmetrics.reason_kind(ex["exit_reason"])
            m = rmetrics.excursions(side, x["entry"], x["stop"], x["target"], td, x["time"], pd.Timestamp(ex["exit_time"]), kind, ex["exit"])
            U.append(dict(date=D.isoformat(), symbol=s, group="N50" if s in n50_today else "extra", setup=setup, side=side,
                          signal_time=x["time"].strftime("%H:%M"), entry=round(x["entry"], 2), stop=round(x["stop"], 2),
                          target=round(x["target"], 2), stop_kind=x["stop_kind"], qty=qty, planned_risk_rs=round(risk, 2),
                          exit_price=round(ex["exit"], 2), exit_time=pd.Timestamp(ex["exit_time"]).strftime("%H:%M"),
                          exit_reason=ex["exit_reason"].split(":", 1)[1], net_pnl_0bps=round(n0, 2), net_pnl_5bps=round(n5, 2),
                          R0=round(n0 / risk, 3), R5=round(n5 / risk, 3), real_entry_fill=round(ref, 4), real_exit_reason=rr,
                          real_exit_time=rt, net_pnl_real_5bps=round(rn, 2), R5_real=round(rn / risk, 3),
                          MFE_R=m["MFE_R"] if m else None, MAE_R=m["MAE_R"] if m else None, rel_volume=round(rv["rv"], 2),
                          prev_day_rule_blocked=bool(blocked)))
            if not blocked:
                sigs.append((setup, x["time"], x))
        news = BR.news_for(D, True)

        def rescan(kind, s, not_before, tn=tn):
            y = sig_fn(s, frames[s], tn, not_before=not_before)
            return y if (y and (sides == "both" or y["side"] == "short")) else None

        eq0 = eq
        trades, out, log, worst = session.simulate_day(D, sigs, frames, rescan, eq0, news, flatten=True)
        day_net = 0.0
        for tr in trades:
            s = tr["sym"]
            risk = rmetrics.planned_risk(tr["qty"], tr["entry"], tr["stop"])
            n0 = tr["net"]
            n5 = session.pnl_slipped(tr["side"], tr["qty"], tr["entry"], tr["exit"])[4]
            ds = tr["exit_reason"].endswith("DAILY_STOP")
            rn, rr, rt, ref = realism(tr, tr["qty"], frames[s], no_vwap,
                                      (tr["exit"], pd.Timestamp(tr["exit_time"]).strftime("%H:%M")) if ds else None)
            day_net += n0
            P.append(dict(date=D.isoformat(), symbol=s, group="N50" if s in n50_today else "extra", setup=setup, side=tr["side"],
                          signal_time=tr["time"].strftime("%H:%M"), entry=round(tr["entry"], 2), stop=round(tr["stop"], 2),
                          target=round(tr["target"], 2), qty=tr["qty"], sized_down_from=tr["sized_from"],
                          planned_risk_rs=round(risk, 2), exit_price=round(tr["exit"], 2),
                          exit_time=pd.Timestamp(tr["exit_time"]).strftime("%H:%M"), exit_reason=tr["exit_reason"].split(":", 1)[1],
                          net_pnl_0bps=round(n0, 2), net_pnl_5bps=round(n5, 2), R0=round(n0 / risk, 3), R5=round(n5 / risk, 3),
                          real_exit_reason=rr, real_exit_time=rt, net_pnl_real_5bps=round(rn, 2), R5_real=round(rn / risk, 3),
                          equity_before_day=round(eq0, 2)))
        eq = round(eq + day_net, 2)
        filled_prev = {tr["sym"] for tr in trades}
        DAYS.append(dict(date=D.isoformat(), passed_rv=n_pass, signals=len([u for u in U if u["date"] == D.isoformat()]),
                         portfolio_trades=len(trades), worst_intraday_pnl=round(worst, 2), day_net_0bps=round(day_net, 2),
                         equity_after=eq, events=" | ".join(log)))
        print(D, a.cand, "sig", DAYS[-1]["signals"], "port", len(trades), "eq", eq, flush=True)
    base = os.path.join(OUT, f"{a.cand}_{a.tag}")
    pd.DataFrame(U).to_csv(base + "_uncapped.csv", index=False)
    pd.DataFrame(P).to_csv(base + "_portfolio.csv", index=False)
    pd.DataFrame(DAYS).to_csv(base + "_days.csv", index=False)
    print("days", len(days), "uncapped", len(U), "portfolio", len(P))


if __name__ == "__main__":
    main()
