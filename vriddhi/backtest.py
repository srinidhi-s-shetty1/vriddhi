"""Portfolio backtest: one account per market, real position sizing, real costs,
the regime limits and the kill switch, all exactly as the live system would apply them.

Conservative assumptions, on purpose:
- if the stop and the target are both touched on the same day, the stop is assumed hit first;
- gaps through the stop fill at the open, not at the stop;
- entries that gap more than 0.5 ATR above the planned entry are skipped (no chasing).
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from .config import BACKTEST, MARKETS, RISK, STRATEGY as S
from .data import default_prices
from .strategy import add_indicators, find_setups, regime_series
from .universe import tickers


@dataclass
class Position:
    ticker: str
    setup: str
    entry_date: pd.Timestamp
    entry: float
    stop: float
    init_stop: float
    target: float
    shares: float
    days: int = 0
    high_close: float = 0.0


@dataclass
class Result:
    market: str
    equity: pd.Series
    trades: pd.DataFrame
    benchmark: pd.Series
    regime: pd.Series
    kill_switch_days: list = field(default_factory=list)


def load_market(market: str, start: str):
    m = MARKETS[market]
    px = default_prices()
    uni = tickers(m["universe"])
    data = px.history(uni + [m["index"], m["vol_index"]], start=start)
    index_df = data.pop(m["index"])
    vol_df = data.pop(m["vol_index"], None)
    return data, index_df, vol_df


def run(market: str, start: str | None = None, capital: float | None = None, data=None) -> Result:
    m = MARKETS[market]
    start = start or BACKTEST["start"]
    stocks, index_df, vol_df = data or load_market(market, start)
    regime = regime_series(index_df, vol_df)
    cal = index_df.index

    frames, setups = {}, {}
    for t, df in stocks.items():
        f = add_indicators(df, index_df["Close"])
        frames[t] = f
        for d, row in find_setups(f, market).iterrows():
            setups.setdefault(d, []).append((t, row))

    cash = float(capital or m["capital"])
    positions: list[Position] = []
    pending: list[tuple] = []
    trades, eq = [], []
    peak, pause_left, kills = cash, 0, []
    cost, fixed = m["cost_pct"], m["fixed_sell_cost"]

    def close_pos(p: Position, d, px, reason):
        nonlocal cash
        cash += p.shares * px * (1 - cost) - fixed
        gross_cost = p.shares * p.entry * (1 + cost)
        pnl = p.shares * px * (1 - cost) - fixed - gross_cost
        r_amt = p.shares * (p.entry - p.init_stop)
        trades.append(dict(ticker=p.ticker, setup=p.setup, entry_date=p.entry_date, exit_date=d,
                           entry=p.entry, exit=px, shares=p.shares, pnl=pnl,
                           r=pnl / r_amt if r_amt > 0 else 0.0, days=p.days, reason=reason))

    for d in cal:
        # 1) manage open positions
        still = []
        for p in positions:
            f = frames[p.ticker]
            if d not in f.index:
                still.append(p)
                continue
            b = f.loc[d]
            p.days += 1
            if b["Low"] <= p.stop:
                close_pos(p, d, min(b["Open"], p.stop), "stop" if p.stop < p.entry else "breakeven/trail")
            elif S["target_r"] and b["High"] >= p.target:
                close_pos(p, d, max(b["Open"], p.target), "target")
            elif p.days >= S["max_hold_days"]:
                close_pos(p, d, b["Close"], "time")
            else:
                if b["Close"] >= p.entry + S["breakeven_at_r"] * (p.entry - p.init_stop):
                    p.stop = max(p.stop, p.entry)
                p.high_close = max(p.high_close, b["Close"])
                if S.get("trail_atr"):
                    p.stop = max(p.stop, p.high_close - S["trail_atr"] * b["atr"])
                still.append(p)
        positions = still

        # 2) fill yesterday's buy-stop orders
        for t, plan, shares in pending:
            f = frames[t]
            if d not in f.index or any(p.ticker == t for p in positions):
                continue
            b = f.loc[d]
            if b["High"] < plan["entry"] or b["Open"] > plan["entry"] + 0.5 * plan["atr"]:
                continue
            fill = max(b["Open"], plan["entry"])
            need = shares * fill * (1 + cost)
            if need > cash:
                continue
            cash -= need
            p = Position(t, plan["setup"], d, fill, plan["stop"], plan["stop"], plan["target"], shares)
            if b["Low"] <= p.stop:              # stopped out the same day
                p.days = 1
                close_pos(p, d, p.stop, "stop")
            else:
                positions.append(p)
        pending = []

        # 3) mark to market, kill switch
        mtm = cash + sum(p.shares * frames[p.ticker]["Close"].asof(d) for p in positions)
        eq.append((d, mtm))
        peak = max(peak, mtm)
        if pause_left > 0:
            pause_left -= 1
            if pause_left == 0:
                peak = mtm                      # fresh start after the pause
        elif mtm < peak * (1 - RISK["kill_switch_dd"]):
            pause_left = RISK["kill_switch_pause_days"]
            kills.append(d)

        # 4) plan tomorrow's orders
        reg = regime.get(d, "risk_off")
        slots = RISK["max_positions"][reg] - len(positions)
        if pause_left > 0 or slots <= 0 or d not in setups:
            continue
        held = {p.ticker for p in positions}
        cands = sorted((c for c in setups[d] if c[0] not in held), key=lambda c: -c[1]["rs63"])
        for t, plan in cands[:slots]:
            risk_amt = mtm * RISK["risk_per_trade"] * RISK["size_mult"][reg]
            per_share = plan["entry"] - plan["stop"]
            shares = min(risk_amt / per_share, mtm * RISK["max_position_frac"] / plan["entry"])
            shares = round(shares, 4) if m["fractional"] else np.floor(shares)
            if shares > 0:
                pending.append((t, plan, shares))

    equity = pd.Series(dict(eq)).sort_index()
    bench = index_df["Close"].reindex(equity.index).ffill()
    return Result(market, equity, pd.DataFrame(trades), bench, regime, kills)


# ---------- metrics ----------
def _cagr(s: pd.Series) -> float:
    s = s.dropna()
    yrs = (s.index[-1] - s.index[0]).days / 365.25
    return (s.iloc[-1] / s.iloc[0]) ** (1 / yrs) - 1 if yrs > 0 else np.nan


def _maxdd(s: pd.Series) -> float:
    return (s / s.cummax() - 1).min()


def stats(res: Result, start=None, end=None) -> dict:
    eq = res.equity.loc[start:end]
    bm = res.benchmark.loc[start:end]
    tr = res.trades
    if len(tr):
        tr = tr[(tr["exit_date"] >= eq.index[0]) & (tr["exit_date"] <= eq.index[-1])]
    wins = tr[tr["pnl"] > 0] if len(tr) else tr
    losses = tr[tr["pnl"] <= 0] if len(tr) else tr
    pf = wins["pnl"].sum() / -losses["pnl"].sum() if len(losses) and losses["pnl"].sum() < 0 else np.nan
    in_mkt = 0.0
    if len(tr):
        days = sum(((r.exit_date - r.entry_date).days for r in tr.itertuples()))
        in_mkt = days / max((eq.index[-1] - eq.index[0]).days, 1)
    return {
        "period": f"{eq.index[0].date()} to {eq.index[-1].date()}",
        "cagr": _cagr(eq), "max_dd": _maxdd(eq),
        "bench_cagr": _cagr(bm), "bench_max_dd": _maxdd(bm),
        "trades": len(tr), "trades_per_year": len(tr) / max((eq.index[-1] - eq.index[0]).days / 365.25, 1e-9),
        "win_rate": len(wins) / len(tr) if len(tr) else np.nan,
        "avg_r": tr["r"].mean() if len(tr) else np.nan,
        "profit_factor": pf,
        "worst_losing_streak": _streak(tr),
        "position_days_per_calendar_day": in_mkt,
    }


def _streak(tr) -> int:
    best = cur = 0
    for p in (tr.sort_values("exit_date")["pnl"] if len(tr) else []):
        cur = cur + 1 if p <= 0 else 0
        best = max(best, cur)
    return best
