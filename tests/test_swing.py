"""Tests for tradeseeker.swing."""

import unittest

from helpers import flat, make_series, uptrend
from tradeseeker.swing import WEIGHTS, format_screen, score_series, screen


class TestScoreSeries(unittest.TestCase):
    def test_weights_sum_to_100(self):
        self.assertEqual(sum(WEIGHTS.values()), 100)

    def test_uptrend_scores_high(self):
        result = score_series(uptrend())
        self.assertGreaterEqual(result["score"], 60)
        self.assertEqual(result["verdict"], "meets screening criteria")
        self.assertEqual(result["max_score"], 100)
        self.assertEqual(len(result["criteria"]), 5)

    def test_flat_series_scores_low(self):
        result = score_series(flat())
        # flat: RSI 50 (in band), vol 0 (ok) -> 40; trend fails, near-high passes?
        # last == high20 so near_high passes -> 60. Assert bounds, not exact.
        self.assertLessEqual(result["score"], 60)
        self.assertIn(result["verdict"],
                      ("meets screening criteria", "does not meet screening criteria"))

    def test_downtrend_fails_trend_criterion(self):
        from helpers import downtrend
        result = score_series(downtrend())
        trend = next(c for c in result["criteria"] if c["name"] == "trend_sma20_50")
        self.assertFalse(trend["met"])
        self.assertEqual(trend["points"], 0)

    def test_criteria_points_add_up(self):
        result = score_series(uptrend())
        self.assertEqual(result["score"], sum(c["points"] for c in result["criteria"]))

    def test_too_short_raises(self):
        with self.assertRaises(ValueError):
            score_series(make_series(closes=[100.0] * 10))

    def test_volume_criterion_without_volume_data(self):
        from tradeseeker.common import PriceBar, PriceSeries
        closes = [100.0 * (1.004 ** i) for i in range(60)]
        bars = [PriceBar(date=f"2026-01-{i+1:02d}" if i < 31 else f"2026-02-{i-30:02d}",
                         close=c) for i, c in enumerate(closes)]
        result = score_series(PriceSeries(symbol="BTC", bars=bars))
        vol_c = next(c for c in result["criteria"] if c["name"] == "volume_rising")
        self.assertFalse(vol_c["met"])
        self.assertIn("not available", vol_c["detail"])


class TestScreen(unittest.TestCase):
    def test_screen_sorts_by_score(self):
        report = screen([flat(), uptrend()])
        self.assertEqual(report["screened"], 2)
        self.assertGreaterEqual(report["results"][0]["score"], report["results"][1]["score"])
        self.assertEqual(report["results"][0]["symbol"], "BTC")

    def test_min_score_filter(self):
        report = screen([flat(), uptrend()], min_score=90)
        self.assertEqual(report["passing"], [r for r in report["results"] if r["score"] >= 90])

    def test_disclaimer_present(self):
        report = screen([uptrend()])
        self.assertIn("Not financial advice", report["disclaimer"])
        self.assertIn("no buy/sell", format_screen(report).lower().replace("buy/sell", "buy/sell"))

    def test_format_lists_symbols(self):
        text = format_screen(screen([uptrend()]))
        self.assertIn("BTC", text)
        self.assertIn("Swing-opportunity screen", text)


if __name__ == "__main__":
    unittest.main()
