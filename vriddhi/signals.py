"""Today's signals for one market: regime, news mood, swing setups and momentum picks."""
from __future__ import annotations

import datetime as dt

import numpy as np
import pandas as pd

from .config import DISCLAIMER, FUNDAMENTALS as F, MARKETS, MOMENTUM, RISK
from .data import default_fundamentals, default_prices
from .sentiment import market_mood
from .strategy import add_indicators, explain, find_setups, regime_series
from .universe import tickers

DOWNGRADE = {"risk_on": "neutral", "neutral": "risk_off", "risk_off": "risk_off"}


def passes_fundamentals(f: dict) -> tuple[bool, str]:
    """Quality screen. Missing data counts as a pass but is flagged, never silently trusted."""
    notes, ok = [], True
    roe, de, eg = f.get("roe"), f.get("debt_to_equity"), f.get("earnings_growth")
    if roe is None:
        notes.append("ROE n/a")
    elif roe < F["min_roe"]:
        ok = False
        notes.append(f"ROE {roe:.0%} < {F['min_roe']:.0%}")
    if de is None:
        notes.append("D/E n/a")
    elif de > F["max_debt_to_equity"]:
        ok = False
        notes.append(f"D/E {de:.2f} > {F['max_debt_to_equity']}")
    if eg is None:
        notes.append("EPS growth n/a")
    elif eg < F["min_earnings_growth"]:
        ok = False
        notes.append(f"EPS growth {eg:.0%} negative")
    return ok, "; ".join(notes) or "quality OK"


def momentum_picks(closes: pd.DataFrame, turnover: pd.DataFrame, market: str) -> list[dict]:
    look, n = MOMENTUM["lookback_days"], MOMENTUM["top_n"]
    last = closes.index[-1]
    mom = closes.shift(5).iloc[-1] / closes.shift(look).iloc[-1] - 1
    above = closes.iloc[-1] > closes.rolling(200).mean().iloc[-1]
    liquid = turnover.iloc[-1] >= MOMENTUM["min_avg_turnover"][market]
    m = MARKETS[market]
    # whole-share markets: skip stocks too expensive for an equal slice of the capital
    affordable = (closes.iloc[-1] <= m["capital"] / n) if not m["fractional"] else above | True
    sc = mom[above & liquid & affordable].dropna().sort_values(ascending=False).head(n)
    return [{"ticker": t, "momentum": round(float(v), 4), "close": round(float(closes.at[last, t]), 2)}
            for t, v in sc.items()]


def is_rebalance_day(dates: pd.DatetimeIndex) -> bool:
    """Last trading day of the month (based on the next weekday falling in a new month)."""
    d = dates[-1]
    nxt = d + pd.offsets.BDay(1)
    return nxt.month != d.month


def run_market(market: str, with_fundamentals: bool = True, with_news: bool = True):
    """Return (report dict, {ticker: indicator frame})."""
    m = MARKETS[market]
    start = (dt.date.today() - dt.timedelta(days=550)).isoformat()
    data = default_prices().history(tickers(m["universe"]) + [m["index"], m["vol_index"]], start=start)
    index_df, vol_df = data.pop(m["index"]), data.pop(m["vol_index"], None)

    reg_trend = regime_series(index_df, vol_df).iloc[-1]
    mood = market_mood(market) if with_news else {"score": None, "headlines": [], "note": "news off"}
    regime = DOWNGRADE[reg_trend] if mood.get("score") is not None and mood["score"] <= -0.15 else reg_trend
    asof = index_df.index[-1]

    capital = m["capital"]
    swing, frames = [], {}
    fund = default_fundamentals() if with_fundamentals else None
    for t, df in data.items():
        f = add_indicators(df, index_df["Close"])
        frames[t] = f
        s = find_setups(f, market)
        if s.empty or s.index[-1] != f.index[-1] or f.index[-1] != asof:
            continue
        row = s.iloc[-1]
        per_share = row["entry"] - row["stop"]
        risk_amt = capital * RISK["risk_per_trade"] * RISK["size_mult"][regime]
        shares = min(risk_amt / per_share, capital * RISK["max_position_frac"] / row["entry"]) if per_share > 0 else 0
        shares = round(shares, 3) if m["fractional"] else int(np.floor(shares))
        item = {
            "ticker": t, "setup": row["setup"], "entry_above": round(row["entry"], 2),
            "stop": round(row["stop"], 2), "initial_target": None if not np.isfinite(row["target"]) else round(row["target"], 2),
            "trail": "after entry, stop trails 3 ATR below the highest close; exit after 30 trading days",
            "shares": shares, "position_value": round(shares * row["entry"], 2),
            "risk_amount": round(shares * per_share, 2), "rs63": round(float(row["rs63"]), 4),
            "why": explain(row, t),
        }
        if fund:
            fs = fund.snapshot(t)
            ok, note = passes_fundamentals(fs)
            item.update({"name": fs.get("name"), "sector": fs.get("sector"), "fundamentals_ok": ok, "fundamentals": note})
        swing.append(item)
    swing.sort(key=lambda x: (not x.get("fundamentals_ok", True), -x["rs63"]))
    slots = RISK["max_positions"][regime]
    for i, s in enumerate(swing):
        s["actionable"] = bool(i < slots and s.get("fundamentals_ok", True) and s["shares"] > 0)

    closes = pd.DataFrame({t: f["Close"] for t, f in frames.items()}).ffill()
    turnover = pd.DataFrame({t: f["turnover20"] for t, f in frames.items()}).ffill()
    mom = momentum_picks(closes, turnover, market) if reg_trend != "risk_off" else []

    return {
        "market": market, "name": m["name"], "currency": m["currency"], "as_of": str(asof.date()),
        "regime_trend": reg_trend, "regime": regime, "news": mood,
        "max_new_swing_trades": slots, "swing": swing,
        "momentum": {"rebalance_today": is_rebalance_day(index_df.index), "picks": mom,
                     "note": ("Index below its 200-day average: momentum basket goes to cash."
                              if reg_trend == "risk_off" else
                              f"Equal weight, {MOMENTUM['top_n']} stocks, reviewed on the last trading day of each month.")},
        "mode": "PAPER", "disclaimer": DISCLAIMER,
    }, frames
