"""Monthly ranking: hold the 5 highest rates of a wider list of currencies."""

import matplotlib.pyplot as plt
import pandas as pd
import yfinance as yf

from src.backtest import base_weights, performance, run_backtest
from src.config import (
    CRISES,
    END_DATE,
    EXTRA_RATE_SERIES,
    EXTRA_TICKERS,
    FX_CORRECTIONS,
    LONGS,
    NUMBER_HELD,
    SHORTS,
    START_DATE,
)
from src.data import (
    DATA_DIR,
    download_fred,
    monthly_fx,
    remove_spikes,
    to_month_end,
    to_usd_per_unit,
)
from src.returns import FIGURES_DIR, load_monthly, total_returns

COLORS = {
    "base": "#7F7F7F",
    "all 10": "#009E73",
    "top 5": "#0072B2",
    "top 5 without TRY": "#D55E00",
}


def correct_quotes(fx):
    """Replace the known wrong quotes listed in the project settings."""
    fixed = fx.copy()
    for (currency, date), local_per_usd in FX_CORRECTIONS.items():
        fixed.loc[date, currency] = 1 / local_per_usd
    return fixed


def load_extra():
    """Month-end FX and rates of the 5 extra currencies, downloaded once."""
    fx_path = DATA_DIR / "extra_fx_monthly.csv"
    rates_path = DATA_DIR / "extra_rates_monthly.csv"
    if not (fx_path.exists() and rates_path.exists()):
        tickers = list(EXTRA_TICKERS.values())
        prices = yf.download(tickers, start=START_DATE, progress=False)["Close"]
        names = {ticker: currency for currency, ticker in EXTRA_TICKERS.items()}
        prices = prices.rename(columns=names)[list(EXTRA_TICKERS)]
        monthly_fx(remove_spikes(to_usd_per_unit(prices))).to_csv(fx_path)
        rates = {
            currency: to_month_end(download_fred(code))
            for currency, code in EXTRA_RATE_SERIES.items()
        }
        (pd.DataFrame(rates) / 100).to_csv(rates_path)
    fx = pd.read_csv(fx_path, index_col=0, parse_dates=True)
    rates = pd.read_csv(rates_path, index_col=0, parse_dates=True)
    return correct_quotes(fx).loc[:END_DATE], rates.loc[:END_DATE]


def ranked_weights(rates, dates, held=NUMBER_HELD):
    """Equal weights on the highest rates known at the end of the previous month."""
    ranks = rates.shift(1).rank(axis=1, ascending=False, method="first")
    longs = (ranks <= held).astype(float) / held
    weights = longs.assign(**{currency: -1 / len(SHORTS) for currency in SHORTS})
    return weights.reindex(dates)


def equal_weights(currencies, dates):
    """Equal weights on every currency of a list."""
    weights = {currency: 1 / len(currencies) for currency in currencies}
    weights |= {currency: -1 / len(SHORTS) for currency in SHORTS}
    return pd.DataFrame(weights, index=dates)


def compare(returns, strategies):
    """Statistics of each strategy, with full roll costs."""
    columns, nets = {}, {}
    for name, weights in strategies.items():
        net = run_backtest(returns, weights, full_roll=True)["net"]
        stats = performance(net)
        stats["skewness"] = net.skew()
        for crisis, (start, end) in CRISES.items():
            stats[f"{crisis} %"] = ((1 + net.loc[start:end]).prod() - 1) * 100
        columns[name], nets[name] = stats, net
    return pd.DataFrame(columns), nets


def currency_table(returns, weights, currencies):
    """How often each currency is held, and what it brings per year."""
    funding = returns[SHORTS].mean(axis=1)
    carry = returns[currencies].sub(funding, axis=0)
    return pd.DataFrame(
        {
            "months held %": (weights[currencies] > 0).mean() * 100,
            "contribution % per year": (weights[currencies] * carry).mean() * 1200,
            "own return/risk": carry.mean() / carry.std() * 12**0.5,
            "worst month %": carry.min() * 100,
            "best month %": carry.max() * 100,
        }
    )


def plot_ranking(nets, path):
    """Growth of the fixed and ranked strategies."""
    fig, ax = plt.subplots(figsize=(10, 5.5))
    for name, net in nets.items():
        ax.plot((1 + net).cumprod(), color=COLORS[name], lw=1.8, label=name)
    ax.axhline(1, color="grey", lw=0.8)
    ax.set_title("Fixed basket and monthly ranking, full roll costs")
    ax.set_ylabel("Value of 1 invested")
    ax.legend(frameon=False)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def main():
    fx, rates = load_monthly()
    extra_fx, extra_rates = load_extra()
    # a missing rate is replaced by the last one known at that time
    fx = fx.join(extra_fx)
    rates = rates.join(extra_rates).ffill()
    returns = total_returns(fx, rates)
    universe = LONGS + list(EXTRA_TICKERS)
    print(f"{len(returns)} months, missing returns: {int(returns.isna().sum().sum())}")

    without_try = [currency for currency in universe if currency != "TRY"]
    strategies = {
        "base": base_weights(returns.index),
        "all 10": equal_weights(universe, returns.index),
        "top 5": ranked_weights(rates[universe], returns.index),
        "top 5 without TRY": ranked_weights(rates[without_try], returns.index),
    }
    table, nets = compare(returns, strategies)
    print("\nComparison, full roll costs")
    print(table.round(2).to_string())
    print("\nCurrencies in the top 5 strategy")
    print(currency_table(returns, strategies["top 5"], universe).round(2).to_string())

    plot_ranking(nets, FIGURES_DIR / "ranking.png")


if __name__ == "__main__":
    main()