"""Vriddhi dashboard.  Run:  streamlit run dashboard.py"""
import hmac, os

import pandas as pd
import streamlit as st

from vriddhi import store
from vriddhi.config import DISCLAIMER

ROOT = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(ROOT, "results")

st.set_page_config(page_title="Vriddhi", page_icon="🌱", layout="wide")


def check_login() -> bool:
    """Single-user password gate. DASHBOARD_PASSWORD is required when hosted (Render sets RENDER)."""
    pw = os.environ.get("DASHBOARD_PASSWORD", "")
    if not pw:
        if os.environ.get("RENDER"):
            st.error("DASHBOARD_PASSWORD is not set on Render, so the dashboard stays locked.")
            return False
        return True  # running on your own PC
    if st.session_state.get("ok"):
        return True
    st.title("🌱 Vriddhi")
    entered = st.text_input("Password", type="password")
    if entered:
        if hmac.compare_digest(entered.encode(), pw.encode()):
            st.session_state["ok"] = True
            st.rerun()
        st.error("Wrong password.")
    return False


if not check_login():
    st.stop()

st.title("🌱 Vriddhi")
st.caption("Systematic swing and momentum research for NSE and US stocks. PAPER MODE.")
st.warning(DISCLAIMER)

REG = {"risk_on": "🟢 Risk-on", "neutral": "🟡 Neutral", "risk_off": "🔴 Risk-off"}
tabs = st.tabs(["India", "United States", "Paper journal", "Backtest"])

for tab, mkt in zip(tabs[:2], ["IN", "US"]):
    with tab:
        r = store.latest_report(mkt)
        if not r:
            st.info("No run yet. Run `python run_daily.py` first.")
            continue
        cur = "₹" if r["currency"] == "INR" else "$"
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("As of", r["as_of"])
        c2.metric("Market regime", REG[r["regime"]])
        c3.metric("News mood", f"{r['news'].get('label', 'n/a')} ({r['news'].get('score')})")
        c4.metric("New swing trades allowed", r["max_new_swing_trades"])

        st.subheader("Swing setups for the next session")
        if r["swing"]:
            df = pd.DataFrame(r["swing"])
            cols = [c for c in ["actionable", "ticker", "name", "setup", "entry_above", "stop", "shares",
                                "position_value", "risk_amount", "fundamentals"] if c in df]
            st.dataframe(df[cols], hide_index=True, width="stretch")
            for s in r["swing"]:
                if s["actionable"]:
                    with st.expander(f"Why {s['ticker']}?"):
                        st.write(s["why"])
                        st.write(f"Exit rule: {s['trail']}.")
        else:
            st.write("No setups today. Doing nothing is a position too.")

        st.subheader("Monthly momentum basket")
        st.caption(r["momentum"]["note"])
        if r["momentum"]["picks"]:
            st.dataframe(pd.DataFrame(r["momentum"]["picks"]), hide_index=True)
        st.write("Rebalance today." if r["momentum"]["rebalance_today"] else "No change until month end.")

        with st.expander("Headlines used for the news mood"):
            for h in r["news"].get("headlines", []):
                st.write("• " + h)

with tabs[2]:
    led = store.load_journal()
    if len(led):
        led["r"] = pd.to_numeric(led["r"], errors="coerce")
        closed = led[led["status"] == "closed"]
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Signals logged", len(led))
        c2.metric("Closed trades", len(closed))
        c3.metric("Win rate", f"{(closed['r'] > 0).mean():.0%}" if len(closed) else "n/a")
        c4.metric("Average R", f"{closed['r'].mean():+.2f}" if len(closed) else "n/a")
        st.caption("Compare with the backtest: it needs 30+ closed trades before the numbers mean much.")
        st.dataframe(led.sort_values("signal_date", ascending=False), hide_index=True, width="stretch")
    else:
        st.info("The paper journal starts with the first daily run.")
    baskets = store.load_baskets()
    if len(baskets):
        st.subheader("Momentum baskets")
        st.dataframe(baskets, hide_index=True)

with tabs[3]:
    st.write("Round 1 swing rules on each market's real capital. Verdict: **no edge**. Full report in "
             "`results/BACKTEST_REPORT.md`.")
    for mkt in ["IN", "US"]:
        p = os.path.join(RES, f"equity_{mkt}.csv")
        if os.path.exists(p):
            e = pd.read_csv(p, index_col=0, parse_dates=True)["equity"]
            st.subheader(mkt)
            st.line_chart(e)
