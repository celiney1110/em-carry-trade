"""Case study: what happens when the carry comes from the Argentine peso."""

import matplotlib.pyplot as plt
import pandas as pd
import requests

from src.backtest import performance
from src.config import (
    ARGENTINA_API,
    ARGENTINA_COST_BPS,
    COSTS_BPS,
    END_DATE,
    LONGS,
    SHORTS,
)
from src.data import DATA_DIR
from src.returns import FIGURES_DIR, load_monthly, total_returns


def download_json(endpoint, value):
    """One daily series of the ArgentinaDatos API."""
    response = requests.get(f"{ARGENTINA_API}/{endpoint}", timeout=60)
    response.raise_for_status()
    table = pd.DataFrame(response.json())
    series = table.set_index(pd.to_datetime(table["fecha"]))[value].astype(float)
    return series[~series.index.duplicated(keep="last")].sort_index()


def load_argentina():
    """Month-end pesos per dollar (official, blue) and deposit rate."""
    path = DATA_DIR / "argentina_monthly.csv"
    if not path.exists():
        daily = {
            "official": download_json("cotizaciones/dolares/oficial", "venta"),
            "blue": download_json("cotizaciones/dolares/blue", "venta"),
            "rate": download_json("finanzas/tasas/depositos30Dias", "valor"),
        }
        monthly = {
            "official": daily["official"].resample("ME").last(),
            "blue": daily["blue"].resample("ME").last(),
            "rate": daily["rate"].resample("ME").mean(),
        }
        pd.DataFrame(monthly).dropna().to_csv(path, index_label="date")
    return pd.read_csv(path, index_col=0, parse_dates=True).loc[:END_DATE]


def peso_returns(argentina, quote):
    """Monthly return in USD of a peso deposit, converted at the chosen quote."""
    value = 1 / argentina[quote]
    income = argentina["rate"].shift(1) / 12
    return ((1 + income) * (value / value.shift(1)) - 1).iloc[1:]


def basket(returns, longs):
    """Net return of an equally weighted carry basket, full roll costs."""
    costs = pd.Series({**COSTS_BPS, "ARS": ARGENTINA_COST_BPS}) / 10_000
    gross = returns[longs].mean(axis=1) - returns[SHORTS].mean(axis=1)
    return gross - costs[longs].mean() - costs[SHORTS].mean()


def plot_argentina(argentina, pesos, path):
    """Gap between the two dollars, and value of a peso deposit in USD."""
    fig, (top, bottom) = plt.subplots(2, 1, figsize=(10, 8), sharex=True)
    gap = (argentina["blue"] / argentina["official"] - 1) * 100
    top.fill_between(gap.index, gap, 0, color="#D55E00", alpha=0.35, lw=0)
    top.plot(gap.index, gap, color="#D55E00", lw=1.2)
    top.set_title("Argentina: gap between the parallel and the official dollar")
    top.set_ylabel("Gap (%)")
    for name, color in {"official": "#7F7F7F", "blue": "#0072B2"}.items():
        bottom.plot((1 + pesos[name]).cumprod(), color=color, lw=1.8, label=name)
    bottom.set_yscale("log")
    bottom.set_title("Value in USD of 1 dollar placed in 30-day peso deposits")
    bottom.set_ylabel("USD (log scale)")
    bottom.legend(frameon=False, title="Converted at")
    for ax in (top, bottom):
        ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def main():
    argentina = load_argentina()
    pesos = pd.DataFrame(
        {quote: peso_returns(argentina, quote) for quote in ("official", "blue")}
    )
    print(f"{len(pesos)} months, {pesos.index[0]:%Y-%m} to {pesos.index[-1]:%Y-%m}")
    print("Average deposit rate (%):", round(argentina["rate"].mean() * 100, 1))

    print("\nPeso deposit, return in USD")
    print(pesos.apply(performance).round(2).to_string())
    print("\nAround the devaluation of December 2023")
    window = slice("2023-10", "2024-02")
    view = argentina.loc[window].assign(
        gap=lambda t: (t["blue"] / t["official"] - 1) * 100,
        rate=lambda t: t["rate"] * 100,
        return_official=pesos["official"] * 100,
        return_blue=pesos["blue"] * 100,
    )
    print(view.round(1).to_string())

    returns = total_returns(*load_monthly()).loc[pesos.index[0] :]
    baskets = {"without ARS": basket(returns, LONGS)}
    for quote in ("official", "blue"):
        extended = returns.assign(ARS=pesos[quote]).dropna()
        baskets[f"ARS at {quote}"] = basket(extended, LONGS + ["ARS"])
    print("\nCarry basket with and without Argentina (full roll costs)")
    print(pd.DataFrame(baskets).apply(performance).round(2).to_string())

    plot_argentina(argentina, pesos, FIGURES_DIR / "argentina.png")


if __name__ == "__main__":
    main()