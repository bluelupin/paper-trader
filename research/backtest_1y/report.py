#!/usr/bin/env python3
"""Metrics + R-curve PNG for the 1-year backtest. Reads the run.py CSVs; writes metrics.md, metrics.json, r_curve.png."""
from __future__ import annotations

import json
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import test_stats  # noqa: E402

COLS = [("R0", "0 bps"), ("R5", "5 bps"), ("R5_real", "5 bps + realism")]


def seq(df):
    return df.sort_values(["date", "exit_time", "symbol"], kind="mergesort").reset_index(drop=True)


def streak(r):
    best = cur = 0
    for v in r:
        cur = cur + 1 if v <= 0 else 0
        best = max(best, cur)
    return best


def quarter(d):
    t = pd.Timestamp(d)
    return f"{t.year}Q{(t.month - 1) // 3 + 1}"


def stats(df, col, days):
    s = seq(df)
    r = s[col]
    n = len(s)
    mid = days[len(days) // 2]
    h1, h2 = s[s.date < mid], s[s.date >= mid]
    months = len(days) / 21.0  # trading months (21 sessions each)
    ev = test_stats.evaluate(s.assign(date=s.date.astype(str)), col)
    out = dict(n=n, wins=int((r > 0).sum()), win_rate=float((r > 0).mean()) if n else None, total=float(r.sum()),
               avg=float(r.mean()) if n else None, R_per_month=float(r.sum()) / months, months=months,
               max_dd=ev["max_dd"], best2=ev["best_days"], ex_best2=ev["net_ex_best"], losing_streak=streak(r),
               h1=dict(range=f"{days[0]}..{days[len(days)//2-1]}", n=len(h1), total=float(h1[col].sum()), avg=float(h1[col].mean()) if len(h1) else None),
               h2=dict(range=f"{mid}..{days[-1]}", n=len(h2), total=float(h2[col].sum()), avg=float(h2[col].mean()) if len(h2) else None))
    q = s.assign(q=s.date.map(quarter)).groupby("q")[col].agg(["count", "sum", "mean"])
    out["quarters"] = {k: dict(n=int(v["count"]), total=float(v["sum"]), avg=float(v["mean"])) for k, v in q.iterrows()}
    out["bar"] = dict(n_ok=n >= 100, avg_ok=(out["avg"] or -9) >= 0.10, ex_best_ok=ev["net_ex_best"] == ev["net_ex_best"] and ev["net_ex_best"] > 0,
                      dd_ok=ev["max_dd"] <= 8.0)
    out["bar"]["met"] = all(out["bar"].values())
    return out


def fmt(x, nd=2):
    return "n/a" if x is None or x != x else f"{x:+.{nd}f}"


def view_md(name, df, days, rupees=False):
    L = [f"### {name}", ""]
    S = {c: stats(df, c, days) for c, _ in COLS}
    L += ["| | " + " | ".join(l for _, l in COLS) + " |", "|---|" + "---|" * len(COLS)]
    rows = [("Trades", lambda s: str(s["n"])), ("Wins (win rate)", lambda s: f"{s['wins']} ({s['win_rate']*100:.0f}%)"),
            ("Total R", lambda s: fmt(s["total"])), ("Average R per trade", lambda s: fmt(s["avg"], 3)),
            ("R per month (21 sessions)", lambda s: fmt(s["R_per_month"])),
            ("First half total / avg", lambda s: f"{fmt(s['h1']['total'])} / {fmt(s['h1']['avg'], 3)} ({s['h1']['n']})"),
            ("Second half total / avg", lambda s: f"{fmt(s['h2']['total'])} / {fmt(s['h2']['avg'], 3)} ({s['h2']['n']})"),
            ("Largest drawdown (R)", lambda s: f"{s['max_dd']:.2f}"),
            ("Best 2 days", lambda s: ", ".join(f"{d} {v:+.2f}" for d, v in s["best2"])),
            ("Total without best 2 days", lambda s: fmt(s["ex_best2"])),
            ("Longest losing streak (trades)", lambda s: str(s["losing_streak"]))]
    for lab, f in rows:
        L.append(f"| {lab} | " + " | ".join(f(S[c]) for c, _ in COLS) + " |")
    if rupees:
        L.append("| Net P&L (Rs) | " + " | ".join(f"{df[k].sum():+,.0f}" for k in ("net_pnl_0bps", "net_pnl_5bps", "net_pnl_real_5bps")) + " |")
    L += ["", f"First half = trading days {S['R5']['h1']['range']}; second half = {S['R5']['h2']['range']} (equal numbers of trading days).", ""]
    # quarters
    qs = sorted(S["R5"]["quarters"])
    L += ["Quarterly (n / total R):", "", "| Quarter | " + " | ".join(l for _, l in COLS) + " |", "|---|" + "---|" * len(COLS)]
    for q in qs:
        L.append(f"| {q} | " + " | ".join(f"{S[c]['quarters'][q]['n']} / {fmt(S[c]['quarters'][q]['total'])}" for c, _ in COLS) + " |")
    # months
    s = seq(df)
    s["month"] = s.date.str[:7]
    g = s.groupby("month").agg(n=("R5", "size"), wins=("R5", lambda r: int((r > 0).sum())), R0=("R0", "sum"), R5=("R5", "sum"), R5_real=("R5_real", "sum"))
    L += ["", "By month:", "", "| Month | Trades | Wins (5 bps) | R 0 bps | R 5 bps | R 5 bps + realism |", "|---|---|---|---|---|---|"]
    for m, v in g.iterrows():
        L.append(f"| {m} | {int(v.n)} | {int(v.wins)} | {v.R0:+.2f} | {v.R5:+.2f} | {v.R5_real:+.2f} |")
    e = s.groupby("exit_reason").agg(n=("R5", "size"), wins=("R5", lambda r: int((r > 0).sum())), R0=("R0", "sum"), R5=("R5", "sum"), avg5=("R5", "mean"))
    L += ["", "By exit reason (engine exits; realism exits differ slightly):", "", "| Exit | Trades | Wins (5 bps) | R 0 bps | R 5 bps | Avg R 5 bps |", "|---|---|---|---|---|---|"]
    for m, v in e.sort_values("n", ascending=False).iterrows():
        L.append(f"| {m} | {int(v.n)} | {int(v.wins)} | {v.R0:+.2f} | {v.R5:+.2f} | {v.avg5:+.3f} |")
    b = S["R5"]["bar"]
    b2 = S["R5_real"]["bar"]
    ok = lambda v: "PASS" if v else "FAIL"  # noqa: E731
    L += ["", "Real-money bar on this view alone (5 bps / 5 bps + realism):", "",
          f"1. >= 100 trades: {S['R5']['n']} [{ok(b['n_ok'])}]",
          f"2. average >= +0.10R after 5 bps: {fmt(S['R5']['avg'], 3)} / {fmt(S['R5_real']['avg'], 3)} [{ok(b['avg_ok'])} / {ok(b2['avg_ok'])}]",
          f"3. positive without best 2 days: {fmt(S['R5']['ex_best2'])} / {fmt(S['R5_real']['ex_best2'])} [{ok(b['ex_best_ok'])} / {ok(b2['ex_best_ok'])}]",
          f"4. largest drawdown <= 8R: {S['R5']['max_dd']:.2f} / {S['R5_real']['max_dd']:.2f} [{ok(b['dd_ok'])} / {ok(b2['dd_ok'])}]",
          f"**Bar {'MET' if b['met'] else 'NOT MET'} at 5 bps; {'MET' if b2['met'] else 'NOT MET'} at 5 bps + realism.**", ""]
    return "\n".join(L), S


def main():
    days = pd.read_csv(os.path.join(HERE, "days.csv")).date.astype(str).tolist()
    U = pd.read_csv(os.path.join(HERE, "trades_uncapped.csv"))
    Uh = U[~U.prev_day_rule_blocked].copy()
    P = pd.read_csv(os.path.join(HERE, "trades_portfolio.csv"))
    md, out = ["## Metrics (generated by report.py)", ""], {}
    t, out["uncapped"] = view_md(f"View 1 - uncapped signal set ({len(Uh)} headline rows; {int(U.prev_day_rule_blocked.sum())} more blocked by the previous-day rule, excluded)", Uh, days)
    md.append(t)
    t, out["portfolio"] = view_md(f"View 2 - portfolio with caps ({len(P)} trades, start equity Rs 3,00,000)", P, days, rupees=True)
    md.append(t)
    if os.path.exists(os.path.join(HERE, "trades_portfolio_nonews.csv")):
        Pn = pd.read_csv(os.path.join(HERE, "trades_portfolio_nonews.csv"))
        sn = stats(Pn, "R5", days)
        md.append(f"Sensitivity: portfolio WITHOUT news windows: {sn['n']} trades, total {sn['total']:+.2f}R at 5 bps (avg {sn['avg']:+.3f}R), "
                  f"vs {out['portfolio']['R5']['n']} trades / {out['portfolio']['R5']['total']:+.2f}R with them.\n")
    open(os.path.join(HERE, "metrics.md"), "w").write("\n".join(md))
    json.dump(out, open(os.path.join(HERE, "metrics.json"), "w"), indent=1, default=str)
    fig, axes = plt.subplots(2, 1, figsize=(11, 8.5), sharex=False)
    for ax, (name, df) in zip(axes, [("Uncapped signal set (first Setup A short per stock-day)", Uh), ("Portfolio view (3 open, 4/day, daily stop, exposure cap)", P)]):
        s = seq(df)
        x = pd.to_datetime(s.date)
        for c, l in COLS:
            ax.plot(x, s[c].cumsum(), label=f"{l}: {s[c].sum():+.1f}R", lw=1.6)
        ax.axhline(0, color="grey", lw=0.8)
        ax.set_title(f"{name} - {len(s)} trades")
        ax.set_ylabel("Cumulative R")
        ax.legend(loc="best", fontsize=9)
        ax.grid(alpha=0.3)
    fig.suptitle("Setup A shorts, frozen engine, Kite 1-minute bars, 15 Dec 2025 - 4 Dec 2026 (paper backtest, not advice)", fontsize=11)
    fig.tight_layout()
    fig.savefig(os.path.join(HERE, "r_curve.png"), dpi=130)
    print("\n".join(md))


if __name__ == "__main__":
    main()
