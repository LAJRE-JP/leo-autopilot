# Segment B — Income portfolio

Autonomy 2 (prepared, Leo approves). Limits in `config/rules.yaml` under `income:`. Nothing here places orders.

## Files
| File | What it is |
|---|---|
| `holdings.yaml` | The portfolio: tickers, weights, benchmark, cost/tax assumptions, optional `positions:` (shares held) |
| `variants.yaml` | Other portfolios to compare against `holdings.yaml` |
| `backtest.py` | Backtest vs all-world index, USD and JPY, after taxes and fees |
| `compare.py` | Runs all portfolios on the same dates and prints one comparison table |
| `monitor.py` | Daily check: prices, yields, dividends, ex-dates, alerts |

## Run (from the repo root)
```
python segments/b-income/backtest.py            # after costs
python segments/b-income/backtest.py --gross    # before costs
python segments/b-income/compare.py
python segments/b-income/monitor.py
```
Output goes to `data/b-income/`. Alerts are appended to `logs/alerts.log`.

## Backtest method
- Benchmark: ACWI. Before ACWI existed (2008-03-28): 60% VTSMX + 40% VGTSX.
- **reinvest** mode = dividends buy more (total return). **payout** mode = dividends taken as cash.
- Quarter-end rebalance only if a holding drifts more than `drift_band_pct`.
- Costs (from `holdings.yaml`, all unconfirmed): 10% US withholding, 20.315% Japan tax on the rest,
  0.495% commission per trade, 0.25 JPY/USD FX spread. The benchmark pays the same costs.
- Not modelled: capital gains tax on rebalance sales, commission caps, foreign tax credit refunds,
  dividends credited at ex-date close, survivorship bias (all sample funds still exist today).
- Checked: per-ticker total return matches Yahoo adjusted close within ~1%.

## Monitor alerts (thresholds in rules.yaml)
- `dividend_cut` — last payment or 12-month total down `dividend_cut_pct` (10%) or more.
  Replayed on ARCC's 2009 cut: caught.
- `dividend_watch` — last payment down `dividend_watch_pct` (5%). Fires on normal ETF payout swings (VNQ) too.
- `yield_range` — trailing yield outside `yield_range_pct` (3–15%). Fires in crashes when prices fall.
- `weight_cap` — a position above 20%. Needs `positions:` in `holdings.yaml`.
- `data_stale` / `data_error` — price data missing or old.
- Next ex-dividend date comes from Yahoo's calendar; usually missing for funds (VNQ, ETV, ETY).

## Not built yet
- Sending alerts to phone (`core/notify.py` logs only).
- Scheduling the monitor daily on a server.
- Quarterly rebalance proposal table.
