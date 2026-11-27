"""Where Vriddhi keeps its results.

With DATABASE_URL set (your Neon connection string), everything goes to Postgres, so the
GitHub Actions job and the Render dashboard share one source of truth.
Without it, files under output/ are used, which is handy on your own PC.
"""
from __future__ import annotations

import json
import os

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "output")

try:  # read a local .env file if python-dotenv is installed
    from dotenv import load_dotenv

    load_dotenv(os.path.join(ROOT, ".env"))
except ImportError:
    pass

_engine = None


def engine():
    """SQLAlchemy engine for Neon, or None for file mode."""
    global _engine
    url = os.environ.get("DATABASE_URL", "").strip()
    if not url:
        return None
    if _engine is None:
        from sqlalchemy import create_engine

        if url.startswith("postgres://"):
            url = "postgresql://" + url[len("postgres://"):]
        if url.startswith("postgresql://"):
            url = "postgresql+psycopg://" + url[len("postgresql://"):]
        # Neon sleeps when idle; pre_ping reconnects cleanly after it wakes.
        _engine = create_engine(url, pool_pre_ping=True, pool_size=2, max_overflow=0)
        _init(_engine)
    return _engine


def _init(eng):
    from sqlalchemy import text

    with eng.begin() as c:
        c.execute(text("""CREATE TABLE IF NOT EXISTS reports (
            market TEXT NOT NULL, as_of DATE NOT NULL, body TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP, PRIMARY KEY (market, as_of))"""))
        c.execute(text("""CREATE TABLE IF NOT EXISTS momentum_baskets (
            as_of DATE NOT NULL, market TEXT NOT NULL, ticker TEXT NOT NULL,
            momentum DOUBLE PRECISION, close DOUBLE PRECISION, PRIMARY KEY (as_of, market, ticker))"""))


# ---------- daily reports ----------
def save_report(r: dict) -> None:
    eng = engine()
    body = json.dumps(r, default=str)
    if eng is None:
        os.makedirs(os.path.join(OUT, "history"), exist_ok=True)
        for p in (f"latest_{r['market']}.json", f"history/{r['as_of']}_{r['market']}.json"):
            with open(os.path.join(OUT, p), "w") as fh:
                fh.write(body)
        return
    from sqlalchemy import text

    with eng.begin() as c:
        c.execute(text("DELETE FROM reports WHERE market = :m AND as_of = :d"), {"m": r["market"], "d": r["as_of"]})
        c.execute(text("INSERT INTO reports (market, as_of, body) VALUES (:m, :d, :b)"),
                  {"m": r["market"], "d": r["as_of"], "b": body})


def latest_report(market: str) -> dict | None:
    eng = engine()
    if eng is None:
        p = os.path.join(OUT, f"latest_{market}.json")
        return json.load(open(p)) if os.path.exists(p) else None
    from sqlalchemy import text

    with eng.connect() as c:
        row = c.execute(text("SELECT body FROM reports WHERE market = :m ORDER BY as_of DESC LIMIT 1"),
                        {"m": market}).fetchone()
    return json.loads(row[0]) if row else None


# ---------- paper journal ----------
JOURNAL_COLS = ["signal_date", "market", "ticker", "setup", "entry_above", "stop", "shares", "atr",
                "status", "fill_date", "fill", "exit_date", "exit", "r", "reason"]


def load_journal() -> pd.DataFrame:
    eng = engine()
    if eng is None:
        p = os.path.join(OUT, "paper_swing.csv")
        df = pd.read_csv(p, dtype={"ticker": str}) if os.path.exists(p) else pd.DataFrame(columns=JOURNAL_COLS)
    else:
        from sqlalchemy import inspect

        df = (pd.read_sql_table("paper_swing", eng) if inspect(eng).has_table("paper_swing")
              else pd.DataFrame(columns=JOURNAL_COLS))
    for c in JOURNAL_COLS:
        if c not in df:
            df[c] = None
    return df[JOURNAL_COLS].astype(object)


def save_journal(df: pd.DataFrame) -> None:
    eng = engine()
    if eng is None:
        os.makedirs(OUT, exist_ok=True)
        df.to_csv(os.path.join(OUT, "paper_swing.csv"), index=False)
    else:  # the journal is small (a few hundred rows a year), so a full rewrite is fine
        df.to_sql("paper_swing", eng, if_exists="replace", index=False)


# ---------- momentum baskets ----------
def save_basket(market: str, as_of: str, picks: list[dict]) -> None:
    eng = engine()
    if eng is None:
        p = os.path.join(OUT, "paper_momentum.csv")
        old = pd.read_csv(p) if os.path.exists(p) else pd.DataFrame()
        new = pd.DataFrame([{"as_of": as_of, "market": market, **x} for x in picks])
        if len(old):
            old = old[~((old["as_of"] == as_of) & (old["market"] == market))]
        os.makedirs(OUT, exist_ok=True)
        pd.concat([old, new]).to_csv(p, index=False)
        return
    from sqlalchemy import text

    with eng.begin() as c:
        c.execute(text("DELETE FROM momentum_baskets WHERE as_of = :d AND market = :m"), {"d": as_of, "m": market})
        for x in picks:
            c.execute(text("INSERT INTO momentum_baskets VALUES (:d, :m, :t, :mo, :cl)"),
                      {"d": as_of, "m": market, "t": x["ticker"], "mo": x["momentum"], "cl": x["close"]})


def load_baskets() -> pd.DataFrame:
    eng = engine()
    if eng is None:
        p = os.path.join(OUT, "paper_momentum.csv")
        return pd.read_csv(p) if os.path.exists(p) else pd.DataFrame()
    return pd.read_sql("SELECT * FROM momentum_baskets ORDER BY as_of DESC, market, momentum DESC", eng)
