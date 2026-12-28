#!/usr/bin/env python3
"""Rights-issue signal exclusions for S1-S3.

Review 2026-12-25 item 3: rights issues stay unadjusted. Treat any Nifty 100
rights ex-date where the theoretical ex-rights price is more than 2% below the
previous close like an unadjusted demerger, and exclude +/-5 trading days.
"""
from __future__ import annotations

import csv
import json
import re
from datetime import date
from pathlib import Path
from typing import Dict, List, Optional, Tuple

RIGHTS_RATIO_RE = re.compile(r"(\d+)\s*:\s*(\d+)")
RIGHTS_PREMIUM_RE = re.compile(
    r"prem(?:ium)?\s*(?:of\s*)?rs\.?\s*(\d+(?:\.\d+)?)", re.IGNORECASE
)


def load_current_face_values(ca_dir: Path) -> Dict[str, float]:
    """NSE corporate-action files carry the current face value on each row."""
    out: Dict[str, float] = {}
    if not ca_dir.exists():
        return out
    for path in sorted(ca_dir.glob("*.json")):
        rec = json.loads(path.read_text(encoding="utf-8"))
        sym = rec.get("canonical_symbol") or path.stem
        for item in rec.get("actions", []):
            raw = item.get("faceVal")
            if raw in (None, "", "-"):
                continue
            try:
                out[sym] = float(raw)
            except ValueError:
                continue
    return out


def historical_face_value(symbol_actions, ex_date: date, current_fv: Optional[float]) -> Optional[float]:
    """Face value on the day before ex_date. Reverse splits on or after ex_date.

    The NSE faceVal field is the current face value. A split factor is
    new_fv / old_fv, so the pre-split face value is current / factor.
    """
    if current_fv is None or current_fv <= 0:
        return None
    fv = current_fv
    for act in symbol_actions:
        if act.kind == "split" and act.factor and act.ex_date >= ex_date:
            fv = fv / act.factor
    return fv


def parse_rights_terms(subject: str) -> Optional[List[Tuple[int, int, float]]]:
    """Return [(new_shares, held_shares, premium), ...].

    'Rights 19:67' means 19 new shares for every 67 held. A subject can list
    more than one tranche (TATASTEEL 2018: fully paid and partly paid).
    """
    subj = subject or ""
    ratios = list(RIGHTS_RATIO_RE.finditer(subj))
    premiums = list(RIGHTS_PREMIUM_RE.finditer(subj))
    if not ratios or not premiums:
        return None
    terms: List[Tuple[int, int, float]] = []
    for i, m in enumerate(ratios):
        new_n = int(m.group(1))
        held_n = int(m.group(2))
        if new_n <= 0 or held_n <= 0:
            return None
        if len(ratios) == len(premiums):
            prem = float(premiums[i].group(1))
        else:
            after = [p for p in premiums if p.start() >= m.end()]
            prem = float((after[0] if after else premiums[-1]).group(1))
        terms.append((new_n, held_n, prem))
    if len({h for _, h, _ in terms}) != 1:
        return None
    return terms


def nifty100_member_on(symbol: str, d: date, stints) -> bool:
    for s in stints:
        if s.symbol != symbol:
            continue
        if s.in_date <= d and (s.out_date is None or d <= s.out_date):
            return True
    return False


def rights_theoretical_drop(
    prev_close: float,
    face_value: float,
    terms: List[Tuple[int, int, float]],
) -> Optional[float]:
    """Fractional drop from the previous close to the theoretical ex-rights price.

    Issue price = face value + premium. A partly paid tranche is valued at the
    full issue price. Paying less cash would lower the theoretical price further,
    so this does not understate a drop that is already above 2%.
    """
    if prev_close <= 0 or not terms:
        return None
    held = terms[0][1]
    new_total = sum(n for n, _, _ in terms)
    cash = sum(n * (face_value + prem) for n, _, prem in terms)
    terp = (held * prev_close + cash) / (held + new_total)
    return (prev_close - terp) / prev_close


def build_rights_exclusions(
    actions_by_sym,
    raw_bars_by_sym,
    dates_loaded: List[date],
    stints,
    face_values: Dict[str, float],
    drop_threshold: float = 0.02,
    window: int = 5,
):
    idx = {d: i for i, d in enumerate(dates_loaded)}
    events: List[dict] = []
    rows: List[dict] = []
    for sym, acts in sorted(actions_by_sym.items()):
        bars = raw_bars_by_sym.get(sym, {})
        bar_dates = sorted(bars)
        for act in acts:
            if act.kind != "rights":
                continue
            member = nifty100_member_on(sym, act.ex_date, stints)
            terms = parse_rights_terms(act.subject)
            fv = historical_face_value(acts, act.ex_date, face_values.get(sym))
            pre = [d for d in bar_dates if d < act.ex_date]
            prev_close = bars[pre[-1]]["close"] if pre else None
            drop = None
            if not member:
                reason = "not a Nifty 100 member on the ex-date"
            elif terms is None:
                reason = "rights ratio or premium not parsed"
            elif fv is None:
                reason = "face value unavailable"
            elif prev_close is None:
                reason = "no previous close"
            else:
                drop = rights_theoretical_drop(float(prev_close), fv, terms)
                if drop is None:
                    reason = "theoretical ex-rights price not computed"
                elif drop > drop_threshold:
                    reason = "theoretical ex-rights drop above 2%"
                else:
                    reason = "theoretical ex-rights drop not above 2%"
            exclude = bool(member and drop is not None and drop > drop_threshold)
            events.append({
                "symbol": sym,
                "ex_date": act.ex_date.isoformat(),
                "nifty100_member": "yes" if member else "no",
                "face_value": "" if fv is None else f"{fv:.4f}",
                "prev_close": "" if prev_close is None else f"{float(prev_close):.2f}",
                "theoretical_drop_pct": "" if drop is None else f"{drop * 100:.4f}",
                "exclude": "yes" if exclude else "no",
                "reason": reason,
                "subject": act.subject,
            })
            if not exclude:
                continue
            centre = idx.get(act.ex_date)
            if centre is None:
                later = [i for i, d in enumerate(dates_loaded) if d >= act.ex_date]
                centre = later[0] if later else None
            if centre is None:
                continue
            for i in range(max(0, centre - window), min(len(dates_loaded) - 1, centre + window) + 1):
                rows.append({
                    "symbol": sym,
                    "date": dates_loaded[i].isoformat(),
                    "rights_ex_date": act.ex_date.isoformat(),
                    "trading_day_offset": i - centre,
                    "theoretical_drop_pct": f"{drop * 100:.4f}",
                })
    stats = {
        "rights_events": len(events),
        "nifty100_rights_excluded": sum(1 for e in events if e["exclude"] == "yes"),
        "excluded_stock_days": len(rows),
        "drop_threshold": drop_threshold,
        "window": f"+/-{window} trading days, inclusive",
        "excluded_events": [
            f"{e['symbol']} {e['ex_date']} drop {e['theoretical_drop_pct']}%"
            for e in events if e["exclude"] == "yes"
        ],
    }
    return events, rows, stats


def write_rights_exclusion(events: List[dict], rows: List[dict], rep_dir: Path) -> None:
    with open(rep_dir / "rights_events.csv", "w", newline="", encoding="utf-8") as f:
        fields = [
            "symbol", "ex_date", "nifty100_member", "face_value", "prev_close",
            "theoretical_drop_pct", "exclude", "reason", "subject",
        ]
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(events)
    with open(rep_dir / "rights_exclusion_stock_days.csv", "w", newline="", encoding="utf-8") as f:
        fields = ["symbol", "date", "rights_ex_date", "trading_day_offset", "theoretical_drop_pct"]
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)


def write_signal_exclusion(demerger_path: Path, rights_rows: List[dict], out_path: Path) -> int:
    """Combined S1-S3 exclusion list: unadjusted demergers plus qualifying rights."""
    combined = []
    if demerger_path.exists():
        with open(demerger_path, newline="", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                combined.append({
                    "symbol": r["symbol"],
                    "date": r["date"],
                    "event_ex_date": r["demerger_ex_date"],
                    "trading_day_offset": r["trading_day_offset"],
                    "reason": "unadjusted_demerger",
                })
    for r in rights_rows:
        combined.append({
            "symbol": r["symbol"],
            "date": r["date"],
            "event_ex_date": r["rights_ex_date"],
            "trading_day_offset": str(r["trading_day_offset"]),
            "reason": "rights_ex_date",
        })
    combined.sort(key=lambda r: (r["symbol"], r["date"], r["reason"]))
    with open(out_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(
            f,
            fieldnames=["symbol", "date", "event_ex_date", "trading_day_offset", "reason"],
        )
        w.writeheader()
        w.writerows(combined)
    return len(combined)
