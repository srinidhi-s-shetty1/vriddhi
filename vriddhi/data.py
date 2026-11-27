"""Data layer. Every source sits behind a small interface so a paid or broker
feed (Kite Connect, Polygon, EODHD...) can replace yfinance without touching
the strategy, backtest or alerts.
"""
from __future__ import annotations

import os
import time
from abc import ABC, abstractmethod

import pandas as pd

CACHE_DIR = os.environ.get("VRIDDHI_CACHE", os.path.join(os.path.dirname(__file__), "..", "cache"))


class PriceProvider(ABC):
    @abstractmethod
    def history(self, tickers: list[str], start: str, end: str | None = None) -> dict[str, pd.DataFrame]:
        """Return {ticker: DataFrame[Open, High, Low, Close, Volume]} of adjusted daily bars."""


class FundamentalsProvider(ABC):
    @abstractmethod
    def snapshot(self, ticker: str) -> dict:
        """Return current fundamentals: roe, debt_to_equity (ratio), earnings_growth, sector."""


class YFinancePrices(PriceProvider):
    def __init__(self, cache: bool = True, max_age_hours: float = 12):
        self.cache = cache
        self.max_age = max_age_hours * 3600
        os.makedirs(CACHE_DIR, exist_ok=True)

    def _path(self, t: str) -> str:
        return os.path.join(CACHE_DIR, t.replace("^", "_").replace("&", "and") + ".csv")

    def history(self, tickers, start, end=None):
        import yfinance as yf

        out, todo = {}, []
        for t in tickers:
            p = self._path(t)
            if self.cache and os.path.exists(p) and time.time() - os.path.getmtime(p) < self.max_age:
                df = pd.read_csv(p, index_col=0, parse_dates=True)
                if len(df) and str(df.index[0].date()) <= start:
                    out[t] = df
                    continue
            todo.append(t)
        for i in range(0, len(todo), 40):
            chunk = todo[i : i + 40]
            raw = yf.download(chunk, start=start, end=end, auto_adjust=True, progress=False,
                              group_by="ticker", threads=True)
            for t in chunk:
                try:
                    df = raw[t] if len(chunk) > 1 else raw
                    if isinstance(df.columns, pd.MultiIndex):
                        df = df.droplevel(0, axis=1)
                    df = df[["Open", "High", "Low", "Close", "Volume"]].dropna(subset=["Close"])
                except KeyError:
                    continue
                if len(df) < 60:
                    continue
                df.index = pd.to_datetime(df.index).tz_localize(None)
                out[t] = df
                if self.cache:
                    df.to_csv(self._path(t))
        return out


class YFinanceFundamentals(FundamentalsProvider):
    def snapshot(self, ticker):
        import yfinance as yf

        try:
            info = yf.Ticker(ticker).info or {}
        except Exception:
            info = {}
        de = info.get("debtToEquity")
        return {
            "roe": info.get("returnOnEquity"),
            # yfinance reports D/E as a percentage (e.g. 45.2 means 0.452)
            "debt_to_equity": de / 100 if isinstance(de, (int, float)) else None,
            "earnings_growth": info.get("earningsGrowth"),
            "sector": info.get("sector"),
            "name": info.get("shortName") or ticker,
        }


def default_prices() -> PriceProvider:
    return YFinancePrices()


def default_fundamentals() -> FundamentalsProvider:
    return YFinanceFundamentals()
