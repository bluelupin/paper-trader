#!/usr/bin/env python3
"""Adjust raw NSE bhavcopies for splits, bonuses, renames, and demergers, and validate.

Outputs under <in_dir>/adjusted/ and <in_dir>/reports/:
  - adjusted/<SYMBOL>.csv          : split/bonus/(demerger)-adjusted OHLCV per canonical symbol
  - adjusted/NIFTY50.csv           : combined Nifty 50 index (NSE ind_close_all 2012+ / Yahoo ^NSEI 2009-2011)
  - reports/actions_parsed.csv     : every parsed split, bonus, demerger, rights action
  - reports/demergers_report.csv   : explicit demerger log (Yahoo-derived factor or flagged unadjusted)
  - reports/missing_member_days.csv: Nifty 100 survivorship / missing member-day audit
  - reports/yahoo_crosscheck.csv   : adjusted NSE close vs Yahoo Finance Close (auto_adjust=False)
  - reports/validation_summary.json: compact summary of all checks
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from collections import defaultdict
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple

from rights_exclusion import (
    build_rights_exclusions,
    load_current_face_values,
    write_rights_exclusion,
    write_signal_exclusion,
)
from common import (
    MANUAL_ACTIONS,
    build_symbol_maps,
    default_membership_path,
    load_membership,
    parse_bhavcopy_zip,
    parse_ind_close_all_csv,
    parse_nse_date,
)

# Also accepts NSE's abbreviated wording, e.g. "Fv Splt Frm Rs 10 To Re 1",
# "Fv Rs10tors5", and "From Rs 10/- Per To Rs 2/- Per Share" (found in the full backfill audit).
SPLIT_RE = re.compile(
    r"(?:from|frm)?\s*r[se]\.?\s*(\d+(?:\.\d+)?)\s*(?:/-)?\s*(?:per\s+share|per)?\s*(?:each\s*)?to\s*r[se]\.?\s*(\d+(?:\.\d+)?)",
    re.IGNORECASE,
)
SPLIT_WORDS = ("split", "splt", "sub-div", "subdiv", "sub div", "consol", "face value", "fv ")
# Allows "Bonus-1:1", "Bonus - 1:2" and the abbreviation "Bon 5:1". Bonus debentures /
# preference shares ("Bonus Debentures 6:1", "Bonus Preference Shares 21:1") do not match.
BONUS_RE = re.compile(r"\bbon(?:us)?\s*(?:issue\s*)?(?:of\s*)?[-\s]*(\d+)\s*:\s*(\d+)", re.IGNORECASE)
DEMERGER_RE = re.compile(r"\b(de[\s-]?merg\w*|spin[\s-]?off|scheme\s+of\s+arrangement|hiving\s+off)\b", re.IGNORECASE)
RIGHTS_RE = re.compile(r"\brights\b", re.IGNORECASE)


@dataclass
class ParsedAction:
    symbol: str
    ex_date: date
    kind: str  # "split", "bonus", "demerger", "rights"
    factor: Optional[float]
    subject: str
    source: str  # "nse_api", "manual", "yahoo_derived"
    status: str = "applied"  # "applied", "flagged_unadjusted", "info_only"
    note: str = ""


def parse_action_subject(symbol: str, ex_date: date, subject: str, source: str = "nse_api") -> List[ParsedAction]:
    """Parse an NSE corporate action subject string into zero or more structured actions."""
    subj = (subject or "").strip()
    if not subj:
        return []
    out: List[ParsedAction] = []

    m_split = SPLIT_RE.search(subj)
    if m_split and any(k in subj.lower() for k in SPLIT_WORDS):
        old_fv = float(m_split.group(1))
        new_fv = float(m_split.group(2))
        if old_fv > 0 and new_fv > 0 and old_fv != new_fv:
            out.append(
                ParsedAction(
                    symbol=symbol,
                    ex_date=ex_date,
                    kind="split",
                    factor=new_fv / old_fv,
                    subject=subj,
                    source=source,
                    status="applied",
                )
            )

    m_bonus = BONUS_RE.search(subj)
    if m_bonus:
        a = int(m_bonus.group(1))
        b = int(m_bonus.group(2))
        if a > 0 and b > 0:
            out.append(
                ParsedAction(
                    symbol=symbol,
                    ex_date=ex_date,
                    kind="bonus",
                    factor=b / (a + b),
                    subject=subj,
                    source=source,
                    status="applied",
                )
            )

    if DEMERGER_RE.search(subj):
        out.append(
            ParsedAction(
                symbol=symbol,
                ex_date=ex_date,
                kind="demerger",
                factor=None,
                subject=subj,
                source=source,
                status="flagged_unadjusted",
                note="NSE corporate actions omit demerger price ratio",
            )
        )

    if RIGHTS_RE.search(subj) and not out:
        out.append(
            ParsedAction(
                symbol=symbol,
                ex_date=ex_date,
                kind="rights",
                factor=None,
                subject=subj,
                source=source,
                status="info_only",
                note="Rights issue logged for audit; not auto-adjusted",
            )
        )

    return out


PRICE_ACTION_WORDS = re.compile(
    r"\b(bonus|bon\s*\d|split|splt|fv\s*splt|fv\s*r[se]|sub-?div\w*|consolidat\w*|de[\s-]?merg\w*|spin[\s-]?off|scheme\s+of\s+arrangement|"
    r"amalgamat\w*|merger|reduction\s+of\s+capital|capital\s+reduction|rights)\b",
    re.IGNORECASE,
)

# Filled by load_corporate_actions: every NSE action row, with how it was classified.
ACTION_ROWS: List[dict] = []


def classify_action_row(symbol: str, ex_date: Optional[date], subject: str) -> str:
    """Classify one NSE corporate-action row for the audit.

    parsed            - produced a split/bonus/demerger/rights action
    no_price_effect   - dividend / AGM / buyback etc. (no share-count change)
    unparsed          - mentions a price-affecting event but the parser produced nothing
    bad_ex_date       - ex-date missing or unreadable
    """
    if ex_date is None:
        return "bad_ex_date"
    if parse_action_subject(symbol, ex_date, subject):
        return "parsed"
    if PRICE_ACTION_WORDS.search(subject or ""):
        return "unparsed"
    return "no_price_effect"


def load_corporate_actions(ca_dir: Path) -> Dict[str, List[ParsedAction]]:
    actions_by_sym: Dict[str, List[ParsedAction]] = defaultdict(list)
    ACTION_ROWS.clear()

    if ca_dir.exists():
        for p in sorted(ca_dir.glob("*.json")):
            rec = json.loads(p.read_text(encoding="utf-8"))
            sym = rec.get("canonical_symbol") or p.stem
            seen = set()
            seen_rows = set()
            for item in rec.get("actions", []):
                ex_d = parse_nse_date(item.get("exDate", ""))
                subj_raw = (item.get("subject") or "").strip()
                row_key = (item.get("exDate", ""), subj_raw)
                if row_key not in seen_rows:
                    seen_rows.add(row_key)
                    ACTION_ROWS.append({
                        "symbol": sym,
                        "queried_symbol": rec.get("queried_symbol", sym),
                        "ex_date": ex_d.isoformat() if ex_d else (item.get("exDate", "") or ""),
                        "subject": subj_raw,
                        "classification": classify_action_row(sym, ex_d, subj_raw),
                    })
                if ex_d is None:
                    continue
                subj = (item.get("subject") or "").strip()
                parsed = parse_action_subject(sym, ex_d, subj, source="nse_api")
                for act in parsed:
                    key = (act.symbol, act.ex_date, act.kind, round(act.factor, 8) if act.factor else None)
                    if key not in seen:
                        seen.add(key)
                        actions_by_sym[sym].append(act)

    # Inject explicit manual actions (e.g., NIFTYBEES 2019-12-19 10:1 split)
    for sym, items in MANUAL_ACTIONS.items():
        for item in items:
            actions_by_sym[sym].append(
                ParsedAction(
                    symbol=sym,
                    ex_date=date.fromisoformat(item["ex_date"]),
                    kind=item["kind"],
                    factor=float(item["factor"]),
                    subject=item["subject"],
                    source="manual",
                    status="applied",
                )
            )

    for sym in actions_by_sym:
        actions_by_sym[sym].sort(key=lambda a: (a.ex_date, a.kind))
    return actions_by_sym


def derive_demerger_factors_from_yahoo(
    actions_by_sym: Dict[str, List[ParsedAction]],
    raw_bars_by_sym: Dict[str, Dict[date, dict]],
    delisted_syms: Set[str],
) -> None:
    """For each demerger action, attempt to derive the price adjustment factor using
    Yahoo Finance Close (auto_adjust=False) across the ex-date vs NSE raw closes:

      demerger_factor = (yf_close(d_pre) / yf_close(d_ex)) / (nse_raw(d_pre) / nse_raw(d_ex))

    Because Yahoo Close (auto_adjust=False) adjusts for splits/bonuses/demergers (and
    not dividends), the market return between d_pre and d_ex and any later splits/bonuses
    cancel out exactly. If d_pre/d_ex are missing locally or Yahoo has no data, the
    demerger stays 'flagged_unadjusted' with an explicit note.
    """
    import yfinance as yf

    for sym, acts in actions_by_sym.items():
        demergers = [a for a in acts if a.kind == "demerger"]
        if not demergers:
            continue
        bars = raw_bars_by_sym.get(sym, {})
        avail_dates = sorted(bars.keys())

        for act in demergers:
            if sym in delisted_syms:
                act.note = "Delisted symbol: Yahoo unavailable; left unadjusted and flagged"
                continue
            pre_candidates = [d for d in avail_dates if act.ex_date - timedelta(days=7) <= d < act.ex_date]
            ex_candidates = [d for d in avail_dates if act.ex_date <= d <= act.ex_date + timedelta(days=7)]
            if not pre_candidates or not ex_candidates:
                act.note = "Adjacent pre/ex NSE bhavcopy dates not in local dataset; left unadjusted and flagged"
                continue
            d_pre = pre_candidates[-1]
            d_ex = ex_candidates[0]
            nse_pre = bars[d_pre]["close"]
            nse_ex = bars[d_ex]["close"]
            if nse_pre <= 0 or nse_ex <= 0:
                act.note = "Non-positive NSE raw close; left unadjusted and flagged"
                continue

            try:
                df = yf.download(
                    f"{sym}.NS",
                    start=(d_pre - timedelta(days=2)).isoformat(),
                    end=(d_ex + timedelta(days=3)).isoformat(),
                    auto_adjust=False,
                    progress=False,
                )
                if df is None or df.empty:
                    act.note = "Yahoo returned empty dataframe around ex-date; left unadjusted and flagged"
                    continue
                if hasattr(df.columns, "levels"):
                    df.columns = [c[0] for c in df.columns]
                yf_map = {idx.date(): float(r["Close"]) for idx, r in df.iterrows() if r["Close"] == r["Close"]}
                if d_pre not in yf_map or d_ex not in yf_map:
                    act.note = f"Yahoo missing {d_pre} or {d_ex}; left unadjusted and flagged"
                    continue
                yf_pre, yf_ex = yf_map[d_pre], yf_map[d_ex]
                if yf_pre <= 0 or yf_ex <= 0:
                    act.note = "Non-positive Yahoo close; left unadjusted and flagged"
                    continue
                factor = (yf_pre / yf_ex) / (nse_pre / nse_ex)
                if not (0.05 <= factor <= 1.05):
                    act.note = f"Derived Yahoo factor {factor:.6f} outside plausible (0.05, 1.05]; flagged for review"
                    continue
                act.factor = factor
                act.source = "yahoo_derived"
                act.status = "applied"
                act.note = f"Derived from Yahoo {sym}.NS across {d_pre}->{d_ex} (NSE {nse_pre}->{nse_ex}, YF {yf_pre:.2f}->{yf_ex:.2f})"
            except Exception as exc:
                act.note = f"Yahoo lookup failed ({exc}); left unadjusted and flagged"


def flag_demergers_yahoo_did_not_adjust(
    actions_by_sym: Dict[str, List[ParsedAction]],
    raw_bars_by_sym: Dict[str, Dict[date, dict]],
    drop_threshold: float = 0.10,
) -> None:
    """A Yahoo-derived factor of ~1.0 means Yahoo's Close has the same ex-date drop as NSE,
    i.e. Yahoo did not adjust that demerger, so the adjusted series keeps the price cliff.
    Mark such demergers 'flagged_unadjusted' when the raw close fell by more than
    drop_threshold from the previous traded close to the ex-date close, so the
    +/-5 trading-day signal exclusion (review 2026-12-23 gate 3) covers them.
    """
    for sym, acts in actions_by_sym.items():
        bars = raw_bars_by_sym.get(sym, {})
        dates = sorted(bars)
        for act in acts:
            if act.kind != "demerger" or act.status != "applied" or act.factor is None:
                continue
            if abs(act.factor - 1.0) > 0.005:
                continue
            pre = [d for d in dates if d < act.ex_date]
            ex = [d for d in dates if d >= act.ex_date]
            if not pre or not ex:
                continue
            c_pre, c_ex = bars[pre[-1]]["close"], bars[ex[0]]["close"]
            if c_pre <= 0:
                continue
            chg = c_ex / c_pre - 1.0
            if chg < -drop_threshold:
                act.status = "flagged_unadjusted"
                act.note = (
                    f"Yahoo-derived factor {act.factor:.6f}: Yahoo Close fell like NSE "
                    f"({pre[-1]} {c_pre} -> {ex[0]} {c_ex}, {chg * 100:.1f}%), so Yahoo did not adjust "
                    f"this demerger; price cliff remains, flagged unadjusted"
                )


def write_action_rows_report(rep_dir: Path) -> dict:
    """Write every NSE corporate-action row with its classification (audit gate 3)."""
    with open(rep_dir / "action_rows_classified.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["symbol", "queried_symbol", "ex_date", "subject", "classification"])
        w.writeheader()
        w.writerows(sorted(ACTION_ROWS, key=lambda r: (r["symbol"], r["ex_date"])))
    counts: Dict[str, int] = defaultdict(int)
    for r in ACTION_ROWS:
        counts[r["classification"]] += 1
    return {"rows": len(ACTION_ROWS), **dict(sorted(counts.items()))}


def write_demerger_exclusion(
    demergers: List[ParsedAction],
    dates_loaded: List[date],
    report_path: Path,
    window: int = 5,
) -> dict:
    """Stock-days within +/- `window` TRADING days of an unadjusted demerger ex-date.

    Review 2026-12-23 gate 3: exclude these stock-days from S1-S3 signals.
    Trading days are counted on the downloaded NSE trading calendar. The window is
    [ex_index - window, ex_index + window] inclusive; if the ex-date itself is not a
    trading day in the data, the first trading day on/after it is used as the centre.
    """
    idx = {d: i for i, d in enumerate(dates_loaded)}
    rows = []
    flagged = [a for a in demergers if a.status != "applied"]
    for a in flagged:
        centre = idx.get(a.ex_date)
        if centre is None:
            later = [i for i, d in enumerate(dates_loaded) if d >= a.ex_date]
            centre = later[0] if later else None
        if centre is None:
            continue
        for i in range(max(0, centre - window), min(len(dates_loaded) - 1, centre + window) + 1):
            rows.append({
                "symbol": a.symbol,
                "date": dates_loaded[i].isoformat(),
                "demerger_ex_date": a.ex_date.isoformat(),
                "trading_day_offset": i - centre,
                "demerger_status": a.status,
            })
    with open(report_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["symbol", "date", "demerger_ex_date", "trading_day_offset", "demerger_status"])
        w.writeheader()
        w.writerows(rows)
    return {
        "flagged_unadjusted_demergers": len(flagged),
        "excluded_stock_days": len(rows),
        "window": f"+/-{window} trading days, inclusive",
    }


def compute_adj_factor(bar_date: date, actions: List[ParsedAction]) -> float:
    """Cumulative price multiplier for bar_date from all applied actions with ex_date > bar_date."""
    f = 1.0
    for act in actions:
        if act.status == "applied" and act.factor is not None and act.ex_date > bar_date:
            f *= act.factor
    return f


def load_raw_bhavcopies(
    bhav_dir: Path,
    alias_to_canon: Dict[str, str],
    keep_symbols: Optional[Set[str]] = None,
    series: Optional[Set[str]] = None,
) -> Tuple[List[date], Dict[str, Dict[date, dict]]]:
    """Load all downloaded bhavcopy zips, mapping raw symbols to canonical symbols."""
    bars_by_sym: Dict[str, Dict[date, dict]] = defaultdict(dict)
    dates_loaded: List[date] = []

    if not bhav_dir.exists():
        return dates_loaded, bars_by_sym

    for zp in sorted(bhav_dir.rglob("cm_*.csv.zip")):
        stem = zp.name.replace("cm_", "").replace(".csv.zip", "")
        try:
            d = date.fromisoformat(stem)
        except ValueError:
            continue
        dates_loaded.append(d)
        rows = parse_bhavcopy_zip(zp.read_bytes(), d, series_filter=series or {"EQ"})
        for r in rows:
            canon = alias_to_canon.get(r["raw_symbol"], r["raw_symbol"])
            if keep_symbols is not None and canon not in keep_symbols:
                continue
            if d in bars_by_sym[canon]:
                prev = bars_by_sym[canon][d]
                # Prefer the EQ row over a trade-for-trade (BE/BZ) row on the same day ...
                if prev.get("series") == "EQ" and r["series"] != "EQ":
                    continue
                # ... and, if both old and new symbol appear on the same day, prefer the canonical match
                if not (prev.get("series") != "EQ" and r["series"] == "EQ") and r["raw_symbol"] != canon:
                    continue
            bars_by_sym[canon][d] = r

    dates_loaded.sort()
    return dates_loaded, bars_by_sym


def build_nifty50_series(in_dir: Path, out_adj_dir: Path) -> dict:
    """Combine NSE ind_close_all (2012+) with Yahoo ^NSEI (2009-2011 fallback)."""
    by_date: Dict[str, dict] = {}
    yahoo_path = in_dir / "indices" / "nifty50_yahoo.csv"
    yahoo_count = 0
    if yahoo_path.exists():
        with open(yahoo_path, newline="", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                by_date[r["date"]] = {
                    "date": r["date"],
                    "open": float(r["open"]),
                    "high": float(r["high"]),
                    "low": float(r["low"]),
                    "close": float(r["close"]),
                    "volume": int(float(r["volume"])),
                    "source": "yahoo_nsei",
                }
                yahoo_count += 1

    nse_count = 0
    idx_dir = in_dir / "indices"
    if idx_dir.exists():
        for p in sorted(idx_dir.rglob("ind_close_all_*.csv")):
            stem = p.name.replace("ind_close_all_", "").replace(".csv", "")
            try:
                d = date.fromisoformat(stem)
            except ValueError:
                continue
            parsed = parse_ind_close_all_csv(p.read_text(encoding="utf-8", errors="replace"), d)
            if parsed:
                by_date[parsed["date"]] = parsed
                nse_count += 1

    out_path = out_adj_dir / "NIFTY50.csv"
    with open(out_path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["date", "open", "high", "low", "close", "volume", "source"])
        for dt_iso in sorted(by_date):
            r = by_date[dt_iso]
            w.writerow([r["date"], f"{r['open']:.2f}", f"{r['high']:.2f}", f"{r['low']:.2f}", f"{r['close']:.2f}", r["volume"], r["source"]])

    return {"total_rows": len(by_date), "nse_rows": nse_count, "yahoo_rows_loaded": yahoo_count}


def audit_survivorship(
    dates_loaded: List[date],
    bars_by_sym: Dict[str, Dict[date, dict]],
    stints: list,
    delisted_syms: Set[str],
    report_path: Path,
) -> dict:
    """Count expected vs present vs missing Nifty 100 member stock-days across dates_loaded."""
    expected = 0
    present = 0
    missing_rows = []
    missing_by_sym: Dict[str, int] = defaultdict(int)
    delisted_present = 0

    for d in dates_loaded:
        active: Dict[str, str] = {}
        for s in stints:
            if s.in_date <= d and (s.out_date is None or d <= s.out_date):
                active[s.symbol] = s.index
        for sym, idx_name in sorted(active.items()):
            expected += 1
            if d in bars_by_sym.get(sym, {}):
                present += 1
                if sym in delisted_syms:
                    delisted_present += 1
            else:
                missing_by_sym[sym] += 1
                missing_rows.append(
                    {
                        "date": d.isoformat(),
                        "symbol": sym,
                        "index": idx_name,
                        "is_delisted": sym in delisted_syms,
                    }
                )

    with open(report_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["date", "symbol", "index", "is_delisted"])
        w.writeheader()
        w.writerows(missing_rows)

    return {
        "dates_checked": len(dates_loaded),
        "expected_member_days": expected,
        "present_member_days": present,
        "missing_member_days": len(missing_rows),
        "missing_pct": round((len(missing_rows) / expected * 100.0), 4) if expected else 0.0,
        "delisted_member_days_present": delisted_present,
        "missing_by_symbol": dict(sorted(missing_by_sym.items(), key=lambda kv: (-kv[1], kv[0]))),
    }


def crosscheck_yahoo(
    symbols: List[str],
    adj_by_sym: Dict[str, Dict[date, dict]],
    report_path: Path,
) -> dict:
    """Compare adjusted NSE closes against Yahoo Finance Close (auto_adjust=False)."""
    import yfinance as yf

    rows = []
    per_sym = {}
    all_abs: List[float] = []

    for sym in symbols:
        sym_bars = adj_by_sym.get(sym, {})
        if not sym_bars:
            continue
        d_min = min(sym_bars)
        d_max = max(sym_bars)
        df = yf.download(
            f"{sym}.NS",
            start=(d_min - timedelta(days=2)).isoformat(),
            end=(d_max + timedelta(days=3)).isoformat(),
            auto_adjust=False,
            progress=False,
        )
        if df is None or df.empty:
            per_sym[sym] = {"n_dates": 0, "note": "Yahoo returned empty"}
            continue
        if hasattr(df.columns, "levels"):
            df.columns = [c[0] for c in df.columns]
        yf_map = {idx.date(): float(r["Close"]) for idx, r in df.iterrows() if r["Close"] == r["Close"]}

        abs_diffs = []
        gt_1pct = 0
        for d in sorted(sym_bars):
            if d not in yf_map or yf_map[d] <= 0:
                continue
            nse_c = sym_bars[d]["close"]
            yf_c = yf_map[d]
            diff_pct = (nse_c - yf_c) / yf_c * 100.0
            abs_d = abs(diff_pct)
            abs_diffs.append(abs_d)
            if abs_d > 1.0:
                gt_1pct += 1
            rows.append(
                {
                    "symbol": sym,
                    "date": d.isoformat(),
                    "nse_raw_close": f"{sym_bars[d]['raw_close']:.2f}",
                    "adj_factor": f"{sym_bars[d]['adj_factor']:.6f}",
                    "nse_adj_close": f"{nse_c:.4f}",
                    "yahoo_close": f"{yf_c:.4f}",
                    "diff_pct": f"{diff_pct:+.4f}",
                }
            )
        if abs_diffs:
            abs_diffs_sorted = sorted(abs_diffs)
            med = abs_diffs_sorted[len(abs_diffs_sorted) // 2]
            p99 = abs_diffs_sorted[min(len(abs_diffs_sorted) - 1, int(round(0.99 * (len(abs_diffs_sorted) - 1))))]
            per_sym[sym] = {
                "n_dates": len(abs_diffs),
                "median_abs_diff_pct": round(med, 4),
                "p99_abs_diff_pct": round(p99, 4),
                "max_abs_diff_pct": round(max(abs_diffs), 4),
                "n_gt_1pct": gt_1pct,
            }
            all_abs.extend(abs_diffs)

    with open(report_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(
            f,
            fieldnames=["symbol", "date", "nse_raw_close", "adj_factor", "nse_adj_close", "yahoo_close", "diff_pct"],
        )
        w.writeheader()
        w.writerows(rows)

    if all_abs:
        srt = sorted(all_abs)
        per_sym["_ALL"] = {
            "symbols_compared": sum(1 for k, v in per_sym.items() if v.get("n_dates")),
            "n_dates": len(srt),
            "median_abs_diff_pct": round(srt[len(srt) // 2], 4),
            "p99_abs_diff_pct": round(srt[min(len(srt) - 1, int(round(0.99 * (len(srt) - 1))))], 4),
            "max_abs_diff_pct": round(srt[-1], 4),
            "n_gt_1pct": sum(1 for x in srt if x > 1.0),
        }
    return per_sym


def main() -> int:
    ap = argparse.ArgumentParser(description="Adjust raw NSE bhavcopies and run validation + Yahoo cross-check")
    ap.add_argument("--in", dest="in_dir", default="nse_daily", help="Input directory from nse_download.py")
    ap.add_argument("--membership", default=str(default_membership_path()), help="Path to membership_nifty100.csv")
    ap.add_argument("--no-yahoo-demergers", action="store_true", help="Do not derive demerger factors from Yahoo (flag all)")
    ap.add_argument("--skip-crosscheck", action="store_true", help="Skip Yahoo Finance cross-check")
    ap.add_argument(
        "--crosscheck-symbols",
        default=("RELIANCE,HDFCBANK,INFY,TCS,ICICIBANK,ITC,SBIN,NIFTYBEES,LT,AXISBANK,KOTAKBANK,"
                   "HINDUNILVR,BHARTIARTL,ASIANPAINT,MARUTI,M&M,WIPRO,HCLTECH,SUNPHARMA,TATASTEEL,"
                   "NTPC,ONGC,BAJFINANCE,TITAN,ULTRACEMCO,ADANIENT,JSWSTEEL,POWERGRID,VEDL,DRREDDY"),
        help="Comma-separated active symbols to cross-check against Yahoo",
    )
    args = ap.parse_args()

    in_dir = Path(args.in_dir)
    adj_dir = in_dir / "adjusted"
    rep_dir = in_dir / "reports"
    adj_dir.mkdir(parents=True, exist_ok=True)
    rep_dir.mkdir(parents=True, exist_ok=True)

    stints = load_membership(Path(args.membership))
    canonical_syms, alias_to_canon, _, delisted_syms = build_symbol_maps(stints)
    keep_syms = canonical_syms | {"NIFTYBEES"}

    print(f"Loading raw bhavcopies from {in_dir / 'bhavcopy'}...")
    dates_loaded, raw_bars = load_raw_bhavcopies(in_dir / "bhavcopy", alias_to_canon, keep_symbols=keep_syms)
    # EQ-only view, used for the demerger factor derivation and the Yahoo cross-check so both
    # compare like with like. The price series itself also uses BE/BZ (trade-for-trade) rows
    # on days when a member had no EQ row (see raw_bars_all below).
    raw_bars_eq = raw_bars
    _, raw_bars = load_raw_bhavcopies(
        in_dir / "bhavcopy", alias_to_canon, keep_symbols=keep_syms, series={"EQ", "BE", "BZ"}
    )
    print(f"  loaded {len(dates_loaded)} trading dates, {len(raw_bars)} symbols")

    print(f"Loading corporate actions from {in_dir / 'corp_actions'}...")
    actions_by_sym = load_corporate_actions(in_dir / "corp_actions")

    if not args.no_yahoo_demergers:
        print("Checking demergers against Yahoo Finance...")
        derive_demerger_factors_from_yahoo(actions_by_sym, raw_bars, delisted_syms)

    flag_demergers_yahoo_did_not_adjust(actions_by_sym, raw_bars)

    # Write actions_parsed.csv and demergers_report.csv
    all_actions = [a for sym in sorted(actions_by_sym) for a in actions_by_sym[sym]]
    with open(rep_dir / "actions_parsed.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["symbol", "ex_date", "kind", "factor", "source", "status", "subject", "note"])
        for a in all_actions:
            w.writerow([
                a.symbol,
                a.ex_date.isoformat(),
                a.kind,
                f"{a.factor:.6f}" if a.factor is not None else "",
                a.source,
                a.status,
                a.subject,
                a.note,
            ])

    action_row_stats = write_action_rows_report(rep_dir)

    demergers = [a for a in all_actions if a.kind == "demerger"]
    with open(rep_dir / "demergers_report.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["symbol", "ex_date", "factor", "source", "status", "subject", "note"])
        for a in demergers:
            w.writerow([
                a.symbol,
                a.ex_date.isoformat(),
                f"{a.factor:.6f}" if a.factor is not None else "",
                a.source,
                a.status,
                a.subject,
                a.note,
            ])

    # Apply adjustments and write adjusted/<SYMBOL>.csv
    adj_by_sym: Dict[str, Dict[date, dict]] = defaultdict(dict)
    for sym, date_map in sorted(raw_bars.items()):
        sym_acts = actions_by_sym.get(sym, [])
        out_csv = adj_dir / f"{sym}.csv"
        with open(out_csv, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["date", "open", "high", "low", "close", "volume", "raw_close", "raw_symbol", "adj_factor"])
            for d in sorted(date_map):
                r = date_map[d]
                fac = compute_adj_factor(d, sym_acts)
                adj_row = {
                    "date": d.isoformat(),
                    "open": r["open"] * fac,
                    "high": r["high"] * fac,
                    "low": r["low"] * fac,
                    "close": r["close"] * fac,
                    "volume": int(round(r["volume"] / fac)) if fac > 0 else r["volume"],
                    "raw_close": r["close"],
                    "raw_symbol": r["raw_symbol"],
                    "adj_factor": fac,
                }
                adj_by_sym[sym][d] = adj_row
                w.writerow([
                    adj_row["date"],
                    f"{adj_row['open']:.4f}",
                    f"{adj_row['high']:.4f}",
                    f"{adj_row['low']:.4f}",
                    f"{adj_row['close']:.4f}",
                    adj_row["volume"],
                    f"{adj_row['raw_close']:.2f}",
                    adj_row["raw_symbol"],
                    f"{adj_row['adj_factor']:.6f}",
                ])

    demerger_excl_stats = write_demerger_exclusion(
        demergers, dates_loaded, rep_dir / "demerger_exclusion_stock_days.csv"
    )

    rights_events, rights_rows, rights_excl_stats = build_rights_exclusions(
        actions_by_sym,
        raw_bars,
        dates_loaded,
        stints,
        load_current_face_values(in_dir / "corp_actions"),
    )
    write_rights_exclusion(rights_events, rights_rows, rep_dir)
    rights_excl_stats["combined_exclusion_rows"] = write_signal_exclusion(
        rep_dir / "demerger_exclusion_stock_days.csv",
        rights_rows,
        rep_dir / "signal_exclusion_stock_days.csv",
    )

    nifty_stats = build_nifty50_series(in_dir, adj_dir)
    surv_stats = audit_survivorship(dates_loaded, raw_bars, stints, delisted_syms, rep_dir / "missing_member_days.csv")

    xc_stats = {}
    if not args.skip_crosscheck:
        xc_syms = [s.strip().upper() for s in args.crosscheck_symbols.split(",") if s.strip()]
        print(f"Cross-checking {len(xc_syms)} symbols against Yahoo Finance...")
        xc_stats = crosscheck_yahoo(xc_syms, adj_by_sym, rep_dir / "yahoo_crosscheck.csv")

    summary = {
        "dates_loaded": len(dates_loaded),
        "first_date": dates_loaded[0].isoformat() if dates_loaded else None,
        "last_date": dates_loaded[-1].isoformat() if dates_loaded else None,
        "symbols_adjusted": len(adj_by_sym),
        "actions_total": len(all_actions),
        "demergers_total": len(demergers),
        "demergers_applied": sum(1 for d in demergers if d.status == "applied"),
        "demergers_flagged_unadjusted": sum(1 for d in demergers if d.status != "applied"),
        "action_rows": action_row_stats,
        "demerger_exclusion": demerger_excl_stats,
        "rights_exclusion": rights_excl_stats,
        "nifty50_index": nifty_stats,
        "survivorship": surv_stats,
        "yahoo_crosscheck": xc_stats,
    }
    (rep_dir / "validation_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
