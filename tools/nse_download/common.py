#!/usr/bin/env python3
"""Shared helpers for the automatic NSE daily bhavcopy downloader and adjuster."""
from __future__ import annotations

import csv
import io
import zipfile
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Set, Tuple

# UDiFF bhavcopy cutover: old format through 2024-07-05, UDiFF from 2024-07-08.
UDIFF_START_DATE = date(2024, 7, 8)

# NSE ind_close_all daily CSVs are available starting March 2012.
IND_CLOSE_ALL_START_DATE = date(2012, 3, 1)

# Canonical rename map: old NSE symbol -> current canonical symbol (matches
# research/swing/tools/build_membership.py so one listed company keeps one series).
RENAME_MAP: Dict[str, str] = {
    "SESAGOA": "VEDL",
    "SSLT": "VEDL",
    "UNIPHOS": "UPL",
    "CADILAHC": "ZYDUSLIFE",
    "MOTHERSUMI": "MOTHERSON",
    "LTI": "LTM",
    "LTIM": "LTM",
    "MCDOWELL-N": "UNITDSPR",
    "INFRATEL": "INDUSTOWER",
    "TATAGLOBAL": "TATACONSUM",
    "SRTRANSFIN": "SHRIRAMFIN",
    "ZOMATO": "ETERNAL",
    "TATAMOTORS": "TMPV",
    "IBULHSGFIN": "SAMMAANCAP",
    "L&TFH": "LTF",
    "ADANITRANS": "ADANIENSOL",
    "CROMPGREAV": "CGPOWER",
    "AVENTIS": "SANOFI",
    "KPIT": "BSOFT",
    "GMRINFRA": "GMRAIRPORT",
    "ICICIPRULI": "ICICILIFE",
    "MUNDRAPORT": "ADANIPORTS",
    "HEROHONDA": "HEROMOTOCO",
    "INFOSYSTCH": "INFY",
}

# Explicit manual corporate actions for ETFs / instruments whose NSE equity
# corporate-actions endpoint returns 0 rows.
# Verified directly from raw NSE bhavcopies:
#   2019-12-18 NIFTYBEES close = 1292.54
#   2019-12-19 NIFTYBEES open = 129.20, close = 130.20 (10:1 split)
MANUAL_ACTIONS: Dict[str, List[dict]] = {
    "NIFTYBEES": [
        {
            "symbol": "NIFTYBEES",
            "ex_date": "2019-12-19",
            "kind": "split",
            "factor": 0.1,
            "subject": "Manual ETF 10:1 unit split (verified from NSE bhavcopies 2019-12-18/19)",
        }
    ]
}

# Index names used by NSE in ind_close_all CSVs across 2012-2026 for Nifty 50.
NIFTY50_INDEX_NAMES: Set[str] = {
    "nifty 50",
    "cnx nifty",
    "s&p cnx nifty",
}


def repo_root() -> Path:
    return Path(__file__).resolve().parents[2]


def default_membership_path() -> Path:
    return repo_root() / "research" / "swing" / "membership_nifty100.csv"


@dataclass(frozen=True)
class MembershipStint:
    index: str
    symbol: str
    pr_symbol: str
    in_date: date
    out_date: Optional[date]
    note: str


def parse_membership_date(raw: str, is_in: bool) -> Optional[date]:
    s = (raw or "").strip()
    if not s:
        return None
    if s.startswith("<="):
        s = s[2:].strip()
    return date.fromisoformat(s)


def load_membership(path: Optional[Path] = None) -> List[MembershipStint]:
    p = path or default_membership_path()
    stints: List[MembershipStint] = []
    with open(p, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            in_d = parse_membership_date(row["in_date"], is_in=True)
            assert in_d is not None, f"Missing in_date in {row}"
            out_d = parse_membership_date(row.get("out_date", ""), is_in=False)
            stints.append(
                MembershipStint(
                    index=row["index"].strip(),
                    symbol=row["symbol"].strip(),
                    pr_symbol=row.get("pr_symbol", "").strip(),
                    in_date=in_d,
                    out_date=out_d,
                    note=row.get("note", "").strip(),
                )
            )
    return stints


def build_symbol_maps(
    stints: Iterable[MembershipStint],
) -> Tuple[Set[str], Dict[str, str], Dict[str, Set[str]], Set[str]]:
    """Return (canonical_symbols, alias_to_canonical, canonical_to_aliases, delisted_symbols)."""
    canonical: Set[str] = set()
    alias_to_canon: Dict[str, str] = dict(RENAME_MAP)
    canon_to_aliases: Dict[str, Set[str]] = {}
    delisted: Set[str] = set()

    for s in stints:
        canonical.add(s.symbol)
        canon_to_aliases.setdefault(s.symbol, set()).add(s.symbol)
        pr = s.pr_symbol
        if pr and not pr.lower().startswith("anchor list"):
            alias_to_canon.setdefault(pr, s.symbol)
            canon_to_aliases[s.symbol].add(pr)
        if any(k in s.note.lower() for k in ("missing", "delist", "merged", "suspended", "insolvency", "cancelled")):
            delisted.add(s.symbol)

    for old, new in RENAME_MAP.items():
        if new in canonical:
            canon_to_aliases.setdefault(new, set()).add(old)

    return canonical, alias_to_canon, canon_to_aliases, delisted


def bhavcopy_url(d: date) -> str:
    """Return the official nsearchives URL for the equity bhavcopy on date d."""
    if d >= UDIFF_START_DATE:
        return (
            "https://nsearchives.nseindia.com/content/cm/"
            f"BhavCopy_NSE_CM_0_0_0_{d.strftime('%Y%m%d')}_F_0000.csv.zip"
        )
    mon = d.strftime("%b").upper()
    dd = d.strftime("%d")
    yyyy = d.strftime("%Y")
    return (
        f"https://nsearchives.nseindia.com/content/historical/EQUITIES/"
        f"{yyyy}/{mon}/cm{dd}{mon}{yyyy}bhav.csv.zip"
    )


def ind_close_all_url(d: date) -> str:
    """Return the official nsearchives URL for the daily index close CSV on date d."""
    return (
        "https://nsearchives.nseindia.com/content/indices/"
        f"ind_close_all_{d.strftime('%d%m%Y')}.csv"
    )


def parse_bhavcopy_zip(
    zip_bytes: bytes,
    trade_date: date,
    series_filter: Optional[Set[str]] = None,
) -> List[dict]:
    """Parse either an old-format or UDiFF-format NSE bhavcopy zip into uniform dicts.

    Each returned dict has keys:
      date, raw_symbol, series, open, high, low, close, prev_close, volume, isin
    """
    allowed = series_filter if series_filter is not None else {"EQ"}
    out: List[dict] = []
    with zipfile.ZipFile(io.BytesIO(zip_bytes)) as zf:
        csv_names = [n for n in zf.namelist() if n.lower().endswith(".csv")]
        if not csv_names:
            return out
        with zf.open(csv_names[0]) as raw:
            reader = csv.DictReader(io.TextIOWrapper(raw, encoding="utf-8-sig"))
            fieldnames = [f.strip() for f in (reader.fieldnames or [])]
            is_udiff = "TckrSymb" in fieldnames

            for row in reader:
                if is_udiff:
                    sym = (row.get("TckrSymb") or "").strip()
                    srs = (row.get("SctySrs") or "").strip()
                    if allowed and srs not in allowed:
                        continue
                    o, h, l, c = row.get("OpnPric"), row.get("HghPric"), row.get("LwPric"), row.get("ClsPric")
                    pc = row.get("PrvsClsgPric")
                    vol = row.get("TtlTradgVol")
                    isin = (row.get("ISIN") or "").strip()
                else:
                    sym = (row.get("SYMBOL") or "").strip()
                    srs = (row.get("SERIES") or "").strip()
                    if allowed and srs not in allowed:
                        continue
                    o, h, l, c = row.get("OPEN"), row.get("HIGH"), row.get("LOW"), row.get("CLOSE")
                    pc = row.get("PREVCLOSE")
                    vol = row.get("TOTTRDQTY")
                    isin = (row.get("ISIN") or "").strip()

                if not sym:
                    continue
                try:
                    out.append(
                        {
                            "date": trade_date.isoformat(),
                            "raw_symbol": sym,
                            "series": srs,
                            "open": float(o),
                            "high": float(h),
                            "low": float(l),
                            "close": float(c),
                            "prev_close": float(pc) if pc not in (None, "", "-") else None,
                            "volume": int(float(vol)) if vol not in (None, "", "-") else 0,
                            "isin": isin,
                        }
                    )
                except (TypeError, ValueError):
                    continue
    return out


def parse_ind_close_all_csv(csv_text: str, trade_date: date) -> Optional[dict]:
    """Extract the Nifty 50 daily OHLCV row from an NSE ind_close_all CSV."""
    reader = csv.DictReader(io.StringIO(csv_text))
    for row in reader:
        name = (row.get("Index Name") or "").strip().lower()
        if name not in NIFTY50_INDEX_NAMES:
            continue
        def _f(key: str) -> Optional[float]:
            v = (row.get(key) or "").strip()
            if not v or v == "-":
                return None
            return float(v)

        o = _f("Open Index Value")
        h = _f("High Index Value")
        l = _f("Low Index Value")
        c = _f("Closing Index Value")
        if c is None:
            return None
        vol_v = _f("Volume")
        return {
            "date": trade_date.isoformat(),
            "open": o if o is not None else c,
            "high": h if h is not None else c,
            "low": l if l is not None else c,
            "close": c,
            "volume": int(vol_v) if vol_v is not None else 0,
            "source": "nse_ind_close_all",
        }
    return None


def parse_nse_date(raw: str) -> Optional[date]:
    """Parse NSE corporate-action date strings such as '26-Nov-2009' or '2024-10-28'."""
    s = (raw or "").strip()
    if not s or s == "-":
        return None
    for fmt in ("%d-%b-%Y", "%d-%B-%Y", "%Y-%m-%d", "%d/%m/%Y"):
        try:
            return datetime.strptime(s, fmt).date()
        except ValueError:
            continue
    return None
