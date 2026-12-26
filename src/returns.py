"""Monthly carry returns of each currency, split into interest and FX."""

import matplotlib.pyplot as plt
import pandas as pd

from src.config import END_DATE, LONGS, SHORTS
from src.data import DATA_DIR

FIGURES_DIR = DATA_DIR.parent / "figures"
COLORS = ["#0072B2", "#D55E00", "#009E73", "#CC79A7", "#000000"]


def load_monthly():
    """Month-end FX rates (USD per unit) and interest rates, up to END_DATE."""
    fx = pd.read_csv(DATA_DIR / "fx_monthly.csv", index_col=0, parse_dates=True)
    rates = pd.read_csv(DATA_DIR / "rates_monthly.csv", index_col=0, parse_dates=True)
    return fx.loc[:END_DATE], rates.loc[:END_DATE]


def interest_income(rates):
    """Interest earned during a month, at the rate known one month earlier."""
    return rates.shift(1) / 12


def fx_returns(fx):
    """Monthly change in the dollar value of each currency."""
    return fx.pct_change(fill_method=None)


def total_returns(fx, rates):
    """Monthly return in USD of cash held in each currency."""
    returns = (1 + interest_income(rates)) * (1 + fx_returns(fx)) - 1
    return returns.iloc[1:]


def versus_funding(returns):
    """Each long currency minus the average of the funding currencies."""
    funding = returns[SHORTS].mean(axis=1)
    return returns[LONGS].sub(funding, axis=0)


def performance_split(fx, rates):
    """Annual averages in %: interest, FX, total, volatility and their ratio."""
    interest = versus_funding(interest_income(rates).iloc[1:])
    currency = versus_funding(fx_returns(fx).iloc[1:])
    total = versus_funding(total_returns(fx, rates))
    table = pd.DataFrame(
        {
            "interest": interest.mean() * 12 * 100,
            "fx": currency.mean() * 12 * 100,
            "total": total.mean() * 12 * 100,
            "volatility": total.std() * 12**0.5 * 100,
        }
    )
    table["return/risk"] = table["total"] / table["volatility"]
    return table


def plot_growth(returns, path):
    """Value of 1 invested in each carry trade, rebalanced every month."""
    growth = (1 + returns).cumprod()
    fig, ax = plt.subplots(figsize=(10, 5.5))
    for currency, color in zip(growth.columns, COLORS):
        ax.plot(growth.index, growth[currency], label=currency, color=color, lw=1.5)
    ax.axhline(1, color="grey", lw=0.8)
    ax.set_title("Carry trade by currency, funded in JPY, CHF and EUR")
    ax.set_ylabel("Value of 1 invested")
    ax.legend(frameon=False, ncols=5)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def main():
    FIGURES_DIR.mkdir(exist_ok=True)
    fx, rates = load_monthly()
    returns = versus_funding(total_returns(fx, rates))

    print(f"{len(returns)} months, {returns.index[0]:%Y-%m} to {returns.index[-1]:%Y-%m}")
    print("Missing values:", int(returns.isna().sum().sum()))
    print("\nAnnual averages against the funding basket (%)")
    print(performance_split(fx, rates).round(2))
    print("\nWorst month (%)")
    for currency in returns.columns:
        worst = returns[currency]
        print(f"{currency}  {worst.min() * 100:6.1f}  {worst.idxmin():%Y-%m}")

    plot_growth(returns, FIGURES_DIR / "carry_by_currency.png")


if __name__ == "__main__":
    main()