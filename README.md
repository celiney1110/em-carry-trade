# Emerging Market Carry Trade: Backtest and Crash Risk

A Python backtest of a currency carry trade: long high-yield emerging currencies
(BRL, MXN, ZAR, INR, HUF), funded in low-yield currencies (JPY, CHF, EUR),
from February 2007 to November 2026.

**Author:** [Your name]

## Key results

| Net of costs | Base strategy | With filters |
|---|---|---|
| Annual return | 3.0% | 2.3% |
| Volatility | 8.4% | 5.1% |
| Sharpe ratio | 0.40 | 0.47 |
| Sharpe ratio, conservative costs | 0.29 | 0.41 |
| Maximum drawdown | -24.0% | -14.2% |
| Skewness | -0.95 | -0.29 |
| Expected shortfall 95% (month) | 6.1% | 3.4% |

- **Carry paid, but not for free.** Currency depreciation took back 40% to 62% of the
  interest rate gap, depending on the currency.
- **Crash risk is real.** March 2020 alone cost 11.6%, and the strategy once spent
  64 months below its previous peak.
- **Filters cut tail risk.** The gain in Sharpe ratio is small, not statistically
  significant, and depends on the momentum horizon.
- **The highest yield was the worst trade.** Argentine peso deposits paid 33% a year on
  average and still lost 5.5% a year in USD.

## 1. Base strategy

Each month the portfolio holds +1/5 of each long currency and -1/3 of each funding
currency. It is self-financed, with a gross exposure of 200%.

{{img:Base strategy|figures/base_strategy.png}}

| % per year, before costs | Interest | FX | Total | Volatility | Return/risk |
|---|---|---|---|---|---|
| BRL | 9.97 | -4.03 | 5.92 | 14.05 | 0.42 |
| MXN | 6.26 | -2.52 | 3.74 | 11.70 | 0.32 |
| ZAR | 6.29 | -3.62 | 2.66 | 13.68 | 0.19 |
| INR | 6.13 | -3.82 | 2.29 | 8.32 | 0.28 |
| HUF | 4.32 | -2.17 | 2.15 | 10.01 | 0.21 |

{{img:Carry trade by currency|figures/carry_by_currency.png}}

## 2. Crash risk

| | Return | Long leg | Short leg | VIX peak |
|---|---|---|---|---|
| 2008 crisis (Jul 2008 - Mar 2009) | -15.8% | -20.5% | +4.4% | 80.9 |
| Taper tantrum (May - Sep 2013) | -7.4% | -5.3% | -2.2% | 20.5 |
| Covid (Feb - Apr 2020) | -13.5% | -13.7% | 0.0% | 82.7 |

- The correlation with monthly changes in the VIX is -0.43. A 10-point rise in the VIX
  goes with a loss of about 2% in the same month.
- The average correlation between the carry trades rises from 0.30 in calm months to
  0.51 in stress months (average VIX above 25): diversification weakens when it is needed.
- The 2013 loss came with a low VIX. It was a shock on US rates, not an equity panic.

{{img:Crash risk|figures/crash_risk.png}}

## 3. Volatility and momentum filters

- **Volatility:** exposure = min(1, usual volatility / recent volatility), with a 60-day
  window and the median of past values only.
- **Momentum:** a currency is held only if its carry trade gained over the last 3 months.

Both settings were chosen before looking at the results. All signals are lagged by one
month, and a test checks that future data does not change past volatility exposure.

{{img:Filtered strategies|figures/filters.png}}

- Most of the improvement comes from momentum. The volatility filter adds nothing to it.
- The Sharpe ratio improves in both halves of the sample (0.19 to 0.25, then 0.66 to 0.76).
- Only 6 of the 12 settings tested beat the base strategy: 3 and 6 months of momentum
  work, 1 and 12 months do not.

## 4. Case study: Argentina

Peso deposits are converted to USD at the official rate and at the parallel ("blue") rate.
In December 2023 the official rate shows a loss of 49.7% in one month. The blue rate shows
only 2.2%, because it had already priced in the devaluation: the gap had reached 141%.

Adding the peso to the basket (2011-2026, conservative costs) cuts the Sharpe ratio from
0.38 to 0.22.

{{img:Argentina|figures/argentina.png}}

## 5. Selection bias: monthly ranking

The base currencies were chosen with hindsight. To test this, a rule holds the 5 highest
rates among 10 emerging currencies (adding TRY, IDR, PLN, KRW and CLP) every month.

| Conservative costs | Base | All 10 | Top 5 |
|---|---|---|---|
| Annual return | 2.13% | 0.60% | 2.64% |
| Sharpe ratio | 0.29 | 0.12 | 0.33 |
| Maximum drawdown | -24.8% | -24.8% | -23.6% |

The rule does slightly better than the fixed basket, so the results do not come from a
flattering choice of currencies. The Turkish lira was held 84% of the time and contributed
nothing.

{{img:Monthly ranking|figures/ranking.png}}

## Data and method

| Data | Source |
|---|---|
| Daily FX rates | Yahoo Finance (yfinance), checked against FRED |
| Interest rates | FRED (OECD): overnight, 3-month for MXN and CHF |
| VIX | FRED |
| Argentina | ArgentinaDatos API (community source) |

- Monthly return of a currency: (1 + previous month rate / 12) x (1 + FX change) - 1.
- Isolated wrong quotes are removed with a 5-day median, while lasting moves such as the
  Swiss franc in January 2015 are kept.
- At month end, the median gap between Yahoo and FRED is 0.2% to 0.5%.
- One wrong month-end quote (IDR, November 2013) is replaced by the OECD rate.

## Limitations

- **Statistical power:** the t-stat of the base strategy is 1.77, below 2. Most of the gain
  came after 2020.
- **Costs are assumptions** (1 to 15 basis points), not observed bid-ask spreads. Two cases
  are shown: rebalancing trades only, and the full position rolled every month.
- **Rates are not tradable yields.** BRL and INR are mostly traded offshore through NDFs,
  whose implied yields can differ.
- The HUF, TRY, PLN, KRW and CLP exchange rates were not checked against a second source.
- Argentine quotes look rounded to the nearest peso before about 2018.
- The list of 10 currencies is itself a choice and is not exhaustive.

## Run it

```bash
git clone https://github.com/celiney1110/em-carry-trade.git
cd em-carry-trade
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

python -m pytest -q          # 38 tests
python -m src.returns        # carry by currency
python -m src.backtest       # base strategy
python -m src.crash_risk     # crises, tails and VIX
python -m src.filters        # volatility and momentum
python -m src.argentina      # case study
python -m src.ranking        # monthly ranking
```

The data files are included. `python -m src.data` downloads the main ones again.

## Next steps

- Rank currencies by real interest rate or by carry divided by volatility.
- Use forward points instead of interbank rates.
- Hedge the tail with FX options.

*Educational project, not investment advice.*