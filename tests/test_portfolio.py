"""Tests for tradeseeker.portfolio."""

import unittest

from helpers import TempDirMixin, write_csv
from tradeseeker.portfolio import format_portfolio, load_prices_csv, review_portfolio


def holdings():
    return [
        {"symbol": "BTC", "amount": 0.5, "avg_buy_price": 60000.0, "current_price": 90000.0},
        {"symbol": "ETH", "amount": 2.0, "avg_buy_price": 3000.0, "current_price": 3400.0},
        {"symbol": "SOL", "amount": 10.0, "avg_buy_price": 120.0, "current_price": 180.0},
    ]


class TestReviewPortfolio(unittest.TestCase):
    def test_totals(self):
        report = review_portfolio(holdings())
        # cost: 30000 + 6000 + 1200 = 37200; value: 45000 + 6800 + 1800 = 53600
        self.assertEqual(report["total_cost"], 37200.0)
        self.assertEqual(report["total_value"], 53600.0)
        self.assertEqual(report["total_unrealised_pnl"], 16400.0)
        self.assertEqual(report["num_assets"], 3)

    def test_allocation_sums_to_100(self):
        report = review_portfolio(holdings())
        total = sum(r["allocation_pct"] for r in report["holdings"])
        self.assertAlmostEqual(total, 100.0, places=1)

    def test_concentration_warning(self):
        report = review_portfolio(holdings())
        self.assertEqual(report["top_holding"], "BTC")
        self.assertGreater(report["top_holding_pct"], 50)
        self.assertTrue(any("Concentration" in w for w in report["warnings"]))

    def test_diversified_no_concentration_warning(self):
        rows = [
            {"symbol": "A", "amount": 1, "avg_buy_price": 100, "current_price": 100},
            {"symbol": "B", "amount": 1, "avg_buy_price": 100, "current_price": 100},
            {"symbol": "C", "amount": 1, "avg_buy_price": 100, "current_price": 100},
            {"symbol": "D", "amount": 1, "avg_buy_price": 100, "current_price": 100},
        ]
        report = review_portfolio(rows)
        self.assertFalse(any("Concentration" in w for w in report["warnings"]))
        self.assertAlmostEqual(report["hhi"], 0.25)

    def test_prices_csv_override(self):
        rows = [{"symbol": "BTC", "amount": 1, "avg_buy_price": 50000, "current_price": None}]
        report = review_portfolio(rows, {"BTC": 80000.0})
        self.assertEqual(report["total_value"], 80000.0)
        self.assertEqual(report["holdings"][0]["price_source"], "prices_csv")

    def test_missing_price_falls_back_to_cost(self):
        rows = [{"symbol": "BTC", "amount": 1, "avg_buy_price": 50000, "current_price": None}]
        report = review_portfolio(rows, {})
        self.assertEqual(report["total_value"], 50000.0)
        self.assertTrue(any("No current price" in w for w in report["warnings"]))
        self.assertEqual(report["holdings"][0]["price_source"], "cost_fallback")

    def test_big_loser_warning(self):
        rows = [{"symbol": "DOGE", "amount": 1000, "avg_buy_price": 1.0, "current_price": 0.4}]
        report = review_portfolio(rows)
        self.assertTrue(any("down -60" in w for w in report["warnings"]))

    def test_format(self):
        text = format_portfolio(review_portfolio(holdings()))
        self.assertIn("BTC", text)
        self.assertIn("Total value", text)


class TestLoadPricesCsv(TempDirMixin, unittest.TestCase):
    def test_loads(self):
        path = write_csv(self.tmp_path("prices.csv"), [["BTC", "90000"], ["ETH", "3400"]],
                         header=("symbol", "price"))
        self.assertEqual(load_prices_csv(path), {"BTC": 90000.0, "ETH": 3400.0})

    def test_missing_columns(self):
        path = write_csv(self.tmp_path("prices.csv"), [["BTC", "90000"]], header=("symbol", "value"))
        with self.assertRaises(ValueError):
            load_prices_csv(path)


if __name__ == "__main__":
    unittest.main()
