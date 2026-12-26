import pandas as pd
import pytest

from src.config import COSTS_BPS, EXTRA_RATE_SERIES, EXTRA_TICKERS, SHORTS
from src.ranking import correct_quotes, equal_weights, ranked_weights

DATES = pd.date_range("2020-01-31", periods=3, freq="ME")
RATES = pd.DataFrame(
    {"AAA": [0.10, 0.10, 0.10], "BBB": [0.05, 0.20, 0.20], "CCC": [0.08, 0.08, 0.08]},
    index=DATES,
)


def test_ranking_uses_the_previous_month():
    weights = ranked_weights(RATES, DATES[1:], held=1)
    # BBB becomes the highest rate in month 2, so it is only held in month 3
    assert weights["AAA"].tolist() == [1, 0]
    assert weights["BBB"].tolist() == [0, 1]


def test_ranked_portfolio_is_self_financed():
    weights = ranked_weights(RATES, DATES[1:], held=2)
    assert weights.sum(axis=1).tolist() == pytest.approx([0, 0])


def test_equal_weights_are_self_financed():
    weights = equal_weights(["AAA", "BBB", "CCC"], DATES)
    assert weights.sum(axis=1).tolist() == pytest.approx([0, 0, 0])
    assert weights[SHORTS].sum(axis=1).tolist() == pytest.approx([-1, -1, -1])


def test_every_extra_currency_has_a_rate_and_a_cost():
    assert set(EXTRA_RATE_SERIES) == set(EXTRA_TICKERS)
    assert set(EXTRA_TICKERS) <= set(COSTS_BPS)


def test_wrong_quote_is_corrected():
    dates = pd.to_datetime(["2013-10-31", "2013-11-30"])
    fx = pd.DataFrame({"IDR": [1 / 11147, 1 / 9612.45]}, index=dates)
    fixed = correct_quotes(fx)["IDR"]
    assert fixed.iloc[0] == pytest.approx(1 / 11147)
    assert fixed.iloc[1] == pytest.approx(1 / 11977)