# TradingView Capture

Captures TradingView screenshots for Vivek's portfolio and watchlist.

## Screenshot Stocks

### Portfolio

ALAB, AMZN, GOOG, NVDA, PYPL, TSLA, UEC, AVGO, HOOD, META, PLTR, RKLB, NFLX

### Watchlist

IREN, ASML, MRVL, SNOW, MSTR

## Run Full Capture

From this folder:

```bash
source .venv/bin/activate
python3 vivek_charts.py
```

Running with no ticker arguments captures both the full portfolio and the full watchlist across all configured timeframes.

## Run Selected Tickers

```bash
source .venv/bin/activate
python3 vivek_charts.py NVDA RKLB NFLX
```
