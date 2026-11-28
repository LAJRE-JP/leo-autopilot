"""Segment B backtest: income portfolio vs all-world index, in USD and JPY.

Two modes are simulated for both the portfolio and the benchmark:
  - reinvest: dividends (after tax) buy more of the paying holding (total return)
  - payout:   dividends (after tax) are taken out as cash (what you could live on)

Rebalance: at each quarter end, if any holding drifts more than income.drift_band_pct
from target, all holdings are reset to target weights. Limits come from config/rules.yaml.

Costs (from the portfolio file's `costs:` section; benchmark pays the same costs):
  - dividend tax: US withholding, then Japan tax on the rest (no foreign tax credit)
  - commission on every buy and sell (initial buy, reinvested dividends, rebalance trades)
  - FX spread on yen->dollar at the start and dollar->yen for payouts and end value (JPY view)

Not modelled: capital gains tax on rebalance sales, commission caps, foreign tax credit refunds.
Dividends are credited at the ex-date close.

Run from the repo root:
  python segments/b-income/backtest.py                       # holdings.yaml, with costs
  python segments/b-income/backtest.py --gross               # without costs
  python segments/b-income/backtest.py path/to/other.yaml
"""
from __future__ import annotations
import argparse
import sys
from dataclasses import dataclass
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.config import rules  # noqa: E402
from core.data import closes_and_dividends, history  # noqa: E402

HERE = Path(__file__).resolve().parent
OUT_ROOT = ROOT / "data" / "b-income"

WINDOWS = {
    "2008 crisis (Oct 2007 - Dec 2009)": ("2007-10-01", "2009-12-31"),
    "2020 COVID (2020)": ("2020-01-01", "2020-12-31"),
}


@dataclass
class Costs:
    div_keep: float = 1.0      # share of each dividend kept after taxes
    commission: float = 0.0    # fraction of each trade's value
    fx_spread: float = 0.0     # yen per dollar per conversion

    @classmethod
    def from_yaml(cls, c: dict | None) -> "Costs":
        c = c or {}
        return cls(
            div_keep=(1 - c.get("us_withholding_pct", 0)) * (1 - c.get("jp_dividend_tax_pct", 0)),
            commission=c.get("commission_pct", 0),
            fx_spread=c.get("fx_spread_jpy", 0),
        )


# ---------- setup ----------

def load_holdings(path: Path | None = None) -> dict:
    with open(path or HERE / "holdings.yaml", encoding="utf-8") as f:
        return yaml.safe_load(f)


def check_rules(weights: dict[str, float], r: dict) -> None:
    """Stop if the portfolio breaks rules.yaml. Never silently adjust it."""
    cap = r["max_single_holding_pct"]
    problems = []
    if len(weights) < r["min_holdings"]:
        problems.append(f"{len(weights)} holdings < min_holdings {r['min_holdings']}")
    for t, w in weights.items():
        if w > cap + 1e-9:
            problems.append(f"{t} weight {w:.2%} > max_single_holding_pct {cap:.0%}")
    total = sum(weights.values())
    if abs(total - 1.0) > 0.001:
        problems.append(f"weights sum to {total:.4f}, not 1.0")
    if problems:
        raise SystemExit("Portfolio breaks rules.yaml:\n  " + "\n  ".join(problems))


# ---------- simulation ----------

def quarter_ends(index: pd.DatetimeIndex) -> set:
    s = pd.Series(index, index=index)
    return set(s.groupby(index.to_period("Q")).max())


def simulate(closes: pd.DataFrame, divs: pd.DataFrame, weights: dict[str, float],
             start_value: float, reinvest: bool, band: float, costs: Costs,
             initial_buy: bool = True) -> pd.DataFrame:
    """Daily value (USD), cash paid out after tax (USD), fees (USD) for one portfolio."""
    tickers = list(weights)
    target = np.array([weights[t] for t in tickers])
    px = closes[tickers].to_numpy()
    dv = divs[tickers].to_numpy()
    qe = quarter_ends(closes.index)
    fee_rate = costs.commission

    invest = start_value * (1 - fee_rate) if initial_buy else start_value
    shares = invest * target / px[0]
    values, paid, fees, rebal = [], [], [], []
    for i, day in enumerate(closes.index):
        p = px[i]
        fee = (start_value - invest) if i == 0 else 0.0
        cash = shares * dv[i] * costs.div_keep if i > 0 else np.zeros(len(tickers))
        if reinvest:
            fee += cash.sum() * fee_rate
            shares = shares + cash * (1 - fee_rate) / p
            paid.append(0.0)
        else:
            paid.append(cash.sum())
        value = float((shares * p).sum())
        did = False
        if day in qe and i > 0:
            w_now = shares * p / value
            if np.max(np.abs(w_now - target)) > band:
                traded = np.abs(value * target - shares * p).sum()
                f = traded * fee_rate
                value -= f
                fee += f
                shares = value * target / p
                did = True
        values.append(value)
        fees.append(fee)
        rebal.append(did)
    return pd.DataFrame({"value": values, "paid": paid, "fees": fees, "rebalanced": rebal},
                        index=closes.index)


def simulate_benchmark(closes, divs, bench: dict, start_value: float,
                       reinvest: bool, band: float, costs: Costs) -> pd.DataFrame:
    """Proxy blend until the benchmark fund exists, then switch fully into it."""
    t = bench["ticker"]
    first = history(t).index.min()
    proxy = bench.get("proxy_before_start") or {}
    if closes.index[0] >= first or not proxy:
        return simulate(closes, divs, {t: 1.0}, start_value, reinvest, band, costs)

    pre = closes.index < first
    a = simulate(closes[pre], divs[pre], proxy, start_value, reinvest, band, costs)
    # Switch: sell the proxy, buy the fund (two commissions).
    switch_value = a["value"].iloc[-1] * (1 - costs.commission) ** 2
    b = simulate(closes[~pre], divs[~pre], {t: 1.0}, switch_value, reinvest, band, costs,
                 initial_buy=False)
    b.iloc[0, b.columns.get_loc("fees")] += a["value"].iloc[-1] - switch_value
    return pd.concat([a, b])


# ---------- metrics ----------

def max_dd(s: pd.Series) -> float:
    return float((s / s.cummax() - 1).min()) if len(s) else float("nan")


def stats(value: pd.Series, paid_cum: pd.Series, start: float, fees_total: float) -> dict:
    years = (value.index[-1] - value.index[0]).days / 365.25
    total = value.iloc[-1] + paid_cum.iloc[-1]
    rets = value.pct_change().dropna()
    out = {
        "end_value": value.iloc[-1],
        "cash_paid_total": paid_cum.iloc[-1],
        "value_plus_cash": total,
        "total_return_pct": (total / start - 1) * 100,
        "cagr_pct": ((total / start) ** (1 / years) - 1) * 100,
        "max_drawdown_pct": max_dd(value) * 100,
        "volatility_pct": rets.std() * np.sqrt(252) * 100,
        "fees_total": fees_total,
    }
    for name, (a, b) in WINDOWS.items():
        out[f"drawdown {name} pct"] = max_dd(value[a:b]) * 100
    return out


def run(h: dict, apply_costs: bool = True) -> dict:
    """Run portfolio + benchmark in both modes. Returns tables and daily series."""
    r = rules()["income"]
    weights = {x["ticker"]: float(x["weight"]) for x in h["holdings"]}
    check_rules(weights, r)
    band = float(r["drift_band_pct"])
    start_usd = float(h["start_capital_usd"])
    bench = h["benchmark"]
    costs = Costs.from_yaml(h.get("costs")) if apply_costs else Costs()

    all_tickers = list(weights) + [bench["ticker"]] + list((bench.get("proxy_before_start") or {}))
    closes, divs = closes_and_dividends(all_tickers)
    start = max(closes[t].first_valid_index() for t in weights)
    if h.get("start_date"):
        start = max(start, pd.Timestamp(h["start_date"]))
    closes, divs = closes.loc[start:], divs.loc[start:]
    fx = history(h["fx"])["Close"].reindex(closes.index).ffill().bfill()
    fx_sell = fx - costs.fx_spread          # dollars -> yen
    start_jpy = start_usd * (fx.iloc[0] + costs.fx_spread)   # yen -> dollars at the start

    runs = {}
    for mode in ("reinvest", "payout"):
        runs[("portfolio", mode)] = simulate(closes, divs, weights, start_usd, mode == "reinvest", band, costs)
        runs[("benchmark", mode)] = simulate_benchmark(closes, divs, bench, start_usd, mode == "reinvest", band, costs)

    rows = {}
    for (who, mode), df in runs.items():
        fees_usd = df["fees"].sum()
        rows[(who, mode, "USD")] = stats(df["value"], df["paid"].cumsum(), start_usd, fees_usd)
        rows[(who, mode, "JPY")] = stats(df["value"] * fx_sell, (df["paid"] * fx_sell).cumsum(),
                                         start_jpy, (df["fees"] * fx).sum())
    table = pd.DataFrame(rows).T
    table.index.names = ["who", "mode", "ccy"]

    p, b = runs[("portfolio", "payout")], runs[("benchmark", "payout")]
    annual = pd.DataFrame({
        "portfolio_usd": p["paid"].groupby(p.index.year).sum(),
        "portfolio_jpy": (p["paid"] * fx_sell).groupby(p.index.year).sum(),
        "benchmark_usd": b["paid"].groupby(b.index.year).sum(),
        "benchmark_jpy": (b["paid"] * fx_sell).groupby(b.index.year).sum(),
    })
    annual["portfolio_yield_on_start_pct"] = annual["portfolio_usd"] / start_usd * 100

    return {"table": table, "annual": annual, "runs": runs, "fx": fx, "weights": weights,
            "start_usd": start_usd, "start_jpy": start_jpy, "closes": closes, "costs": costs}


# ---------- main ----------

def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("holdings", nargs="?", help="portfolio yaml (default: holdings.yaml)")
    ap.add_argument("--gross", action="store_true", help="ignore taxes, fees and FX spread")
    args = ap.parse_args()

    h = load_holdings(Path(args.holdings) if args.holdings else None)
    res = run(h, apply_costs=not args.gross)
    table, annual, runs, fx = res["table"], res["annual"], res["runs"], res["fx"]

    tag = "gross" if args.gross else "net"
    out = OUT_ROOT / f"backtest_{date.today():%Y%m%d}_{h['name']}_{tag}"
    out.mkdir(parents=True, exist_ok=True)
    table.to_csv(out / "summary.csv")
    annual.to_csv(out / "annual_cash.csv")
    daily = pd.concat({f"{w}_{m}": df for (w, m), df in runs.items()}, axis=1)
    daily[("fx", "USDJPY")] = fx
    daily.to_csv(out / "daily.csv")

    c = res["costs"]
    pd.set_option("display.width", 220)
    pd.set_option("display.max_columns", 20)
    print(f"Portfolio: {h['name']}  {', '.join(f'{t} {w:.1%}' for t, w in res['weights'].items())}")
    print(f"Period: {res['closes'].index[0].date()} -> {res['closes'].index[-1].date()}  "
          f"start ${res['start_usd']:,.0f} = JPY {res['start_jpy']:,.0f}")
    print(f"Costs ({tag}): dividends kept {c.div_keep:.1%}, commission {c.commission:.3%}, "
          f"FX spread {c.fx_spread} JPY/USD")
    print(f"Rebalances (reinvest mode): {int(runs[('portfolio', 'reinvest')]['rebalanced'].sum())}")
    print(f"Benchmark: {h['benchmark']['ticker']} (proxy {h['benchmark'].get('proxy_before_start')} before it existed)\n")
    print(table.round(1).to_string())
    print("\nCash paid per year after tax (payout mode):")
    print(annual.round(0).to_string())
    print(f"\nSaved to {out}")


if __name__ == "__main__":
    main()
