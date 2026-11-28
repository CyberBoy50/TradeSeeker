"""Tests for tradeseeker.plan."""

import json
import unittest

from tradeseeker.plan import blank_template, build_plan, format_plan, plan_to_json


class TestBuildPlan(unittest.TestCase):
    def test_long_plan_math(self):
        plan = build_plan(symbol="btc", direction="long", entry=95000, stop_loss=90000,
                          target=105000, account_size=10000, risk_pct=1.0)
        self.assertEqual(plan.symbol, "BTC")
        # risk $100 / $5000 per unit = 0.02 units; reward 0.02 * 10000 = $200
        self.assertAlmostEqual(plan.position_size, 0.02)
        self.assertEqual(plan.risk_amount, 100.0)
        self.assertEqual(plan.reward_amount, 200.0)
        self.assertEqual(plan.risk_reward, 2.0)

    def test_short_plan_math(self):
        plan = build_plan(symbol="ETH", direction="short", entry=3400, stop_loss=3600,
                          target=3000, account_size=5000, risk_pct=2.0)
        self.assertAlmostEqual(plan.position_size, 0.5)  # $100 / $200
        self.assertEqual(plan.risk_reward, 2.0)

    def test_risk_reward_below_one(self):
        plan = build_plan(symbol="BTC", direction="long", entry=100, stop_loss=90,
                          target=105, account_size=1000, risk_pct=1.0)
        self.assertEqual(plan.risk_reward, 0.5)

    def test_invalid_direction(self):
        with self.assertRaises(ValueError):
            build_plan(symbol="BTC", direction="sideways", entry=100, stop_loss=90,
                       target=110, account_size=1000, risk_pct=1.0)

    def test_long_stop_above_entry_rejected(self):
        with self.assertRaises(ValueError):
            build_plan(symbol="BTC", direction="long", entry=100, stop_loss=110,
                       target=120, account_size=1000, risk_pct=1.0)

    def test_long_target_below_entry_rejected(self):
        with self.assertRaises(ValueError):
            build_plan(symbol="BTC", direction="long", entry=100, stop_loss=90,
                       target=95, account_size=1000, risk_pct=1.0)

    def test_short_stop_below_entry_rejected(self):
        with self.assertRaises(ValueError):
            build_plan(symbol="BTC", direction="short", entry=100, stop_loss=90,
                       target=80, account_size=1000, risk_pct=1.0)

    def test_short_target_above_entry_rejected(self):
        with self.assertRaises(ValueError):
            build_plan(symbol="BTC", direction="short", entry=100, stop_loss=110,
                       target=120, account_size=1000, risk_pct=1.0)

    def test_risk_pct_too_high(self):
        with self.assertRaises(ValueError):
            build_plan(symbol="BTC", direction="long", entry=100, stop_loss=90,
                       target=120, account_size=1000, risk_pct=10.0)

    def test_risk_pct_zero_rejected(self):
        with self.assertRaises(ValueError):
            build_plan(symbol="BTC", direction="long", entry=100, stop_loss=90,
                       target=120, account_size=1000, risk_pct=0.0)

    def test_non_positive_entry_rejected(self):
        with self.assertRaises(ValueError):
            build_plan(symbol="BTC", direction="long", entry=0, stop_loss=90,
                       target=120, account_size=1000, risk_pct=1.0)

    def test_thesis_and_invalidation_kept(self):
        plan = build_plan(symbol="BTC", direction="long", entry=100, stop_loss=90,
                          target=120, account_size=1000, risk_pct=1.0,
                          thesis="trend", invalidation="close below 90")
        self.assertEqual(plan.thesis, "trend")
        self.assertEqual(plan.invalidation, "close below 90")

    def test_json_round_trip(self):
        plan = build_plan(symbol="BTC", direction="long", entry=100, stop_loss=90,
                          target=120, account_size=1000, risk_pct=1.0)
        data = json.loads(plan_to_json(plan))
        self.assertEqual(data["symbol"], "BTC")
        self.assertEqual(data["risk_reward"], 2.0)

    def test_format(self):
        plan = build_plan(symbol="BTC", direction="long", entry=100, stop_loss=90,
                          target=120, account_size=1000, risk_pct=1.0)
        text = format_plan(plan)
        self.assertIn("BTC", text)
        self.assertIn("Position size", text)
        self.assertIn("Not financial advice", text)


class TestBlankTemplate(unittest.TestCase):
    def test_template_shape(self):
        template = blank_template("ETH")
        self.assertEqual(template["symbol"], "ETH")
        self.assertIsNone(template["entry"])
        self.assertEqual(template["risk_pct"], 1.0)
        self.assertTrue(len(template["checklist"]) >= 3)


if __name__ == "__main__":
    unittest.main()
