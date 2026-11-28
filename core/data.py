"""Shared market data: daily prices and dividends, cached as CSV in data/cache/.

Source: Yahoo Finance via yfinance (unofficial API — data can have gaps or errors).
Run from a local machine or server; Yahoo is blocked from the Claude cloud workspace (see ERRORS.md).
"""
from datetime import date
import pandas as pd
import yfinance as yf
from .config import ROOT

CACHE = ROOT / "data" / "cache"


def history(ticker: str, refresh: bool = False) -> pd.DataFrame:
    """Daily Close (split-adjusted, not dividend-adjusted) and Dividends per share.

    Cached once per day per ticker. Index is timezone-free dates.
    """
    CACHE.mkdir(parents=True, exist_ok=True)
    path = CACHE / f"{ticker.replace('=', '_').replace('^', '_')}_{date.today():%Y%m%d}.csv"
    if path.exists() and not refresh:
        return pd.read_csv(path, index_col=0, parse_dates=True)

    h = yf.Ticker(ticker).history(period="max", auto_adjust=False, actions=True)
    if h.empty:
        raise RuntimeError(f"No data from Yahoo for {ticker}")
    out = pd.DataFrame({
        "Close": h["Close"],
        "Dividends": h["Dividends"] if "Dividends" in h else 0.0,
    })
    out.index = pd.to_datetime(out.index).tz_localize(None).normalize()
    out = out[~out.index.duplicated(keep="last")]
    out.to_csv(path)
    return out


def closes_and_dividends(tickers: list[str], refresh: bool = False) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Two aligned frames (dates x tickers): closes (forward-filled) and dividends (0 if none)."""
    frames = {t: history(t, refresh) for t in tickers}
    closes = pd.DataFrame({t: f["Close"] for t, f in frames.items()}).sort_index().ffill()
    divs = pd.DataFrame({t: f["Dividends"] for t, f in frames.items()}).sort_index().fillna(0.0)
    return closes, divs
