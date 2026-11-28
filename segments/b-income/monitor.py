"""Segment B daily monitor: prices, yields, dividends and ex-dividend dates for holdings.yaml.

Alerts (via core.notify, thresholds from config/rules.yaml `income:`):
  - dividend_cut:     last payment (vs median of the 6 before it) or trailing-12-month total
                      down by dividend_cut_pct or more
  - dividend_watch:   last payment down by dividend_watch_pct or more (ETF payouts like VNQ
                      vary each quarter, so this fires on noise too)
  - yield_range:      trailing yield outside yield_range_pct
  - weight_cap:       a held position above max_single_holding_pct (needs `positions:` in holdings.yaml)
  - data_stale:       latest price older than stale_data_days

Read-only: it never trades. Run from the repo root:  python segments/b-income/monitor.py
"""
from __future__ import annotations
import logging
import sys
from datetime import date
from pathlib import Path

import pandas as pd
import yaml
import yfinance as yf

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.config import rules  # noqa: E402
from core.data import history  # noqa: E402
from core.notify import alert  # noqa: E402

HERE = Path(__file__).resolve().parent
SEGMENT = "income"


def next_ex_date(ticker: str):
    """Upcoming ex-dividend date from Yahoo's calendar. Often missing for funds — unconfirmed data."""
    logging.getLogger("yfinance").setLevel(logging.CRITICAL)  # funds have no calendar: quiet 404s
    try:
        cal = yf.Ticker(ticker).calendar or {}
        d = cal.get("Ex-Dividend Date")
        d = pd.Timestamp(d).date() if d else None
        return d if d and d >= date.today() else None   # Yahoo sometimes returns the last, past date
    except Exception:
        return None


def check(ticker: str, r: dict, today: pd.Timestamp) -> tuple[dict, list[tuple[str, str]]]:
    h = history(ticker)
    price, as_of = float(h["Close"].iloc[-1]), h.index[-1]
    divs = h["Dividends"][h["Dividends"] > 0]
    ttm = divs[divs.index > as_of - pd.Timedelta(days=365)].sum()
    prior_ttm = divs[(divs.index > as_of - pd.Timedelta(days=730)) &
                     (divs.index <= as_of - pd.Timedelta(days=365))].sum()
    yld = ttm / price if price else float("nan")

    last = float(divs.iloc[-1]) if len(divs) else float("nan")
    ref = float(divs.iloc[-7:-1].median()) if len(divs) >= 2 else float("nan")
    last_drop = 1 - last / ref if len(divs) >= 2 and ref else 0.0
    ttm_drop = 1 - ttm / prior_ttm if prior_ttm else 0.0
    detail = (f"{ticker} last {last:.4f} vs usual {ref:.4f} ({-last_drop:+.1%}); "
              f"12m {ttm:.2f} vs prior 12m {prior_ttm:.2f} ({-ttm_drop:+.1%})")

    alerts = []
    if r.get("alert_on_dividend_cut", True):
        if last_drop >= r["dividend_cut_pct"] or ttm_drop >= r["dividend_cut_pct"]:
            alerts.append(("dividend_cut", detail))
        elif last_drop >= r["dividend_watch_pct"]:
            alerts.append(("dividend_watch", detail))
    lo, hi = r["yield_range_pct"]
    if not lo <= yld <= hi:
        alerts.append(("yield_range", f"{ticker} trailing yield {yld:.1%} outside {lo:.0%}-{hi:.0%}"))
    age = (today - as_of).days
    if age > r["stale_data_days"]:
        alerts.append(("data_stale", f"{ticker} latest price is {age} days old ({as_of.date()})"))

    row = {
        "ticker": ticker, "as_of": as_of.date(), "price": price,
        "ttm_dividends": ttm, "prior_ttm_dividends": prior_ttm,
        "ttm_change_%": (ttm / prior_ttm - 1) * 100 if prior_ttm else float("nan"),
        "yield_%": yld * 100,
        "last_dividend": last, "last_ex_date": divs.index[-1].date() if len(divs) else None,
        "usual_dividend": ref, "next_ex_date": next_ex_date(ticker),
    }
    return row, alerts


def main() -> None:
    r = rules()[SEGMENT]
    with open(HERE / "holdings.yaml", encoding="utf-8") as f:
        h = yaml.safe_load(f)
    tickers = [x["ticker"] for x in h["holdings"]]
    today = pd.Timestamp(date.today())

    rows, alerts = [], []
    for t in tickers:
        try:
            row, a = check(t, r, today)
        except Exception as e:
            row, a = {"ticker": t}, [("data_error", f"{t}: {e}")]
        rows.append(row)
        alerts += a
    df = pd.DataFrame(rows).set_index("ticker")

    positions = h.get("positions") or {}
    if positions:
        value = {t: positions.get(t, 0) * df.loc[t, "price"] for t in tickers}
        total = sum(value.values())
        df["weight_%"] = [value[t] / total * 100 if total else 0 for t in tickers]
        cap = r["max_single_holding_pct"]
        for t in tickers:
            if total and value[t] / total > cap:
                alerts.append(("weight_cap", f"{t} is {value[t] / total:.1%} of portfolio > {cap:.0%}"))

    out = ROOT / "data" / "b-income" / f"monitor_{today:%Y%m%d}.csv"
    out.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out)

    pd.set_option("display.width", 220)
    pd.set_option("display.max_columns", 20)
    print(f"Segment B monitor {today.date()}  (autonomy {r['autonomy']}: alerts only, no orders)\n")
    print(df.round(3).to_string())
    if not positions:
        print("\nWeight check skipped: no `positions:` in holdings.yaml yet.")
    print()
    for kind, msg in alerts:
        alert(SEGMENT, kind, msg)
    if not alerts:
        print("No alerts.")
    print(f"\nSaved to {out}")


if __name__ == "__main__":
    main()
