#!/usr/bin/env python3
"""One parameterised Paper Trader session (replaces the per-day close_MMDD.py / live_MMDD.py copies).

  python3 session.py live  --date 2026-12-07                  # mid-day check-in (bars up to now)
  python3 session.py close --date 2026-12-07 --write-ledger   # official close-out replay + ledger rows
  python3 session.py close --date 2026-12-04 --raw raw_1m_2026-12-04.pkl   # replay from saved bars (no fetch, no write)

Run from /home/box/paper-trader/research. Rules are unchanged from the 4 Dec rulebook (PHASES.md) except the
four 5 Dec fixes, each marked FIX-1..4 below:
  FIX-1  no F&O-ban skip (a ban does not block cash intraday trades)
  FIX-2  total open position value (at entry) + new position <= current equity; otherwise the new position is
         SIZED DOWN to the headroom (skipped if < 1 share). Current equity = day-start equity + realised net P&L of
         trades already closed (unrealised P&L is not counted).
  FIX-3  daily stop -Rs 2,000 counts realised net P&L + open mark-to-market (marked at the last completed 1-minute
         close, less the round-trip costs it would take to close there), checked at every 1-minute bar. On breach:
         open positions are closed at that bar's close (reason DAILY_STOP) and no new entries are taken that day.
         (--no-flatten keeps the old behaviour: only new entries stop.)
  FIX-4  news windows (news_windows.json): no entry whose signal candle closes inside a window.

FIXED TEST (reviewer protocol, from Mon 7 Dec 2026) - `--strategy a_short` (the default for dates >= 2026-12-07):
  MAIN strategy = Setup A SHORTS ONLY, exactly as engine.py does them (engine.py is untouched). Same sizing, same caps
  (3 open, 4/day, one per stock, exposure <= equity), daily stop on realised + open loss, news window.
  Every other signal (Setup A longs, all Setup B) is NOT traded; `close` appends it to all_signals.csv with taken=False
  (shadow log).  Each main trade is booked at 0 bps (columns pnl/R, as always) AND at 5 bps slippage per leg
  (columns entry_5bps, exit_5bps, net_pnl_5bps, R_5bps).
  `--strategy full` is the old behaviour and stays the default for dates before 7 Dec (reproduces the old ledger).
"""
from __future__ import annotations

import argparse
import json
import pickle
import re
import shutil
import sys
from datetime import date, datetime, time, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
import engine  # noqa: E402
import rmetrics  # noqa: E402

TZ = "Asia/Calcutta"
N50 = "ADANIENT ADANIPORTS APOLLOHOSP ASIANPAINT AXISBANK BAJAJ-AUTO BAJFINANCE BAJAJFINSV BEL BHARTIARTL CIPLA COALINDIA DRREDDY EICHERMOT ETERNAL GRASIM HCLTECH HDFCBANK HDFCLIFE HINDALCO HINDUNILVR ICICIBANK INDIGO INFY ITC JIOFIN JSWSTEEL KOTAKBANK LT M&M MARUTI NESTLEIND NTPC ONGC POWERGRID RELIANCE SBILIFE SBIN SHRIRAMFIN SUNPHARMA TATACONSUM TMPV TATASTEEL TCS TECHM TITAN TRENT ULTRACEMCO WIPRO".split()
PHASE3_START = "2026-11-30"
MAX_TRADES, MAX_OPEN, DAY_STOP = 4, 3, -2000.0
FIXED_TEST_START = "2026-12-07"  # strategy default switches to a_short on this date
SLIP_BPS = 5.0                   # second booking: slippage per leg, adverse, applied to every fill price


# ---------------------------------------------------------------- config / ledger helpers
def load_news_windows(path: Path, day: date):
    cfg = json.loads(Path(path).read_text())
    if cfg.get("effective_from") and day < date.fromisoformat(cfg["effective_from"]):
        return []
    out = []
    for w in cfg.get("windows", []):
        if w["date"] != day.isoformat():
            continue
        h, m = map(int, w["time"].split(":"))
        start = pd.Timestamp(datetime.combine(day, time(h, m)), tz=TZ)
        end = start + pd.Timedelta(minutes=int(w.get("minutes", cfg.get("default_minutes", 15))))
        out.append((start, end, w.get("event", "news window")))
    return out


def ledger_context(day: date):
    """(equity before this day, set of symbols (with .NS) filled on the previous ledger date)."""
    led = pd.read_csv(ROOT / "ledger.csv")
    led = led[(led["date"].astype(str) < day.isoformat())
              | (led["symbol"].astype(str).str.endswith("_START") & (led["date"].astype(str) <= day.isoformat()))]
    if led.empty:
        raise SystemExit("ledger has no rows before this date")
    eq0 = float(led.iloc[-1]["equity_after"])
    real = led[(~led["symbol"].astype(str).str.endswith("_START")) & led["exit"].notna()
               & (~led["exit_reason"].astype(str).str.startswith("UNFILLED"))]
    prev = real[real["date"] == real["date"].max()] if len(real) else real
    return eq0, {f"{s}.NS" for s in prev["symbol"]}, (prev["date"].max() if len(prev) else None)


def universe(extra_arg: str | None):
    extra = (HERE / "universe_extra.txt").read_text().split()
    if extra_arg:
        extra += extra_arg.split()
    return list(dict.fromkeys([x + ".NS" for x in N50 + extra]))


def to_ist(df):
    df.index = df.index.tz_convert(TZ) if df.index.tz is not None else df.index.tz_localize("UTC").tz_convert(TZ)
    return df


# ---------------------------------------------------------------- simulation
def mark_price(frame: pd.DataFrame, c: pd.Timestamp):
    x = frame["Close"].loc[:c - pd.Timedelta(minutes=1)]
    return float(x.iloc[-1]) if len(x) else None


def pnl_of(side, qty, entry, px):
    g = round((px - entry) * qty if side == "long" else (entry - px) * qty, 2)
    c = engine.calc_costs(side, qty, entry, px)
    return g, c, round(g - c["total"], 2)


def pnl_slipped(side, qty, entry, exit_, bps=SLIP_BPS):
    """Same trade booked with `bps` adverse slippage per leg (long: buy +, sell -; short: sell -, cover +),
    full statutory costs recomputed on the slipped prices. Returns (entry_s, exit_s, gross, costs, net)."""
    sl = bps / 1e4
    sgn = 1 if side == "long" else -1
    e, x = entry * (1 + sgn * sl), exit_ * (1 - sgn * sl)
    g = (x - e) * qty * sgn
    c = engine.calc_costs(side, qty, e, x)["total"]
    return e, x, g, c, g - c


def simulate_day(day, sigs, frames, rescan, eq0, news, flatten=True):
    """Portfolio loop, one step per 1-minute bar completion. Returns (trades, out, log, worst_day_pnl)."""
    pending = sorted(sigs, key=lambda z: (z[1], z[0]))
    times = sorted({ts + pd.Timedelta(minutes=1) for f in frames.values() for ts in f.index})
    trades, taken, out, log = [], set(), {}, []
    stopped, worst = False, 0.0
    lastbar = times[-1] if times else None

    def is_open(tr, c):
        return tr["x_time"] <= c and (tr["open"] or tr["exit_time"] > c)

    def realized(c):
        return sum(tr["net"] for tr in trades if not tr["open"] and tr["exit_time"] <= c)

    def day_mtm(c):
        tot = realized(c)
        for tr in trades:
            if is_open(tr, c):
                px = mark_price(frames[tr["sym"]], c)
                if px is not None:
                    tot += pnl_of(tr["side"], tr["qty"], tr["entry"], px)[2]
        return tot

    for c in times:
        # FIX-3: daily stop on realised + open mark-to-market, every minute
        if trades:
            d = day_mtm(c)
            worst = min(worst, d)
            if not stopped and d <= DAY_STOP:
                stopped = True
                log.append(f"DAILY STOP {c:%H:%M}: realised+open P&L {d:.2f} <= {DAY_STOP:.0f}")
                if flatten:
                    for tr in trades:
                        if is_open(tr, c):
                            px = mark_price(frames[tr["sym"]], c)
                            tr.update(exit=px, exit_time=c, exit_reason=tr["setup_tag"] + "DAILY_STOP", open=False)
                            tr["gross"], tr["costs"], tr["net"] = pnl_of(tr["side"], tr["qty"], tr["entry"], px)
                            log.append(f"  flattened {tr['sym']} at {px:.2f}")
        # entries
        while pending and pending[0][1] <= c:
            kind, t, x = pending.pop(0)
            s = x["sym"]
            if s in taken:
                continue
            # FIX-4 news window
            win = next(((a, b, n) for a, b, n in news if a <= t < b), None)
            if win:
                nx = rescan(kind, s, win[1])
                log.append(f"NEWS WINDOW {win[2]} {win[0]:%H:%M}-{win[1]:%H:%M}: {s} Setup{kind} signal {t:%H:%M} deferred"
                           + (f"; next signal {nx['time']:%H:%M}" if nx else "; no later signal"))
                out[s] = f"NEWS WINDOW deferred Setup{kind} {t:%H:%M}" + ("" if nx else " (no later signal)")
                if nx:
                    pending.append((kind, nx["time"], nx))
                    pending.sort(key=lambda z: (z[1], z[0]))
                continue
            open_now = [tr for tr in trades if is_open(tr, t)]
            if stopped or len(trades) >= MAX_TRADES or len(open_now) >= MAX_OPEN:
                why = "daily stop" if stopped else "cap"
                out[s] = f"SIGNAL but {why} (Setup{kind} {x['side']} @{x['entry']:.2f} {t:%H:%M})"
                taken.add(s)
                continue
            # FIX-2 total exposure <= current equity
            eq_now = eq0 + realized(t)
            headroom = eq_now - sum(tr["qty"] * tr["entry"] for tr in open_now)
            qty = x["qty"]
            sized_from = None
            if qty * x["entry"] > headroom:
                sized_from = qty
                qty = int(np.floor(headroom / x["entry"])) if headroom > 0 else 0
                if qty < 1:
                    out[s] = f"SIGNAL but exposure cap (Setup{kind} {x['side']} @{x['entry']:.2f} {t:%H:%M}; headroom {headroom:.0f})"
                    log.append(f"EXPOSURE skip {s}: headroom {headroom:.0f}")
                    taken.add(s)
                    continue
                log.append(f"EXPOSURE size-down {s}: qty {sized_from} -> {qty} (headroom {headroom:.0f})")
            x = {**x, "qty": qty}
            ex = engine.simulate_exit(x, frames[s])
            isopen = ex["exit_reason"].endswith("SQUARE_OFF_15:15") and frames[s].index[-1].time() < time(15, 15)
            g, cst, net = pnl_of(x["side"], qty, x["entry"], ex["exit"])
            taken.add(s)
            trades.append({**x, **ex, "gross": g, "costs": cst, "net": net, "open": isopen, "x_time": t,
                           "sized_from": sized_from, "setup_tag": f"Setup{x['setup']}:"})
            out[s] = f"TRADED Setup{kind}"
    return trades, out, log, worst


# ---------------------------------------------------------------- ledger writer
STOP_DESC = {"mid": "range midpoint", "far": "range far side", "4%cap": "4% cap", "dip": "just beyond dip", "0.4%min": "0.4% minimum"}


def bars_for(frame, day):
    return frame[frame.index.date == day]


def trade_metrics(tr, frame):
    risk = rmetrics.planned_risk(tr["qty"], tr["entry"], tr["stop"])
    m = rmetrics.excursions(tr["side"], tr["entry"], tr["stop"], tr["target"], frame, tr["x_time"], pd.Timestamp(tr["exit_time"]),
                            rmetrics.reason_kind(tr["exit_reason"]), tr["exit"])
    return risk, round(tr["net"] / risk, 2) if risk else None, m


def write_ledger(day, trades, rel, frames, eq0, strategy="full"):
    led_path = ROOT / "ledger.csv"
    bak = ROOT / f"ledger.bak.{day:%Y%m%d}-closeout"
    if not bak.exists():
        shutil.copy2(led_path, bak)
    led = pd.read_csv(led_path)
    if (led["date"].astype(str) == day.isoformat()).any():
        raise SystemExit(f"ledger already has rows for {day}; refusing to write twice (restore from backup first)")
    eq, rows = eq0, []
    for tr in trades:
        sym = tr["sym"].replace(".NS", "")
        eq = round(eq + tr["net"], 2)
        risk, R, m = trade_metrics(tr, frames[tr["sym"]])
        name = "Nifty 50 name" if sym in N50 else "extra-universe name (not Nifty 50)"
        sd = f"; sized down from {tr['sized_from']} shares by the exposure cap" if tr["sized_from"] else ""
        note = (f"{tr['exit_reason']}: filled {tr['x_time']:%H:%M} at {tr['entry']:.2f} (5m close; stop {STOP_DESC.get(tr['stop_kind'], tr['stop_kind'])}; "
                f"{name}; RV={rel[tr['sym']]['rv']:.2f}x; Nifty-VWAP filter via NIFTYBEES.NS proxy since ^NSEI volume is zero{sd}); "
                f"Yahoo {tr['sym']} 1m; gross {tr['gross']:+.2f} less {tr['costs']['total']:.2f} full statutory costs")
        e5, x5, g5, c5, n5 = pnl_slipped(tr["side"], tr["qty"], tr["entry"], tr["exit"])
        rows.append({"date": day.isoformat(), "symbol": sym, "side": tr["side"], "qty": float(tr["qty"]),
                     "entry": round(tr["entry"], 2), "target": round(tr["target"], 2), "stop": round(tr["stop"], 2),
                     "exit": round(tr["exit"], 2), "exit_time": f"{pd.Timestamp(tr['exit_time']):%H:%M}",
                     "exit_reason": note, "pnl": tr["net"], "equity_after": eq,
                     "planned_risk_rs": round(risk, 2), "R": R,
                     "MFE_R": m["MFE_R"] if m else None, "MAE_R": m["MAE_R"] if m else None,
                     "strategy": strategy, "entry_5bps": round(e5, 4), "exit_5bps": round(x5, 4),
                     "net_pnl_5bps": round(n5, 2), "R_5bps": round(n5 / risk, 2) if risk else None})
    out = pd.concat([led, pd.DataFrame(rows)], ignore_index=True)
    out.to_csv(led_path, index=False)
    print(f"WROTE {len(rows)} ledger rows for {day}; backup {bak.name}")


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["live", "close"])
    ap.add_argument("--date", default=str(date.today()))
    ap.add_argument("--raw", help="saved raw_1m pickle to replay instead of fetching (never writes the ledger)")
    ap.add_argument("--extra", help="extra symbols (no .NS) appended to universe_extra.txt for this run")
    ap.add_argument("--filled-yesterday", help="override the auto list (symbols without .NS)")
    ap.add_argument("--news-windows", default=str(HERE / "news_windows.json"))
    ap.add_argument("--strategy", choices=["full", "a_short"],
                    help="a_short = fixed test (Setup A shorts only); full = old rulebook. Default: a_short for dates >= "
                         + FIXED_TEST_START + ", else full")
    ap.add_argument("--signals-csv", help="shadow-log file to append to (default research/all_signals.csv)")
    ap.add_argument("--write-shadow", action="store_true", help="append the day's shadow rows even without --write-ledger (replay from --raw)")
    ap.add_argument("--no-shadow-log", action="store_true", help="with --write-ledger: do not append the day's shadow rows")
    ap.add_argument("--no-flatten", action="store_true")
    ap.add_argument("--write-ledger", action="store_true")
    ap.add_argument("--no-save", action="store_true", help="do not write raw/result pickles")
    ap.add_argument("--equity-start", type=float)
    ap.add_argument("--ledger-dir", help="use <dir>/ledger.csv instead of the real one (for tests)")
    a = ap.parse_args()
    global ROOT
    if a.ledger_dir:
        ROOT = Path(a.ledger_dir)
    day = date.fromisoformat(a.date)
    strategy = a.strategy or ("a_short" if day >= date.fromisoformat(FIXED_TEST_START) else "full")
    engine.DAY = day
    now = pd.Timestamp.now(tz=TZ)
    cut = now.floor("5min") if a.mode == "live" else pd.Timestamp(datetime.combine(day, time(15, 16)), tz=TZ)

    if a.raw:
        raw = pickle.load(open(a.raw, "rb"))
        raw = {s: df[df.index < cut] for s, df in raw.items()}
        syms = [s for s in raw if s not in ("^NSEI", "NIFTYBEES.NS")]
    else:
        syms = universe(a.extra)
        raw = {}
        for s in syms + ["^NSEI", "NIFTYBEES.NS"]:
            try:
                df = engine.fetch_1m_chunked(s, day - timedelta(days=22), day)
            except Exception as e:  # noqa: BLE001
                print("ERR", s, e)
                continue
            if df.empty:
                print("EMPTY", s)
                continue
            raw[s] = to_ist(df)[lambda d: d.index < cut]
        if not a.no_save:
            fn = f"raw_1m_{day}.pkl" if a.mode == "close" else f"raw_1m_{day}-live-{now:%H%M}.pkl"
            pickle.dump(raw, open(HERE / fn, "wb"))

    prep_day, vwap_series = engine.prep_day, engine.vwap_series
    nb = prep_day(raw["NIFTYBEES.NS"], day)
    nbv = vwap_series(nb)

    def nifty_dir(last1):
        x = nb[nb.index <= last1]
        if x.empty:
            return None
        c, v = float(x.iloc[-1]["Close"]), float(nbv.loc[x.index[-1]])
        return "long" if c > v else "short" if c < v else None

    engine.nifty_dir = nifty_dir
    tn = prep_day(raw["^NSEI"], day)
    eq0, filled_y, fy_date = ledger_context(day)
    if a.equity_start is not None:
        eq0 = a.equity_start
    if a.filled_yesterday is not None:
        filled_y = {f"{s}.NS" for s in a.filled_yesterday.split()}
    news = load_news_windows(a.news_windows, day)
    print("STRATEGY", strategy, "(a_short = Setup A shorts only; every other signal goes to the shadow log)" if strategy == "a_short" else "(all setups, both sides)")
    print("run", now, "mode", a.mode, "day", day, "cut", cut, "start equity", eq0)
    print("NSEI last", tn.index[-1], float(tn.iloc[-1].Close), "| NB last", nb.index[-1], float(nb.iloc[-1].Close), "NB vwap", round(float(nbv.iloc[-1]), 3))
    print("filled previous ledger day", fy_date, sorted(filled_y), "| news windows today", [(f"{x:%H:%M}", f"{y:%H:%M}", n) for x, y, n in news])

    rel, frames, out, A, B = {}, {}, {}, [], []
    for s in syms:
        if s not in raw:
            continue
        rv = engine.relative_volume(raw[s], day)
        rel[s] = rv
        td = prep_day(raw[s], day)
        frames[s] = td
        if td.empty:
            out[s] = "NO DATA"
            continue
        if not rv["passed"]:
            out[s] = f"FILTERED RV={rv['rv']:.2f}x"
            continue
        if s in filled_y and rv["rv"] < 5:  # FIX-1: no F&O-ban skip any more
            out[s] = f"SKIP filled previous day, RV={rv['rv']:.2f}x<5"
            continue
        sa, sb = engine.setup_a_signal(s, td, tn), engine.setup_b_signal(s, td, tn)
        shadow_only = []
        if strategy == "a_short":  # fixed test: only Setup A shorts are traded; the rest is shadow-logged at close
            if sa and sa["side"] != "short":
                shadow_only.append(f"A {sa['side']} {sa['time']:%H:%M}")
                sa = None
            if sb:
                shadow_only.append(f"B {sb['side']} {sb['time']:%H:%M}")
                sb = None
        if sa:
            A.append(sa)
        if sb:
            B.append(sb)
        if not sa and not sb:
            out[s] = f"passed RV={rv['rv']:.2f}x, no trigger" if not shadow_only else \
                f"passed RV={rv['rv']:.2f}x, SHADOW ONLY (not main strategy): " + ", ".join(shadow_only)
    sigs = [("A", x["time"], x) for x in A] + [("B", x["time"], x) for x in B]
    sigs.sort(key=lambda z: (z[1], z[0]))
    for k, t, x in sigs:
        print("SIG", k, x["sym"], x["side"], t, round(x["entry"], 2), round(x["stop"], 2), x["qty"])

    def rescan(kind, s, not_before):
        fn = engine.setup_a_signal if kind == "A" else engine.setup_b_signal
        return fn(s, frames[s], tn, not_before=not_before)

    trades, out2, log, worst = simulate_day(day, sigs, frames, rescan, eq0, news, flatten=not a.no_flatten)
    out.update(out2)
    for l in log:
        print("EVENT", l)
    print("worst intraday day P&L (realised + open mark-to-market):", round(worst, 2))
    for t in trades:
        risk, R, m = trade_metrics(t, frames[t["sym"]])
        print("TRADE", t["sym"], t["side"], t["setup"], t["qty"], round(t["entry"], 2), round(t["stop"], 2), round(t["target"], 2),
              "exit/last", round(t["exit"], 2), pd.Timestamp(t["exit_time"]).strftime("%H:%M"), "OPEN" if t["open"] else t["exit_reason"],
              t["gross"], round(t["costs"]["total"], 2), t["net"], round(rel[t["sym"]]["rv"], 2),
              f"R={R} MFE_R={m['MFE_R'] if m else None} MAE_R={m['MAE_R'] if m else None}")
    top = sorted(((v["rv"], s) for s, v in rel.items() if v["passed"]), reverse=True)
    print("last bar", max(f.index[-1] for f in frames.values() if not f.empty))
    print("nifty dir now", nifty_dir(nb.index[-1]), nb.index[-1])
    print("passed all", [(s, round(r, 2)) for r, s in top])
    print("missing", [s for s in syms if s not in raw])
    for s in [s for r, s in top]:
        print("OUT", s, out.get(s))
    if not a.no_save and not a.raw:
        pickle.dump({"trades": trades, "out": out, "rel": rel, "strategy": strategy},
                    open(HERE / (f"replay_results_{day}.pkl" if a.mode == "close" else f"live_results_{day}-{now:%H%M}.pkl"), "wb"))
    if a.write_ledger:
        if a.mode != "close" or (a.raw and not a.ledger_dir):
            raise SystemExit("--write-ledger only with `close` on freshly fetched bars (or with --ledger-dir for a test)")
        write_ledger(day, trades, rel, frames, eq0, strategy)
        import test_stats
        print("\n" + test_stats.format_bar(test_stats.bar_status()) + "\n\n" + test_stats.format_test())
    if a.mode == "close" and ((a.write_ledger and not a.no_shadow_log) or a.write_shadow):
        import shadow_log  # lazy: shadow_log imports all_signals, which imports this module
        shadow_log.append_day(day, raw, trades, out, filled_y, strategy, rel, csv_path=a.signals_csv, ledger_root=ROOT)


if __name__ == "__main__":
    main()
