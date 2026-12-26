"""Volatility and momentum filters, compared with the base strategy."""

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from src.backtest import base_weights, performance, run_backtest
from src.config import (
    CRISES,
    END_DATE,
    LONGS,
    MOMENTUM_WINDOW,
    SHORTS,
    VOLATILITY_WINDOW,
)
from src.crash_risk import drawdown, tail_statistics
from src.data import DATA_DIR
from src.returns import FIGURES_DIR, load_monthly, total_returns, versus_funding

COLORS = {
    "base": "#7F7F7F",
    "volatility": "#009E73",
    "momentum": "#D55E00",
    "combined": "#0072B2",
}


def daily_fx_returns():
    """Daily FX return of the base portfolio, used to measure its volatility."""
    fx = pd.read_csv(DATA_DIR / "fx_daily.csv", index_col=0, parse_dates=True)
    returns = fx.loc[:END_DATE].ffill().pct_change().iloc[1:]
    return (base_weights(returns.index) * returns).sum(axis=1)


def volatility_exposure(daily, dates, window=VOLATILITY_WINDOW):
    """Share of the portfolio to hold: below 1 when volatility is unusually high.

    Recent volatility is compared with its own median up to that date.
    The result is shifted by one month: it only uses the past.
    """
    recent = (daily.rolling(window).std() * 252**0.5).resample("ME").last()
    usual = recent.expanding(min_periods=12).median()
    exposure = (usual / recent).clip(upper=1)
    return exposure.shift(1).reindex(dates).fillna(1)


def momentum_signal(carry, window=MOMENTUM_WINDOW):
    """1 if the carry trade made money over the past months, 0 otherwise."""
    past = (1 + carry).rolling(window).apply(np.prod, raw=True) - 1
    signal = (past > 0).astype(float).where(past.notna())
    return signal.shift(1).fillna(1)


def filtered_weights(weights, signal=None, exposure=None):
    """Apply the filters and keep longs and shorts of equal size."""
    result = weights.copy()
    if signal is not None:
        result[LONGS] = weights[LONGS] * signal
        result[SHORTS] = weights[SHORTS].mul(result[LONGS].sum(axis=1), axis=0)
    if exposure is not None:
        result = result.mul(exposure, axis=0)
    return result


def build_strategies(returns, daily):
    """Monthly weights of the four strategies."""
    weights = base_weights(returns.index)
    signal = momentum_signal(versus_funding(returns))
    exposure = volatility_exposure(daily, returns.index)
    return {
        "base": weights,
        "volatility": filtered_weights(weights, exposure=exposure),
        "momentum": filtered_weights(weights, signal=signal),
        "combined": filtered_weights(weights, signal=signal, exposure=exposure),
    }


def comparison(returns, strategies):
    """Risk and return of each strategy, net of costs."""
    columns = {}
    for name, weights in strategies.items():
        result = run_backtest(returns, weights)
        rolled = run_backtest(returns, weights, full_roll=True)["net"]
        net = result["net"]
        stats = performance(net)
        stats["drawdown / volatility"] = -stats["max drawdown %"] / stats["volatility %"]
        stats["skewness"] = net.skew()
        stats["ES 95% (month) %"] = tail_statistics(net)["ES 95% (month) %"]
        stats["average exposure %"] = weights[LONGS].sum(axis=1).mean() * 100
        stats["turnover per month %"] = result["turnover"].mean() * 100
        stats["Sharpe, full roll"] = performance(rolled)["Sharpe"]
        for crisis, (start, end) in CRISES.items():
            stats[f"{crisis} %"] = ((1 + net.loc[start:end]).prod() - 1) * 100
        columns[name] = stats
    return pd.DataFrame(columns)


def sharpe_by_period(nets):
    """Sharpe ratio in each half of the sample."""
    periods = {"2007-2016": slice(None, "2016"), "2017-2026": slice("2017", None)}
    return pd.DataFrame(
        {
            label: {name: performance(net.loc[dates])["Sharpe"] for name, net in nets.items()}
            for label, dates in periods.items()
        }
    )


def sensitivity(returns, daily):
    """Sharpe and drawdown of the combined strategy for other settings."""
    weights = base_weights(returns.index)
    carry = versus_funding(returns)
    rows = []
    for days in (30, 60, 120):
        exposure = volatility_exposure(daily, returns.index, days)
        for months in (1, 3, 6, 12):
            signal = momentum_signal(carry, months)
            stats = performance(
                run_backtest(returns, filtered_weights(weights, signal, exposure))["net"]
            )
            rows.append(
                {
                    "vol days": days,
                    "momentum months": months,
                    "Sharpe": stats["Sharpe"],
                    "max drawdown %": stats["max drawdown %"],
                }
            )
    table = pd.DataFrame(rows)
    return table.pivot(index="vol days", columns="momentum months")


def plot_comparison(nets, path):
    """Growth and drawdown of the four strategies."""
    fig, (top, bottom) = plt.subplots(
        2, 1, figsize=(10, 8), sharex=True, gridspec_kw={"height_ratios": [1.6, 1]}
    )
    for name, net in nets.items():
        width = 2.2 if name in ("base", "combined") else 1.2
        top.plot((1 + net).cumprod(), color=COLORS[name], lw=width, label=name)
    for name in ("base", "combined"):
        bottom.plot(drawdown(nets[name]) * 100, color=COLORS[name], lw=1.6, label=name)
    for ax in (top, bottom):
        for start, end in CRISES.values():
            ax.axvspan(
                pd.Timestamp(start), pd.Timestamp(end), color="#D55E00", alpha=0.12, lw=0
            )
        ax.spines[["top", "right"]].set_visible(False)
        ax.legend(frameon=False, ncols=4)
    top.axhline(1, color="grey", lw=0.8)
    top.set_title("Base and filtered carry strategies, net of costs (crises shaded)")
    top.set_ylabel("Value of 1 invested")
    bottom.set_ylabel("Drawdown (%)")
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def main():
    returns = total_returns(*load_monthly())
    daily = daily_fx_returns()
    strategies = build_strategies(returns, daily)
    nets = {name: run_backtest(returns, w)["net"] for name, w in strategies.items()}

    print("Comparison, net of costs")
    print(comparison(returns, strategies).round(2).to_string())
    print("\nSharpe ratio by period")
    print(sharpe_by_period(nets).round(2).to_string())
    print("\nCombined strategy with other settings")
    print(sensitivity(returns, daily).round(2).to_string())

    plot_comparison(nets, FIGURES_DIR / "filters.png")


if __name__ == "__main__":
    main()