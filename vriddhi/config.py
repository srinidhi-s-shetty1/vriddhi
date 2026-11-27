"""Vriddhi settings. Change numbers here, not in the code.

Every value below is a rule, not a prediction. Vriddhi is an educational
research tool, not financial advice.
"""

DISCLAIMER = (
    "Vriddhi is a personal research and learning tool, not financial advice. "
    "Signals can and will be wrong. You place every order yourself and own every decision."
)

MARKETS = {
    "IN": {
        "name": "India (NSE)",
        "index": "^NSEI",          # Nifty 50 for the market regime
        "vol_index": "^INDIAVIX",
        "currency": "INR",
        "capital": 25_000,
        "fractional": False,       # Kite: whole shares only
        # Costs per side as a fraction of trade value (STT 0.1%, exchange/SEBI/stamp ~0.02%,
        # slippage ~0.1%) plus a fixed DP charge on each sell.
        "cost_pct": 0.0022,
        "fixed_sell_cost": 16.0,
        "universe": "nifty_liquid",
    },
    "US": {
        "name": "United States",
        "index": "^GSPC",          # S&P 500
        "vol_index": "^VIX",
        "currency": "USD",
        "capital": 290,
        "fractional": True,        # INDMoney allows fractional US shares
        # No commission assumed, but spread/slippage on small fractional orders ~0.15%.
        "cost_pct": 0.0015,
        "fixed_sell_cost": 0.0,
        "universe": "us_large",
    },
}

RISK = {
    "risk_per_trade": 0.01,        # 1% of current equity lost if the stop is hit
    "max_position_frac": 0.40,     # no single position above 40% of equity
    "max_positions": {"risk_on": 3, "neutral": 2, "risk_off": 0},
    "size_mult": {"risk_on": 1.0, "neutral": 0.5, "risk_off": 0.0},
    "kill_switch_dd": 0.10,        # pause new entries after a 10% fall from peak equity
    "kill_switch_pause_days": 20,  # trading days to sit out after the kill switch fires
}

STRATEGY = {
    "atr_len": 14,
    "max_stop_atr": 2.5,           # skip trades whose stop would be wider than this
    # v2 rules, chosen on 2014-2020 data only: no fixed target, let winners run
    # with a 3 ATR trailing stop. A 2R target and 10-day limit lost money in testing.
    "target_r": None,              # None = no fixed target; or e.g. 2.0 for a 2R target
    "trail_atr": 3.0,              # trailing stop: highest close minus 3 ATR
    "breakeven_at_r": 1.0,         # move stop to entry once price is +1R
    "max_hold_days": 30,           # time stop: exit after ~6 weeks whatever happens
    "entry_buffer": 0.001,         # buy-stop 0.1% above the signal day's high
    "breakout_lookback": 55,
    "min_avg_turnover": {"IN": 20e7, "US": 50e6},  # 20-day average traded value
}

FUNDAMENTALS = {
    # Applied to live signals only. Free data has no point-in-time history of these,
    # so the backtest cannot test them honestly. That is a known limitation.
    "min_roe": 0.15,
    "max_debt_to_equity": 1.0,     # yfinance reports D/E in percent; handled in code
    "min_earnings_growth": 0.0,
}

BACKTEST = {
    "start": "2014-01-01",
    "in_sample_end": "2020-12-31",  # rules were designed without looking past this date
}

STRATEGY["setups"] = ["pullback", "breakout"]   # "trend" exists for research only

MOMENTUM = {
    # Textbook settings, deliberately not tuned (see results/BACKTEST_REPORT.md, round 2).
    "lookback_days": 126,          # ~6 months, skipping the most recent week
    "top_n": 5,                    # 5 not 10: with Rs25K / $290, 10 positions are too small
    "min_avg_turnover": {"IN": 20e7, "US": 50e6},
}
