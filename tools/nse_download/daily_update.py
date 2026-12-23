#!/usr/bin/env python3
"""Daily incremental NSE update for the swing research dataset (review 2026-12-23, gate 6).

Runs unattended on the desk's own schedule. No step from Ashish, no broker, no login.

Steps:
  1. nse_download.py --incremental           (new bhavcopies, ind_close_all, Yahoo ^NSEI)
  2. nse_download.py --only corp-actions --refresh-corp-actions
                                             (re-fetch corporate actions so new splits/bonuses/demergers apply)
  3. tri_download.py --incremental           (NIFTY 50 TRI, current year re-fetched and merged)
  4. adjust_and_validate.py --skip-crosscheck (rebuild adjusted prices and audit reports)

Retries: each step is retried up to --attempts times with backoff. A refusal by NSE
(exit code 3) is never retried and never worked around; it is logged and the run exits 3.
Every run appends one JSON line to <out>/logs/daily_update.log.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
IST = timezone(timedelta(hours=5, minutes=30))


def run_step(name: str, cmd: list, attempts: int, backoff: float, log: dict) -> int:
    rec = {"step": name, "cmd": " ".join(cmd), "attempts": []}
    log["steps"].append(rec)
    code = 1
    for i in range(1, attempts + 1):
        t0 = time.time()
        p = subprocess.run(cmd, cwd=HERE.parents[1], capture_output=True, text=True)
        code = p.returncode
        rec["attempts"].append({
            "n": i,
            "exit": code,
            "secs": round(time.time() - t0, 1),
            "tail": (p.stdout + p.stderr)[-600:],
        })
        if code == 0 or code == 3:
            return code
        if i < attempts:
            time.sleep(backoff * i)
    return code


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default="/home/box/paper-trader/data/nse_daily")
    ap.add_argument("--attempts", type=int, default=3)
    ap.add_argument("--backoff", type=float, default=120.0, help="Seconds before retry n (x n)")
    ap.add_argument("--skip-corp-actions", action="store_true")
    ap.add_argument("--skip-tri", action="store_true")
    args = ap.parse_args()

    out = Path(args.out)
    log_dir = out / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    py = sys.executable
    log = {"started_ist": datetime.now(IST).isoformat(timespec="seconds"), "steps": []}

    steps = [
        ("download_incremental", [py, str(HERE / "nse_download.py"), "--incremental", "--out", str(out)]),
    ]
    if not args.skip_corp_actions:
        steps.append(("refresh_corp_actions", [py, str(HERE / "nse_download.py"), "--only", "corp-actions",
                                               "--refresh-corp-actions", "--out", str(out)]))
    if not args.skip_tri:
        steps.append(("update_tri", [py, str(HERE / "tri_download.py"), "--incremental", "--out", str(out)]))
    steps.append(("adjust_and_validate", [py, str(HERE / "adjust_and_validate.py"), "--in", str(out), "--skip-crosscheck"]))

    final = 0
    for name, cmd in steps:
        code = run_step(name, cmd, args.attempts, args.backoff, log)
        if code != 0:
            final = code
            if code == 3 or name not in ("refresh_corp_actions", "update_tri"):
                break
    log["finished_ist"] = datetime.now(IST).isoformat(timespec="seconds")
    log["exit"] = final
    log["status"] = "ok" if final == 0 else ("nse_refused" if final == 3 else "failed")
    with open(log_dir / "daily_update.log", "a", encoding="utf-8") as f:
        f.write(json.dumps(log) + "\n")
    print(json.dumps({k: log[k] for k in ("started_ist", "finished_ist", "exit", "status")}))
    return final


if __name__ == "__main__":
    raise SystemExit(main())
