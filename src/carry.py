"""Basic carry trade formulas (annual rates in decimals: 0.10 = 10%)."""


def carry_return(rate_long, rate_short, fx_change, years=1.0):
    """Return of a carry trade, measured in the funding currency.

    fx_change: change in value of the long currency
               against the funding currency (-0.05 = -5%).
    """
    invested = (1 + rate_long * years) * (1 + fx_change)
    debt = 1 + rate_short * years
    return invested - debt


def breakeven_fx_change(rate_long, rate_short, years=1.0):
    """FX change of the long currency that brings the return to zero."""
    return (1 + rate_short * years) / (1 + rate_long * years) - 1