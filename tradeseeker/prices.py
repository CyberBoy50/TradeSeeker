"""Free public price data (no API key, no account, no exchange).

Source: CoinGecko public API (api.coingecko.com), market_chart endpoint.
Only daily closing prices are used. All HTTP goes through ``urllib``
from the standard library so tests can mock it easily.

If the network or the endpoint is unavailable, callers get a clear
error and can fall back to a local CSV — the tool never needs this
endpoint to work.
"""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from datetime import datetime, timezone

from .common import PriceBar, PriceSeries

COINGECKO_IDS = {
    "BTC": "bitcoin",
    "ETH": "ethereum",
    "SOL": "solana",
    "XRP": "ripple",
    "DOGE": "dogecoin",
    "ADA": "cardano",
    "LINK": "chainlink",
    "LTC": "litecoin",
    "AVAX": "avalanche-2",
    "DOT": "polkadot",
}

DEFAULT_DAYS = 365


def fetch_prices(symbol: str, days: int = DEFAULT_DAYS, opener=None) -> PriceSeries:
    """Fetch daily closes for ``symbol`` from CoinGecko (free, no key).

    ``opener`` is an injectable callable(url) -> response, used by tests.
    Raises ValueError for unknown symbols and RuntimeError for HTTP
    failures.
    """
    symbol = symbol.upper()
    coin_id = COINGECKO_IDS.get(symbol)
    if coin_id is None:
        raise ValueError(
            f"unknown symbol {symbol!r} for free fetch; known: "
            f"{', '.join(sorted(COINGECKO_IDS))} — or use a local CSV instead"
        )
    if days < 2 or days > 365:
        raise ValueError("days must be between 2 and 365")
    url = (
        f"https://api.coingecko.com/api/v3/coins/{coin_id}/market_chart"
        f"?vs_currency=usd&days={days}&interval=daily"
    )
    open_url = opener or urllib.request.urlopen
    try:
        with open_url(url) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        raise RuntimeError(f"CoinGecko request failed (HTTP {exc.code}); try a local CSV") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Could not reach CoinGecko ({exc.reason}); try a local CSV") from exc
    raw_prices = payload.get("prices")
    if not raw_prices:
        raise RuntimeError("CoinGecko returned no price data; try a local CSV")
    bars: list[PriceBar] = []
    seen: set[str] = set()
    for millis, price in raw_prices:
        day = datetime.fromtimestamp(millis / 1000, tz=timezone.utc).date().isoformat()
        if day in seen or price <= 0:
            continue
        seen.add(day)
        bars.append(PriceBar(date=day, close=float(price)))
    bars.sort(key=lambda b: b.date)
    if len(bars) < 2:
        raise RuntimeError("CoinGecko returned too few price rows; try a local CSV")
    return PriceSeries(symbol=symbol, bars=bars)
