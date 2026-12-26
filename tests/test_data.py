import pandas as pd
import pytest

from src.config import FX_TICKERS, RATE_SERIES
from src.data import monthly_fx, remove_spikes, to_month_end, to_usd_per_unit

DAYS = pd.date_range("2020-01-01", periods=9, freq="D")


def test_every_currency_has_a_rate():
    assert set(RATE_SERIES) == set(FX_TICKERS)


def test_only_usd_base_quotes_are_inverted():
    raw = pd.DataFrame({"BRL": [5.0], "EUR": [1.10]})
    fx = to_usd_per_unit(raw)
    assert fx["BRL"].iloc[0] == pytest.approx(0.20)
    assert fx["EUR"].iloc[0] == pytest.approx(1.10)


def test_isolated_spike_is_removed():
    fx = pd.DataFrame({"MXN": [1, 1, 1, 1, 10, 1, 1, 1, 1]}, index=DAYS, dtype=float)
    cleaned = remove_spikes(fx)
    assert cleaned["MXN"].isna().sum() == 1
    assert pd.isna(cleaned["MXN"].iloc[4])


def test_lasting_jump_is_kept():
    fx = pd.DataFrame({"CHF": [1, 1, 1, 1, 1.2, 1.2, 1.2, 1.2, 1.2]}, index=DAYS)
    assert remove_spikes(fx)["CHF"].isna().sum() == 0


def test_monthly_fx_takes_the_last_quote():
    dates = pd.to_datetime(["2020-01-10", "2020-01-31", "2020-02-14"])
    fx = pd.DataFrame({"ZAR": [1.0, 2.0, 3.0]}, index=dates)
    assert monthly_fx(fx)["ZAR"].tolist() == [2.0, 3.0]


def test_rates_are_dated_at_month_end():
    rate = pd.Series([5.0], index=pd.to_datetime(["2020-01-01"]))
    assert to_month_end(rate).index[0] == pd.Timestamp("2020-01-31")




def test_spike_limit_depends_on_the_currency():
    quotes = [1, 1, 1, 1, 1.07, 1, 1, 1, 1]
    fx = pd.DataFrame({"EUR": quotes, "BRL": quotes}, index=DAYS)
    cleaned = remove_spikes(fx)
    assert cleaned["EUR"].isna().sum() == 1
    assert cleaned["BRL"].isna().sum() == 0