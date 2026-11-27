# Vriddhi backtest report: round 1 (27 Nov 2026)

> Vriddhi is a personal research and learning tool, not financial advice.

## Verdict: no edge. Do not trade these rules with real money.

Rules were designed and tuned on 2014–2020 only, then tested once on 2021–Nov 2026 data they had never seen.
That unseen period is the one that matters, and the rules failed it in both markets.

| Market (capital) | Period | Vriddhi CAGR | Index CAGR | Vriddhi max drawdown | Index max drawdown | Trades | Win rate | Avg result per trade | Worst losing streak |
|---|---|---|---|---|---|---|---|---|---|
| India (₹25,000) | 2014–2020 (tuning) | −2.3% | +12.3% | −34.7% | −38.4% | 192 | 27% | −0.09R | 26 |
| India (₹25,000) | **2021–2026 (unseen)** | **−3.8%** | +10.8% | −36.7% | −17.2% | 185 | 28% | −0.05R | 17 |
| US ($290) | 2014–2020 (tuning) | +15.4% | +10.8% | −17.2% | −33.9% | 208 | 38% | +0.53R | 12 |
| US ($290) | **2021–2026 (unseen)** | **+1.9%** | +11.9% | −29.0% | −25.4% | 214 | 23% | 0.00R | 20 |

R = the amount risked on a trade (entry minus stop). +0.5R means you made half of what you risked.

## What was tested

- Universe: ~85 liquid Nifty names, ~80 US large caps. Signals on daily close, orders the next day.
- Setups: (a) pullback to the 20-day average in an uptrend, stock beating its index; (b) 55-day-high breakout on 1.5× volume.
- Market regime: index vs its 50/200-day averages, VIX spike filter. Fewer or no new trades when risk-off.
- Risk: 1% of equity per trade, max 3 positions, max 40% in one stock, pause for 20 days after a 10% drawdown.
- Exits: initial stop below the swing low, breakeven at +1R, 3 ATR trailing stop, 30-day time limit.
- Costs: India 0.22% per side plus ₹16 DP charge per sell; US 0.15% per side.
- Round 0 (2R target, 10-day limit) was worse: India −8.9%, US +1.7% a year even in the tuning period.

## What the numbers teach

1. **The US 2014–2020 result was a mirage.** +15% a year, beating the index, profit factor 2.1. Then it fell apart on unseen data.
   This is the most common way retail traders fool themselves: a backtest that looks great because it was fitted to the past.
2. **₹25,000 is too small for India.** The average position was ~₹4,150, so the fixed ₹16 DP charge plus STT took ~0.8% per round trip,
   about 0.2R off every trade. With ₹1 crore the same rules made +3.5% a year in 2014–2020 instead of −2.3%.
3. **Winners came from holding.** Trades that reached the 30-day limit averaged +3R; stops averaged −1.2R. Short, quick swings lost money after costs.
4. **Buying the index beat everything here.** Nifty and S&P 500 returned 11–12% a year with no effort. Any strategy must beat that after costs and tax to be worth your time.

## Known limitations (they make results look *better* than reality)

- Survivorship bias: today's index names were used for the whole period.
- Fundamentals and news sentiment are not in the backtest: free data has no point-in-time history.
- Taxes (STCG 20% India) are not deducted.

## Next research (tuning period only, then a fresh walk-forward test)

- Longer holds (trend following on weekly bars, 1–3 months), since that is where the edge appeared.
- Fewer, higher-quality trades in India so fixed costs matter less.
- Walk-forward testing: re-tune every year on the past, test on the next year, never peek.

---

# Round 2: walk-forward tests (27 Nov 2026)

## Longer-hold swing rules: still no edge

Each year from 2017, I picked the best of 18 rule variants (pullback or trend entry, 3–5 ATR trailing stop,
30–60 day holds) using only earlier years, then traded it on the next year. This is what a real trader could have done.

| Market | Walk-forward CAGR 2017–2026 | Index CAGR |
|---|---|---|
| India (₹25,000) | +3.8% | +12.1% |
| US ($290) | +3.4% | +12.4% |

Even picking the best variant with hindsight (cheating) gave only +2.3% (India) and +8.1% (US).
One useful trait: in 2022 the US index fell 19% and the rules lost only 5.6%, because the regime filter kept them mostly in cash.

## Monthly momentum rotation: promising, but not proven

Hold the 5–10 strongest stocks (6- or 12-month return), above their 200-day average, swap monthly,
go to cash when the index is below its 200-day average. Standard textbook settings, no tuning.

| Market | Version | CAGR 2015–2026 | Max drawdown | Index CAGR | Index max drawdown | 2021–2026 CAGR | Index 2021–2026 |
|---|---|---|---|---|---|---|---|
| India | top 10, 6-month | +11.3% | −27.3% | +9.9% | −38.4% | +20.1% | +10.8% |
| India | top 5, 12-month | +10.3% | −24.0% | +9.9% | −38.4% | +17.3% | +10.8% |
| US | top 10, 6-month | +14.0% | −30.9% | +11.1% | −33.9% | +7.4% | +11.9% |

**Why I don't trust this yet:** survivorship bias hits momentum hardest. The India list includes names like HAL, Trent,
Polycab and Persistent partly *because* they went up and joined the index. A fair test needs historical index
membership (paid data, or NSE's published momentum index as a real-world check) plus live paper trading.
