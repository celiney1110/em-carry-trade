"""Project settings: currencies, conventions and crisis periods."""

LONGS = ["BRL", "MXN", "ZAR", "INR", "HUF"]
SHORTS = ["JPY", "CHF", "EUR"]
CASE_STUDY = "ARS"

START_DATE = "2007-01-01"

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