import pandas as pd
import pytest

from src.config import LONGS, SHORTS
from src.returns import fx_returns, interest_income, total_returns, versus_funding

MONTHS = pd.date_range("2020-01-31", periods=3, freq="ME")


def test_interest_uses_the_previous_month_rate():
    rates = pd.DataFrame({"BRL": [0.12, 0.24, 0.36]}, index=MONTHS)
    income = interest_income(rates)["BRL"]
    assert pd.isna(income.iloc[0])
    assert income.iloc[1] == pytest.approx(0.01)
    assert income.iloc[2] == pytest.approx(0.02)


def test_fx_return_is_the_change_in_dollar_value():
    fx = pd.DataFrame({"BRL": [0.20, 0.18, 0.18]}, index=MONTHS)
    assert fx_returns(fx)["BRL"].iloc[1] == pytest.approx(-0.10)


def test_total_return_combines_interest_and_fx():
    fx = pd.DataFrame({"BRL": [0.20, 0.18, 0.18]}, index=MONTHS)
    rates = pd.DataFrame({"BRL": [0.12, 0.12, 0.12]}, index=MONTHS)
    returns = total_returns(fx, rates)["BRL"]
    assert returns.iloc[0] == pytest.approx(1.01 * 0.90 - 1)
    assert returns.iloc[1] == pytest.approx(0.01)


def test_a_move_of_the_dollar_alone_has_no_effect():
    returns = pd.DataFrame({c: [0.03, -0.02, 0.01] for c in LONGS + SHORTS})
    assert versus_funding(returns).abs().max().max() == pytest.approx(0.0)