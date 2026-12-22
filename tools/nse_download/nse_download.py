#!/usr/bin/env python3
"""Automatic NSE daily data downloader (zero login, read-only public endpoints).

Downloads:
  1. NSE equity bhavcopies from nsearchives.nseindia.com
     - Old format (cmDDMMMYYYYbhav.csv.zip) through 2024-07-05
     - UDiFF format (BhavCopy_NSE_CM_0_0_0_YYYYMMDD_F_0000.csv.zip) from 2024-07-08
  2. NSE index daily closes (ind_close_all_DDMMYYYY.csv) from 2012-03-01 onward
  3. Yahoo Finance ^NSEI daily bars (covers 2009-2011 and cross-checks 2012+)
  4. NSE corporate actions JSON for every symbol in research/swing/membership_nifty100.csv
     (canonical symbols + pr_symbol fallback + delisted names)

Resumable: skips already-downloaded files and caches 404 holiday dates.
Raw data is written to nse_daily/ by default (gitignored; never commit raw data).
"""
from __future__ import annotations

import argparse
import json
import random
import sys
import time
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Iterable, List, Optional, Set

from curl_cffi import requests as cffi_requests

from common import (
    IND_CLOSE_ALL_START_DATE,
    bhavcopy_url,
    build_symbol_maps,
    default_membership_path,
    ind_close_all_url,
    load_membership,
)


class NSESession:
    """Thin wrapper around curl_cffi Chrome impersonation with polite pacing and cookie warmup."""

    def __init__(self, delay: float = 0.35, timeout: int = 25):
        self.delay = delay
        self.timeout = timeout
        self.sess = cffi_requests.Session(impersonate="chrome")
        self._warmed = False

    def _sleep(self) -> None:
        if self.delay > 0:
            time.sleep(self.delay * random.uniform(0.75, 1.35))

    def warmup_nse(self) -> None:
        if self._warmed:
            return
        self.sess.get("https://www.nseindia.com/", timeout=self.timeout)
        self._sleep()
        self._warmed = True

    def reset_and_warmup(self) -> None:
        self.sess = cffi_requests.Session(impersonate="chrome")
        self._warmed = False
        self.warmup_nse()

    def get(self, url: str, headers: Optional[dict] = None, retries: int = 3):
        last_exc = None
        for attempt in range(retries):
            try:
                resp = self.sess.get(url, headers=headers, timeout=self.timeout)
                if resp.status_code in (401, 403) and "www.nseindia.com" in url:
                    self.reset_and_warmup()
                    continue
                if resp.status_code in (429, 500, 502, 503, 504):
                    time.sleep(1.5 * (attempt + 1))
                    continue
                return resp
            except Exception as exc:
                last_exc = exc
                time.sleep(1.0 * (attempt + 1))
        if last_exc is not None:
            raise last_exc
        return resp


def load_date_set(path: Path) -> Set[str]:
    if not path.exists():
        return set()
    return {ln.strip() for ln in path.read_text(encoding="utf-8").splitlines() if ln.strip()}


def append_date(path: Path, iso_date: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8") as f:
        f.write(iso_date + "\n")


def iter_weekdays(start: date, end: date) -> List[date]:
    days: List[date] = []
    cur = start
    while cur <= end:
        if cur.weekday() < 5:
            days.append(cur)
        cur += timedelta(days=1)
    return days


def find_latest_bhavcopy_date(bhav_dir: Path) -> Optional[date]:
    latest: Optional[date] = None
    if not bhav_dir.exists():
        return None
    for p in bhav_dir.rglob("cm_*.csv.zip"):
        stem = p.name.replace("cm_", "").replace(".csv.zip", "")
        try:
            d = date.fromisoformat(stem)
        except ValueError:
            continue
        if latest is None or d > latest:
            latest = d
    return latest


def download_bhavcopies(
    nse: NSESession,
    dates: Iterable[date],
    out_dir: Path,
    force: bool = False,
) -> dict:
    bhav_dir = out_dir / "bhavcopy"
    cache_404 = out_dir / "holidays_404.txt"
    known_404 = set() if force else load_date_set(cache_404)

    stats = {"downloaded": 0, "skipped_existing": 0, "skipped_404": 0, "new_404": 0, "errors": 0}
    for d in dates:
        iso = d.isoformat()
        target = bhav_dir / str(d.year) / f"cm_{iso}.csv.zip"
        if not force and target.exists() and target.stat().st_size > 100:
            stats["skipped_existing"] += 1
            continue
        if iso in known_404:
            stats["skipped_404"] += 1
            continue

        url = bhavcopy_url(d)
        try:
            resp = nse.get(url)
            if resp.status_code == 200 and len(resp.content) > 100 and resp.content[:2] == b"PK":
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(resp.content)
                stats["downloaded"] += 1
            elif resp.status_code == 404:
                append_date(cache_404, iso)
                known_404.add(iso)
                stats["new_404"] += 1
            else:
                print(f"[bhavcopy] {iso}: unexpected HTTP {resp.status_code} ({len(resp.content)}B)", file=sys.stderr)
                stats["errors"] += 1
        except Exception as exc:
            print(f"[bhavcopy] {iso}: error {exc}", file=sys.stderr)
            stats["errors"] += 1
        nse._sleep()
    return stats


def download_indices(
    nse: NSESession,
    dates: Iterable[date],
    out_dir: Path,
    force: bool = False,
) -> dict:
    idx_dir = out_dir / "indices"
    cache_404 = out_dir / "indices_404.txt"
    known_404 = set() if force else load_date_set(cache_404)

    stats = {"downloaded": 0, "skipped_existing": 0, "skipped_pre_2012": 0, "skipped_404": 0, "new_404": 0, "errors": 0}
    for d in dates:
        if d < IND_CLOSE_ALL_START_DATE:
            stats["skipped_pre_2012"] += 1
            continue
        iso = d.isoformat()
        target = idx_dir / str(d.year) / f"ind_close_all_{iso}.csv"
        if not force and target.exists() and target.stat().st_size > 100:
            stats["skipped_existing"] += 1
            continue
        if iso in known_404:
            stats["skipped_404"] += 1
            continue

        url = ind_close_all_url(d)
        try:
            resp = nse.get(url)
            if resp.status_code == 200 and "Index Name" in resp.text[:200]:
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(resp.text, encoding="utf-8")
                stats["downloaded"] += 1
            elif resp.status_code == 404:
                append_date(cache_404, iso)
                known_404.add(iso)
                stats["new_404"] += 1
            else:
                print(f"[index] {iso}: unexpected HTTP {resp.status_code}", file=sys.stderr)
                stats["errors"] += 1
        except Exception as exc:
            print(f"[index] {iso}: error {exc}", file=sys.stderr)
            stats["errors"] += 1
        nse._sleep()
    return stats


def download_yahoo_nifty50(start: date, end: date, out_dir: Path) -> dict:
    """Download Yahoo Finance ^NSEI daily OHLCV (fills 2009-2011 and cross-checks 2012+)."""
    import yfinance as yf

    target = out_dir / "indices" / "nifty50_yahoo.csv"
    target.parent.mkdir(parents=True, exist_ok=True)
    end_plus = (end + timedelta(days=1)).isoformat()
    df = yf.download("^NSEI", start=start.isoformat(), end=end_plus, auto_adjust=False, progress=False)
    if df is None or df.empty:
        return {"rows": 0, "path": str(target), "error": "empty dataframe"}

    # Flatten MultiIndex columns if yfinance returns them
    if hasattr(df.columns, "levels"):
        df.columns = [c[0] for c in df.columns]
    df = df.reset_index()
    date_col = "Date" if "Date" in df.columns else df.columns[0]
    rows_written = 0
    with open(target, "w", newline="", encoding="utf-8") as f:
        w = __import__("csv").writer(f)
        w.writerow(["date", "open", "high", "low", "close", "volume", "source"])
        for _, r in df.iterrows():
            c = r.get("Close")
            if c is None or c != c:
                continue
            dt_val = r[date_col]
            iso = dt_val.strftime("%Y-%m-%d") if hasattr(dt_val, "strftime") else str(dt_val)[:10]
            o = r.get("Open")
            h = r.get("High")
            l = r.get("Low")
            v = r.get("Volume")
            w.writerow([
                iso,
                f"{float(o):.2f}" if o == o else f"{float(c):.2f}",
                f"{float(h):.2f}" if h == h else f"{float(c):.2f}",
                f"{float(l):.2f}" if l == l else f"{float(c):.2f}",
                f"{float(c):.2f}",
                int(float(v)) if v == v else 0,
                "yahoo_nsei",
            ])
            rows_written += 1
    return {"rows": rows_written, "path": str(target)}


def download_corp_actions(
    nse: NSESession,
    symbols: List[str],
    canon_to_aliases: dict,
    from_date: date,
    to_date: date,
    out_dir: Path,
    force: bool = False,
) -> dict:
    ca_dir = out_dir / "corp_actions"
    ca_dir.mkdir(parents=True, exist_ok=True)
    nse.warmup_nse()

    headers = {
        "Referer": "https://www.nseindia.com/companies-listing/corporate-filings-actions",
        "Accept": "application/json, text/plain, */*",
    }
    f_str = from_date.strftime("%d-%m-%Y")
    t_str = to_date.strftime("%d-%m-%Y")

    stats = {"downloaded": 0, "skipped_existing": 0, "empty": 0, "fallback_used": 0, "errors": 0}
    for sym in sorted(set(symbols)):
        target = ca_dir / f"{sym}.json"
        if not force and target.exists():
            stats["skipped_existing"] += 1
            continue

        # Query canonical symbol first; if empty, also try historical aliases (pr_symbol)
        candidates = [sym] + sorted(a for a in canon_to_aliases.get(sym, set()) if a != sym)
        combined = []
        queried_symbol = sym
        had_error = False

        for idx_c, cand in enumerate(candidates):
            url = (
                "https://www.nseindia.com/api/corporates-corporateActions"
                f"?index=equities&symbol={cand}&from_date={f_str}&to_date={t_str}"
            )
            try:
                resp = nse.get(url, headers=headers)
                if resp.status_code == 200:
                    payload = resp.json()
                    if isinstance(payload, list) and payload:
                        combined = payload
                        queried_symbol = cand
                        if idx_c > 0:
                            stats["fallback_used"] += 1
                        break
                else:
                    print(f"[corp_actions] {cand}: HTTP {resp.status_code}", file=sys.stderr)
                    had_error = True
            except Exception as exc:
                print(f"[corp_actions] {cand}: error {exc}", file=sys.stderr)
                had_error = True
            nse._sleep()

        if had_error and not combined:
            stats["errors"] += 1
            continue

        record = {
            "canonical_symbol": sym,
            "queried_symbol": queried_symbol,
            "from_date": from_date.isoformat(),
            "to_date": to_date.isoformat(),
            "fetched_at": datetime.now().isoformat(timespec="seconds"),
            "actions": combined,
        }
        target.write_text(json.dumps(record, indent=2), encoding="utf-8")
        if combined:
            stats["downloaded"] += 1
        else:
            stats["empty"] += 1
        nse._sleep()
    return stats


def main() -> int:
    ap = argparse.ArgumentParser(description="Automatic NSE daily bhavcopy + corporate actions downloader")
    ap.add_argument("--start", help="Start date YYYY-MM-DD (default: 2009-01-01)")
    ap.add_argument("--end", help="End date YYYY-MM-DD (default: today)")
    ap.add_argument("--dates", help="Comma-separated list of specific YYYY-MM-DD dates (overrides --start/--end)")
    ap.add_argument("--incremental", action="store_true", help="Download from day after latest local bhavcopy through --end")
    ap.add_argument("--out", default="nse_daily", help="Output directory (default: nse_daily, gitignored)")
    ap.add_argument(
        "--only",
        choices=["all", "bhavcopy", "indices", "yahoo-index", "corp-actions"],
        default="all",
        help="Which component to download",
    )
    ap.add_argument("--symbols", help="Comma-separated canonical symbols for corp-actions (default: all Nifty 100 members + NIFTYBEES)")
    ap.add_argument("--membership", default=str(default_membership_path()), help="Path to membership_nifty100.csv")
    ap.add_argument("--delay", type=float, default=0.35, help="Polite delay between requests in seconds (default: 0.35)")
    ap.add_argument("--force", action="store_true", help="Re-download existing files and retry cached 404s")
    args = ap.parse_args()

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)

    today = date.today()
    end_date = date.fromisoformat(args.end) if args.end else today

    if args.dates:
        date_list = sorted({date.fromisoformat(s.strip()) for s in args.dates.split(",") if s.strip()})
        start_date = date_list[0]
        end_date = date_list[-1]
    elif args.incremental:
        latest = find_latest_bhavcopy_date(out_dir / "bhavcopy")
        start_date = (latest + timedelta(days=1)) if latest else date(2009, 1, 1)
        date_list = iter_weekdays(start_date, end_date)
    else:
        start_date = date.fromisoformat(args.start) if args.start else date(2009, 1, 1)
        date_list = iter_weekdays(start_date, end_date)

    stints = load_membership(Path(args.membership))
    canonical_syms, _, canon_to_aliases, _ = build_symbol_maps(stints)
    if args.symbols:
        target_syms = [s.strip().upper() for s in args.symbols.split(",") if s.strip()]
    else:
        target_syms = sorted(canonical_syms | {"NIFTYBEES"})

    nse = NSESession(delay=args.delay)
    summary = {
        "run_at": datetime.now().isoformat(timespec="seconds"),
        "out_dir": str(out_dir),
        "start": start_date.isoformat(),
        "end": end_date.isoformat(),
        "dates_requested": len(date_list),
    }

    if args.only in ("all", "bhavcopy"):
        print(f"Downloading bhavcopies for {len(date_list)} dates ({start_date} .. {end_date})...")
        summary["bhavcopy"] = download_bhavcopies(nse, date_list, out_dir, force=args.force)
        print("  bhavcopy:", summary["bhavcopy"])

    if args.only in ("all", "indices"):
        print(f"Downloading NSE ind_close_all for {len(date_list)} dates...")
        summary["indices"] = download_indices(nse, date_list, out_dir, force=args.force)
        print("  indices:", summary["indices"])

    if args.only in ("all", "yahoo-index"):
        print(f"Downloading Yahoo ^NSEI ({start_date} .. {end_date})...")
        summary["yahoo_index"] = download_yahoo_nifty50(start_date, end_date, out_dir)
        print("  yahoo_index:", summary["yahoo_index"])

    if args.only in ("all", "corp-actions"):
        ca_start = min(start_date, date(2009, 1, 1))
        print(f"Downloading NSE corporate actions for {len(target_syms)} symbols ({ca_start} .. {end_date})...")
        summary["corp_actions"] = download_corp_actions(
            nse, target_syms, canon_to_aliases, ca_start, end_date, out_dir, force=args.force
        )
        print("  corp_actions:", summary["corp_actions"])

    manifest = out_dir / "download_manifest.json"
    manifest.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"Manifest saved to {manifest}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
