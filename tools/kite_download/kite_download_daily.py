#!/usr/bin/env python3
"""
Kite Connect DAILY-candle history downloader (run it yourself, on your own Mac).
Swing research step 1 (handshake/reviews/2026-12-06.md). Same login flow and safety rules as kite_download_1m.py.

What it does
  1. Asks for your Kite API key and secret (or reads KITE_API_KEY / KITE_API_SECRET
     from the environment). Input is hidden; nothing is saved.
  2. Opens the Kite login page. After you log in, Kite redirects to your redirect
     URL; paste that whole URL (or just the request_token) back into the prompt.
  3. Downloads DAILY candles for every symbol in symbols_daily.txt, in <=2000-day chunks,
     at most ~3 requests per second, retrying on errors, and saves:
        kite_daily/SYMBOL.csv        date (IST, ISO), open, high, low, close, volume
        kite_daily/download_log.csv  symbol, kite_tradingsymbol, instrument_token, status, chunks, rows, first, last, errors
     Finished chunks are cached in kite_daily_parts/ so a re-run only fetches what is
     missing. kite_daily/ never contains anything except price data and the log.
     Requests use continuous=False and oi=False (plain cash-market candles, no open interest).
     Symbols that don't resolve in today's instruments list (delisted / renamed / merged)
     are logged with status MISSING: that is a known survivorship gap, see README_daily.md.
  4. Logs the session out (invalidates the access token) when it finishes.

Credentials are held in memory only. They are never written to disk, to the CSVs,
to the log, or printed (error messages are scrubbed before printing).

Usage
  python3 kite_download_daily.py                   # default window 2000-01-01 .. 2026-12-04
  python3 kite_download_daily.py --from 2005-01-01 --to 2026-12-04
  python3 kite_download_daily.py --plan            # show what would be fetched; no login

Kite endpoints used (read-only only): kite.instruments("NSE"), kite.historical_data(...),
plus the login handshake (generate_session) and logout (invalidate_access_token).
Nothing here can place, modify or cancel an order.
"""
from __future__ import annotations

import argparse
import csv
import getpass
import os
import sys
import time
import webbrowser
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from pathlib import Path
from urllib.parse import parse_qs, urlparse

DEFAULT_FROM = "2000-01-01"   # earlier than Kite has for most names; empty chunks are harmless
DEFAULT_TO = "2026-12-04"
CHUNK_DAYS = 2000          # Kite's limit for the 'day' interval is 2000 days per request
MIN_GAP_S = 0.35           # >= 0.35 s between historical requests (Kite allows 3/s)
MAX_RETRIES = 5
HERE = Path(__file__).resolve().parent
OUT_DIR = Path("kite_daily")
PARTS_DIR = Path("kite_daily_parts")
LOG_NAME = "download_log.csv"
INDEX_ALIASES = {"NIFTY 50": "NIFTY50", "NIFTY BANK": "NIFTYBANK"}
CSV_HEADER = ["date", "open", "high", "low", "close", "volume"]
INTERVAL = "day"

# Errors that mean "stop everything" (session dead / no historical-data permission).
FATAL_ERRORS = {"TokenException", "PermissionException"}
# Errors that are worth retrying (network hiccups, 429 Too Many Requests, 5xx).
RETRY_ERRORS = {"NetworkException", "DataException", "GeneralException",
                "ConnectionError", "Timeout", "ReadTimeout", "ConnectTimeout",
                "ChunkedEncodingError", "OSError", "TimeoutError"}


class FatalDownloadError(RuntimeError):
    pass


# ----------------------------------------------------------------- secrets hygiene
_SECRETS: list[str] = []


def remember_secret(value: str) -> None:
    if value and len(value) >= 4:
        _SECRETS.append(value)


def scrub(text: object) -> str:
    """Remove any known credential from a message before it is printed or logged."""
    s = str(text)
    for v in _SECRETS:
        s = s.replace(v, "***")
    return s


# ----------------------------------------------------------------- small helpers
def file_name_for(symbol: str) -> str:
    name = INDEX_ALIASES.get(symbol, symbol)
    return name.replace(" ", "_").replace("/", "_")


def read_symbols(path: Path) -> list[str]:
    out, seen = [], set()
    for line in path.read_text(encoding="utf-8").splitlines():
        s = line.strip()
        if not s or s.startswith("#"):
            continue
        s = s.upper()
        if s not in seen:
            seen.add(s)
            out.append(s)
    return out


def make_chunks(start: date, end: date, days: int = CHUNK_DAYS) -> list[tuple[date, date]]:
    """Inclusive [from, to] date ranges, each spanning at most `days` calendar days."""
    if end < start:
        raise ValueError("--to is before --from")
    chunks, cur = [], start
    while cur <= end:
        stop = min(cur + timedelta(days=days - 1), end)
        chunks.append((cur, stop))
        cur = stop + timedelta(days=1)
    return chunks


class RateLimiter:
    """Guarantees at least `gap` seconds between consecutive calls to wait()."""

    def __init__(self, gap: float = MIN_GAP_S, clock=time.monotonic, sleep=time.sleep):
        self.gap, self.clock, self.sleep = gap, clock, sleep
        self.last: float | None = None

    def wait(self) -> None:
        now = self.clock()
        if self.last is not None:
            remaining = self.gap - (now - self.last)
            if remaining > 0:
                self.sleep(remaining)
                now = self.clock()
        self.last = now


def resolve_tokens(instruments: list[dict], symbols: list[str]) -> tuple[dict, list[str]]:
    """Map each symbol to an NSE instrument token using kite.instruments('NSE')."""
    exact: dict[str, dict] = {}
    for ins in instruments:
        ts = str(ins.get("tradingsymbol", "")).upper()
        seg = ins.get("segment", "")
        if seg not in ("NSE", "INDICES"):
            continue
        # Prefer the plain equity / index row if a symbol appears more than once.
        if ts not in exact or ins.get("instrument_type") == "EQ" or seg == "INDICES":
            exact[ts] = ins
    tokens, missing = {}, []
    for s in symbols:
        ins = exact.get(s)
        if ins is None:  # e.g. a stock that trades in another series such as KWIL-BE
            alts = sorted(t for t in exact if t.startswith(s + "-"))
            ins = exact[alts[0]] if alts else None
        if ins is None:
            missing.append(s)
        else:
            tokens[s] = {"token": int(ins["instrument_token"]),
                         "tradingsymbol": ins.get("tradingsymbol"),
                         "segment": ins.get("segment")}
    return tokens, missing


def part_path(symbol: str, a: date, b: date) -> Path:
    return PARTS_DIR / file_name_for(symbol) / f"{a:%Y%m%d}_{b:%Y%m%d}.csv"


def write_csv_atomic(path: Path, header: list[str], rows) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    with open(tmp, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)
    os.replace(tmp, path)


def candle_rows(candles: list[dict]) -> list[list]:
    rows = []
    for c in candles:
        d = c["date"]
        ts = d.isoformat() if hasattr(d, "isoformat") else str(d)
        rows.append([ts, c["open"], c["high"], c["low"], c["close"], c.get("volume", 0)])
    return rows


@dataclass
class SymbolResult:
    symbol: str
    chunks_total: int = 0
    chunks_done: int = 0
    chunks_cached: int = 0
    rows: int = 0
    first: str = ""
    last: str = ""
    errors: list[str] = field(default_factory=list)
    tradingsymbol: str = ""
    token: int | None = None

    @property
    def status(self) -> str:
        if self.symbol == "(stopped)":
            return "STOPPED"
        if self.errors and self.token is None:
            return "MISSING"           # not in today's instruments list (delisted / renamed / merged)
        if self.errors:
            return "ERRORS"
        return "OK" if self.rows else "EMPTY"


def fetch_chunk(kite, token: int, a: date, b: date, limiter: RateLimiter,
                sleep=time.sleep, max_retries: int = MAX_RETRIES) -> list[dict]:
    frm = f"{a:%Y-%m-%d} 00:00:00"
    to = f"{b:%Y-%m-%d} 23:59:59"
    attempt = 0
    while True:
        limiter.wait()
        try:
            return kite.historical_data(token, frm, to, INTERVAL, continuous=False, oi=False) or []
        except Exception as e:  # classify by name so this file runs without kiteconnect
            name = type(e).__name__
            msg = scrub(e)
            if name in FATAL_ERRORS or "permission" in msg.lower() or "api_key" in msg.lower():
                raise FatalDownloadError(f"{name}: {msg}") from None
            attempt += 1
            code = getattr(e, "code", None)
            retryable = (name in RETRY_ERRORS or code in (429, 500, 502, 503, 504)
                         or "too many" in msg.lower() or "429" in msg)
            if not retryable or attempt > max_retries:
                raise RuntimeError(f"{name}: {msg}") from None
            backoff = min(30.0, 1.0 * 2 ** (attempt - 1))
            if code == 429 or "too many" in msg.lower() or "429" in msg:
                backoff = max(backoff, 2.0)
            print(f"      retry {attempt}/{max_retries} in {backoff:.0f}s ({name}: {msg[:80]})")
            sleep(backoff)


def download_symbol(kite, symbol: str, token: int, chunks: list[tuple[date, date]],
                    limiter: RateLimiter, today: date, sleep=time.sleep) -> SymbolResult:
    res = SymbolResult(symbol, chunks_total=len(chunks))
    for a, b in chunks:
        p = part_path(symbol, a, b)
        if p.exists():
            res.chunks_done += 1
            res.chunks_cached += 1
            continue
        try:
            candles = fetch_chunk(kite, token, a, b, limiter, sleep=sleep)
        except FatalDownloadError:
            raise
        except Exception as e:
            res.errors.append(f"{a}..{b}: {scrub(e)}")
            print(f"      chunk {a}..{b} FAILED: {scrub(e)[:120]}")
            continue
        rows = candle_rows(candles)
        if b >= today:
            # Chunk includes today or the future: keep the data but don't mark it final,
            # so the next run fetches it again.
            write_csv_atomic(p.with_suffix(".partial"), CSV_HEADER, rows)
        else:
            write_csv_atomic(p, CSV_HEADER, rows)
            stale = p.with_suffix(".partial")
            if stale.exists():
                stale.unlink()
        res.chunks_done += 1
    merge_symbol(symbol, res)
    return res


def merge_symbol(symbol: str, res: SymbolResult) -> None:
    d = PARTS_DIR / file_name_for(symbol)
    if not d.exists():
        return
    by_ts: dict[str, list] = {}
    for f in sorted(list(d.glob("*.csv")) + list(d.glob("*.partial"))):
        with open(f, newline="", encoding="utf-8") as fh:
            r = csv.reader(fh)
            next(r, None)
            for row in r:
                if row:
                    by_ts[row[0]] = row
    rows = [by_ts[k] for k in sorted(by_ts)]
    if rows:
        write_csv_atomic(OUT_DIR / f"{file_name_for(symbol)}.csv", CSV_HEADER, rows)
        res.rows, res.first, res.last = len(rows), rows[0][0], rows[-1][0]


def write_log(results: list[SymbolResult]) -> Path:
    path = OUT_DIR / LOG_NAME
    write_csv_atomic(path, ["symbol", "kite_tradingsymbol", "instrument_token", "status", "chunks", "rows",
                            "first", "last", "errors"], [
        [r.symbol, r.tradingsymbol, r.token if r.token is not None else "", r.status,
         f"{r.chunks_done}/{r.chunks_total}", r.rows, r.first, r.last, " | ".join(r.errors)] for r in results])
    return path


def estimate_minutes(n_symbols: int, n_chunks: int, per_call_s: float = MIN_GAP_S) -> float:
    return n_symbols * n_chunks * per_call_s / 60.0


# ----------------------------------------------------------------- login (interactive)
def read_secret(env_name: str, prompt: str) -> str:
    v = os.environ.get(env_name, "").strip()
    if not v:
        v = getpass.getpass(prompt).strip()
    if not v:
        sys.exit(f"No value given for {env_name}. Stopping.")
    remember_secret(v)
    return v


def extract_request_token(pasted: str) -> str:
    pasted = pasted.strip()
    if "request_token=" in pasted:
        q = parse_qs(urlparse(pasted).query)
        vals = q.get("request_token") or []
        if not vals:  # tolerate a pasted query string without a scheme
            vals = parse_qs(pasted.split("?", 1)[-1]).get("request_token") or []
        return vals[0].strip() if vals else ""
    return pasted


def login(open_browser: bool = True):
    try:
        from kiteconnect import KiteConnect
    except ImportError:
        sys.exit("kiteconnect is not installed. Run:  pip install kiteconnect pandas")
    api_key = read_secret("KITE_API_KEY", "Kite API key (hidden): ")
    api_secret = read_secret("KITE_API_SECRET", "Kite API secret (hidden): ")
    kite = KiteConnect(api_key=api_key)
    url = kite.login_url()
    print("\nStep 1. Log in to Kite in your browser. If it doesn't open by itself, copy this link:")
    print("        " + url)
    if open_browser:
        try:
            webbrowser.open(url)
        except Exception:
            pass
    print("Step 2. After logging in, the browser goes to your redirect URL (the page may say")
    print("        it can't be reached; that's fine). Copy the WHOLE address from the address bar.")
    pasted = getpass.getpass("Step 3. Paste it here and press Enter (hidden): ")
    request_token = extract_request_token(pasted)
    del pasted
    if not request_token:
        sys.exit("Couldn't find a request_token in what was pasted. Run the script again.")
    remember_secret(request_token)
    try:
        session = kite.generate_session(request_token, api_secret=api_secret)
    except Exception as e:
        sys.exit(f"Login failed ({type(e).__name__}: {scrub(e)}). The request token is single-use "
                 "and expires within minutes; run the script again and paste a fresh one.")
    access_token = session["access_token"]
    remember_secret(access_token)
    kite.set_access_token(access_token)
    del session, request_token, api_secret, access_token
    print("Logged in. (Nothing about your login is saved to disk.)\n")
    return kite


# ----------------------------------------------------------------- main
def parse_args(argv=None):
    ap = argparse.ArgumentParser(description="Download Kite DAILY candles to ./kite_daily/")
    ap.add_argument("--from", dest="frm", default=DEFAULT_FROM, help="start date YYYY-MM-DD")
    ap.add_argument("--to", dest="to", default=DEFAULT_TO, help="end date YYYY-MM-DD (inclusive)")
    ap.add_argument("--symbols", default=str(HERE / "symbols_daily.txt"), help="symbol list file")
    ap.add_argument("--plan", action="store_true", help="print the plan and exit (no login)")
    ap.add_argument("--no-browser", action="store_true", help="don't open the login page")
    ap.add_argument("--keep-session", action="store_true",
                    help="don't log the API session out at the end")
    return ap.parse_args(argv)


def run(kite, symbols, chunks, today, limiter=None, sleep=time.sleep) -> list[SymbolResult]:
    limiter = limiter or RateLimiter()
    print("Looking up instrument tokens (kite.instruments('NSE')) ...")
    tokens, missing = resolve_tokens(kite.instruments("NSE"), symbols)
    results: list[SymbolResult] = []
    for s in missing:
        r = SymbolResult(s, chunks_total=len(chunks), errors=["symbol not found in kite.instruments('NSE')"])
        results.append(r)
        print(f"  !! {s}: not found in Kite's NSE instrument list (delisted/renamed/merged?); logged as MISSING")
    order = [s for s in symbols if s in tokens]
    try:
        for i, s in enumerate(order, 1):
            info = tokens[s]
            note = f" (as {info['tradingsymbol']})" if info["tradingsymbol"] != s else ""
            print(f"[{i}/{len(order)}] {s}{note}")
            r = download_symbol(kite, s, info["token"], chunks, limiter, today, sleep=sleep)
            r.tradingsymbol, r.token = info["tradingsymbol"], info["token"]
            cached = f", {r.chunks_cached} from cache" if r.chunks_cached else ""
            print(f"      {r.rows:,} rows  {r.first[:10]} .. {r.last[:10]}  "
                  f"chunks {r.chunks_done}/{r.chunks_total}{cached}"
                  + (f"  ERRORS: {len(r.errors)}" if r.errors else ""))
            results.append(r)
    except FatalDownloadError as e:
        print(f"\nSTOPPED: {e}")
        print("This usually means the login expired (tokens end around 6 AM the next day) or the app "
              "doesn't include historical data. Fix that and run again; finished chunks are kept.")
        results.append(SymbolResult("(stopped)", errors=[str(e)]))
    return results


def main(argv=None) -> int:
    args = parse_args(argv)
    start = datetime.strptime(args.frm, "%Y-%m-%d").date()
    end = datetime.strptime(args.to, "%Y-%m-%d").date()
    symbols = read_symbols(Path(args.symbols))
    chunks = make_chunks(start, end)
    est = estimate_minutes(len(symbols), len(chunks))
    print(f"Window {start} .. {end}: {len(symbols)} symbols x {len(chunks)} chunks "
          f"= {len(symbols) * len(chunks)} requests.")
    print(f"Estimated time: about {est:.1f} min of rate-limit waiting, typically "
          f"{est * 2:.0f}-{est * 3.5:.0f} min in practice. Re-runs skip finished chunks.")
    if args.plan:
        for s in symbols:
            print("  " + s)
        return 0

    OUT_DIR.mkdir(exist_ok=True)
    PARTS_DIR.mkdir(exist_ok=True)
    kite = login(open_browser=not args.no_browser)
    t0 = time.time()
    try:
        results = run(kite, symbols, chunks, date.today())
    finally:
        if not args.keep_session:
            try:
                kite.invalidate_access_token()
                print("API session logged out.")
            except Exception:
                pass
        _SECRETS.clear()
    log_path = write_log(results)

    ok = [r for r in results if r.rows and not r.errors]
    bad = [r for r in results if r.errors]
    total_rows = sum(r.rows for r in results)
    print("\n================ SUMMARY ================")
    print(f"Symbols with complete data : {len(ok)} of {len(symbols)}")
    print(f"Total daily rows           : {total_rows:,}")
    print(f"Time taken                 : {(time.time() - t0) / 60:.1f} min")
    missing = [r.symbol for r in results if r.status == "MISSING"]
    empty = [r.symbol for r in results if r.status == "EMPTY"]
    if missing:
        print(f"Not in Kite's instrument list today ({len(missing)}; expected for delisted/renamed/merged names): "
              + ", ".join(missing))
    if empty:
        print(f"Resolved but no candles returned ({len(empty)}): " + ", ".join(empty))
    bad = [r for r in bad if r.status == "ERRORS"]
    if bad:
        print("Problems (details in the log):")
        for r in bad:
            print(f"  - {r.symbol}: {len(r.errors)} error(s); {scrub(r.errors[0])[:100]}")
        print("Run the same command again to retry just the missing pieces.")
    print(f"Log: {log_path}")
    print("\nWhen you're happy, make the zip (it contains only price data and the log):")
    print("    zip -r kite_daily.zip kite_daily")
    return 0 if not bad else 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("\nInterrupted. Run the same command again to resume; finished chunks are kept.")
        sys.exit(130)
