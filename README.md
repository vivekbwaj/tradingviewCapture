# TradingView Capture

Captures TradingView screenshots for Vivek's portfolio and watchlist.

## Requirements

- macOS, Windows, or Linux
- Python 3.10 or newer
- Internet access

This project uses Playwright to open TradingView in Chromium and capture chart screenshots.

## First-Time Setup

From this repository folder:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install playwright
playwright install chromium
```

On Windows PowerShell, activate the virtual environment with:

```powershell
.\.venv\Scripts\Activate.ps1
```

## Screenshot Stocks

### Portfolio

ALAB, AMZN, GOOG, NVDA, PYPL, TSLA, UEC, AVGO, HOOD, META, PLTR, RKLB, NFLX

### Watchlist

IREN, ASML, MRVL, SNOW, MSTR

## Run Full Capture

After setup, run:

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

## Output

Screenshots are saved into a dated folder such as:

```text
charts_2026-07-07/
```

The generated chart folders are intentionally ignored by Git so the repository stays small.

## Troubleshooting

If `python3` is not found, install Python from https://www.python.org/downloads/ and restart your terminal.

If Playwright cannot open Chromium, run:

```bash
source .venv/bin/activate
playwright install chromium
```
