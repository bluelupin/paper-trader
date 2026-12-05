#!/usr/bin/env python3
"""Canonical Phase 2 / Phase 3 fill counts and P&L from ledger.csv.

A fill is a trade row with an actual exit price. PHASE*_START capital-reset
rows and any UNFILLED rows are not fills — they must not be included in
n_filled, win rate, average win/loss, or net P&L.

Phase 2 (4–27 Nov 2026, ₹1,00,000) is frozen. Its slice stops just before
PHASE3_START. Phase 3 starts 30 Nov 2026 at ₹3,00,000.

Run from anywhere (prints Phase 2 frozen, Phase 3, and combined readiness):
    python3 /home/box/paper-trader/research/phase2_stats.py

Use this for close-outs, dashboard updates, and the weekly review.
Do not use len(phase rows) as the fill count, and do not treat pnl == 0
marker rows as losses (that is what produced the 14-fill / avg-loss
-300.03 error on 13 Nov).
"""
from __future__ import annotations

import re
from pathlib import Path

import pandas as pd

ROOT = Path("/home/box/paper-trader")
LEDGER = ROOT / "ledger.csv"
PHASE2_START_EQUITY = 100000.0
PHASE3_START_EQUITY = 300000.0
PHASE2_START_DATE = "2026-11-04"
PHASE3_START_DATE = "2026-11-30"
READINESS_FILLS = 60  # OLD bar, replaced 5 Dec 2026 (see test_stats.py)
PHASE_START_RE = re.compile(r"^PHASE\d+_START$")


def _is_phase_start(symbol) -> bool:
    return bool(PHASE_START_RE.fullmatch(str(symbol)))


def _inr(n: float, *, signed: bool = False, paise: bool = True) -> str:
    """Indian grouping: ₹1,01,995.34."""
    if pd.isna(n):
        return "n/a"
    sign = ""
    if n < 0:
        sign = "−"
        n = abs(float(n))
    elif signed and n > 0:
        sign = "+"
    else:
        n = float(n)
    text = f"{n:.2f}" if paise else f"{n:.0f}"
    whole, _, frac = text.partition(".")
    if len(whole) > 3:
        last3 = whole[-3:]
        head = whole[:-3]
        groups = []
        while len(head) > 2:
            groups.append(head[-2:])
            head = head[:-2]
        if head:
            groups.append(head)
        whole = ",".join(reversed(groups)) + "," + last3
    if paise:
        return f"{sign}₹{whole}.{frac}"
    return f"{sign}₹{whole}"


def _slice_phase(df: pd.DataFrame, start_symbol: str, end_symbol: str | None = None) -> pd.DataFrame:
    """Inclusive of start_symbol, exclusive of end_symbol (the next phase start)."""
    start_idx = df.index[df["symbol"].astype(str) == start_symbol]
    if len(start_idx) == 0:
        return df.iloc[0:0].copy()
    start = start_idx[0]
    if end_symbol:
        end_idx = df.index[df["symbol"].astype(str) == end_symbol]
        if len(end_idx):
            end = end_idx[0]
            if end <= start:
                return df.loc[[start]].copy()
            return df.loc[start : end - 1].copy()
    return df.loc[start:].copy()


def _filled_mask(frame: pd.DataFrame) -> pd.Series:
    if len(frame) == 0:
        return pd.Series(dtype=bool)
    reason = frame["exit_reason"].astype(str)
    exit_px = frame["exit"]
    return (
        (~frame["symbol"].map(_is_phase_start))
        & (~reason.str.startswith("UNFILLED"))
        & (exit_px.notna())
        & (exit_px.astype(str).str.strip() != "")
        & (exit_px.astype(str).str.lower() != "nan")
    )


def _unfilled_mask(frame: pd.DataFrame) -> pd.Series:
    if len(frame) == 0:
        return pd.Series(dtype=bool)
    reason = frame["exit_reason"].astype(str)
    return (~frame["symbol"].map(_is_phase_start)) & reason.str.startswith("UNFILLED")


def _phase_stats(
    frame: pd.DataFrame,
    start_equity: float,
    start_symbol: str,
) -> dict:
    """Stats for one phase. Fills exclude PHASE*_START and UNFILLED rows.

    The returned ``frame`` still includes those non-fill rows so the
    equity curve can annotate them. Never use ``len(frame)`` as the fill
    count — always use ``n_filled``. Average loss uses only rows with
    pnl < 0, not pnl <= 0.
    """
    filled_mask = _filled_mask(frame)
    unfilled_mask = _unfilled_mask(frame)
    filled = frame.loc[filled_mask].copy()
    if len(filled):
        filled["pnl"] = pd.to_numeric(filled["pnl"], errors="coerce")
        filled["equity_after"] = pd.to_numeric(filled["equity_after"], errors="coerce")

    if len(filled) and filled["symbol"].map(_is_phase_start).any():
        raise ValueError(f"{start_symbol} (or another PHASE*_START) leaked into filled trades")
    if len(filled) and filled["exit_reason"].astype(str).str.startswith("UNFILLED").any():
        raise ValueError("UNFILLED row leaked into filled trades")

    wins = filled[filled["pnl"] > 0] if len(filled) else filled
    losses = filled[filled["pnl"] < 0] if len(filled) else filled
    eq_points = [start_equity] + (
        filled["equity_after"].tolist() if len(filled) else []
    )
    peak = eq_points[0]
    max_dd = 0.0
    for e in eq_points:
        peak = max(peak, e)
        max_dd = max(max_dd, peak - e)

    dates = (
        frame.loc[~frame["symbol"].map(_is_phase_start), "date"].astype(str).unique()
        if len(frame)
        else []
    )
    equity = start_equity
    if len(filled):
        equity = float(filled["equity_after"].iloc[-1])
    frame_eq = pd.to_numeric(frame["equity_after"], errors="coerce").dropna() if len(frame) else pd.Series(dtype=float)
    if len(frame_eq):
        equity = float(frame_eq.iloc[-1])

    n_filled = int(len(filled))
    n_wins = int(len(wins))
    n_losses = int(len(losses))
    return {
        "equity": equity,
        "n_filled": n_filled,
        "n_wins": n_wins,
        "n_losses": n_losses,
        "n_unfilled": int(unfilled_mask.sum()) if len(frame) else 0,
        "win_rate": (n_wins / n_filled * 100) if n_filled else 0.0,
        "avg_win": float(wins["pnl"].mean()) if n_wins else 0.0,
        "avg_loss": float(losses["pnl"].mean()) if n_losses else 0.0,
        "net_pnl": float(filled["pnl"].sum()) if n_filled else 0.0,
        "max_dd": max_dd,
        "days_logged": int(len(dates)),
        "filled": filled,
        "eq_points": eq_points,
        "frame": frame,
        "started": len(frame) > 0,
        "start_equity": start_equity,
        "start_symbol": start_symbol,
    }


def load_ledger(ledger_path: Path | None = None) -> pd.DataFrame:
    ledger_path = Path(ledger_path) if ledger_path else LEDGER
    return pd.read_csv(ledger_path)


def phase2_frame(df: pd.DataFrame) -> pd.DataFrame:
    return _slice_phase(df, "PHASE2_START", "PHASE3_START")


def phase3_frame(df: pd.DataFrame) -> pd.DataFrame:
    return _slice_phase(df, "PHASE3_START")


def phase2_stats(ledger_path: Path | None = None) -> dict:
    """Return Phase 2 stats only (frozen once PHASE3_START is present).

    Kept as the import used by older close-out / curve scripts. The returned
    ``p2`` frame is the Phase 2 slice, inclusive of PHASE2_START and exclusive
    of PHASE3_START. Never use ``len(p2)`` as the fill count.
    """
    df = load_ledger(ledger_path)
    p2 = phase2_frame(df)
    stats = _phase_stats(p2, PHASE2_START_EQUITY, "PHASE2_START")
    # Backward-compatible key used by research/replay_2026-11-06.py.
    stats["p2"] = stats["frame"]
    return stats


def phase3_stats(ledger_path: Path | None = None) -> dict:
    """Return Phase 3 stats from ₹3,00,000. Handles zero fills cleanly."""
    df = load_ledger(ledger_path)
    p3 = phase3_frame(df)
    return _phase_stats(p3, PHASE3_START_EQUITY, "PHASE3_START")


def _day_nets(filled: pd.DataFrame) -> pd.Series:
    if len(filled) == 0:
        return pd.Series(dtype=float)
    out = filled.copy()
    out["pnl"] = pd.to_numeric(out["pnl"], errors="coerce")
    out["date"] = out["date"].astype(str)
    return out.groupby("date", sort=True)["pnl"].sum()


def combined_readiness(p2: dict, p3: dict) -> dict:
    """Phase 2 + Phase 3 fills at the same ₹1,000 risk. Excludes START/UNFILLED."""
    frames = [s["filled"] for s in (p2, p3) if s["n_filled"]]
    filled = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame(columns=["date", "pnl"])
    n_filled = int(len(filled))
    net = float(filled["pnl"].sum()) if n_filled else 0.0
    day_nets = _day_nets(filled)
    if len(day_nets):
        best_day = str(day_nets.idxmax())
        best_pnl = float(day_nets.max())
        net_without_best = net - best_pnl
    else:
        best_day = None
        best_pnl = 0.0
        net_without_best = 0.0
    return {
        "n_filled": n_filled,
        "target_fills": READINESS_FILLS,
        "net_pnl": net,
        "best_day": best_day,
        "best_day_pnl": best_pnl,
        "net_without_best_day": net_without_best,
        "profitable": net > 0,
        "profitable_without_best_day": net_without_best > 0,
        "day_nets": day_nets,
        "ready": (
            n_filled >= READINESS_FILLS
            and net > 0
            and net_without_best > 0
        ),
    }


def desk_stats(ledger_path: Path | None = None) -> dict:
    p2 = phase2_stats(ledger_path)
    p3 = phase3_stats(ledger_path)
    return {
        "phase2": p2,
        "phase3": p3,
        "readiness": combined_readiness(p2, p3),
    }


def _format_phase_block(
    title: str,
    stats: dict,
    start_equity: float,
    start_label: str,
    start_symbol: str,
) -> list[str]:
    eq = stats["equity"]
    ret = (eq - start_equity) / start_equity * 100 if start_equity else 0.0
    wr = f"{stats['n_wins']}/{stats['n_filled']}"
    wr_pct = f"{stats['win_rate']:.0f}%" if stats["n_filled"] else "n/a"
    avg_loss = stats["avg_loss"]
    # Keep the numeric 9/28 style; show a minus sign in front of the rupee for losses.
    lines = [
        title,
        f"Equity: {_inr(eq)} ({ret:+.2f}% from {start_label})",
        f"Net P&L: {_inr(stats['net_pnl'], signed=True)}",
        f"Fills: {stats['n_filled']}  (unfilled excluded: {stats['n_unfilled']}; "
        f"do not count {start_symbol})",
        f"Win rate: {wr} ({wr_pct}) — {stats['n_wins']} wins, {stats['n_losses']} losses",
        f"Avg win {_inr(stats['avg_win'])}; avg loss {_inr(avg_loss)}",
        f"Max DD {_inr(stats['max_dd'])} "
        f"({stats['max_dd']/start_equity*100:.2f}% from peak)",
        f"Days logged: {stats['days_logged']}",
    ]
    return lines


def format_report(stats: dict) -> str:
    """Backward-compatible Phase 2-only report (no longer printed by __main__)."""
    lines = _format_phase_block(
        "=== Phase 2 (frozen, 4–27 Nov 2026) ===",
        stats,
        PHASE2_START_EQUITY,
        "₹1,00,000",
        "PHASE2_START",
    )
    return "\n".join(lines)


def format_full_report(bundle: dict | None = None, ledger_path: Path | None = None) -> str:
    bundle = bundle if bundle is not None else desk_stats(ledger_path)
    p2 = bundle["phase2"]
    p3 = bundle["phase3"]
    ready = bundle["readiness"]
    lines: list[str] = []
    lines += _format_phase_block(
        "=== Phase 2 (frozen, 4–27 Nov 2026) ===",
        p2,
        PHASE2_START_EQUITY,
        "₹1,00,000",
        "PHASE2_START",
    )
    lines.append("")
    if p3["started"]:
        p3_title = "=== Phase 3 (from 30 Nov 2026, ₹3,00,000) ==="
    else:
        p3_title = "=== Phase 3 (not started; begins 30 Nov 2026 at ₹3,00,000) ==="
    lines += _format_phase_block(
        p3_title,
        p3,
        PHASE3_START_EQUITY,
        "₹3,00,000",
        "PHASE3_START",
    )
    lines.append("")
    lines.append("=== OLD 60-fill readiness bar (Phase 2 + Phase 3, same ₹1,000 risk) - REPLACED 5 Dec 2026, reference only ===")
    lines.append("The live bar is the fixed-test bar: python3 /home/box/paper-trader/research/test_stats.py")
    lines.append(f"Fills: {ready['n_filled']} of {ready['target_fills']}")
    lines.append(f"Combined net: {_inr(ready['net_pnl'], signed=True)}")
    if ready["best_day"]:
        lines.append(
            f"Combined net without best day ({ready['best_day']}, "
            f"{_inr(ready['best_day_pnl'], signed=True)}): "
            f"{_inr(ready['net_without_best_day'], signed=True)}"
        )
    else:
        lines.append(
            f"Combined net without best day: {_inr(ready['net_without_best_day'], signed=True)}"
        )
    still = "yes" if ready["profitable_without_best_day"] else "no"
    lines.append(f"Still profitable without best day: {still}")
    lines.append("Old target start 1 Jan 2027 no longer applies unless the new bar (test_stats.py) is met")
    return "\n".join(lines)


def r_summary(ledger_path: Path | None = None) -> dict:
    """R-multiples by phase (R = net P&L / planned risk; MFE_R/MAE_R from 1-minute bars). Blank cells are skipped."""
    df = pd.read_csv(ledger_path or LEDGER)
    if "R" not in df.columns:
        return {}
    df = df[~df["symbol"].map(_is_phase_start) & df["R"].notna()].copy()
    for c in ["R", "MFE_R", "MAE_R", "pnl", "planned_risk_rs"]:
        df[c] = pd.to_numeric(df[c], errors="coerce")
    d = df["date"].astype(str)
    out = {}
    for name, m in (("Phase 1", d < PHASE2_START_DATE), ("Phase 2", (d >= PHASE2_START_DATE) & (d < PHASE3_START_DATE)),
                    ("Phase 3", d >= PHASE3_START_DATE)):
        x = df[m]
        if x.empty:
            continue
        w, l = x[x["R"] > 0], x[x["R"] <= 0]
        out[name] = {"n": len(x), "total_R": round(x["R"].sum(), 2), "avg_R": round(x["R"].mean(), 2),
                     "avg_win_R": round(w["R"].mean(), 2) if len(w) else None,
                     "avg_loss_R": round(l["R"].mean(), 2) if len(l) else None,
                     "avg_MFE_R": round(x["MFE_R"].mean(), 2), "avg_MAE_R": round(x["MAE_R"].mean(), 2),
                     "n_mfe": int(x["MFE_R"].notna().sum())}
    return out


def format_r_report(ledger_path: Path | None = None) -> str:
    rs = r_summary(ledger_path)
    if not rs:
        return ""
    lines = ["", "", "=== Results in R (net P&L / planned risk; 1R = qty x stop distance) ==="]
    for k, v in rs.items():
        lines.append(f"{k}: {v['n']} fills, total {v['total_R']:+.2f}R, avg {v['avg_R']:+.2f}R "
                     f"(win {v['avg_win_R']}, loss {v['avg_loss_R']}); avg best move {v['avg_MFE_R']:+.2f}R, "
                     f"avg worst move {v['avg_MAE_R']:+.2f}R ({v['n_mfe']} with bars)")
    return "\n".join(lines)


if __name__ == "__main__":
    print(format_full_report() + format_r_report())
