"""Vriddhi's rules: market regime, technical setups and the trade plan.

All signals are computed on a day's close and act on the NEXT day, so nothing
uses information that would not have been known at the time.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .config import STRATEGY as S


# ---------- indicators ----------
def ema(s, n):
    return s.ewm(span=n, adjust=False).mean()


def rsi(close, n=14):
    d = close.diff()
    up = d.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean()
    dn = (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean()
    return 100 - 100 / (1 + up / dn.replace(0, np.nan))


def atr(df, n=14):
    pc = df["Close"].shift()
    tr = pd.concat([df["High"] - df["Low"], (df["High"] - pc).abs(), (df["Low"] - pc).abs()], axis=1).max(axis=1)
    return tr.ewm(alpha=1 / n, adjust=False).mean()


def add_indicators(df: pd.DataFrame, index_close: pd.Series) -> pd.DataFrame:
    df = df.copy()
    c = df["Close"]
    df["ema20"], df["ema50"] = ema(c, 20), ema(c, 50)
    df["sma200"] = c.rolling(200).mean()
    df["rsi"] = rsi(c)
    df["atr"] = atr(df, S["atr_len"])
    df["vol20"] = df["Volume"].rolling(20).mean()
    df["turnover20"] = (c * df["Volume"]).rolling(20).mean()
    idx = index_close.reindex(df.index).ffill()
    df["rs63"] = c.pct_change(63) - idx.pct_change(63)   # strength vs the index
    df["rs126"] = c.pct_change(126) - idx.pct_change(126)
    df["hh_trend"] = df["High"].shift(1).rolling(S.get("trend_lookback", 20)).max()
    df["hh"] = df["High"].shift(1).rolling(S["breakout_lookback"]).max()
    df["rsi_max10"] = df["rsi"].rolling(10).max()
    df["low5"] = df["Low"].rolling(5).min()
    df["low3"] = df["Low"].rolling(3).min()
    return df


# ---------- market regime ----------
def regime_series(index_df: pd.DataFrame, vol_df: pd.DataFrame | None) -> pd.Series:
    """risk_on / neutral / risk_off for each day, from index trend and fear gauge."""
    c = index_df["Close"]
    sma50, sma200 = c.rolling(50).mean(), c.rolling(200).mean()
    score = (c > sma200).astype(int) + (sma50 > sma200).astype(int)   # 0, 1 or 2
    if vol_df is not None and len(vol_df):
        v = vol_df["Close"].reindex(c.index).ffill()
        spike = v > v.rolling(252, min_periods=120).quantile(0.9)
        score = score - spike.astype(int)
    lab = np.select([score >= 2, score == 1], ["risk_on", "neutral"], "risk_off")
    return pd.Series(lab, index=c.index).where(sma200.notna(), "risk_off")


# ---------- setups and trade plan ----------
def find_setups(df: pd.DataFrame, market: str) -> pd.DataFrame:
    """Rows where a setup triggered on that day's close, with the trade plan for tomorrow."""
    liquid = df["turnover20"] >= S["min_avg_turnover"][market]
    uptrend = (df["Close"] > df["sma200"]) & (df["ema50"] > df["sma200"])

    # A) Pullback in an uptrend: stock was strong (RSI > 60 recently), dipped to the
    #    20 EMA with RSI 40-55, still above the 50 EMA, and is outperforming the index.
    pull = (uptrend & liquid & (df["rs63"] > 0) & (df["rsi_max10"] >= 60)
            & df["rsi"].between(40, 55) & (df["Low"] <= df["ema20"] + 0.2 * df["atr"])
            & (df["Close"] > df["ema50"]))

    # B) Breakout: close above the 55-day high on 1.5x volume, closing near the day's high.
    rng = (df["High"] - df["Low"]).replace(0, np.nan)
    brk = (uptrend & liquid & (df["Close"] > df["hh"]) & (df["Volume"] >= 1.5 * df["vol20"])
           & ((df["Close"] - df["Low"]) / rng >= 0.7))

    # C) Trend continuation: a stock beating its index over 3 and 6 months makes a new
    #    N-day closing high. Meant for longer holds (weeks to a few months).
    trend = (uptrend & liquid & (df["rs63"] > 0) & (df["rs126"] > 0) & (df["Close"] > df["hh_trend"]))

    sig = df[pull | brk | trend].copy()
    if sig.empty:
        return sig
    sig["setup"] = np.select([brk[sig.index], pull[sig.index]], ["breakout", "pullback"], "trend")
    sig["entry"] = sig["High"] * (1 + S["entry_buffer"])
    swing = np.where(sig["setup"] == "pullback", sig["low5"],
                     np.where(sig["setup"] == "trend", sig["entry"] - 2.0 * sig["atr"] + 0.2 * sig["atr"], sig["low3"]))
    sig["stop"] = swing - 0.2 * sig["atr"]
    risk = sig["entry"] - sig["stop"]
    ok = (risk <= S["max_stop_atr"] * sig["atr"]) & (risk >= 0.5 * sig["atr"])
    sig = sig[ok]
    if S.get("setups"):
        sig = sig[sig["setup"].isin(S["setups"])]
    sig["target"] = sig["entry"] + (S["target_r"] or 99) * (sig["entry"] - sig["stop"])
    return sig[["setup", "entry", "stop", "target", "atr", "rs63", "rsi", "Close"]]


def explain(row, ticker: str) -> str:
    """Plain-language reason for a signal, so every alert also teaches something."""
    r = row["entry"] - row["stop"]
    if row["setup"] == "pullback":
        why = ("Strong stock in an uptrend, beating its index over 3 months, has dipped to its "
               f"20-day average (RSI {row['rsi']:.0f}). Buying the dip only if it turns back up.")
    else:
        why = ("Closed at a 55-day high on heavy volume, near the day's top. Buying only if "
               "tomorrow trades above today's high, which confirms buyers are still in charge.")
    wrong = f"The idea is wrong if price falls to {row['stop']:.2f}, below the recent swing low."
    exit_rule = (f"target is {S['target_r']:.0f}R" if S.get("target_r")
                 else f"no fixed target: a {S.get('trail_atr', 3):.0f} ATR trailing stop lets winners run")
    return f"{why} Risk per share {r:.2f}; {exit_rule}. {wrong}"
