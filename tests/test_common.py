"""Tests for tradeseeker.common: CSV loading and indicators."""

import math
import unittest

from helpers import TempDirMixin, make_series, write_csv
from tradeseeker.common import (
    annualised_volatility,
    atr,
    daily_returns,
    ema,
    load_holdings_csv,
    load_price_csv,
    max_drawdown,
    pct_change,
    rsi,
    sma,
    stdev,
)


class TestSmaEma(TempDirMixin, unittest.TestCase):
    def test_sma_basic(self):
        self.assertEqual(sma([1, 2, 3, 4, 5], 3), 4.0)

    def test_sma_not_enough_data(self):
        self.assertIsNone(sma([1, 2], 5))

    def test_sma_period_one(self):
        self.assertEqual(sma([1, 2, 3], 1), 3.0)

    def test_sma_bad_period(self):
        with self.assertRaises(ValueError):
            sma([1, 2, 3], 0)

    def test_ema_matches_sma_on_flat_series(self):
        self.assertAlmostEqual(ema([10.0] * 30, 10), 10.0)

    def test_ema_follows_uptrend(self):
        values = [100.0 + i for i in range(30)]
        result = ema(values, 10)
        self.assertIsNotNone(result)
        self.assertGreater(result, 120.0)
        self.assertLess(result, 129.0)

    def test_ema_not_enough_data(self):
        self.assertIsNone(ema([1, 2], 10))

    def test_ema_bad_period(self):
        with self.assertRaises(ValueError):
            ema([1, 2, 3], -1)


class TestRsi(unittest.TestCase):
    def test_rsi_all_gains_is_100(self):
        self.assertEqual(rsi([100 + i for i in range(20)], 14), 100.0)

    def test_rsi_all_losses_is_0(self):
        self.assertEqual(rsi([200 - i for i in range(20)], 14), 0.0)

    def test_rsi_flat_is_50(self):
        self.assertEqual(rsi([100.0] * 20, 14), 50.0)

    def test_rsi_in_range(self):
        series = [100, 102, 101, 103, 102, 104, 103, 105, 104, 106,
                  105, 107, 106, 108, 107, 109, 108, 110, 109, 111]
        value = rsi(series, 14)
        self.assertIsNotNone(value)
        self.assertGreaterEqual(value, 0)
        self.assertLessEqual(value, 100)

    def test_rsi_not_enough_data(self):
        self.assertIsNone(rsi([100, 101, 102], 14))


class TestVolatilityDrawdown(unittest.TestCase):
    def test_daily_returns(self):
        result = daily_returns([100, 110, 99])
        self.assertAlmostEqual(result[0], 0.1)
        self.assertAlmostEqual(result[1], -0.1)

    def test_stdev_none_for_single_value(self):
        self.assertIsNone(stdev([1.0]))

    def test_stdev_known(self):
        self.assertAlmostEqual(stdev([1, 2, 3, 4, 5]), math.sqrt(2.5))

    def test_annualised_volatility_flat_is_zero(self):
        self.assertAlmostEqual(annualised_volatility([100.0] * 60), 0.0)

    def test_annualised_volatility_none_for_short(self):
        self.assertIsNone(annualised_volatility([100.0]))

    def test_max_drawdown(self):
        result = max_drawdown([100, 120, 90, 110])
        self.assertAlmostEqual(result["drawdown"], 0.25)
        self.assertEqual(result["peak_index"], 1)
        self.assertEqual(result["trough_index"], 2)

    def test_max_drawdown_no_drawdown(self):
        self.assertEqual(max_drawdown([100, 110, 120])["drawdown"], 0.0)

    def test_pct_change(self):
        self.assertAlmostEqual(pct_change([100, 110, 121], 2), 0.21)

    def test_pct_change_not_enough_data(self):
        self.assertIsNone(pct_change([100, 110], 5))

    def test_atr_flat_range(self):
        series = make_series(closes=[100.0] * 30)
        value = atr(series.bars, 14)
        self.assertIsNotNone(value)
        self.assertAlmostEqual(value, 2.0)  # high 101 - low 99

    def test_atr_none_without_high_low(self):
        from tradeseeker.common import PriceBar, PriceSeries
        bars = [PriceBar(date=f"2026-01-{i+1:02d}", close=100.0) for i in range(30)]
        self.assertIsNone(atr(bars, 14))


class TestLoadPriceCsv(TempDirMixin, unittest.TestCase):
    def test_loads_and_sorts(self):
        path = write_csv(self.tmp_path("p.csv"), [
            ["2026-01-03", "103", "104", "102", "10"],
            ["2026-01-01", "100", "101", "99", "10"],
            ["2026-01-02", "101", "102", "100", "10"],
        ])
        series = load_price_csv(path, symbol="btc")
        self.assertEqual(series.symbol, "BTC")
        self.assertEqual(series.closes, [100.0, 101.0, 103.0])
        self.assertEqual(series.dates[0], "2026-01-01")

    def test_skips_bad_rows(self):
        path = write_csv(self.tmp_path("p.csv"), [
            ["2026-01-01", "100", "101", "99", "10"],
            ["2026-01-02", "not-a-number", "101", "99", "10"],
            ["2026-01-03", "-5", "101", "99", "10"],
        ])
        series = load_price_csv(path)
        self.assertEqual(len(series), 1)

    def test_missing_columns(self):
        path = write_csv(self.tmp_path("p.csv"), [["2026-01-01", "100"]], header=("date", "price"))
        with self.assertRaises(ValueError):
            load_price_csv(path)

    def test_empty_file(self):
        path = self.tmp_path("empty.csv")
        open(path, "w").close()
        with self.assertRaises(ValueError):
            load_price_csv(path)

    def test_no_usable_rows(self):
        path = write_csv(self.tmp_path("p.csv"), [["2026-01-01", "abc", "1", "1", "1"]])
        with self.assertRaises(ValueError):
            load_price_csv(path)

    def test_optional_columns_absent(self):
        path = write_csv(self.tmp_path("p.csv"), [["2026-01-01", "100"], ["2026-01-02", "101"]],
                         header=("date", "close"))
        series = load_price_csv(path)
        self.assertIsNone(series.bars[0].high)
        self.assertEqual(series.closes, [100.0, 101.0])


class TestLoadHoldingsCsv(TempDirMixin, unittest.TestCase):
    def test_loads_holdings(self):
        path = write_csv(self.tmp_path("h.csv"), [
            ["BTC", "0.5", "60000", "90000"],
            ["ETH", "2", "3000", ""],
        ], header=("symbol", "amount", "avg_buy_price", "current_price"))
        rows = load_holdings_csv(path)
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["symbol"], "BTC")
        self.assertIsNone(rows[1]["current_price"])

    def test_missing_columns(self):
        path = write_csv(self.tmp_path("h.csv"), [["BTC", "0.5"]], header=("symbol", "amount"))
        with self.assertRaises(ValueError):
            load_holdings_csv(path)

    def test_skips_bad_rows(self):
        path = write_csv(self.tmp_path("h.csv"), [
            ["BTC", "0.5", "60000", "90000"],
            ["ETH", "oops", "3000", "3400"],
            ["SOL", "0", "100", "150"],
        ], header=("symbol", "amount", "avg_buy_price", "current_price"))
        self.assertEqual(len(load_holdings_csv(path)), 1)


if __name__ == "__main__":
    unittest.main()
