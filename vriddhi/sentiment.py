"""News and geopolitical mood from free RSS headlines, scored with VADER (free, local).

This is a blunt tool: it only lowers risk when headlines are broadly negative. It never
creates a buy signal. Swap `score_headlines` for an LLM (e.g. Claude Haiku) later if wanted.
"""
from __future__ import annotations

import urllib.parse

QUERIES = {
    "IN": ["Indian stock market", "Sensex Nifty", "RBI policy", "India geopolitics trade"],
    "US": ["US stock market", "Federal Reserve", "Wall Street", "geopolitics markets"],
}


def fetch_headlines(market: str, per_query: int = 15) -> list[str]:
    import feedparser

    out = []
    loc = "hl=en-IN&gl=IN&ceid=IN:en" if market == "IN" else "hl=en-US&gl=US&ceid=US:en"
    for q in QUERIES[market]:
        url = f"https://news.google.com/rss/search?q={urllib.parse.quote(q + ' when:2d')}&{loc}"
        try:
            feed = feedparser.parse(url)
            out += [e.title for e in feed.entries[:per_query]]
        except Exception:
            continue
    return list(dict.fromkeys(out))


def score_headlines(headlines: list[str]) -> float | None:
    if not headlines:
        return None
    from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer

    an = SentimentIntensityAnalyzer()
    return sum(an.polarity_scores(h)["compound"] for h in headlines) / len(headlines)


def market_mood(market: str) -> dict:
    h = fetch_headlines(market)
    s = score_headlines(h)
    label = "unknown" if s is None else "negative" if s <= -0.15 else "positive" if s >= 0.15 else "mixed"
    return {"score": None if s is None else round(s, 3), "label": label, "count": len(h), "headlines": h[:8]}
