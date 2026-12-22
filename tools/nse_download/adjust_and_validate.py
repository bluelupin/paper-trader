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

from common import (
    MANUAL_ACTIONS,
    build_symbol_maps,
    default_membership_path,
    load_membership,
    parse_bhavcopy_zip,
    parse_ind_close_all_csv,
    parse_nse_date,
)

SPLIT_RE = re.compile(
    r"(?:from\s+)?r[se]\.?\s*(\d+(?:\.\d+)?)\s*(?:/-)?\s*(?:per\s+share)?\s*(?:each\s*)?to\s+r[se]\.?\s*(\d+(?:\.\d+)?)",
    re.IGNORECASE,
)
BONUS_RE = re.compile(r"bonus\s*(?:issue\s*)?(?:of\s*)?(\d+)\s*:\s*(\d+)", re.IGNORECASE)
DEMERGER_RE = re.compile(r"\b(demerg\w*|spin[\s-]?off|scheme\s+of\s+arrangement|hiving\s+off)\b", re.IGNORECASE)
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
    if m_split and any(k in subj.lower() for k in ("split", "sub-div", "subdiv", "consol", "face value")):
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


def load_corporate_actions(ca_dir: Path) -> Dict[str, List[ParsedAction]]:
    actions_by_sym: Dict[str, List[ParsedAction]] = defaultdict(list)

    if ca_dir.exists():
        for p in sorted(ca_dir.glob("*.json")):
            rec = json.loads(p.read_text(encoding="utf-8"))
            sym = rec.get("canonical_symbol") or p.stem
            seen = set()
            for item in rec.get("actions", []):
                ex_d = parse_nse_date(item.get("exDate", ""))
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
        rows = parse_bhavcopy_zip(zp.read_bytes(), d, series_filter={"EQ"})
        for r in rows:
            canon = alias_to_canon.get(r["raw_symbol"], r["raw_symbol"])
            if keep_symbols is not None and canon not in keep_symbols:
                continue
            # If both old and new symbol somehow appear on the same day, prefer exact canonical match
            if d in bars_by_sym[canon] and r["raw_symbol"] != canon:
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
            per_sym[sym] = {
                "n_dates": len(abs_diffs),
                "median_abs_diff_pct": round(med, 4),
                "max_abs_diff_pct": round(max(abs_diffs), 4),
                "n_gt_1pct": gt_1pct,
            }

    with open(report_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(
            f,
            fieldnames=["symbol", "date", "nse_raw_close", "adj_factor", "nse_adj_close", "yahoo_close", "diff_pct"],
        )
        w.writeheader()
        w.writerows(rows)

    return per_sym


def main() -> int:
    ap = argparse.ArgumentParser(description="Adjust raw NSE bhavcopies and run validation + Yahoo cross-check")
    ap.add_argument("--in", dest="in_dir", default="nse_daily", help="Input directory from nse_download.py")
    ap.add_argument("--membership", default=str(default_membership_path()), help="Path to membership_nifty100.csv")
    ap.add_argument("--no-yahoo-demergers", action="store_true", help="Do not derive demerger factors from Yahoo (flag all)")
    ap.add_argument("--skip-crosscheck", action="store_true", help="Skip Yahoo Finance cross-check")
    ap.add_argument(
        "--crosscheck-symbols",
        default="RELIANCE,HDFCBANK,INFY,TCS,ICICIBANK,ITC,SBIN,NIFTYBEES",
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
    print(f"  loaded {len(dates_loaded)} trading dates, {len(raw_bars)} symbols")

    print(f"Loading corporate actions from {in_dir / 'corp_actions'}...")
    actions_by_sym = load_corporate_actions(in_dir / "corp_actions")

    if not args.no_yahoo_demergers:
        print("Checking demergers against Yahoo Finance...")
        derive_demerger_factors_from_yahoo(actions_by_sym, raw_bars, delisted_syms)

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
        "nifty50_index": nifty_stats,
        "survivorship": surv_stats,
        "yahoo_crosscheck": xc_stats,
    }
    (rep_dir / "validation_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
