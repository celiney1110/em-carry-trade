import pandas as pd
import pytest

from src.argentina import basket, peso_returns
from src.config import ARGENTINA_COST_BPS, COSTS_BPS, LONGS, SHORTS

DATES = pd.date_range("2023-11-30", periods=2, freq="ME")
ARGENTINA = pd.DataFrame(
    {"official": [366.5, 800.0], "blue": [1000.0, 1000.0], "rate": [1.2, 1.2]},
    index=DATES,
)


def test_devaluation_destroys_the_interest():
    result = peso_returns(ARGENTINA, "official")
    assert result.iloc[0] == pytest.approx(1.10 * 366.5 / 800 - 1)
    assert result.iloc[0] < -0.49


def test_blue_dollar_tells_another_story():
    assert peso_returns(ARGENTINA, "blue").iloc[0] == pytest.approx(0.10)


def test_argentina_weighs_one_sixth_of_the_basket():
    returns = pd.DataFrame(0.0, index=DATES, columns=LONGS + SHORTS + ["ARS"])
    returns["ARS"] = -0.54
    longs = LONGS + ["ARS"]
    costs = (sum(COSTS_BPS[c] for c in LONGS) + ARGENTINA_COST_BPS) / 6
    costs += sum(COSTS_BPS[c] for c in SHORTS) / 3
    expected = -0.54 / 6 - costs / 10_000
    assert basket(returns, longs).iloc[0] == pytest.approx(expected)