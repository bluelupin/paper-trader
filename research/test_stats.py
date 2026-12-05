#!/usr/bin/env python3
"""Fixed test (from Mon 7 Dec 2026): progress against the NEW real-money bar.

  python3 /home/box/paper-trader/research/test_stats.py            # new bar + test (paper) results
  python3 /home/box/paper-trader/research/test_stats.py --old      # also print the OLD 60-fill bar (reference only)
  python3 /home/box/paper-trader/research/test_stats.py --canvas   # also print the TS rows the close-out appends to the dashboard

NEW REAL-MONEY BAR (reviewer protocol, replaces the 60-fill bar) - ALL four must hold, else the answer is "keep paper trading":
  1. at least 100 Setup A SHORT trades (backtest + paper)
  2. average R per trade >= +0.10 after 5 bps slippage per leg
  3. still positive without the best 2 days (days ranked by summed R at 5 bps)
  4. largest drawdown <= 8R (peak-to-trough of the running R total, at 5 bps)
Criteria 3 and 4 are measured at 5 bps (the stricter booking); the same numbers at 0 bps are printed for reference.

Sample = BACKTEST + PAPER
  backtest = research/all_signals.csv rows with setup A, side short, signal_seq 1, prev_day_rule_blocked False
             (the headline set), dated BEFORE 2026-12-07.  These are uncapped signals (no 3-open / 4-a-day / daily
             stop), replayed with the frozen engine on cached real 1-minute bars (4 Nov - 4 Dec 2026).
  paper    = ledger.csv fills dated 2026-12-07 or later with strategy == a_short (the actual capped, booked trades).
Sequence order for the drawdown: date, then exit time (when the R is realised), backtest before paper on the same date.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))

TEST_START = "2026-12-07"
BAR_N, BAR_AVG_R, BAR_DROP_DAYS, BAR_MAX_DD_R = 100, 0.10, 2, 8.0
TEST_START_EQUITY_FALLBACK = 297005.48  # ledger equity after the 4 Dec close (used only if the ledger has no earlier row)


def backtest_rows(csv=None) -> pd.DataFrame:
    df = pd.read_csv(csv or HERE / "all_signals.csv")
    m = ((df["setup"] == "A") & (df["side"] == "short") & (df["signal_seq"] == 1)
         & (~df["prev_day_rule_blocked"].astype(str).str.lower().eq("true")) & (df["date"].astype(str) < TEST_START))
    x = df[m].copy()
    return pd.DataFrame({"src": "backtest", "date": x["date"].astype(str), "symbol": x["symbol"], "exit_time": x["exit_time"].astype(str),
                         "R0": pd.to_numeric(x["R_net_0bps"]), "R5": pd.to_numeric(x["R_net_5bps"])})


def paper_rows(ledger=None) -> pd.DataFrame:
    led = pd.read_csv(ledger or ROOT / "ledger.csv")
    if "strategy" not in led.columns:
        return pd.DataFrame(columns=["src", "date", "symbol", "exit_time", "R0", "R5"])
    m = ((led["date"].astype(str) >= TEST_START) & (led["strategy"] == "a_short") & led["exit"].notna()
         & ~led["exit_reason"].astype(str).str.startswith("UNFILLED"))
    x = led[m].copy()
    return pd.DataFrame({"src": "paper", "date": x["date"].astype(str), "symbol": x["symbol"], "exit_time": x["exit_time"].astype(str),
                         "R0": pd.to_numeric(x["R"]), "R5": pd.to_numeric(x["R_5bps"])})


def test_start_equity(ledger=None) -> float:
    led = pd.read_csv(ledger or ROOT / "ledger.csv")
    before = led[led["date"].astype(str) < TEST_START]
    return float(before.iloc[-1]["equity_after"]) if len(before) else TEST_START_EQUITY_FALLBACK


def max_drawdown(r: pd.Series) -> float:
    cum = r.cumsum()
    peak = cum.cummax().clip(lower=0)  # the start (0R) counts as a peak
    return float((peak - cum).max()) if len(cum) else 0.0


def evaluate(seq: pd.DataFrame, col: str) -> dict:
    r = seq[col]
    n = len(seq)
    daily = seq.groupby("date")[col].sum().sort_values(ascending=False)
    drop = daily.head(BAR_DROP_DAYS)
    net = float(r.sum())
    return {"n": n, "total": net, "avg": float(r.mean()) if n else float("nan"),
            "best_days": [(d, float(v)) for d, v in drop.items()], "n_days": int(len(daily)),
            "net_ex_best": net - float(drop.sum()) if len(daily) > BAR_DROP_DAYS else float("nan"),
            "max_dd": max_drawdown(r), "wins": int((r > 0).sum())}


def bar_status(ledger=None, csv=None) -> dict:
    seq = pd.concat([backtest_rows(csv), paper_rows(ledger)], ignore_index=True)
    seq["_o"] = (seq["src"] != "backtest").astype(int)
    seq = seq.sort_values(["date", "exit_time", "_o"], kind="mergesort").reset_index(drop=True)
    e5, e0 = evaluate(seq, "R5"), evaluate(seq, "R0")
    crit = {
        "n": e5["n"] >= BAR_N,
        "avg": e5["avg"] >= BAR_AVG_R,
        "ex_best": e5["net_ex_best"] == e5["net_ex_best"] and e5["net_ex_best"] > 0,
        "dd": e5["max_dd"] <= BAR_MAX_DD_R,
    }
    return {"seq": seq, "e5": e5, "e0": e0, "crit": crit, "met": all(crit.values()),
            "n_backtest": int((seq["src"] == "backtest").sum()), "n_paper": int((seq["src"] == "paper").sum())}


def _r(x, nd=2):
    return "n/a" if x != x else f"{x:+.{nd}f}R"


def format_bar(b: dict) -> str:
    e5, e0, c = b["e5"], b["e0"], b["crit"]
    ok = lambda v: "PASS" if v else "not yet"  # noqa: E731
    L = ["=== NEW REAL-MONEY BAR (fixed test, from 7 Dec 2026): Setup A shorts, backtest + paper ===",
         f"Sample: {e5['n']} trades = {b['n_backtest']} backtest (uncapped signals before 7 Dec) + {b['n_paper']} paper (test ledger) over {e5['n_days']} days",
         f"1. Trades >= {BAR_N}:                       {e5['n']} of {BAR_N}  [{ok(c['n'])}]",
         f"2. Average R after 5 bps >= +{BAR_AVG_R:.2f}R:   {_r(e5['avg'], 3)} per trade  (0 bps: {_r(e0['avg'], 3)})  [{ok(c['avg'])}]",
         f"3. Positive without best {BAR_DROP_DAYS} days (5 bps): total {_r(e5['total'])}; best days "
         + ", ".join(f"{d} {_r(v)}" for d, v in e5["best_days"]) + f"; without them {_r(e5['net_ex_best'])}  [{ok(c['ex_best'])}]"
         + f"   (0 bps: total {_r(e0['total'])}, without {_r(e0['net_ex_best'])})",
         f"4. Largest drawdown <= {BAR_MAX_DD_R:.0f}R (5 bps):   {e5['max_dd']:.2f}R  (0 bps: {e0['max_dd']:.2f}R)  [{ok(c['dd'])}]",
         f"Wins at 5 bps: {e5['wins']} of {e5['n']}",
         "BAR MET - real-money discussion can start (Ashish decides)" if b["met"] else
         "BAR NOT MET -> answer is KEEP PAPER TRADING (also on 31 Dec unless all four hold)"]
    return "\n".join(L)


def test_block(ledger=None) -> dict:
    led = pd.read_csv(ledger or ROOT / "ledger.csv")
    start = test_start_equity(ledger)
    if "strategy" not in led.columns:
        return {"trades": led.iloc[0:0], "start": start}
    x = led[(led["date"].astype(str) >= TEST_START) & (led["strategy"] == "a_short") & led["exit"].notna()
            & ~led["exit_reason"].astype(str).str.startswith("UNFILLED")].copy()
    return {"trades": x, "start": start}


def format_test(ledger=None) -> str:
    t = test_block(ledger)
    x, s = t["trades"], t["start"]
    L = [f"=== TEST RESULTS (paper only, from 7 Dec 2026; start equity {s:,.2f} = ledger equity after the 4 Dec close) ==="]
    if x.empty:
        return "\n".join(L + ["No test trades yet."])
    p0, p5 = pd.to_numeric(x["pnl"]), pd.to_numeric(x["net_pnl_5bps"])
    r0, r5 = pd.to_numeric(x["R"]), pd.to_numeric(x["R_5bps"])
    eq0, eq5 = s + p0.cumsum(), s + p5.cumsum()
    L += [f"Trades {len(x)} over {x['date'].nunique()} days; wins {int((r0 > 0).sum())} (0 bps), {int((r5 > 0).sum())} (5 bps)",
          f"0 bps: net {p0.sum():+,.2f}  {r0.sum():+.2f}R  avg {r0.mean():+.3f}R  equity {eq0.iloc[-1]:,.2f}  max DD {max_drawdown(r0):.2f}R",
          f"5 bps: net {p5.sum():+,.2f}  {r5.sum():+.2f}R  avg {r5.mean():+.3f}R  equity {eq5.iloc[-1]:,.2f}  max DD {max_drawdown(r5):.2f}R"]
    return "\n".join(L)


def canvas_rows(ledger=None) -> str:
    """TypeScript rows for TEST_TRADES in the dashboard (one per filled test trade, ledger order)."""
    x = test_block(ledger)["trades"]
    out = []
    for _, r in x.iterrows():
        d = pd.Timestamp(r["date"])
        fmt = lambda v: "null" if pd.isna(v) else f"{float(v):g}"  # noqa: E731
        import rmetrics
        reason = {"TARGET": "target hit", "VWAP_CROSS": "average-price exit", "TIME_STOP": "time stop", "SQUARE_OFF": "3:15 square-off",
                  "STOP": "stop", "DAILY_STOP": "daily stop"}.get(rmetrics.reason_kind(r["exit_reason"]), "other")
        fill = str(r["exit_reason"]).split("filled ")[1].split(" at")[0] if "filled " in str(r["exit_reason"]) else ""
        out.append(f'  {{ date: "{d.day} {d:%b}", time: "{fill.lstrip("0") if fill else ""}", stock: "{r["symbol"]}", qty: {int(r["qty"])}, '
                   f'entry: {fmt(r["entry"])}, exit: {fmt(r["exit"])}, reason: "{reason}", pnl0: {fmt(r["pnl"])}, r0: {fmt(r["R"])}, '
                   f'pnl5: {fmt(r["net_pnl_5bps"])}, r5: {fmt(r["R_5bps"])}, mfe: {fmt(r["MFE_R"])}, mae: {fmt(r["MAE_R"])} }},')
    return "\n".join(out)


def backtest_canvas_rows() -> str:
    """TEST_BACKTEST rows for the dashboard (frozen: Setup A short headline signals before 7 Dec; [day, R at 0 bps, R at 5 bps])."""
    b = backtest_rows().sort_values(["date", "exit_time"], kind="mergesort")
    lab = lambda d: f"{pd.Timestamp(d).day} {pd.Timestamp(d):%b}"  # noqa: E731
    return ",\n  ".join(f'["{lab(d)}", {r0:g}, {r5:g}]' for d, r0, r5 in zip(b["date"], b["R0"].round(3), b["R5"].round(3)))


if __name__ == "__main__":
    print(format_bar(bar_status()))
    print()
    print(format_test())
    if "--old" in sys.argv:
        import phase2_stats
        print("\n=== OLD 60-fill bar (REPLACED on 5 Dec 2026 by the bar above; reference only) ===")
        print(phase2_stats.format_full_report())
    if "--canvas" in sys.argv:
        print("\n// TEST_TRADES rows (append inside the array):")
        print(canvas_rows())
        print("\n// TEST_BACKTEST rows (frozen):")
        print(backtest_canvas_rows())
