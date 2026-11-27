"""Daily Vriddhi run:  python run_daily.py IN   (or US, or both: IN US)

Builds each market's report, updates the paper journal and momentum baskets, saves
everything to Neon (or output/ files if DATABASE_URL is not set) and sends Telegram."""
import sys

from vriddhi import paper, store
from vriddhi.signals import run_market
from vriddhi.telegram import format_report, send


def main(markets):
    journal = store.load_journal()
    for mkt in markets:
        report, frames = run_market(mkt)
        journal = paper.update(journal, mkt, report, frames)
        if report["momentum"]["rebalance_today"]:
            store.save_basket(mkt, report["as_of"], report["momentum"]["picks"])
        store.save_report(report)
        send(format_report(report))
    store.save_journal(journal)


if __name__ == "__main__":
    main([m.upper() for m in sys.argv[1:]] or ["IN", "US"])
