import pandas as pd
import pytest

from src.backtest import base_weights, max_drawdown, run_backtest
from src.config import COSTS_BPS, LONGS, SHORTS
from src.returns import versus_funding

DATES = pd.date_range("2020-01-31", periods=3, freq="ME")
RETURNS = pd.DataFrame(
    {c: [0.01 * i, -0.02, 0.005 * i] for i, c in enumerate(LONGS + SHORTS)},
    index=DATES,
)


def test_portfolio_is_self_financed():
    weights = base_weights(DATES)
    assert weights.sum(axis=1).tolist() == pytest.approx([0, 0, 0])
    assert weights.abs().sum(axis=1).tolist() == pytest.approx([2, 2, 2])


def test_gross_return_is_the_average_carry_trade():
    result = run_backtest(RETURNS, base_weights(DATES))
    expected = versus_funding(RETURNS).mean(axis=1)
    assert result["gross"].tolist() == pytest.approx(expected.tolist())


def test_no_rebalancing_when_nothing_moves():
    result = run_backtest(RETURNS * 0, base_weights(DATES))
    assert result["turnover"].tolist() == pytest.approx([2, 0, 0])


def test_full_roll_pays_on_the_whole_position():
    result = run_backtest(RETURNS, base_weights(DATES), full_roll=True)
    longs = sum(COSTS_BPS[c] for c in LONGS) / 5
    shorts = sum(COSTS_BPS[c] for c in SHORTS) / 3
    assert result["cost"].iloc[1] == pytest.approx((longs + shorts) / 10_000)


def test_max_drawdown():
    assert max_drawdown(pd.Series([0.10, -0.20, 0.05])) == pytest.approx(-0.20)
    assert max_drawdown(pd.Series([-0.10, 0.05])) == pytest.approx(-0.10)