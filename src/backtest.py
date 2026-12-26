"""Backtest of the base strategy: long 5 currencies, short 3, equal weights."""

import matplotlib.pyplot as plt
import pandas as pd

from src.config import COSTS_BPS, CRISES, LONGS, SHORTS
from src.returns import FIGURES_DIR, load_monthly, total_returns


def base_weights(dates):
    """Same weights every month: +1/5 on each long, -1/3 on each short."""
    weights = {currency: 1 / len(LONGS) for currency in LONGS}
    weights |= {currency: -1 / len(SHORTS) for currency in SHORTS}
    return pd.DataFrame(weights, index=dates)


def run_backtest(returns, weights, full_roll=False):
    """Monthly gross return, trading cost and net return of the portfolio.

    weights: positions held during each month, decided before it starts.
    full_roll: if True, pay the cost on the whole position every month,
               instead of paying only on the rebalancing trades.
    """
    returns = returns[weights.columns]
    gross = (weights * returns).sum(axis=1)

    drifted = (weights * (1 + returns)).div(1 + gross, axis=0)
    previous = drifted.shift(1).fillna(0)
    trades = weights.abs() if full_roll else (weights - previous).abs()

    cost = (trades * pd.Series(COSTS_BPS) / 10_000).sum(axis=1)
    return pd.DataFrame(
        {
            "gross": gross,
            "cost": cost,
            "net": gross - cost,
            "turnover": trades.sum(axis=1),
        }
    )


def max_drawdown(returns):
    """Largest fall from a previous peak, starting capital included."""
    value = (1 + returns).cumprod()
    peak = value.cummax().clip(lower=1)
    return (value / peak - 1).min()


def performance(returns):
    """Main statistics of a series of monthly returns."""
    years = len(returns) / 12
    mean = returns.mean() * 12
    volatility = returns.std() * 12**0.5
    sharpe = mean / volatility
    return pd.Series(
        {
            "annual return %": ((1 + returns).prod() ** (1 / years) - 1) * 100,
            "volatility %": volatility * 100,
            "Sharpe": sharpe,
            "t-stat": sharpe * years**0.5,
            "max drawdown %": max_drawdown(returns) * 100,
            "positive months %": (returns > 0).mean() * 100,
        }
    )


def plot_backtest(returns, path):
    """Value of 1 invested in the strategy, with the three crises shaded."""
    value = (1 + returns).cumprod()
    fig, ax = plt.subplots(figsize=(10, 5.5))
    ax.plot(value.index, value, color="#0072B2", lw=1.8)
    ax.axhline(1, color="grey", lw=0.8)
    for name, (start, end) in CRISES.items():
        start, end = pd.Timestamp(start), pd.Timestamp(end)
        ax.axvspan(start, end, color="#D55E00", alpha=0.15, lw=0)
        ax.text(
            start + (end - start) / 2, 1.01, name,
            transform=ax.get_xaxis_transform(), ha="center", fontsize=9,
        )
    ax.set_title("Base carry strategy, net of costs", pad=22)
    ax.set_ylabel("Value of 1 invested")
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def main():
    returns = total_returns(*load_monthly())
    weights = base_weights(returns.index)
    base = run_backtest(returns, weights)
    rolled = run_backtest(returns, weights, full_roll=True)

    print("Base strategy")
    table = pd.DataFrame(
        {
            "gross": performance(base["gross"]),
            "net": performance(base["net"]),
            "net, full roll": performance(rolled["net"]),
        }
    )
    print(table.round(2))
    print("\nAverage turnover per month (%):", round(base["turnover"].mean() * 100, 1))
    print("Cost per year (%):", round(base["cost"].mean() * 1200, 2))
    print("Cost per year, full roll (%):", round(rolled["cost"].mean() * 1200, 2))
    print("\nFive worst months, net (%)")
    print((base["net"].nsmallest(5) * 100).round(1).to_string())

    plot_backtest(base["net"], FIGURES_DIR / "base_strategy.png")


if __name__ == "__main__":
    main()