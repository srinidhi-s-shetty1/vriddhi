# 🌱 Vriddhi

Systematic swing and momentum research for NSE (India) and US stocks. It works like an independent
consultant: it tells you about opportunities and the reasoning behind them, and **you place every order yourself**.
It never connects to Kite, INDMoney or any broker.

> Vriddhi is a personal research and learning tool, not financial advice. Signals can and will be wrong.

## Status: PAPER MODE
The round 1 and 2 backtests found **no edge** in the swing rules, and only an unproven one in monthly momentum
(see `results/BACKTEST_REPORT.md`). Paper trade for 3–6 months. Move real money only if live paper results
match the backtest over 30+ closed trades, and then only from the existing ₹25K / $290 trading balances.

## What it does each day (after market close)
1. **Market regime**: index vs its 50/200-day averages, VIX spike check, and a news-mood check from Google News headlines.
   Negative news lowers the regime one step. Risk-on allows 3 new swing trades, neutral 2 (half size), risk-off none.
2. **Swing setups**: pullbacks in uptrends and volume breakouts, on liquid Nifty and US large-cap names.
3. **Quality screen**: ROE ≥ 15%, debt/equity ≤ 1, earnings growth ≥ 0 (current data, from Yahoo).
4. **Trade plan**: buy-stop entry, initial stop, 3 ATR trailing stop, 30-day time limit, size from 1% risk.
5. **Monthly momentum basket**: 5 strongest stocks (6-month return), reviewed on the last trading day of the month.
6. Writes `output/latest_<IN|US>.json`, updates the paper journal, sends a Telegram summary.

## Architecture ($0 a month)
GitHub Actions runs the daily job (17:00 IST India, 04:00 IST US) → results go to **Neon Postgres** →
the **Streamlit dashboard on Render** (free, password protected) reads them → **Telegram** sends alerts.
Without `DATABASE_URL`, everything falls back to files in `output/`, which is handy on your own PC.

**Step-by-step Windows setup: [docs/SETUP_WINDOWS.md](docs/SETUP_WINDOWS.md).**

## Run it locally
```powershell
pip install -r requirements.txt
copy .env.example .env           # then fill in your values
python run_daily.py IN US        # today's signals (run after the market closes)
streamlit run dashboard.py       # dashboard at http://localhost:8501
python run_backtest.py           # rerun the backtest
```
All rules and money settings live in `vriddhi/config.py`.

## Swapping to paid data later
`vriddhi/data.py` defines `PriceProvider` and `FundamentalsProvider`. Write a class for the new source
(e.g. Kite Connect historical API, EODHD) and return it from `default_prices()` / `default_fundamentals()`.
Paid data with historical index membership is also what's needed to test momentum without survivorship bias.

## Layout
```
vriddhi/config.py      settings: capital, risk, rules, costs
vriddhi/data.py        swappable price and fundamentals sources (yfinance now)
vriddhi/universe.py    stock lists
vriddhi/strategy.py    indicators, regime, setups, plain-language reasons
vriddhi/sentiment.py   Google News RSS + VADER news mood
vriddhi/signals.py     builds the daily report per market
vriddhi/backtest.py    portfolio backtest with costs, regime limits, kill switch
vriddhi/paper.py       paper-trading journal, replayed with the backtest's rules
vriddhi/store.py       Neon Postgres storage (file fallback)
vriddhi/telegram.py    alert formatting and sending
run_daily.py, run_backtest.py, dashboard.py, research/
render.yaml            Render free web service (dashboard)
.github/workflows/     GitHub Actions daily job
docs/SETUP_WINDOWS.md  setup guide
```
