import numpy as np
import pandas as pd
import pytest

from src.backtest import base_weights
from src.config import LONGS, SHORTS
from src.filters import filtered_weights, momentum_signal, volatility_exposure

DATES = pd.date_range("2020-01-31", periods=6, freq="ME")


def test_momentum_only_uses_past_months():
    carry = pd.DataFrame({"BRL": [0.01, 0.01, -0.10, 0.01, 0.01, 0.01]}, index=DATES)
    signal = momentum_signal(carry, window=1)["BRL"]
    # the loss of month 3 cuts the position in month 4, not in month 3
    assert signal.tolist() == [1, 1, 1, 0, 1, 1]


def test_shorts_match_the_remaining_longs():
    weights = base_weights(DATES)
    signal = pd.DataFrame(1.0, index=DATES, columns=LONGS)
    signal["BRL"] = 0.0
    result = filtered_weights(weights, signal=signal)
    assert result["BRL"].tolist() == [0.0] * 6
    assert result.sum(axis=1).tolist() == pytest.approx([0] * 6)
    assert result[SHORTS].sum(axis=1).tolist() == pytest.approx([-0.8] * 6)


def volatile_series():
    days = pd.bdate_range("2018-01-01", "2020-12-31")
    signs = np.where(np.arange(len(days)) % 2 == 0, 1, -1)
    size = np.where(days >= "2020-03-01", 0.02, 0.005)
    return pd.Series(signs * size, index=days)


def test_exposure_falls_one_month_after_a_volatility_shock():
    months = pd.date_range("2019-06-30", "2020-12-31", freq="ME")
    exposure = volatility_exposure(volatile_series(), months, window=20)
    assert exposure.loc["2020-03-31"] == pytest.approx(1, abs=0.01)
    assert exposure.loc["2020-04-30"] < 0.5
    assert exposure.max() <= 1


def test_future_data_does_not_change_past_exposure():
    months = pd.date_range("2019-06-30", "2020-12-31", freq="ME")
    daily = volatile_series()
    full = volatility_exposure(daily, months, window=20)
    cut = volatility_exposure(daily.loc[:"2020-02-29"], months, window=20)
    assert full.loc[:"2020-03-31"].tolist() == pytest.approx(
        cut.loc[:"2020-03-31"].tolist()
    )