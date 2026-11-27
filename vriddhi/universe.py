"""Stock lists Vriddhi scans.

These are today's large, liquid names. Using today's list for a 10-year backtest
adds survivorship bias (stocks that collapsed or were dropped are missing), so
backtest results will look better than reality. Replace with point-in-time index
membership when moving to a paid data source.
"""

NIFTY_LIQUID = [
    "RELIANCE", "TCS", "HDFCBANK", "ICICIBANK", "INFY", "BHARTIARTL", "ITC", "SBIN",
    "LT", "HINDUNILVR", "KOTAKBANK", "AXISBANK", "BAJFINANCE", "MARUTI", "SUNPHARMA",
    "HCLTECH", "TITAN", "ASIANPAINT", "ULTRACEMCO", "NTPC", "POWERGRID", "TATASTEEL",
    "M&M", "WIPRO", "NESTLEIND", "ONGC", "JSWSTEEL", "ADANIPORTS", "COALINDIA",
    "TECHM", "BAJAJFINSV", "GRASIM", "HINDALCO", "DRREDDY", "CIPLA", "BRITANNIA",
    "EICHERMOT", "HEROMOTOCO", "BAJAJ-AUTO", "APOLLOHOSP", "DIVISLAB", "TATACONSUM",
    "INDUSINDBK", "SBILIFE", "HDFCLIFE", "BPCL", "SHREECEM", "PIDILITIND", "DABUR",
    "GODREJCP", "HAVELLS", "SIEMENS", "DLF", "AMBUJACEM", "BERGEPAINT", "MARICO",
    "COLPAL", "LUPIN", "TORNTPHARM", "BIOCON", "MCDOWELL-N", "BANKBARODA", "PNB",
    "CANBK", "BEL", "HAL", "TRENT", "TVSMOTOR", "VOLTAS", "MUTHOOTFIN", "PAGEIND",
    "BOSCHLTD", "MRF", "CHOLAFIN", "ICICIGI", "LTIM", "PERSISTENT", "MPHASIS",
    "COFORGE", "AUROPHARMA", "ZYDUSLIFE", "INDHOTEL", "IRCTC", "POLYCAB", "ASHOKLEY",
]

US_LARGE = [
    "AAPL", "MSFT", "AMZN", "GOOGL", "META", "NVDA", "BRK-B", "JPM", "V", "MA",
    "UNH", "JNJ", "PG", "HD", "XOM", "CVX", "LLY", "ABBV", "MRK", "PFE", "KO",
    "PEP", "COST", "WMT", "MCD", "DIS", "NFLX", "ADBE", "CRM", "ORCL", "CSCO",
    "INTC", "AMD", "QCOM", "TXN", "AVGO", "IBM", "ACN", "NKE", "SBUX", "LOW",
    "TGT", "BAC", "WFC", "GS", "MS", "C", "AXP", "BLK", "SCHW", "CAT", "DE",
    "HON", "GE", "MMM", "UPS", "UNP", "LMT", "RTX", "BA", "TMO", "DHR", "ABT",
    "MDT", "ISRG", "AMGN", "GILD", "BMY", "CVS", "CI", "NEE", "DUK", "SO",
    "LIN", "APD", "SHW", "AMT", "PLD", "BKNG", "TJX",
]


def tickers(universe: str) -> list[str]:
    if universe == "nifty_liquid":
        return [t + ".NS" for t in NIFTY_LIQUID]
    if universe == "us_large":
        return list(US_LARGE)
    raise ValueError(f"unknown universe {universe}")
