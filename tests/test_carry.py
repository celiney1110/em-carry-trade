import pytest

from src.carry import breakeven_fx_change, carry_return
from src.config import FX_TICKERS, LONGS, SHORTS


def test_stable_fx_earns_the_rate_gap():
    assert carry_return(0.10, 0.02, 0.0) == pytest.approx(0.08)


def test_breakeven_gives_zero_return():
    fx = breakeven_fx_change(0.10, 0.02)
    assert carry_return(0.10, 0.02, fx) == pytest.approx(0.0)


def test_crash_wipes_out_the_carry():
    assert carry_return(0.10, 0.02, -0.20) < 0


def test_every_currency_has_a_ticker():
    assert set(LONGS + SHORTS) == set(FX_TICKERS)