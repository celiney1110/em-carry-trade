"""Project settings: currencies, conventions and crisis periods."""

LONGS = ["BRL", "MXN", "ZAR", "INR", "HUF"]
SHORTS = ["JPY", "CHF", "EUR"]
CASE_STUDY = "ARS"

START_DATE = "2007-01-01"
END_DATE = "2026-11-30"  # last complete month, frozen so results can be reproduced

# Yahoo Finance tickers
FX_TICKERS = {
    "BRL": "BRL=X",
    "MXN": "MXN=X",
    "ZAR": "ZAR=X",
    "INR": "INR=X",
    "HUF": "HUF=X",
    "JPY": "JPY=X",
    "CHF": "CHF=X",
    "EUR": "EURUSD=X",
}

# Currencies already quoted as "USD per 1 unit of currency"
QUOTED_IN_USD = {"EUR"}

CRISES = {
    "GFC 2008": ("2008-07-01", "2009-03-31"),
    "Taper tantrum 2013": ("2013-05-01", "2013-09-30"),
    "Covid 2020": ("2020-02-01", "2020-04-30"),
}


# FRED monthly interest rates, in percent per year
RATE_SERIES = {
    "BRL": "IRSTCI01BRM156N",
    "MXN": "IR3TIB01MXM156N",  # 3-month: the overnight series is too low
    "ZAR": "IRSTCI01ZAM156N",
    "INR": "IRSTCI01INM156N",
    "HUF": "IRSTCI01HUM156N",
    "JPY": "IRSTCI01JPM156N",
    "CHF": "IR3TIB01CHM156N",  # 3-month: the overnight series stops in 2024
    "EUR": "IRSTCI01EZM156N",
}

# ECB deposit rate, used after the end of the EUR series above
EUR_BACKUP_SERIES = "ECBDFR"


# Maximum gap to the 5-quote median before a quote is treated as an error
DEFAULT_SPIKE_THRESHOLD = 0.10
SPIKE_THRESHOLDS = {"INR": 0.05, "JPY": 0.05, "CHF": 0.05, "EUR": 0.05}

# FRED daily FX rates, used only to check Yahoo (no HUF series)
FRED_FX_SERIES = {
    "BRL": "DEXBZUS",
    "MXN": "DEXMXUS",
    "ZAR": "DEXSFUS",
    "INR": "DEXINUS",
    "JPY": "DEXJPUS",
    "CHF": "DEXSZUS",
    "EUR": "DEXUSEU",
}


# Assumed cost of trading each currency against USD, in basis points (0.01%)
COSTS_BPS = {
    "BRL": 10,
    "MXN": 4,
    "ZAR": 6,
    "INR": 6,
    "HUF": 6,
    "JPY": 1,
    "CHF": 1,
    "EUR": 1,
}


# VIX index (daily, FRED). Months with an average VIX above the limit are "stress"
VIX_SERIES = "VIXCLS"
VIX_STRESS_LEVEL = 25


# Filters: values chosen before looking at the results
VOLATILITY_WINDOW = 60  # trading days
MOMENTUM_WINDOW = 3  # months


# Argentina case study: official and parallel ("blue") dollar, 30-day deposits
ARGENTINA_API = "https://api.argentinadatos.com/v1"
ARGENTINA_COST_BPS = 10  # same as BRL: deliberately favourable to Argentina



# Wider universe for the monthly ranking: emerging currencies with an OECD
# overnight rate on FRED since 2007, whatever their later performance
EXTRA_TICKERS = {
    "TRY": "TRY=X",
    "IDR": "IDR=X",
    "PLN": "PLN=X",
    "KRW": "KRW=X",
    "CLP": "CLP=X",
}
EXTRA_RATE_SERIES = {
    "TRY": "IRSTCI01TRM156N",
    "IDR": "IRSTCI01IDM156N",
    "PLN": "IRSTCI01PLM156N",
    "KRW": "IRSTCI01KRM156N",
    "CLP": "IRSTCI01CLM156N",
}
COSTS_BPS |= {"TRY": 15, "IDR": 10, "PLN": 6, "KRW": 6, "CLP": 10}  # assumptions
NUMBER_HELD = 5  # same number of longs as the base strategy


# Wrong Yahoo month-end quote, replaced by the OECD end-of-period rate
# (FRED series CCUSSP02IDM650N), in local currency per USD
FX_CORRECTIONS = {("IDR", "2013-11-30"): 11_977}