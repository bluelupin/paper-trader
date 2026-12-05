#!/usr/bin/env python3
"""Write Phase 2 and Phase 3 equity-curve PNGs from ledger.csv.

Phase 2 is frozen (4–27 Nov 2026, from ₹1,00,000):
    /home/box/paper-trader/equity-curve-phase2.png

Phase 3 (from 30 Nov 2026, ₹3,00,000) is written to:
    /home/box/paper-trader/equity-curve-phase3.png

The Phase 3 file is always written. Before the first Phase 3 fill it is
just the ₹3,00,000 start; after fills exist it plots from that start.

Run from anywhere:
    python3 /home/box/paper-trader/research/equity_curve.py

Close-out should attach equity-curve-phase3.png once Phase 3 trades exist.
The Phase 2 PNG remains the frozen Phase 2 record.
"""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import pandas as pd

from phase2_stats import (
    PHASE2_START_DATE,
    PHASE2_START_EQUITY,
    PHASE3_START_DATE,
    PHASE3_START_EQUITY,
    desk_stats,
)

ROOT = Path("/home/box/paper-trader")
PHASE2_PNG = ROOT / "equity-curve-phase2.png"
PHASE3_PNG = ROOT / "equity-curve-phase3.png"


def _points(start_date: str, start_eq: float, frame: pd.DataFrame, start_symbol: str):
    points = [(pd.Timestamp(start_date), float(start_eq), "start")]
    if frame is None or len(frame) == 0:
        return points
    for _, row in frame.iterrows():
        if str(row["symbol"]) == start_symbol:
            continue
        d = pd.Timestamp(str(row["date"]))
        eq = pd.to_numeric(row["equity_after"], errors="coerce")
        if pd.isna(eq):
            continue
        reason = str(row.get("exit_reason", ""))
        label = str(row["symbol"])
        if reason.startswith("UNFILLED"):
            points.append((d, float(eq), f"{label} unfilled"))
        else:
            points.append((d, float(eq), f"{label} {row['side']}"))
    return points


def _plot(points, start_eq: float, start_label: str, title: str, out: Path) -> Path:
    fig, ax = plt.subplots(figsize=(10.8, 6.0), dpi=100)
    xs = []
    ys = []
    annotations = []
    for i, (d, eq, lab) in enumerate(points):
        same = sum(1 for j in range(i) if points[j][0] == d)
        x = d + pd.Timedelta(hours=9 + same * 2)
        xs.append(x)
        ys.append(eq)
        annotations.append(lab)

    ax.plot(xs, ys, marker="o", color="#1f77b4", linewidth=2, markersize=7)
    ax.axhline(start_eq, color="#888", linestyle="--", linewidth=1, label=start_label)
    for x, y, lab in zip(xs, ys, annotations):
        if lab == "start":
            continue
        ax.annotate(
            lab,
            (x, y),
            textcoords="offset points",
            xytext=(0, 8),
            ha="center",
            fontsize=7,
            color="#333",
        )
    ax.set_title(title)
    ax.set_ylabel("Equity (₹)")
    ax.set_xlabel("Date (Asia/Calcutta)")
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%d-%b"))
    ax.xaxis.set_major_locator(mdates.AutoDateLocator())
    if len(xs) <= 1:
        # A single start-point must not let matplotlib pick a multi-year axis.
        anchor = xs[0]
        ax.set_xlim(anchor - pd.Timedelta(days=3), anchor + pd.Timedelta(days=17))
        ax.xaxis.set_major_locator(mdates.DayLocator(interval=2))
    ax.grid(True, alpha=0.3)
    ax.legend(loc="best")
    fig.autofmt_xdate()
    fig.tight_layout()
    fig.savefig(out)
    plt.close(fig)
    print(f"Equity curve → {out}")
    return out


def write_phase2_curve(bundle: dict | None = None) -> Path:
    bundle = bundle if bundle is not None else desk_stats()
    p2 = bundle["phase2"]
    points = _points(PHASE2_START_DATE, PHASE2_START_EQUITY, p2["frame"], "PHASE2_START")
    return _plot(
        points,
        PHASE2_START_EQUITY,
        "Phase 2 start ₹1,00,000",
        "Paper Trader — Phase 2 equity (from 4 Nov 2026, frozen)",
        PHASE2_PNG,
    )


def write_phase3_curve(bundle: dict | None = None) -> Path:
    bundle = bundle if bundle is not None else desk_stats()
    p3 = bundle["phase3"]
    points = _points(PHASE3_START_DATE, PHASE3_START_EQUITY, p3["frame"], "PHASE3_START")
    return _plot(
        points,
        PHASE3_START_EQUITY,
        "Phase 3 start ₹3,00,000",
        "Paper Trader — Phase 3 equity (from 30 Nov 2026)",
        PHASE3_PNG,
    )


def write_curves() -> tuple[Path, Path]:
    bundle = desk_stats()
    p2 = write_phase2_curve(bundle)
    p3 = write_phase3_curve(bundle)
    n = bundle["phase3"]["n_filled"]
    if n == 0:
        print("Phase 3 has no fills yet; equity-curve-phase3.png is the ₹3,00,000 start only.")
    else:
        print(f"Phase 3 curve includes {n} fill(s).")
    return p2, p3


if __name__ == "__main__":
    write_curves()
