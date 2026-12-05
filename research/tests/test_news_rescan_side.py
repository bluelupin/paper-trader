#!/usr/bin/env python3
"""Regression test: in `--strategy a_short`, a news-window deferral must never turn into a LONG trade.

Reproduces the bug in session.py main(): rescan() calls engine.setup_a_signal(..., not_before=window_end)
with no side check, so a deferred Setup A SHORT can be replaced by a later Setup A LONG, and simulate_day
trades it as a main-strategy trade.

Runs session.main() end to end on synthetic bars (--raw pickle, --ledger-dir temp ledger, custom news-window
file, --no-save; nothing real is read or written). Only the signal finder is stubbed so the scenario is exact:
  * first scan (no not_before)       -> Setup A SHORT at 10:05 (inside the 10:00-10:15 window -> deferred)
  * re-scan (not_before = 10:15)     -> Setup A LONG at 10:30
  * relative_volume                  -> passed (5x), so the stock reaches the signal stage
  * setup_b_signal                   -> None
engine.simulate_exit, costs, caps and the portfolio loop are the real code.

  python3 research/tests/test_news_rescan_side.py                       # test the live research/session.py
  python3 research/tests/test_news_rescan_side.py --session /path/x.py  # test a patched copy
Exit 0 = PASS (no long traded), exit 1 = FAIL (bug present).
"""
from __future__ import annotations

import argparse
import contextlib
import importlib.util
import io
import json
import os
import pickle
import sys
import tempfile
from datetime import date, datetime, time

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
RESEARCH = os.path.dirname(HERE)
sys.path.insert(0, RESEARCH)
import engine  # noqa: E402

TZ = "Asia/Calcutta"
DAY = date(2027, 2, 5)  # RBI MPC decision day, the first live news window
SYM = "TESTCO.NS"


def bars(base: float, seed: int) -> pd.DataFrame:
    idx = pd.date_range(datetime.combine(DAY, time(9, 15)), datetime.combine(DAY, time(15, 15)), freq="1min", tz=TZ)
    rng = np.random.default_rng(seed)
    c = base + np.cumsum(rng.normal(0, 0.01, len(idx)))  # nearly flat: no stop / target / big VWAP swings matter
    return pd.DataFrame({"Open": c, "High": c + 0.02, "Low": c - 0.02, "Close": c, "Volume": 10000.0}, index=idx)


def sig(side: str, hhmm: str, td: pd.DataFrame) -> dict:
    lab = pd.Timestamp(datetime.combine(DAY, time(*map(int, hhmm.split(":")))), tz=TZ) - pd.Timedelta(minutes=5)
    entry = float(td.loc[lab + pd.Timedelta(minutes=4), "Close"])
    stop = entry * (1.01 if side == "short" else 0.99)
    risk = abs(entry - stop)
    target = entry - 2 * risk if side == "short" else entry + 2 * risk
    return {"time": lab + pd.Timedelta(minutes=5), "label": lab, "sym": SYM, "side": side, "setup": "A", "entry": entry,
            "stop": stop, "target": target, "risk": risk, "stop_kind": "mid", "qty": engine.size_qty(entry, stop),
            "vwap_at_entry": entry, "rs": -0.01 if side == "short" else 0.01, "or_high": entry + 1, "or_low": entry - 1}


def fake_setup_a(sym, td, tn, not_before=None):
    if not_before is None:
        return sig("short", "10:05", td)  # inside 10:00-10:15 -> deferred by the news window
    return sig("long", "10:30", td)       # what the unfiltered re-scan finds after the window


def load_session(path: str):
    spec = importlib.util.spec_from_file_location("session_under_test", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--session", default=os.path.join(RESEARCH, "session.py"))
    a = ap.parse_args()
    session = load_session(a.session)
    with tempfile.TemporaryDirectory() as tmp:
        raw = {SYM: bars(100.0, 1), "NIFTYBEES.NS": bars(250.0, 2), "^NSEI": bars(25000.0, 3)}
        rawp = os.path.join(tmp, "raw.pkl")
        pickle.dump(raw, open(rawp, "wb"))
        pd.DataFrame([{"date": "2027-02-04", "symbol": "PHASE3_START", "side": "", "qty": 0, "entry": "", "target": "", "stop": "",
                       "exit": "", "exit_time": "", "exit_reason": "test start", "pnl": 0.0, "equity_after": 300000.0}]
                     ).to_csv(os.path.join(tmp, "ledger.csv"), index=False)
        newsp = os.path.join(tmp, "news.json")
        json.dump({"default_minutes": 15, "windows": [{"date": DAY.isoformat(), "time": "10:00", "minutes": 15,
                                                       "event": "RBI MPC decision (test)"}]}, open(newsp, "w"))
        engine.setup_a_signal = fake_setup_a
        engine.setup_b_signal = lambda *x, **k: None
        engine.relative_volume = lambda df, d: {"today_v": 5.0, "avg10": 1.0, "n_baseline": 10, "rv": 5.0, "passed": True, "prior_sessions": []}
        sys.argv = ["session.py", "close", "--date", DAY.isoformat(), "--raw", rawp, "--ledger-dir", tmp,
                    "--news-windows", newsp, "--strategy", "a_short", "--no-save"]
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            session.main()
    out = buf.getvalue()
    trades = [l for l in out.splitlines() if l.startswith("TRADE ")]
    events = [l for l in out.splitlines() if l.startswith("EVENT ")]
    print("\n".join(events + trades) or "(no events, no trades)")
    longs = [l for l in trades if l.split()[2] == "long"]
    if longs:
        print(f"FAIL: a_short traded {len(longs)} LONG after a news-window deferral (bug present)")
        return 1
    print("PASS: no long traded in a_short mode; the deferred short was re-scanned for shorts only")
    return 0


if __name__ == "__main__":
    sys.exit(main())
