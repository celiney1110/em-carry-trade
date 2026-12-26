import pandas as pd
import pytest

from src.backtest import base_weights
from src.config import LONGS, SHORTS
from src.crash_risk import (
    average_correlation,
    crisis_table,
    longest_under_water,
    tail_statistics,
    vix_change,
)


def test_one_crash_gives_negative_skewness():
    returns = pd.Series([0.01] * 30 + [-0.20])
    assert tail_statistics(returns)["skewness"] < 0


def test_expected_shortfall_is_at_least_the_var():
    stats = tail_statistics(pd.Series(range(-50, 50)) / 1000)
    assert stats["ES 95% (month) %"] >= stats["VaR 95% (month) %"]


def test_time_under_water():
    # peak, 3 months below it, then a new peak
    returns = pd.Series([0.10, -0.10, 0.02, 0.02, 0.20])
    assert longest_under_water(returns) == 3


def test_average_correlation_of_identical_columns_is_one():
    column = [0.01, -0.02, 0.03]
    table = pd.DataFrame({"a": column, "b": column, "c": column})
    assert average_correlation(table) == pytest.approx(1.0)


def test_crisis_legs_add_up_to_the_gross_return():
    dates = pd.date_range("2020-02-29", periods=3, freq="ME")
    returns = pd.DataFrame(0.0, index=dates, columns=LONGS + SHORTS)
    returns.loc["2020-03-31", LONGS] = -0.10
    returns.loc["2020-03-31", "JPY"] = 0.03
    weights = base_weights(dates)
    net = (weights * returns).sum(axis=1)
    row = crisis_table(net, returns, weights, pd.Series(80.0, index=dates))
    covid = row.loc["Covid 2020"]
    assert covid["longs %"] == pytest.approx(-10)
    assert covid["shorts %"] == pytest.approx(-1)
    assert covid["return %"] == pytest.approx(-11)


def test_vix_change_uses_month_end_levels():
    dates = pd.to_datetime(["2020-01-31", "2020-02-10", "2020-02-28"])
    vix = pd.Series([20.0, 60.0, 35.0], index=dates)
    month_ends = pd.to_datetime(["2020-02-29"])
    assert vix_change(vix, month_ends).tolist() == [15.0]