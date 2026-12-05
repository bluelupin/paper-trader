#!/usr/bin/env python3
"""Report for H1/H2 (PREREGISTRATION.md).  --phase 1: first half only (reads only *_h1st files); writes results/first_half.md/.json
--phase 2: second half (+ whole year for reference); writes results/second_half.md/.json.  Bootstrap: day-level, 10,000, seed 20261205."""
from __future__ import annotations

import argparse
import json
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "results")
sys.path.insert(0, os.path.dirname(HERE))
import test_stats  # noqa: E402

NAMES = {"C1": "H1 both sides (Setup A, no VWAP-cross exit)", "C2": "H1 shorts only (Setup A, no VWAP-cross exit)",
         "C3": "H2 Setup B (engine unchanged)"}
COLS = [("R0", "0 bps"), ("R5", "5 bps"), ("R5_real", "5 bps + realism")]
H1_END = "2026-06-11"


def seq(df):
    return df.sort_values(["date", "exit_time", "symbol"], kind="mergesort").reset_index(drop=True)


def boot(df, col, n=10000, seed=20261205):
    if df.empty:
        return (float("nan"), float("nan"))
    g = df.groupby("date")[col].agg(["sum", "count"])
    s, c = g["sum"].to_numpy(), g["count"].to_numpy()
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(g), size=(n, len(g)))
    m = s[idx].sum(1) / c[idx].sum(1)
    return float(np.percentile(m, 5)), float(np.percentile(m, 95))


def ev(df, col):
    s = seq(df)
    e = test_stats.evaluate(s.assign(date=s.date.astype(str)), col)
    lo, hi = boot(s, col)
    return dict(n=e["n"], total=e["total"], avg=e["avg"], win=float((s[col] > 0).mean()) if len(s) else float("nan"),
                max_dd=e["max_dd"], ex_best2=e["net_ex_best"], best2=e["best_days"], boot=(lo, hi))


def f(x, nd=2):
    return "n/a" if x is None or x != x else f"{x:+.{nd}f}"


def block(df, title, rupees=False):
    E = {c: ev(df, c) for c, _ in COLS}
    L = [f"**{title}**", "", "| | 0 bps | 5 bps | 5 bps + realism |", "|---|---|---|---|"]
    rows = [("Trades", lambda e: str(e["n"])), ("Win rate", lambda e: f"{e['win']*100:.0f}%" if e["n"] else "n/a"),
            ("Total R", lambda e: f(e["total"])), ("Mean R per trade", lambda e: f(e["avg"], 3)),
            ("Bootstrap 90% range of mean R", lambda e: f"{f(e['boot'][0],3)} to {f(e['boot'][1],3)}"),
            ("Largest drawdown (R)", lambda e: f"{e['max_dd']:.2f}"),
            ("Total without best 2 days", lambda e: f(e["ex_best2"]))]
    for lab, fn in rows:
        L.append(f"| {lab} | " + " | ".join(fn(E[c]) for c, _ in COLS) + " |")
    if rupees and len(df):
        L.append("| Net P&L (Rs) | " + " | ".join(f"{df[k].sum():+,.0f}" for k in ("net_pnl_0bps", "net_pnl_5bps", "net_pnl_real_5bps")) + " |")
    L.append("")
    return L, E


def splits(df, col="R5"):
    L = ["| Split | n | Total R 5 bps | Mean R 5 bps |", "|---|---|---|---|"]
    for name, sub in [("Nifty 50", df[df.group == "N50"]), ("Extra (hindsight-picked)", df[df.group == "extra"]),
                      ("Longs", df[df.side == "long"]), ("Shorts", df[df.side == "short"])]:
        if len(sub):
            L.append(f"| {name} | {len(sub)} | {sub[col].sum():+.2f} | {sub[col].mean():+.3f} |")
    e = df.groupby("exit_reason").agg(n=("R5", "size"), R5=("R5", "sum"), avg=("R5", "mean")).sort_values("n", ascending=False)
    L += ["", "| Exit | n | Total R 5 bps | Mean R 5 bps |", "|---|---|---|---|"]
    L += [f"| {k} | {int(v.n)} | {v.R5:+.2f} | {v.avg:+.3f} |" for k, v in e.iterrows()]
    return L + [""]


def load(c, tag):
    u = pd.read_csv(os.path.join(RES, f"{c}_{tag}_uncapped.csv"))
    p = pd.read_csv(os.path.join(RES, f"{c}_{tag}_portfolio.csv"))
    return u[~u.prev_day_rule_blocked].copy(), p


def vwap_question(c2u, base_csv, label, first_half_only):
    """Former VWAP-cross trades in the standard run -> what they become in C2 (same signal, no VWAP exit)."""
    b = pd.read_csv(base_csv)
    b = b[~b.prev_day_rule_blocked]
    if first_half_only:
        b = b[b.date <= H1_END]
    v = b[b.exit_reason == "VWAP_CROSS"][["date", "symbol", "signal_time", "R0", "R5", "R5_real"]]
    allc2 = c2u  # include rows blocked in C2's own portfolio: the signal itself is the same
    m = v.merge(allc2[["date", "symbol", "signal_time", "exit_reason", "R0", "R5", "R5_real"]], on=["date", "symbol", "signal_time"],
                how="left", suffixes=("_std", "_novwap"))
    L = [f"Former VWAP-cross trades in `{os.path.basename(base_csv)}` ({label}): {len(v)} trades, {v.R5.sum():+.2f}R at 5 bps "
         f"({int((v.R5 > 0).sum())} winners). Without the VWAP exit they become:", "",
         "| New exit | n | R 5 bps with VWAP exit | R 5 bps without | Difference (5 bps) | Difference (realism) |", "|---|---|---|---|---|---|"]
    for k, g in m.groupby(m.exit_reason.fillna("NOT FOUND")):
        L.append(f"| {k} | {len(g)} | {g.R5_std.sum():+.2f} | {g.R5_novwap.sum():+.2f} | {(g.R5_novwap - g.R5_std).sum():+.2f} | "
                 f"{(g.R5_real_novwap - g.R5_real_std).sum():+.2f} |")
    L.append(f"| **All** | {len(m)} | {m.R5_std.sum():+.2f} | {m.R5_novwap.sum():+.2f} | {(m.R5_novwap - m.R5_std).sum():+.2f} | "
             f"{(m.R5_real_novwap - m.R5_real_std).sum():+.2f} |")
    return L + [""], m


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--phase", type=int, choices=[1, 2], required=True)
    a = ap.parse_args()
    BT = os.path.join(os.path.dirname(HERE), "backtest_1y")
    J = {}
    if a.phase == 1:
        L = ["# H1 / H2 — first half (development) results", "",
             "Trading days 2025-12-15 to 2026-06-11 only. No second-half number had been computed when this was written. "
             "Universe: the full live universe (date-correct Nifty 50 + `universe_extra.txt`). The extra names were picked in Nov–Dec 2026, partly from recent moves, so their rows carry hindsight bias.", ""]
        L += ["## Summary (portfolio view = deciding view)", "", "| Candidate | Trades | Mean R 0 bps | **Mean R 5 bps** | Mean R realism | Total R 5 bps | Bootstrap 90% (5 bps) | Max DD | Without best 2 | Carry forward? |", "|---|---|---|---|---|---|---|---|---|---|"]
        S = {}
        for c in NAMES:
            u, p = load(c, "h1st")
            S[c] = (u, p, {k: ev(p, k) for k, _ in COLS})
        ok = {c: S[c][2]["R5"]["avg"] > 0 for c in NAMES}
        h1pick = None
        if ok["C1"] and ok["C2"]:
            h1pick = "C1" if S["C1"][2]["R5"]["avg"] > S["C2"][2]["R5"]["avg"] else "C2"
        elif ok["C1"] or ok["C2"]:
            h1pick = "C1" if ok["C1"] else "C2"
        carry = {"C1": h1pick == "C1", "C2": h1pick == "C2", "C3": ok["C3"]}
        for c in NAMES:
            e = S[c][2]
            L.append(f"| {c} {NAMES[c]} | {e['R5']['n']} | {f(e['R0']['avg'],3)} | **{f(e['R5']['avg'],3)}** | {f(e['R5_real']['avg'],3)} | "
                     f"{f(e['R5']['total'])} | {f(e['R5']['boot'][0],3)} to {f(e['R5']['boot'][1],3)} | {e['R5']['max_dd']:.2f} | {f(e['R5']['ex_best2'])} | "
                     f"{'**YES**' if carry[c] else 'no — failed in development'} |")
        L += ["", "Carry-forward rule (pre-registered): first-half portfolio mean R at 5 bps > 0; for H1, the better of C1/C2 if both qualify.", ""]
        for c in NAMES:
            u, p, _ = S[c]
            L += [f"## {c}: {NAMES[c]}", ""]
            b, _ = block(p, "Portfolio view (3 open, 4/day, daily stop, exposure cap, news windows), from Rs 3,00,000", rupees=True)
            L += b + ["Portfolio splits and exits:", ""] + splits(p) if len(p) else b
            b, _ = block(u, "Uncapped view (every signal; reference only)")
            L += b + splits(u)
            J[c] = {"portfolio": {k: S[c][2][k] for k in S[c][2]}, "carry": carry[c]}
        q, _ = vwap_question(pd.read_csv(os.path.join(RES, "C2_h1st_uncapped.csv")), os.path.join(BT, "trades_uncapped.csv"),
                             "Nifty 50, first half only", True)
        L += ["## Reviewer's H1 question, first-half part", ""] + q
        q, _ = vwap_question(pd.read_csv(os.path.join(RES, "C2_h1st_uncapped.csv")), os.path.join(BT, "trades_uncapped_full.csv"),
                             "full universe, first half only", True)
        L += q
        J["carry_forward"] = [c for c in NAMES if carry[c]]
        open(os.path.join(RES, "first_half.md"), "w").write("\n".join(L))
        json.dump(J, open(os.path.join(RES, "first_half.json"), "w"), indent=1, default=str)
        print("\n".join(L))
        return
    # ---------------- phase 2
    carry = json.load(open(os.path.join(RES, "first_half.json")))["carry_forward"]
    L = ["# H1 / H2 — second half (holdout) results, reported once", "",
         f"Trading days 2026-06-12 to 2026-12-04. Computed once, after the first-half results and the carry-forward choice ({', '.join(carry) or 'none'}) were committed. "
         "The extra names in the universe carry hindsight bias.", "",
         "## Pass test (pre-registered; second half, portfolio view, 5 bps)", "",
         "| Candidate | Carried forward? | Trades (2nd half / year) | Mean R 0 bps | **Mean R 5 bps** | Mean R realism | Bootstrap 90% (5 bps) | Max DD | Without best 2 | Result |", "|---|---|---|---|---|---|---|---|---|---|"]
    for c in NAMES:
        u2, p2 = load(c, "h2nd")
        u1, p1 = load(c, "h1st")
        e = {k: ev(p2, k) for k, _ in COLS}
        n_year = len(p1) + len(p2)
        crit = dict(avg=e["R5"]["avg"] >= 0.10, ex=e["R5"]["ex_best2"] == e["R5"]["ex_best2"] and e["R5"]["ex_best2"] > 0,
                    dd=e["R5"]["max_dd"] <= 8.0, n=n_year >= 100)
        passed = c in carry and all(crit.values())
        res = "PASS" if passed else ("FAIL" if c in carry else "not eligible (failed in development)" + ("; would also fail" if not all(crit.values()) else "; would have passed"))
        L.append(f"| {c} {NAMES[c]} | {'yes' if c in carry else 'no'} | {len(p2)} / {n_year} | {f(e['R0']['avg'],3)} | **{f(e['R5']['avg'],3)}** | "
                 f"{f(e['R5_real']['avg'],3)} | {f(e['R5']['boot'][0],3)} to {f(e['R5']['boot'][1],3)} | {e['R5']['max_dd']:.2f} | {f(e['R5']['ex_best2'])} | {res} |")
        J[c] = dict(second_half={k: e[k] for k in e}, crit=crit, passed=passed)
    L.append("")
    for c in NAMES:
        u2, p2 = load(c, "h2nd")
        u1, p1 = load(c, "h1st")
        L += [f"## {c}: {NAMES[c]}", "", "### Second half (holdout)", ""]
        b, _ = block(p2, "Portfolio view", rupees=True)
        L += b + splits(p2)
        b, _ = block(u2, "Uncapped view (reference)")
        L += b + splits(u2)
        L += ["### Whole year (first + second half, for reference only; the test is the second half)", ""]
        b, E = block(pd.concat([p1, p2]), "Portfolio view, whole year", rupees=True)
        L += b
        b, Eu = block(pd.concat([u1, u2]), "Uncapped view, whole year")
        L += b + splits(pd.concat([u1, u2]))
        J[c]["year_portfolio"] = E["R5"]
        J[c]["year_uncapped"] = Eu["R5"]
    c2all = pd.concat([pd.read_csv(os.path.join(RES, f"C2_{t}_uncapped.csv")) for t in ("h1st", "h2nd")])
    L += ["## Reviewer's H1 question: what happens to the former VWAP-cross trades", ""]
    q, m = vwap_question(c2all, os.path.join(BT, "trades_uncapped.csv"), "Nifty 50, whole year: the reviewer's 115", False)
    L += q
    m.to_csv(os.path.join(RES, "vwap_cross_115_without_vwap.csv"), index=False)
    q, m = vwap_question(c2all, os.path.join(BT, "trades_uncapped_full.csv"), "full universe, whole year", False)
    L += q
    m.to_csv(os.path.join(RES, "vwap_cross_full_without_vwap.csv"), index=False)
    open(os.path.join(RES, "second_half.md"), "w").write("\n".join(L))
    json.dump(J, open(os.path.join(RES, "second_half.json"), "w"), indent=1, default=str)
    print("\n".join(L))


if __name__ == "__main__":
    main()
