"""
vivek_charts.py
---------------
Captures TradingView charts for Vivek's portfolio and watchlist.
Clicks timeframe buttons directly on the page for accurate capture.
Deletes any previous charts_ folders before creating a fresh one.

Setup (one time only):
    cd ~/Documents/Claude/TradingViewCapture
    python3 -m venv .venv
    source .venv/bin/activate
    pip install playwright
    playwright install chromium

Run (every time):
    cd ~/Documents/Claude/TradingViewCapture
    source .venv/bin/activate
    python3 vivek_charts.py
"""

import asyncio
import os
import shutil
import sys
from datetime import date
from pathlib import Path
from playwright.async_api import async_playwright

# ── CONFIGURATION ─────────────────────────────────────────────────────────────

PORTFOLIO = [
    "ALAB",   # Astera Labs
    "AMZN",   # Amazon
    "GOOG",   # Alphabet
    "NVDA",   # Nvidia
    "PYPL",   # PayPal
    "TSLA",   # Tesla
    "UEC",    # Uranium Energy
    "AVGO",   # Broadcom
    "HOOD",   # Robinhood
    "META",   # Meta
    "PLTR",   # Palantir
    "RKLB",   # Rocket Lab
    "NFLX",   # Netflix
]

WATCHLIST = [
    "IREN",   # IREN
    "ASML",   # ASML
    "MRVL",   # Marvell
    "SNOW",   # Snowflake
    "MSTR",   # MicroStrategy
]

# Timeframes: label → exact button text shown on TradingView toolbar
TIMEFRAMES = [
    "1M",   # 1 month  — entry timing
    "6M",   # 6 months — sub-wave structure
    "1Y",   # 1 year   — current major wave
    "5Y",   # 5 years  — big picture wave count
]

# Exchange map
EXCHANGE_MAP = {
    "ALAB": "NASDAQ", "GOOG": "NASDAQ", "NVDA": "NASDAQ",
    "PYPL": "NASDAQ", "TSLA": "NASDAQ", "AVGO": "NASDAQ",
    "HOOD": "NASDAQ", "META": "NASDAQ", "PLTR": "NASDAQ",
    "NFLX": "NASDAQ", "AMZN": "NASDAQ", "IREN": "NASDAQ",
    "ASML": "NASDAQ", "MRVL": "NASDAQ",
    "MSTR": "NASDAQ", "RKLB": "NASDAQ", "SNOW": "NYSE",   "UEC":  "AMEX",
}

# Script directory — charts save here
SCRIPT_DIR  = Path(os.path.abspath(__file__)).parent
CAPTURE_DIR = SCRIPT_DIR / f"charts_{date.today()}"

def tv_url(ticker: str) -> str:
    if ":" in ticker:
        return f"https://www.tradingview.com/chart/?symbol={ticker}"
    exchange = EXCHANGE_MAP.get(ticker, "NASDAQ")
    return f"https://www.tradingview.com/chart/?symbol={exchange}:{ticker}"


def display_symbol(ticker: str) -> str:
    if ":" in ticker:
        exchange, symbol = ticker.split(":", 1)
        return f"{symbol}  [{exchange}]"
    return f"{ticker}  [{EXCHANGE_MAP.get(ticker, 'NASDAQ')}]"


def ticker_symbol(ticker: str) -> str:
    """Return the plain ticker portion, without an exchange prefix."""
    return ticker.split(":", 1)[-1]


def screenshot_name(ticker: str, label: str) -> str:
    return f"{ticker_symbol(ticker)}_{label}.png"


def output_dir_for_ticker(ticker: str, portfolio_dir: Path, watchlist_dir: Path) -> Path:
    symbol = ticker_symbol(ticker)
    if symbol in PORTFOLIO:
        return portfolio_dir
    return watchlist_dir


def delete_previous_ticker_files(ticker: str, output_dir: Path):
    """Remove only the existing screenshots/error file for this ticker in its target folder."""
    output_dir.mkdir(parents=True, exist_ok=True)
    deleted = 0

    for label in TIMEFRAMES:
        screenshot = output_dir / screenshot_name(ticker, label)
        if screenshot.exists():
            screenshot.unlink()
            deleted += 1

    failed = output_dir / f"{ticker_symbol(ticker)}_FAILED.txt"
    if failed.exists():
        failed.unlink()
        deleted += 1

    if deleted:
        print(f"  🗑  Deleted {deleted} old file(s) for {ticker_symbol(ticker)}")
    else:
        print(f"  🗑  No old files for {ticker_symbol(ticker)}")


def count_ticker_screenshots(tickers, portfolio_dir: Path, watchlist_dir: Path) -> int:
    total = 0
    for ticker in tickers:
        output_dir = output_dir_for_ticker(ticker, portfolio_dir, watchlist_dir)
        for label in TIMEFRAMES:
            if (output_dir / screenshot_name(ticker, label)).exists():
                total += 1
    return total

# ── CLEANUP — delete previous charts_ folders ─────────────────────────────────

def cleanup_old_captures():
    """Remove any existing charts_YYYY-MM-DD folders before starting fresh."""
    deleted = []
    for item in SCRIPT_DIR.iterdir():
        if item.is_dir() and item.name.startswith("charts_"):
            shutil.rmtree(item)
            deleted.append(item.name)
    if deleted:
        print(f"  🗑  Deleted old folders: {', '.join(deleted)}")
    else:
        print(f"  🗑  No old folders to delete")

# ── HELPERS ───────────────────────────────────────────────────────────────────

SYMBOL_NOT_FOUND = [
    "This symbol doesn't exist",
    "symbol doesn't exist",
    "Change symbol",
    "No data here",
]

async def symbol_exists(page) -> bool:
    for text in SYMBOL_NOT_FOUND:
        try:
            if await page.locator(f"text={text}").is_visible(timeout=2000):
                return False
        except Exception:
            pass
    return True


async def dismiss_popups(page):
    selectors = [
        "button[data-name='accept-all']",
        "button[data-name='close']",
        ".tv-dialog__close",
        "[data-role='toast-close-button']",
        "button:has-text('Got it')",
        "button:has-text('Accept')",
        "button:has-text('No thanks')",
        "button:has-text('Maybe later')",
        "button:has-text('Dismiss')",
        "button:has-text('Close')",
    ]
    for sel in selectors:
        try:
            btn = page.locator(sel).first
            if await btn.is_visible(timeout=500):
                await btn.click()
                await asyncio.sleep(0.3)
        except Exception:
            pass


async def click_timeframe(page, label: str) -> bool:
    """Click the timeframe button on the TradingView toolbar."""
    selectors = [
        f"button[data-value='{label}']",
        f"div[data-value='{label}']",
        f".tv-category-header button:has-text('{label}')",
        f"button:text-is('{label}')",
    ]
    for sel in selectors:
        try:
            btn = page.locator(sel).first
            if await btn.is_visible(timeout=2000):
                await btn.click()
                return True
        except Exception:
            pass

    # Fallback: scan all buttons for exact text match
    try:
        buttons = await page.locator("button").all()
        for btn in buttons:
            try:
                text = (await btn.inner_text()).strip()
                if text == label:
                    if await btn.is_visible(timeout=500):
                        await btn.click()
                        return True
            except Exception:
                pass
    except Exception:
        pass

    return False


async def capture_ticker(page, ticker: str, output_dir: Path) -> bool:
    """
    Load chart page once, click through each timeframe, screenshot each.
    Returns False if symbol not found.
    """
    url = tv_url(ticker)
    print(f"\n  {display_symbol(ticker)}", end=" ... ", flush=True)

    try:
        await page.goto(url, wait_until="domcontentloaded", timeout=35000)
        await asyncio.sleep(3)

        if not await symbol_exists(page):
            print("⚠️  symbol not found — skipping")
            return False

        await page.wait_for_selector("canvas", timeout=15000)
        await asyncio.sleep(2)
        await dismiss_popups(page)
        print("✅ loaded")

        for label in TIMEFRAMES:
            print(f"    📸 {label} ... ", end="", flush=True)
            clicked = await click_timeframe(page, label)

            if not clicked:
                print(f"⚠️  '{label}' button not found — skipping")
                continue

            await asyncio.sleep(3)
            await dismiss_popups(page)

            filename = output_dir / screenshot_name(ticker, label)
            await page.screenshot(path=str(filename), full_page=False)
            print("✅")

        return True

    except Exception as e:
        print(f"\n    ❌ Error: {e}")
        (output_dir / f"{ticker_symbol(ticker)}_FAILED.txt").write_text(str(e))
        return False


# ── MAIN ──────────────────────────────────────────────────────────────────────

async def main():
    requested = [arg.upper() for arg in sys.argv[1:]]
    single_symbol_mode = bool(requested)
    total_symbols = len(requested) if single_symbol_mode else len(PORTFOLIO) + len(WATCHLIST)
    total = total_symbols * len(TIMEFRAMES)

    print(f"\n{'═'*55}")
    print(f"  Vivek Charts — {date.today()}")
    if single_symbol_mode:
        print(f"  Requested : {', '.join(requested)}")
    else:
        print(f"  Portfolio : {len(PORTFOLIO)} stocks")
        print(f"  Watchlist : {len(WATCHLIST)} stocks")
    print(f"  Timeframes: {', '.join(TIMEFRAMES)}")
    print(f"  Total     : ~{total} screenshots")
    print(f"{'═'*55}\n")

    portfolio_dir = CAPTURE_DIR / "PORTFOLIO"
    watchlist_dir = CAPTURE_DIR / "WATCHLIST"

    if single_symbol_mode:
        print("  🗑  Keeping existing chart folders")
        portfolio_dir.mkdir(parents=True, exist_ok=True)
        watchlist_dir.mkdir(parents=True, exist_ok=True)
        for ticker in requested:
            output_dir = output_dir_for_ticker(ticker, portfolio_dir, watchlist_dir)
            delete_previous_ticker_files(ticker, output_dir)
    else:
        # Delete old capture folders only when rebuilding the full portfolio/watchlist.
        cleanup_old_captures()
        portfolio_dir.mkdir(parents=True, exist_ok=True)
        watchlist_dir.mkdir(parents=True, exist_ok=True)
    if single_symbol_mode:
        print(f"  📁 Using: charts_{date.today()}\n")
    else:
        print(f"  📁 Created: charts_{date.today()}\n")

    skipped = []

    async with async_playwright() as p:
        browser = await p.chromium.launch(
            headless=False,
            args=["--window-size=1440,900", "--start-maximized"]
        )
        context = await browser.new_context(
            viewport={"width": 1440, "height": 900},
            user_agent=(
                "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/124.0.0.0 Safari/537.36"
            )
        )
        page = await context.new_page()

        if single_symbol_mode:
            print("REQUESTED TICKERS")
            print("─" * 40)
            for ticker in requested:
                output_dir = output_dir_for_ticker(ticker, portfolio_dir, watchlist_dir)
                ok = await capture_ticker(page, ticker, output_dir)
                if not ok:
                    skipped.append(ticker)
        else:
            print("PORTFOLIO")
            print("─" * 40)
            for ticker in PORTFOLIO:
                ok = await capture_ticker(page, ticker, portfolio_dir)
                if not ok:
                    skipped.append(ticker)

            print("\nWATCHLIST")
            print("─" * 40)
            for ticker in WATCHLIST:
                ok = await capture_ticker(page, ticker, watchlist_dir)
                if not ok:
                    skipped.append(ticker)

        await browser.close()

    # Summary
    p_shots  = list(portfolio_dir.glob("*.png"))
    w_shots  = list(watchlist_dir.glob("*.png"))
    s_shots  = count_ticker_screenshots(requested, portfolio_dir, watchlist_dir)
    failures = list(CAPTURE_DIR.rglob("*_FAILED.txt"))

    print(f"\n{'═'*55}")
    print(f"  Done!")
    if single_symbol_mode:
        print(f"  ✅ {s_shots} refreshed symbol charts")
    else:
        print(f"  ✅ {len(p_shots)} portfolio charts")
        print(f"  ✅ {len(w_shots)} watchlist charts")
    if skipped:
        print(f"  ⚠️  Skipped: {', '.join(set(skipped))}")
    if failures:
        names = [f.stem.replace('_FAILED', '') for f in failures]
        print(f"  ❌ Errors : {', '.join(names)}")
    print(f"\n  📁 {CAPTURE_DIR}")
    print(f"  💬 Open Claude and say 'analyse my portfolio'")
    print(f"{'═'*55}\n")

    os.system(f'open "{CAPTURE_DIR}"')


if __name__ == "__main__":
    asyncio.run(main())
