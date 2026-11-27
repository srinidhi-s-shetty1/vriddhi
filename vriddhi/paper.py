"""Paper-trading journal. Every actionable signal is recorded, then replayed each day
against real prices with the same rules as the backtest, so live results can be
compared honestly with the backtest before any real money is used."""
from __future__ import annotations

import os

import pandas as pd

from .config import STRATEGY as S

COLS = ["signal_date", "market", "ticker", "setup", "entry_above", "stop", "shares", "atr",
        "status", "fill_date", "fill", "exit_date", "exit", "r", "reason"]


def replay(row: pd.Series, f: pd.DataFrame) -> dict:
    """Walk forward from the signal day and return the trade's current state."""
    bars = f.loc[f.index > pd.Timestamp(row["signal_date"])]
    if bars.empty:
        return {"status": "pending"}
    b = bars.iloc[0]
    entry, stop0, atr = row["entry_above"], row["stop"], row["atr"]
    if b["High"] < entry or b["Open"] > entry + 0.5 * atr:
        return {"status": "not filled"}
    fill = max(b["Open"], entry)
    stop, hi, days = stop0, fill, 0
    for d, x in bars.iterrows():
        days += 1
        if x["Low"] <= stop:
            px = stop if d == bars.index[0] else min(x["Open"], stop)
            return dict(status="closed", fill_date=str(bars.index[0].date()), fill=fill,
                        exit_date=str(d.date()), exit=px, r=(px - fill) / (fill - stop0),
                        reason="stop" if px < fill else "trailing stop")
        if days >= S["max_hold_days"]:
            return dict(status="closed", fill_date=str(bars.index[0].date()), fill=fill,
                        exit_date=str(d.date()), exit=x["Close"], r=(x["Close"] - fill) / (fill - stop0), reason="time")
        if x["Close"] >= fill + S["breakeven_at_r"] * (fill - stop0):
            stop = max(stop, fill)
        hi = max(hi, x["Close"])
        stop = max(stop, hi - S["trail_atr"] * x["atr"])
    last = bars.iloc[-1]["Close"]
    return dict(status="open", fill_date=str(bars.index[0].date()), fill=fill,
                exit=None, r=(last - fill) / (fill - stop0), reason=f"current stop {stop:.2f}")


def update(led: pd.DataFrame, market: str, report: dict, frames: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Add today's actionable signals and replay every open one against the latest prices."""
    for s in report["swing"]:
        if not s["actionable"]:
            continue
        if ((led["signal_date"].astype(str) == report["as_of"]) & (led["ticker"] == s["ticker"])).any():
            continue
        atr = float(frames[s["ticker"]]["atr"].iloc[-1]) if s["ticker"] in frames else 0.0
        led.loc[len(led)] = {"signal_date": report["as_of"], "market": market, "ticker": s["ticker"],
                             "setup": s["setup"], "entry_above": s["entry_above"], "stop": s["stop"],
                             "shares": s["shares"], "atr": atr, "status": "pending"}
    for i, row in led.iterrows():
        if row["market"] != market or row["status"] in ("closed", "not filled") or row["ticker"] not in frames:
            continue
        for k, v in replay(row, frames[row["ticker"]]).items():
            led.at[i, k] = v
    return led
