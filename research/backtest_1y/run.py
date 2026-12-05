#!/usr/bin/env python3
"""One-year backtest of the fixed-test MAIN strategy (Setup A shorts) on Kite Connect 1-minute bars.
Reviewer question via Ashish, 5 Dec 2026.  NO RULE IS CHANGED; engine.py / session.py are imported, not edited.

Signal + exit logic: the frozen engine functions, called exactly as all_signals.signals_for_day / session.py do:
  engine.relative_volume (09:16-09:45 volume vs the 10 prior sessions, >= 2x), engine.setup_a_signal (first Setup A
  signal of the day, 09:50-11:30 candles, Nifty-VWAP filter through NIFTYBEES), kept only when side == short
  (a first signal that is LONG means no main-strategy trade that day, as in session.py --strategy a_short),
  engine.simulate_exit (2R target, stop, 5m VWAP cross, 1:30 time stop, 15:15 square-off), engine.calc_costs,
  engine.size_qty (Rs 1,000 risk, Rs 1 lakh cap).  Fill = close of the signal candle (engine convention).

Universe: on each date only the stocks in the Nifty 50 that day (tools/kite_download/nifty50_membership.csv).
Bars: data/kite_1m/*.csv (Kite Connect, downloaded by Ashish 5 Dec 2026). 2026-11-08 (Muhurat) excluded.
First traded day = the 11th session in the file, so every day has a full 10-session volume baseline.

Two views
  UNCAPPED  : every first Setup A short per stock per day (like TEST_BACKTEST).  No caps, no daily stop, no news window.
  PORTFOLIO : session.simulate_day (the live code): 3 open, 4 per day, one per stock, exposure <= equity (size-down),
              daily stop on realised + open MTM at -Rs 2,000 (flatten), news windows on verified historical RBI/Budget dates
              (NEWS below, with sources).  Equity starts at Rs 3,00,000 and compounds with the 0 bps net P&L.
  Previous-day 5x rule (both views): a stock FILLED IN THIS BACKTEST'S OWN PORTFOLIO VIEW on the previous trading day
  needs RV >= 5x.  UNCAPPED rows it blocks are kept with prev_day_rule_blocked=True and left out of headline numbers.

Bookings: R0 (0 bps), R5 (5 bps adverse slippage per leg, session.pnl_slipped), R5_real = realism variant at 5 bps
(research/realism/rerun.simulate with a+b+c: entry at the next 1m bar's open, gap-through stops fill at the bar open,
stop-vs-target decided by 1-minute order).  For PORTFOLIO trades flattened by the daily stop, the realism booking keeps
the flatten price/time and changes only the entry (next 1m open) and slippage.

Run:  python3 research/backtest_1y/run.py   [--no-news] [--universe n50|extra|full]  -> writes CSVs in research/backtest_1y/
      (--universe extra / full add the suffix _extra / _full to every output file; added 5 Dec 2026 for the full live universe)
"""
from __future__ import annotations

import argparse
import os
import sys
from datetime import date, datetime, time

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
RESEARCH = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, RESEARCH)
sys.path.insert(0, os.path.join(RESEARCH, "realism"))
import engine  # noqa: E402
import kite_data as K  # noqa: E402
import rerun  # noqa: E402  (research/realism/rerun.py)
import rmetrics  # noqa: E402
import session  # noqa: E402

TZ = K.TZ
START_EQUITY = 300000.0
SLIP = 5e-4

# Verified historical news windows (same rule format as news_windows.json: no entry whose signal candle closes inside).
# RBI time 10:00 IST = the policy-statement time the rule uses; dates from RBI's official MPC schedules.
RBI_25 = "RBI press release 2024-2025/2464, 26 Mar 2025, MPC schedule 2025-26: https://www.rbi.org.in/Scripts/BS_PressReleaseDisplay.aspx?prid=60062"
RBI_26 = "RBI press release 2025-2026/2306, 23 Mar 2026, MPC schedule 2026-27: https://www.rbi.org.in/scripts/BS_PressReleaseDisplay.aspx?prid=62422"
NEWS = [
    ("2025-12-05", "10:00", "RBI MPC decision (3-5 Dec 2025; resolution prid=61749)", RBI_25),
    ("2026-02-01", "11:00", "Union Budget 2026-27 (Sunday live session)", "NSE circular NSE/CMTR/72349, 16 Jan 2026 (live session 01-Feb-2026): https://nsearchives.nseindia.com/content/circulars/CMTR72349.pdf ; PIB 'Highlights of Union Budget 2026-27', 01 Feb 2026: https://www.pib.gov.in/PressReleseDetailm.aspx?PRID=2221455 ; 11:00 start: DD News 31 Jan 2026"),
    ("2026-02-06", "10:00", "RBI MPC decision (4-6 Feb 2026; resolution prid=62169)", RBI_25),
    ("2026-04-08", "10:00", "RBI MPC decision (6-8 Apr 2026)", RBI_26),
    ("2026-06-05", "10:00", "RBI MPC decision (3-5 Jun 2026)", RBI_26),
    ("2026-08-05", "10:00", "RBI MPC decision (3-5 Aug 2026)", RBI_26),
    ("2026-10-07", "10:00", "RBI MPC decision (5-7 Oct 2026)", RBI_26),
    ("2026-12-04", "10:00", "RBI MPC decision (2-4 Dec 2026)", RBI_26),
]


def news_for(d: date, use: bool):
    if not use:
        return []
    out = []
    for ds, hm, ev, _src in NEWS:
        if ds == d.isoformat():
            h, m = map(int, hm.split(":"))
            a = pd.Timestamp(datetime.combine(d, time(h, m)), tz=TZ)
            out.append((a, a + pd.Timedelta(minutes=15), ev))
    return out


def net_pnl(side, qty, entry, exit_, slip=0.0):
    sgn = 1 if side == "long" else -1
    e, x = entry * (1 + sgn * slip), exit_ * (1 - sgn * slip)
    g = (x - e) * qty * sgn
    c = engine.calc_costs(side, qty, e, x)["total"]
    return g - c


def realism(sig, qty, td, exit_override=None):
    """5 bps realism booking (a+b+c). Returns (net, exit_reason, exit_time, entry_fill)."""
    if exit_override is not None:  # daily-stop flatten: next-open entry, same flatten price, 5 bps both legs
        eb = td[td.index >= sig["time"]]
        e = float(eb.iloc[0]["Open"]) if len(eb) else sig["entry"]
        return net_pnl(sig["side"], qty, e, exit_override[0], SLIP), "DAILY_STOP", exit_override[1], e * (1 - SLIP)
    t = dict(side=sig["side"], stop=sig["stop"], target=sig["target"], qty=qty, entry=sig["entry"], legacy=False, fill_ts=sig["time"])
    r = rerun.simulate(t, td, a=True, b=True, c=True)
    return r["net"], r["reason"], r["exit_time"], r["entry_fill"]


class Bars:
    def __init__(self, sym):
        df = K.load(sym)
        self.by_day = {d: g for d, g in df.groupby(df.index.date)}
        self.days = sorted(self.by_day)

    def day(self, d):
        return self.by_day.get(d)

    def hist(self, d, n=11):
        prior = [x for x in self.days if x <= d][-n:]
        return pd.concat([self.by_day[x] for x in prior]) if prior else pd.DataFrame()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-news", action="store_true", help="portfolio view without news windows (sensitivity)")
    ap.add_argument("--tag", default="")
    ap.add_argument("--universe", choices=["n50", "extra", "full"], default="n50",
                    help="n50 = date-correct Nifty 50 (original run); extra = universe_extra.txt names not in that day's Nifty 50; "
                         "full = date-correct Nifty 50 + universe_extra.txt (the live a_short universe)")
    a = ap.parse_args()
    use_news = not a.no_news
    tag = a.tag or (("" if a.universe == "n50" else f"_{a.universe}") + ("" if use_news else "_nonews"))

    mem = K.membership()
    nbB, nfB = Bars("NIFTYBEES"), Bars("NIFTY 50")
    stock_bars = {s: Bars(s) for s in (K.stock_symbols() if a.universe == "n50" else K.all_symbols())}
    days = nbB.days[10:]
    eq = START_EQUITY
    filled_prev: set[str] = set()
    U, P, SK, MISS, DAYS = [], [], [], [], []
    for D in days:
        engine.DAY = D
        nb, tn = engine.prep_day(nbB.day(D), D), engine.prep_day(nfB.day(D), D)
        nbv = engine.vwap_series(nb)

        def nifty_dir(last1, nb=nb, nbv=nbv):  # identical to session.py's definition
            x = nb[nb.index <= last1]
            if x.empty:
                return None
            c, v = float(x.iloc[-1]["Close"]), float(nbv.loc[x.index[-1]])
            return "long" if c > v else "short" if c < v else None

        engine.nifty_dir = nifty_dir
        members = K.universe_on(D, a.universe, mem)
        n50_today = set(K.members_on(D, mem))
        frames, sigs, n_pass, n_long_first = {}, [], 0, 0
        for s in members:
            raw = stock_bars[s].day(D)
            if raw is None or raw.empty:
                MISS.append(dict(date=D, symbol=s, issue="no Kite bars this day"))
                continue
            td = engine.prep_day(raw, D)
            frames[s] = td
            if len(td) < 350:
                MISS.append(dict(date=D, symbol=s, issue=f"incomplete day: {len(td)} bars 09:15-15:15"))
            rv = engine.relative_volume(stock_bars[s].hist(D), D)
            if not rv["passed"]:
                continue
            n_pass += 1
            sa = engine.setup_a_signal(s, td, tn)
            if not sa:
                continue
            if sa["side"] != "short":
                n_long_first += 1
                continue
            blocked = (s in filled_prev) and rv["rv"] < 5
            ex = engine.simulate_exit(sa, td)
            qty = sa["qty"]
            risk = rmetrics.planned_risk(qty, sa["entry"], sa["stop"])
            n0, n5 = net_pnl("short", qty, sa["entry"], ex["exit"]), net_pnl("short", qty, sa["entry"], ex["exit"], SLIP)
            rn, rr, rt, ref = realism(sa, qty, td)
            kind = rmetrics.reason_kind(ex["exit_reason"])
            m = rmetrics.excursions("short", sa["entry"], sa["stop"], sa["target"], td, sa["time"], pd.Timestamp(ex["exit_time"]), kind, ex["exit"])
            hi, lo, mid = engine.opening_range(td)
            U.append(dict(date=D.isoformat(), symbol=s, group="N50" if s in n50_today else "extra", setup="A", side="short", signal_time=sa["time"].strftime("%H:%M"),
                          entry=round(sa["entry"], 2), stop=round(sa["stop"], 2), target=round(sa["target"], 2), stop_kind=sa["stop_kind"],
                          qty=qty, planned_risk_rs=round(risk, 2), exit_price=round(ex["exit"], 2),
                          exit_time=pd.Timestamp(ex["exit_time"]).strftime("%H:%M"), exit_reason=ex["exit_reason"].split(":", 1)[1],
                          net_pnl_0bps=round(n0, 2), net_pnl_5bps=round(n5, 2), R0=round(n0 / risk, 3), R5=round(n5 / risk, 3),
                          real_entry_fill=round(ref, 4), real_exit_reason=rr, real_exit_time=rt, net_pnl_real_5bps=round(rn, 2),
                          R5_real=round(rn / risk, 3), MFE_R=m["MFE_R"] if m else None, MAE_R=m["MAE_R"] if m else None,
                          rel_volume=round(rv["rv"], 2), or_width_pct=round((hi - lo) / mid * 100, 3),
                          prev_day_rule_blocked=bool(blocked), bars=len(td), last_bar=td.index[-1].strftime("%H:%M")))
            if not blocked:
                sigs.append(("A", sa["time"], sa))
        # ---------------- portfolio view: the live portfolio loop
        news = news_for(D, use_news)

        def rescan(kind, s, not_before, tn=tn):
            x = engine.setup_a_signal(s, frames[s], tn, not_before=not_before)
            return x if (x and x["side"] == "short") else None  # main strategy = shorts only (see REPORT: session.py rescan note)

        eq0 = eq
        trades, out, log, worst = session.simulate_day(D, sigs, frames, rescan, eq0, news, flatten=True)
        day_net = 0.0
        for tr in trades:
            s = tr["sym"]
            risk = rmetrics.planned_risk(tr["qty"], tr["entry"], tr["stop"])
            n0 = tr["net"]
            n5 = session.pnl_slipped(tr["side"], tr["qty"], tr["entry"], tr["exit"])[4]
            ds = tr["exit_reason"].endswith("DAILY_STOP")
            rn, rr, rt, ref = realism(tr, tr["qty"], frames[s], (tr["exit"], pd.Timestamp(tr["exit_time"]).strftime("%H:%M")) if ds else None)
            kind = rmetrics.reason_kind(tr["exit_reason"])
            m = rmetrics.excursions("short", tr["entry"], tr["stop"], tr["target"], frames[s], tr["x_time"], pd.Timestamp(tr["exit_time"]), kind, tr["exit"])
            day_net += n0
            P.append(dict(date=D.isoformat(), symbol=s, group="N50" if s in n50_today else "extra", setup="A", side="short", signal_time=tr["time"].strftime("%H:%M"),
                          entry=round(tr["entry"], 2), stop=round(tr["stop"], 2), target=round(tr["target"], 2), qty=tr["qty"],
                          sized_down_from=tr["sized_from"], planned_risk_rs=round(risk, 2), exit_price=round(tr["exit"], 2),
                          exit_time=pd.Timestamp(tr["exit_time"]).strftime("%H:%M"), exit_reason=tr["exit_reason"].split(":", 1)[1],
                          net_pnl_0bps=round(n0, 2), net_pnl_5bps=round(n5, 2), R0=round(n0 / risk, 3), R5=round(n5 / risk, 3),
                          real_exit_reason=rr, real_exit_time=rt, net_pnl_real_5bps=round(rn, 2), R5_real=round(rn / risk, 3),
                          MFE_R=m["MFE_R"] if m else None, MAE_R=m["MAE_R"] if m else None, equity_before_day=round(eq0, 2)))
        for s, why in out.items():
            if not why.startswith("TRADED"):
                SK.append(dict(date=D.isoformat(), symbol=s, why=why))
        for l in log:
            if l.startswith(("DAILY STOP", "NEWS", "EXPOSURE")) or l.strip().startswith("flattened"):
                SK.append(dict(date=D.isoformat(), symbol="", why=l))
        eq = round(eq + day_net, 2)
        filled_prev = {tr["sym"] for tr in trades}
        DAYS.append(dict(date=D.isoformat(), members=len(members), with_bars=len(frames), passed_rv=n_pass,
                         first_A_long=n_long_first, a_short_signals=len([u for u in U if u["date"] == D.isoformat()]),
                         portfolio_trades=len(trades), worst_intraday_pnl=round(worst, 2), day_net_0bps=round(day_net, 2), equity_after=eq,
                         news=";".join(n for _, _, n in news)))
        print(D, "members", len(members), "passed", n_pass, "A-short", DAYS[-1]["a_short_signals"], "port", len(trades), "eq", eq, flush=True)
    pd.DataFrame(U).to_csv(os.path.join(HERE, f"trades_uncapped{tag}.csv"), index=False)
    pd.DataFrame(P).to_csv(os.path.join(HERE, f"trades_portfolio{tag}.csv"), index=False)
    pd.DataFrame(SK).to_csv(os.path.join(HERE, f"portfolio_not_taken{tag}.csv"), index=False)
    if not a.no_news:
        pd.DataFrame(MISS).to_csv(os.path.join(HERE, f"missing_bars{tag}.csv"), index=False)
    if not tag:
        pd.DataFrame(MISS).to_csv(os.path.join(HERE, "missing_bars.csv"), index=False)
    pd.DataFrame(DAYS).to_csv(os.path.join(HERE, f"days{tag}.csv"), index=False)
    if not tag:
        pd.DataFrame([dict(date=d, time=t, event=e, source=s) for d, t, e, s in NEWS]).to_csv(os.path.join(HERE, "news_windows_used.csv"), index=False)
    print("days", len(days), "uncapped rows", len(U), "portfolio trades", len(P))


if __name__ == "__main__":
    main()
