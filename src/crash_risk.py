"""Crash risk of the base strategy: tails, crises and link with the VIX."""

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from src.backtest import base_weights, max_drawdown, run_backtest
from src.config import CRISES, END_DATE, LONGS, SHORTS, VIX_SERIES, VIX_STRESS_LEVEL
from src.data import DATA_DIR, download_fred
from src.returns import FIGURES_DIR, load_monthly, total_returns, versus_funding


def load_vix():
    """Daily VIX, downloaded once and then read from the data folder."""
    path = DATA_DIR / "vix_daily.csv"
    if not path.exists():
        download_fred(VIX_SERIES).rename("VIX").to_csv(path)
    return pd.read_csv(path, index_col=0, parse_dates=True)["VIX"].loc[:END_DATE]


def drawdown(returns):
    """Distance to the previous peak, month by month."""
    value = (1 + returns).cumprod()
    return value / value.cummax().clip(lower=1) - 1


def longest_under_water(returns):
    """Largest number of months in a row spent below a previous peak."""
    below = drawdown(returns) < 0
    streak = below.groupby((~below).cumsum()).sum()
    return int(streak.max())


def tail_statistics(returns):
    """Shape of the distribution and size of the extreme losses."""
    limit = returns.quantile(0.05)
    return pd.Series(
        {
            "skewness": returns.skew(),
            "excess kurtosis": returns.kurt(),
            "VaR 95% (month) %": -limit * 100,
            "ES 95% (month) %": -returns[returns <= limit].mean() * 100,
            "worst month %": returns.min() * 100,
        }
    )


def crisis_table(net, returns, weights, vix):
    """Result of the strategy in each crisis, split between the two legs."""
    contributions = weights * returns[weights.columns]
    rows = {}
    for name, (start, end) in CRISES.items():
        window = net.loc[start:end]
        parts = contributions.loc[start:end]
        rows[name] = {
            "return %": ((1 + window).prod() - 1) * 100,
            "max drawdown %": max_drawdown(window) * 100,
            "longs %": parts[LONGS].sum().sum() * 100,
            "shorts %": parts[SHORTS].sum().sum() * 100,
            "VIX peak": vix.loc[start:end].max(),
        }
    return pd.DataFrame(rows).T


def average_correlation(returns):
    """Mean of the correlations between all pairs of columns."""
    matrix = returns.corr().to_numpy()
    return matrix[np.triu_indices_from(matrix, k=1)].mean()


def vix_table(net, carry, vix):
    """Strategy in calm and stress months, sorted by the average VIX."""
    level = vix.resample("ME").mean().reindex(net.index)
    stress = level > VIX_STRESS_LEVEL
    rows = {}
    for name, months in {"calm": ~stress, "stress": stress}.items():
        rows[name] = {
            "months": months.sum(),
            "average month %": net[months].mean() * 100,
            "volatility %": net[months].std() * 12**0.5 * 100,
            "avg correlation": average_correlation(carry[months]),
        }
    return pd.DataFrame(rows).T


def vix_change(vix, dates):
    """Monthly change of the VIX, in points."""
    return vix.resample("ME").last().diff().reindex(dates)


def plot_crash_risk(net, change, path):
    """Drawdowns through time, and monthly returns against VIX changes."""
    fig, (left, right) = plt.subplots(
        1, 2, figsize=(13, 5), gridspec_kw={"width_ratios": [1.6, 1]}
    )
    curve = drawdown(net) * 100
    left.fill_between(curve.index, curve, 0, color="#0072B2", alpha=0.35, lw=0)
    left.plot(curve.index, curve, color="#0072B2", lw=1.2)
    for start, end in CRISES.values():
        left.axvspan(
            pd.Timestamp(start), pd.Timestamp(end), color="#D55E00", alpha=0.15, lw=0
        )
    left.set_title("Distance to the previous peak (crises shaded)")
    left.set_ylabel("Drawdown (%)")

    slope, intercept = np.polyfit(change, net * 100, 1)
    line = np.array([change.min(), change.max()])
    right.scatter(change, net * 100, s=18, color="#0072B2", alpha=0.6, lw=0)
    right.plot(line, intercept + slope * line, color="#D55E00", lw=1.8)
    right.axhline(0, color="grey", lw=0.8)
    right.axvline(0, color="grey", lw=0.8)
    right.set_title("Monthly return against change in VIX")
    right.set_xlabel("Change in VIX (points)")
    right.set_ylabel("Strategy return (%)")

    for ax in (left, right):
        ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def main():
    returns = total_returns(*load_monthly())
    weights = base_weights(returns.index)
    carry = versus_funding(returns)
    net = run_backtest(returns, weights)["net"]
    vix = load_vix()
    change = vix_change(vix, net.index)

    print("Tail statistics")
    tails = carry.apply(tail_statistics)
    tails.insert(0, "PORTFOLIO", tail_statistics(net))
    print(tails.round(2).to_string())
    print("\nLongest time under water (months):", longest_under_water(net))

    print("\nCrises")
    print(crisis_table(net, returns, weights, vix).round(1).to_string())

    print(f"\nCalm and stress months (average VIX above {VIX_STRESS_LEVEL})")
    print(vix_table(net, carry, vix).round(2).to_string())

    print("\nCorrelation with the monthly change in VIX")
    correlations = carry.corrwith(change)
    print("PORTFOLIO ", round(net.corr(change), 2))
    print(correlations.round(2).to_string())
    slope = np.polyfit(change, net * 100, 1)[0]
    print("Return for +10 VIX points (%):", round(slope * 10, 1))

    plot_crash_risk(net, change, FIGURES_DIR / "crash_risk.png")


if __name__ == "__main__":
    main()