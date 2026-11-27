"""Telegram alerts. Needs TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID environment variables
(store them as GitHub Actions secrets, never in code). Without them, prints instead."""
from __future__ import annotations

import json
import os
import urllib.request


def send(text: str) -> bool:
    token, chat = os.environ.get("TELEGRAM_BOT_TOKEN"), os.environ.get("TELEGRAM_CHAT_ID")
    if not token or not chat:
        print("[telegram dry run]\n" + text)
        return False
    for i in range(0, len(text), 3900):  # Telegram limit is 4096 chars
        body = json.dumps({"chat_id": chat, "text": text[i:i + 3900], "parse_mode": "HTML",
                           "disable_web_page_preview": True}).encode()
        req = urllib.request.Request(f"https://api.telegram.org/bot{token}/sendMessage", data=body,
                                     headers={"Content-Type": "application/json"})
        urllib.request.urlopen(req, timeout=20).read()
    return True


def format_report(r: dict) -> str:
    cur = "₹" if r["currency"] == "INR" else "$"
    regime_emoji = {"risk_on": "🟢", "neutral": "🟡", "risk_off": "🔴"}[r["regime"]]
    lines = [f"<b>Vriddhi · {r['name']} · {r['as_of']}</b> (PAPER)",
             f"{regime_emoji} Market: <b>{r['regime'].replace('_', '-')}</b>"
             f" (trend {r['regime_trend'].replace('_', '-')}, news {r['news'].get('label', 'n/a')})",
             f"New swing trades allowed today: {r['max_new_swing_trades']}", ""]
    act = [s for s in r["swing"] if s["actionable"]]
    if act:
        lines.append("<b>Swing setups for tomorrow</b>")
        for s in act:
            lines += [f"• <b>{s['ticker']}</b> ({s['setup']}) {s.get('name') or ''}",
                      f"  Buy only above {cur}{s['entry_above']}, stop {cur}{s['stop']}, qty {s['shares']}"
                      f" (~{cur}{s['position_value']}, risk {cur}{s['risk_amount']})",
                      f"  Exit: {s['trail']}", f"  Why: {s['why']}",
                      f"  Fundamentals: {s.get('fundamentals', 'not checked')}"]
    else:
        lines.append("No swing setup passes today. Doing nothing is a position too.")
    skipped = [s["ticker"] for s in r["swing"] if not s["actionable"]]
    if skipped:
        lines.append(f"Also triggered but filtered out: {', '.join(skipped[:10])}")
    mom = r["momentum"]
    lines.append("")
    if mom["rebalance_today"]:
        lines.append("<b>Monthly momentum basket (rebalance today)</b>")
        lines += [f"• {p['ticker']} ({p['momentum']:+.0%} over 6 months)" for p in mom["picks"]] or ["• Cash"]
        lines.append(mom["note"])
    else:
        lines.append("Momentum basket: no change until month end.")
    lines += ["", f"<i>{r['disclaimer']}</i>"]
    return "\n".join(lines)
