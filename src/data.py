"""Download, clean and save FX rates (Yahoo Finance) and interest rates (FRED)."""

from io import StringIO
from pathlib import Path

import pandas as pd
import requests
import yfinance as yf

from src.config import (
    DEFAULT_SPIKE_THRESHOLD,
    EUR_BACKUP_SERIES,
    FX_TICKERS,
    QUOTED_IN_USD,
    RATE_SERIES,
    SPIKE_THRESHOLDS,
    START_DATE,
)

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
FRED_URL = "https://fred.stlouisfed.org/graph/fredgraph.csv"


def download_fx():
    """Daily closing FX rates, with Yahoo's own quoting conventions."""
    tickers = list(FX_TICKERS.values())
    prices = yf.download(tickers, start=START_DATE, progress=False)["Close"]
    names = {ticker: currency for currency, ticker in FX_TICKERS.items()}
    prices = prices.rename(columns=names)[list(FX_TICKERS)]
    prices.columns.name = None
    return prices


def to_usd_per_unit(raw):
    """Quote every currency as USD per 1 unit: up = the currency appreciates."""
    fx = raw.copy()
    for currency in fx.columns:
        if currency not in QUOTED_IN_USD:
            fx[currency] = 1 / fx[currency]
    return fx


def remove_spikes(fx):
    """Blank out isolated bad quotes, but keep lasting moves.

    A quote is dropped if it is too far away from the median
    of the 5 quotes centred on it. The limit depends on the currency.
    """
    cleaned = fx.copy()
    for currency in fx.columns:
        threshold = SPIKE_THRESHOLDS.get(currency, DEFAULT_SPIKE_THRESHOLD)
        quotes = fx[currency].dropna()
        median = quotes.rolling(5, center=True, min_periods=3).median()
        bad = (quotes / median - 1).abs() > threshold
        cleaned.loc[bad[bad].index, currency] = float("nan")
    return cleaned


def download_fred(series_id):
    """One FRED series, in percent."""
    params = {"id": series_id, "cosd": START_DATE}
    response = requests.get(FRED_URL, params=params, timeout=30)
    response.raise_for_status()
    table = pd.read_csv(
        StringIO(response.text), index_col=0, parse_dates=True, na_values="."
    )
    return table.iloc[:, 0].astype(float)


def to_month_end(series):
    """Monthly average, dated on the last day of the month."""
    return series.resample("ME").mean()


def download_rates():
    """Monthly interest rates in decimals (0.10 = 10%)."""
    rates = {
        currency: to_month_end(download_fred(series_id))
        for currency, series_id in RATE_SERIES.items()
    }
    backup = to_month_end(download_fred(EUR_BACKUP_SERIES))
    rates["EUR"] = rates["EUR"].combine_first(backup)
    return pd.DataFrame(rates) / 100


def monthly_fx(fx):
    """Last available quote of each month."""
    return fx.resample("ME").last()


def summary(table):
    """Coverage of each column: first date, last date, missing values."""
    return pd.DataFrame(
        {
            "first": table.apply(lambda col: col.first_valid_index().date()),
            "last": table.apply(lambda col: col.last_valid_index().date()),
            "missing": table.isna().sum(),
        }
    )


def main():
    DATA_DIR.mkdir(exist_ok=True)

    raw = to_usd_per_unit(download_fx())
    fx = remove_spikes(raw)
    rates = download_rates()

    fx.to_csv(DATA_DIR / "fx_daily.csv")
    monthly_fx(fx).to_csv(DATA_DIR / "fx_monthly.csv")
    rates.to_csv(DATA_DIR / "rates_monthly.csv")

    print("Daily FX (USD per unit)")
    print(summary(fx))
    print("\nBad quotes removed")
    print(raw.notna().sum() - fx.notna().sum())
    print("\nMonthly rates")
    print(summary(rates))
    print("\nLatest rates (%)")
    print((rates.ffill().iloc[-1] * 100).round(2))


if __name__ == "__main__":
    main()

