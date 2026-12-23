#!/usr/bin/env python3
"""NIFTY 50 Total Return Index (TRI) download from niftyindices.com (plain HTTP, honest User-Agent).

Review 2026-12-23 gate 5: S3 and the benchmark CAGR also report total return using NIFTY 50 TRI.
Writes <out>/tri/nifty50_tri.csv (date, tri, ntr) and <out>/tri/tri_download_log.json.
Raw data stays outside the repo.

  python3 tools/nse_download/tri_download.py                 # full 2009-01-01 .. today
  python3 tools/nse_download/tri_download.py --incremental   # re-fetch the current year and merge

Exit codes: 0 ok, 1 error, 3 refused (401/403 or block page) - never worked around.
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
import time
from datetime import date, datetime
from pathlib import Path

import requests

USER_AGENT = "paper-trader-nse-download/1.0"
URL = "https://www.niftyindices.com/BackPage/getTotalReturnIndexString"


class Refused(RuntimeError):
    pass


def fetch_year(sess: requests.Session, year: int, end: date) -> tuple:
    s = f"01-Jan-{year}"
    e = f"31-Dec-{year}" if year < end.year else end.strftime("%d-%b-%Y")
    body = {"cinfo": "{'name':'NIFTY 50','startDate':'%s','endDate':'%s','indexName':'NIFTY 50'}" % (s, e)}
    last = None
    for attempt in range(3):
        try:
            r = sess.post(URL, data=json.dumps(body), timeout=60, allow_redirects=False)
        except requests.RequestException as exc:
            last = str(exc)
            time.sleep(3.0 * (attempt + 1))
            continue
        if r.status_code in (401, 403):
            raise Refused(f"HTTP {r.status_code} for {URL}")
        head = r.content[:600].lower()
        if r.status_code == 200 and b"<html" in head:
            raise Refused(f"HTML block page for {URL}")
        if r.status_code in (429, 500, 502, 503, 504):
            last = f"HTTP {r.status_code}"
            time.sleep(3.0 * (attempt + 1))
            continue
        if r.status_code != 200:
            return r.status_code, []
        data = r.json()
        if isinstance(data, str):
            data = json.loads(data)
        return 200, data if isinstance(data, list) else []
    raise RuntimeError(f"TRI {year}: failed after retries ({last})")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default="/home/box/paper-trader/data/nse_daily")
    ap.add_argument("--start-year", type=int, default=2009)
    ap.add_argument("--incremental", action="store_true", help="Only re-fetch the current year and merge")
    args = ap.parse_args()

    out = Path(args.out) / "tri"
    out.mkdir(parents=True, exist_ok=True)
    path = out / "nifty50_tri.csv"
    today = date.today()

    existing = {}
    if path.exists():
        with open(path, newline="", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                existing[r["date"]] = r

    years = [today.year] if (args.incremental and existing) else list(range(args.start_year, today.year + 1))
    sess = requests.Session()
    sess.headers.update({"User-Agent": USER_AGENT, "Content-Type": "application/json; charset=utf-8"})
    log = []
    merged = dict(existing) if (args.incremental and existing) else {}
    for y in years:
        st, data = fetch_year(sess, y, today)
        rows = 0
        for d in data:
            iso = datetime.strptime(d["Date"], "%d %b %Y").date().isoformat()
            merged[iso] = {"date": iso, "tri": d["TotalReturnsIndex"], "ntr": d.get("NTR_Value", "")}
            rows += 1
        log.append({"year": y, "status": st, "rows": rows})
        print(y, st, rows, flush=True)
        time.sleep(1.0)

    tmp = path.with_suffix(".csv.tmp")
    with open(tmp, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["date", "tri", "ntr"])
        w.writeheader()
        for k in sorted(merged):
            w.writerow(merged[k])
    tmp.replace(path)
    dates = sorted(merged)
    (out / "tri_download_log.json").write_text(json.dumps({
        "run_at": datetime.now().isoformat(timespec="seconds"),
        "mode": "incremental" if args.incremental else "full",
        "source": URL + " (plain POST, UA " + USER_AGENT + ")",
        "log": log,
        "rows": len(dates),
        "first": dates[0] if dates else None,
        "last": dates[-1] if dates else None,
    }, indent=2), encoding="utf-8")
    bad = [x for x in log if x["status"] != 200 or x["rows"] == 0]
    return 1 if bad or not dates else 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Refused as exc:
        print(f"STOPPED: niftyindices.com refused a plain request: {exc}. Not working around it; report it.", file=sys.stderr)
        raise SystemExit(3)
