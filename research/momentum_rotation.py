import sys, pandas as pd, numpy as np
sys.path.insert(0, __import__("os").path.join(__import__("os").path.dirname(__file__), ".."))
from vriddhi import backtest as bt
from vriddhi.config import MARKETS
for m in ["IN","US"]:
    stocks, idx, vol = bt.load_market(m,"2014-01-01")
    C=pd.DataFrame({t:d["Close"] for t,d in stocks.items()}).reindex(idx.index).ffill()
    TV=pd.DataFrame({t:(d["Close"]*d["Volume"]).rolling(20).mean() for t,d in stocks.items()}).reindex(idx.index).ffill()
    ic=idx["Close"]; on=(ic>ic.rolling(200).mean())
    sma200=C.rolling(200).mean()
    cost=MARKETS[m]["cost_pct"]; cap0=MARKETS[m]["capital"]; fixed=MARKETS[m]["fixed_sell_cost"]
    for N,look in [(5,126),(5,252),(10,126)]:
        mom=C.shift(5).pct_change(look-5)
        rebal=C.groupby([C.index.year,C.index.month]).tail(1).index
        eq=cap0; hold={}; curve=[]; turns=0
        dates=C.index[C.index>="2015-01-01"]
        last=None
        for d in dates:
            if last is not None and hold:
                r=sum(w*(C.at[d,t]/C.at[last,t]) for t,w in hold.items())
                cashw=1-sum(hold.values())
                eq*= (r+cashw)
                tot=sum(w*(C.at[d,t]/C.at[last,t]) for t,w in hold.items())+cashw
                hold={t:w*(C.at[d,t]/C.at[last,t])/tot for t,w in hold.items()}
            if d in rebal:
                elig=(C.loc[d]>sma200.loc[d])&(TV.loc[d]>=(20e7 if m=="IN" else 50e6))
                sc=mom.loc[d][elig].dropna().sort_values(ascending=False)
                new= {t:1/N for t in sc.index[:N]} if on.loc[d] else {}
                sells=[t for t in hold if t not in new]; buys=[t for t in new if t not in hold]
                turnover=sum(abs(new.get(t,0)-hold.get(t,0)) for t in set(new)|set(hold))
                eq-= eq*turnover*cost + fixed*len(sells)
                hold=new
            curve.append((d,eq)); last=d
        e=pd.Series(dict(curve))
        b=ic.reindex(e.index)
        def cagr(s): return (s.iloc[-1]/s.iloc[0])**(365.25/(s.index[-1]-s.index[0]).days)-1
        def dd(s): return (s/s.cummax()-1).min()
        yrs=(e.groupby(e.index.year).last()/e.groupby(e.index.year).first()-1)
        oos=e.loc["2021":]; boos=b.loc["2021":]
        print(f"{m} top{N} {look}d: CAGR {cagr(e):+.3f} DD {dd(e):+.3f} | index {cagr(b):+.3f} DD {dd(b):+.3f} | 2021+: {cagr(oos):+.3f} vs {cagr(boos):+.3f}")
