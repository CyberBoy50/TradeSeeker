"""Tests for tradeseeker.regime."""

import unittest

from helpers import downtrend, flat, uptrend
from tradeseeker.regime import analyse_regime, classify_regime, format_regime


class TestClassifyRegime(unittest.TestCase):
    def test_bull(self):
        self.assertEqual(
            classify_regime(price_vs_sma50=0.05, sma50_vs_sma200=0.03, rsi14=60, volatility=0.5),
            "BULL_TREND",
        )

    def test_bear(self):
        self.assertEqual(
            classify_regime(price_vs_sma50=-0.05, sma50_vs_sma200=-0.03, rsi14=40, volatility=0.5),
            "BEAR_TREND",
        )

    def test_sideways(self):
        self.assertEqual(
            classify_regime(price_vs_sma50=0.01, sma50_vs_sma200=-0.01, rsi14=50, volatility=0.5),
            "SIDEWAYS",
        )

    def test_high_volatility_wins(self):
        self.assertEqual(
            classify_regime(price_vs_sma50=0.05, sma50_vs_sma200=0.03, rsi14=60, volatility=1.5),
            "HIGH_VOLATILITY",
        )

    def test_overbought(self):
        self.assertEqual(
            classify_regime(price_vs_sma50=None, sma50_vs_sma200=None, rsi14=80, volatility=0.5),
            "OVERBOUGHT_RANGE",
        )

    def test_oversold(self):
        self.assertEqual(
            classify_regime(price_vs_sma50=None, sma50_vs_sma200=None, rsi14=20, volatility=0.5),
            "OVERSOLD_RANGE",
        )


class TestAnalyseRegime(unittest.TestCase):
    def test_uptrend_is_bull(self):
        report = analyse_regime(uptrend())
        self.assertEqual(report["regime"], "BULL_TREND")
        self.assertEqual(report["symbol"], "BTC")
        self.assertEqual(report["rows"], 250)
        self.assertGreater(report["rsi14"], 50)
        self.assertEqual(report["confidence"], "high")

    def test_downtrend_is_bear(self):
        report = analyse_regime(downtrend())
        self.assertEqual(report["regime"], "BEAR_TREND")
        self.assertLess(report["rsi14"], 50)

    def test_flat_is_sideways(self):
        report = analyse_regime(flat())
        self.assertEqual(report["regime"], "SIDEWAYS")
        self.assertEqual(report["annualised_volatility"], 0.0)

    def test_short_series_low_confidence(self):
        report = analyse_regime(uptrend(n=30))
        self.assertEqual(report["confidence"], "low")
        self.assertIsNone(report["sma50"])
        self.assertIsNone(report["sma200"])

    def test_medium_confidence(self):
        report = analyse_regime(uptrend(n=100))
        self.assertEqual(report["confidence"], "medium")

    def test_too_short_raises(self):
        from helpers import make_series
        with self.assertRaises(ValueError):
            analyse_regime(make_series(closes=[100.0]))

    def test_report_has_disclaimer(self):
        report = analyse_regime(uptrend())
        self.assertIn("Not financial advice", report["disclaimer"])
        self.assertIn("posture_note", report)
        self.assertGreaterEqual(report["max_drawdown_pct"], 0.0)

    def test_format_contains_regime(self):
        report = analyse_regime(uptrend())
        text = format_regime(report)
        self.assertIn("BULL_TREND", text)
        self.assertIn("BTC", text)


if __name__ == "__main__":
    unittest.main()
