"""Compare the main portfolio (holdings.yaml) with the variants in variants.yaml, after costs.

Run from the repo root:  python segments/b-income/compare.py [--gross]
"""
from __future__ import annotations
import argparse
import copy
import sys
from datetime import date
from pathlib import Path

import pandas as pd
import yaml

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import backtest  # noqa: E402


def summarize(name: str, res: dict, who: str = "portfolio") -> dict:
    t = res["table"]
    ri_usd, ri_jpy = t.loc[(who, "reinvest", "USD")], t.loc[(who, "reinvest", "JPY")]
    po_usd, po_jpy = t.loc[(who, "payout", "USD")], t.loc[(who, "payout", "JPY")]
    years = (res["closes"].index[-1] - res["closes"].index[0]).days / 365.25
    return {
        "portfolio": name,
        "cagr_usd_%": ri_usd["cagr_pct"],
        "cagr_jpy_%": ri_jpy["cagr_pct"],
        "max_dd_usd_%": ri_usd["max_drawdown_pct"],
        "dd_2008_%": ri_usd["drawdown 2008 crisis (Oct 2007 - Dec 2009) pct"],
        "dd_2020_%": ri_usd["drawdown 2020 COVID (2020) pct"],
        "cash_paid_usd": po_usd["cash_paid_total"],
        "cash_paid_jpy": po_jpy["cash_paid_total"],
        "avg_cash_yield_on_start_%": po_usd["cash_paid_total"] / res["start_usd"] / years * 100,
        "payout_value_plus_cash_usd": po_usd["value_plus_cash"],
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--gross", action="store_true")
    args = ap.parse_args()

    base = backtest.load_holdings()
    with open(HERE / "variants.yaml", encoding="utf-8") as f:
        variants = yaml.safe_load(f)["variants"]

    portfolios = {base["name"]: base}
    for name, holdings in variants.items():
        h = copy.deepcopy(base)
        h["name"], h["holdings"] = name, holdings
        portfolios[name] = h

    # Same start date for all, so the comparison is fair.
    from core.data import closes_and_dividends
    tickers = sorted({x["ticker"] for h in portfolios.values() for x in h["holdings"]})
    closes, _ = closes_and_dividends(tickers)
    common_start = max(closes[t].first_valid_index() for t in tickers)

    rows, first = [], None
    for name, h in portfolios.items():
        h["start_date"] = str(common_start.date())
        res = backtest.run(h, apply_costs=not args.gross)
        rows.append(summarize(name, res))
        first = first or res
    rows.append(summarize("benchmark (all-world)", first, who="benchmark"))

    df = pd.DataFrame(rows).set_index("portfolio")
    tag = "gross" if args.gross else "net"
    out = backtest.OUT_ROOT / f"compare_{date.today():%Y%m%d}_{tag}.csv"
    out.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out)

    pd.set_option("display.width", 220)
    pd.set_option("display.max_columns", 20)
    print(f"Period: {first['closes'].index[0].date()} -> {first['closes'].index[-1].date()}  ({tag} of costs)")
    print(df.round(1).to_string())
    print(f"\nSaved to {out}")


if __name__ == "__main__":
    main()
