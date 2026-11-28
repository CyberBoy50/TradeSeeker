"""Tests for tradeseeker.prices (mocked HTTP — no network)."""

import io
import json
import unittest
import urllib.error

from tradeseeker.prices import COINGECKO_IDS, fetch_prices


def fake_response(payload):
    class Resp:
        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

        def read(self):
            return json.dumps(payload).encode("utf-8")

    return Resp()


def prices_payload(n=10, start_price=100.0):
    # 2026-01-01 UTC in ms, one day apart
    base = 1767225600000
    return {"prices": [[base + i * 86400000, start_price + i] for i in range(n)]}


class TestFetchPrices(unittest.TestCase):
    def test_fetches_and_parses(self):
        series = fetch_prices("BTC", days=10, opener=lambda url: fake_response(prices_payload(10)))
        self.assertEqual(series.symbol, "BTC")
        self.assertEqual(len(series), 10)
        self.assertEqual(series.closes[0], 100.0)
        self.assertEqual(series.dates[0], "2026-01-01")

    def test_url_contains_coin_id(self):
        seen = {}

        def opener(url):
            seen["url"] = url
            return fake_response(prices_payload(5))

        fetch_prices("ETH", days=5, opener=opener)
        self.assertIn("ethereum", seen["url"])
        self.assertIn("vs_currency=usd", seen["url"])
        self.assertIn("days=5", seen["url"])

    def test_unknown_symbol(self):
        with self.assertRaises(ValueError):
            fetch_prices("NOTACOIN", opener=lambda url: fake_response(prices_payload(5)))

    def test_days_out_of_range(self):
        with self.assertRaises(ValueError):
            fetch_prices("BTC", days=1, opener=lambda url: fake_response(prices_payload(5)))
        with self.assertRaises(ValueError):
            fetch_prices("BTC", days=400, opener=lambda url: fake_response(prices_payload(5)))

    def test_http_error_becomes_runtime_error(self):
        def opener(url):
            raise urllib.error.HTTPError(url, 429, "Too Many Requests", {}, io.BytesIO(b""))

        with self.assertRaises(RuntimeError) as ctx:
            fetch_prices("BTC", days=5, opener=opener)
        self.assertIn("429", str(ctx.exception))

    def test_url_error_becomes_runtime_error(self):
        def opener(url):
            raise urllib.error.URLError("no network")

        with self.assertRaises(RuntimeError):
            fetch_prices("BTC", days=5, opener=opener)

    def test_empty_prices_payload(self):
        with self.assertRaises(RuntimeError):
            fetch_prices("BTC", days=5, opener=lambda url: fake_response({"prices": []}))

    def test_duplicate_days_deduplicated(self):
        payload = {"prices": [[1767225600000, 100.0], [1767225600000, 101.0],
                               [1767312000000, 102.0]]}
        series = fetch_prices("BTC", days=5, opener=lambda url: fake_response(payload))
        self.assertEqual(len(series), 2)

    def test_known_symbols_cover_btc_eth(self):
        self.assertIn("BTC", COINGECKO_IDS)
        self.assertIn("ETH", COINGECKO_IDS)


if __name__ == "__main__":
    unittest.main()
