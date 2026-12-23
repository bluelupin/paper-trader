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
from typing import Dict, Iterable, List, Optional, Set

import requests
from urllib.parse import quote

from common import (
    IND_CLOSE_ALL_START_DATE,
    bhavcopy_url,
    build_symbol_maps,
    default_membership_path,
    ind_close_all_url,
    load_membership,
)


USER_AGENT = "paper-trader-nse-download/1.0"


class AccessRefused(RuntimeError):
    """NSE refused a plain request (401/403). Stop; do not work around it."""


class NSESession:
    """Plain `requests` client with an honest User-Agent naming this tool and polite pacing.

    Review 2026-12-23: no browser impersonation, no browser User-Agent, no TLS fingerprint
    spoofing, no cookie warm-up. If NSE answers 401/403, raise AccessRefused so the run
    stops and the refusal is reported. Transient errors (429, 5xx, timeouts) are retried
    with backoff.
    """

    def __init__(self, delay: float = 0.5, timeout: int = 30):
        self.delay = max(delay, 0.3)
        self.timeout = timeout
        self.sess = requests.Session()
        self.sess.headers.clear()
        self.sess.headers.update({"User-Agent": USER_AGENT})
        self.request_log: List[dict] = []
        self.refused: List[dict] = []

    def _sleep(self) -> None:
        if self.delay > 0:
            time.sleep(self.delay * random.uniform(1.0, 1.4))

    def get(self, url: str, retries: int = 4):
        last_exc = None
        resp = None
        for attempt in range(retries):
            try:
                resp = self.sess.get(url, timeout=self.timeout)
            except requests.RequestException as exc:
                last_exc = exc
                time.sleep(2.0 * (attempt + 1))
                continue
            if resp.status_code in (429, 500, 502, 503, 504):
                time.sleep(3.0 * (attempt + 1))
                continue
            break
        if resp is None:
            raise last_exc
        self.request_log.append({"url": url, "status": resp.status_code, "bytes": len(resp.content)})
        head = resp.content[:600].lower()
        if resp.status_code == 200 and (b"access denied" in head or (b"<html" in head and "nseindia" in url)):
            self.refused.append({"url": url, "status": resp.status_code, "note": "HTML block page instead of data"})
            raise AccessRefused(f"HTML block page for {url}")
        if resp.status_code in (401, 403):
            self.refused.append({"url": url, "status": resp.status_code})
            raise AccessRefused(f"HTTP {resp.status_code} for {url}")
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
    """Every calendar day from start to end, weekends included.

    NSE holds occasional weekend sessions (Union Budget Saturdays, special live sessions,
    Muhurat trading on a weekend). 21 such sessions fell on weekends in 2009-2026, and NSE
    publishes bhavcopies for them. Non-trading days simply return 404 and are cached.
    The name is kept for compatibility.
    """
    days: List[date] = []
    cur = start
    while cur <= end:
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


RECENT_DAYS = 7  # 404s for dates within this many days of today are not cached as holidays


def is_recent(d: date, today: Optional[date] = None) -> bool:
    return (today or date.today()) - d <= timedelta(days=RECENT_DAYS)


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
        if iso in known_404 and not is_recent(d):
            stats["skipped_404"] += 1
            continue

        url = bhavcopy_url(d)
        try:
            resp = nse.get(url)
            if resp.status_code == 200 and len(resp.content) > 100 and resp.content[:2] == b"PK":
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(resp.content)
                stats["downloaded"] += 1
            elif resp.status_code == 404 and is_recent(d):
                # Recent date: the file may simply not be published yet. Do not cache it as a
                # holiday; the next daily run retries it.
                stats["recent_404_not_cached"] = stats.get("recent_404_not_cached", 0) + 1
            elif resp.status_code == 404:
                if iso not in known_404:
                    append_date(cache_404, iso)
                    known_404.add(iso)
                stats["new_404"] += 1
            else:
                print(f"[bhavcopy] {iso}: unexpected HTTP {resp.status_code} ({len(resp.content)}B)", file=sys.stderr)
                stats["errors"] += 1
        except AccessRefused:
            raise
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
        if iso in known_404 and not is_recent(d):
            stats["skipped_404"] += 1
            continue

        url = ind_close_all_url(d)
        try:
            resp = nse.get(url)
            if resp.status_code == 200 and "Index Name" in resp.text[:200]:
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(resp.text, encoding="utf-8")
                stats["downloaded"] += 1
            elif resp.status_code == 404 and is_recent(d):
                # Recent date: the file may simply not be published yet. Do not cache it as a
                # holiday; the next daily run retries it.
                stats["recent_404_not_cached"] = stats.get("recent_404_not_cached", 0) + 1
            elif resp.status_code == 404:
                if iso not in known_404:
                    append_date(cache_404, iso)
                    known_404.add(iso)
                stats["new_404"] += 1
            else:
                print(f"[index] {iso}: unexpected HTTP {resp.status_code}", file=sys.stderr)
                stats["errors"] += 1
        except AccessRefused:
            raise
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
    # Merge with the existing file by date, so an incremental run (which asks Yahoo only
    # for the new dates) never truncates the 2009+ history.
    csv_mod = __import__("csv")
    merged: Dict[str, list] = {}
    if target.exists():
        with open(target, newline="", encoding="utf-8") as f:
            for old_row in csv_mod.DictReader(f):
                merged[old_row["date"]] = [old_row[k] for k in ("date", "open", "high", "low", "close", "volume", "source")]
    rows_written = 0
    fetched = []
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
            merged[iso] = [
                iso,
                f"{float(o):.2f}" if o == o else f"{float(c):.2f}",
                f"{float(h):.2f}" if h == h else f"{float(c):.2f}",
                f"{float(l):.2f}" if l == l else f"{float(c):.2f}",
                f"{float(c):.2f}",
                int(float(v)) if v == v else 0,
                "yahoo_nsei",
            ]
            rows_written += 1
    tmp = target.with_suffix(".csv.tmp")
    with open(tmp, "w", newline="", encoding="utf-8") as f:
        w = csv_mod.writer(f)
        w.writerow(["date", "open", "high", "low", "close", "volume", "source"])
        for k in sorted(merged):
            w.writerow(merged[k])
    tmp.replace(target)
    return {"rows": rows_written, "rows_in_file": len(merged), "path": str(target)}


def download_corp_actions(
    nse: NSESession,
    symbols: List[str],
    canon_to_aliases: dict,
    from_date: date,
    to_date: date,
    out_dir: Path,
    force: bool = False,
    refresh: bool = False,
) -> dict:
    ca_dir = out_dir / "corp_actions"
    ca_dir.mkdir(parents=True, exist_ok=True)

    f_str = from_date.strftime("%d-%m-%Y")
    t_str = to_date.strftime("%d-%m-%Y")

    stats = {"downloaded": 0, "skipped_existing": 0, "empty": 0, "fallback_used": 0, "errors": 0}
    for sym in sorted(set(symbols)):
        target = ca_dir / f"{sym}.json"
        if not force and not refresh and target.exists():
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
                f"?index=equities&symbol={quote(cand, safe='')}&from_date={f_str}&to_date={t_str}"
            )
            try:
                resp = nse.get(url)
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
            except AccessRefused:
                raise
            except Exception as exc:
                print(f"[corp_actions] {cand}: error {exc}", file=sys.stderr)
                had_error = True
            nse._sleep()

        if had_error and not combined:
            stats["errors"] += 1
            continue  # keep any existing file; the next run retries
        if refresh and not combined and target.exists():
            try:
                prev = json.loads(target.read_text(encoding="utf-8")).get("actions", [])
            except Exception:
                prev = []
            if prev:
                # Never replace a non-empty history with an empty answer.
                stats["refresh_kept_previous_nonempty"] = stats.get("refresh_kept_previous_nonempty", 0) + 1
                nse._sleep()
                continue

        record = {
            "canonical_symbol": sym,
            "queried_symbol": queried_symbol,
            "from_date": from_date.isoformat(),
            "to_date": to_date.isoformat(),
            "fetched_at": datetime.now().isoformat(timespec="seconds"),
            "actions": combined,
        }
        tmp = target.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(record, indent=2), encoding="utf-8")
        tmp.replace(target)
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
    ap.add_argument("--delay", type=float, default=0.5, help="Polite delay between requests in seconds (minimum 0.3, default: 0.5)")
    ap.add_argument("--force", action="store_true", help="Re-download existing files and retry cached 404s")
    ap.add_argument(
        "--refresh-corp-actions",
        action="store_true",
        help="Re-fetch corporate actions even if cached; replace a file only when the fetch succeeds",
    )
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
            nse, target_syms, canon_to_aliases, ca_start, end_date, out_dir, force=args.force,
            refresh=args.refresh_corp_actions,
        )
        print("  corp_actions:", summary["corp_actions"])

    summary["http_client"] = "requests (plain), User-Agent " + USER_AGENT
    summary["requests_total"] = len(nse.request_log)
    summary["status_counts"] = {}
    for rec in nse.request_log:
        k = str(rec["status"])
        summary["status_counts"][k] = summary["status_counts"].get(k, 0) + 1
    manifest = out_dir / "download_manifest.json"
    manifest.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"Manifest saved to {manifest}")
    errors = sum(v.get("errors", 0) for v in summary.values() if isinstance(v, dict))
    return 1 if errors else 0


def run() -> int:
    try:
        return main()
    except AccessRefused as exc:
        print(f"STOPPED: NSE refused a plain request: {exc}. Not working around it; report it.", file=sys.stderr)
        return 3


if __name__ == "__main__":
    raise SystemExit(run())
