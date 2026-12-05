"""Load the Kite Connect 1-minute CSVs (data/kite_1m/) into engine-shaped frames.

Frames: index = tz-aware Asia/Calcutta minute labels (Kite labels a candle by its START minute, same as Yahoo),
columns Open, High, Low, Close, Volume (the names engine.py expects). Nothing is adjusted or filled.
Excluded session: 2026-11-08 (Sunday Diwali Muhurat session, 14:20 start; not a regular session and absent
from the cached Yahoo bars the live system used).
"""
from __future__ import annotations

import os
from functools import lru_cache

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
KDIR = os.path.join(ROOT, "data", "kite_1m")
MEMBERSHIP = os.path.join(HERE, "nifty50_membership.csv")  # copy of tools/kite_download/nifty50_membership.csv (dates + sources)
TZ = "Asia/Calcutta"
EXCLUDED_SESSIONS = {pd.Timestamp("2026-11-08").date()}
FILE_FOR = {"NIFTY 50": "NIFTY50"}


@lru_cache(maxsize=None)
def load(sym: str) -> pd.DataFrame:
    f = os.path.join(KDIR, FILE_FOR.get(sym, sym) + ".csv")
    df = pd.read_csv(f)
    idx = pd.to_datetime(df["datetime"]).dt.tz_convert(TZ)
    out = pd.DataFrame({"Open": df["open"].values, "High": df["high"].values, "Low": df["low"].values,
                        "Close": df["close"].values, "Volume": df["volume"].astype(float).values}, index=pd.DatetimeIndex(idx))
    out = out[~out.index.duplicated(keep="last")].sort_index()
    out = out[~pd.Index(out.index.date).isin(list(EXCLUDED_SESSIONS))]
    return out


def membership() -> pd.DataFrame:
    m = pd.read_csv(MEMBERSHIP)
    m["in_date"] = pd.to_datetime(m["in_date"]).dt.date
    m["out_date"] = pd.to_datetime(m["out_date"]).dt.date
    return m


def members_on(d, m=None) -> list[str]:
    m = membership() if m is None else m
    ok = m.apply(lambda r: r["in_date"] <= d and (pd.isna(r["out_date"]) or d <= r["out_date"]), axis=1)
    return sorted(m.loc[ok, "symbol"].tolist())


def stock_symbols() -> list[str]:
    return sorted(membership()["symbol"].unique().tolist())
