"""Compare the month-end FX rates from Yahoo with the ones from FRED."""

import pandas as pd

from src.config import FRED_FX_SERIES
from src.data import DATA_DIR, download_fred, to_usd_per_unit


def month_end_gaps(yahoo, fred):
    """Gap in % on the last day of each month quoted by both sources."""
    both = pd.concat({"yahoo": yahoo, "fred": fred}, axis=1, sort=True).dropna()
    last = both.groupby(both.index.to_period("M")).tail(1)
    return (last["yahoo"] / last["fred"] - 1) * 100


def main():
    yahoo = pd.read_csv(DATA_DIR / "fx_daily.csv", index_col=0, parse_dates=True)
    series = {name: download_fred(code) for name, code in FRED_FX_SERIES.items()}
    fred = to_usd_per_unit(pd.DataFrame(series))

    rows = {}
    for currency in fred.columns:
        gaps = month_end_gaps(yahoo[currency], fred[currency]).abs()
        rows[currency] = {
            "median gap %": round(gaps.median(), 2),
            "max gap %": round(gaps.max(), 2),
            "worst date": gaps.idxmax().date(),
            "months > 3%": int((gaps > 3).sum()),
        }
    print(pd.DataFrame(rows).T)


if __name__ == "__main__":
    main()