import sys, itertools, pandas as pd, numpy as np
sys.path.insert(0, __import__("os").path.join(__import__("os").path.dirname(__file__), ".."))
from vriddhi import backtest as bt
from vriddhi.config import STRATEGY as S
base=dict(S)
grid=[dict(setups=[st],target_r=None,trail_atr=ta,max_hold_days=mh,trend_lookback=lb)
      for st in ["trend","pullback"] for ta in [3.0,4.0,5.0] for mh in [30,60] for lb in ([20,55] if st=="trend" else [20])]
data={m:bt.load_market(m,"2014-01-01") for m in ["IN","US"]}
for m in ["IN","US"]:
    yr={}
    for i,g in enumerate(grid):
        S.clear(); S.update(base); S.update(g)
        r=bt.run(m,data=data[m], capital=None)
        e=r.equity
        yr[i]=e.groupby(e.index.year).last().pct_change()  # yearly returns
        yr[i].iloc[0]=e.groupby(e.index.year).last().iloc[0]/e.iloc[0]-1
    Y=pd.DataFrame(yr)
    bench=data[m][1]["Close"]; b=bench.groupby(bench.index.year).last().pct_change()
    picks=[]; wf=[]
    for y in range(2017,2027):
        past=Y.loc[2014:y-1]
        score=(1+past).prod()           # best compounded return so far
        best=score.idxmax(); picks.append((y,best)); wf.append(Y.loc[y,best])
    wf=pd.Series(wf,index=range(2017,2027))
    print(m,"walk-forward yearly:",(wf*100).round(1).to_dict())
    print(m,"index yearly       :",(b.loc[2017:2026]*100).round(1).to_dict())
    print(m,"WF CAGR %.3f  index CAGR %.3f" % ((1+wf).prod()**(1/len(wf))-1, (1+b.loc[2017:2026]).prod()**(1/10)-1))
    print(m,"picked:",[ (y,grid[i]['setups'][0],grid[i]['trail_atr'],grid[i]['max_hold_days'],grid[i]['trend_lookback']) for y,i in picks])
    best_all=(1+Y.loc[2014:2026]).prod().sort_values(ascending=False).head(3)
    print(m,"best in hindsight (cheating):",[(grid[i]['setups'][0],grid[i]['trail_atr'],grid[i]['max_hold_days'],grid[i]['trend_lookback'],round(v**(1/13)-1,3)) for i,v in best_all.items()])
