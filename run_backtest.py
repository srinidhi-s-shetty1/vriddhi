"""Run Vriddhi's backtest for both markets and print an honest summary."""
import json, sys
from vriddhi import backtest as bt
from vriddhi.config import BACKTEST, DISCLAIMER

out = {}
for mkt in sys.argv[1:] or ["IN", "US"]:
    res = bt.run(mkt)
    res.trades.to_csv(f"results/trades_{mkt}.csv", index=False)
    res.equity.to_csv(f"results/equity_{mkt}.csv", header=["equity"])
    out[mkt] = {
        "full": bt.stats(res),
        "in_sample": bt.stats(res, end=BACKTEST["in_sample_end"]),
        "out_of_sample": bt.stats(res, start=BACKTEST["in_sample_end"]),
        "kill_switch_fired": [str(d.date()) for d in res.kill_switch_days],
        "by_setup": res.trades.groupby("setup")["r"].agg(["count", "mean"]).round(3).to_dict() if len(res.trades) else {},
        "by_exit": res.trades["reason"].value_counts().to_dict() if len(res.trades) else {},
    }
json.dump(out, open("results/summary.json", "w"), indent=2, default=float)
print(json.dumps(out, indent=2, default=lambda x: round(float(x), 4)))
print(DISCLAIMER)
