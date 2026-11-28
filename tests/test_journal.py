"""Tests for tradeseeker.journal."""

import unittest

from helpers import TempDirMixin
from tradeseeker.journal import add_entry, format_review, list_entries, review


def entry(**overrides):
    base = {"symbol": "BTC", "direction": "long", "entry": 90000,
            "exit": 95000, "size": 0.1, "risk_amount": 200,
            "setup": "trend", "lesson": "patience paid"}
    base.update(overrides)
    return base


class TestJournal(TempDirMixin, unittest.TestCase):
    def test_add_long_win(self):
        path = self.tmp_path("j.jsonl")
        stored = add_entry(path, entry())
        self.assertEqual(stored["pnl"], 500.0)
        self.assertEqual(stored["r_multiple"], 2.5)
        self.assertEqual(stored["symbol"], "BTC")

    def test_add_short_win(self):
        path = self.tmp_path("j.jsonl")
        stored = add_entry(path, entry(direction="short", entry=95000, exit=90000))
        self.assertEqual(stored["pnl"], 500.0)

    def test_add_long_loss(self):
        path = self.tmp_path("j.jsonl")
        stored = add_entry(path, entry(exit=88000))
        self.assertEqual(stored["pnl"], -200.0)
        self.assertEqual(stored["r_multiple"], -1.0)

    def test_missing_field_rejected(self):
        path = self.tmp_path("j.jsonl")
        with self.assertRaises(ValueError):
            add_entry(path, {"symbol": "BTC", "direction": "long", "entry": 1})

    def test_bad_direction_rejected(self):
        path = self.tmp_path("j.jsonl")
        with self.assertRaises(ValueError):
            add_entry(path, entry(direction="hold"))

    def test_non_positive_size_rejected(self):
        path = self.tmp_path("j.jsonl")
        with self.assertRaises(ValueError):
            add_entry(path, entry(size=0))

    def test_list_empty_when_no_file(self):
        self.assertEqual(list_entries(self.tmp_path("missing.jsonl")), [])

    def test_list_round_trip(self):
        path = self.tmp_path("j.jsonl")
        add_entry(path, entry())
        add_entry(path, entry(symbol="ETH", entry=3000, exit=3200, size=1, risk_amount=100))
        entries = list_entries(path)
        self.assertEqual(len(entries), 2)
        self.assertEqual(entries[1]["symbol"], "ETH")

    def test_review_empty(self):
        summary = review(self.tmp_path("j.jsonl"))
        self.assertEqual(summary["trades"], 0)
        self.assertIsNone(summary["win_rate_pct"])
        self.assertEqual(format_review(summary), "Journal is empty — no closed trades recorded yet.")

    def test_review_stats(self):
        path = self.tmp_path("j.jsonl")
        add_entry(path, entry())  # +500, R 2.5
        add_entry(path, entry(exit=88000))  # -200, R -1.0
        add_entry(path, entry(symbol="ETH", entry=3000, exit=2800, size=1, risk_amount=100))  # -200, R -2.0
        summary = review(path)
        self.assertEqual(summary["trades"], 3)
        self.assertEqual(summary["wins"], 1)
        self.assertEqual(summary["losses"], 2)
        self.assertAlmostEqual(summary["win_rate_pct"], 33.3, places=1)
        self.assertEqual(summary["total_pnl"], 100.0)
        self.assertEqual(summary["by_symbol"]["BTC"]["trades"], 2)
        self.assertEqual(summary["by_symbol"]["ETH"]["total_pnl"], -200.0)
        self.assertAlmostEqual(summary["avg_r_multiple"], -0.17, places=2)
        self.assertEqual(summary["plan_followed_pct"], 100.0)
        self.assertEqual(len(summary["lessons"]), 3)

    def test_broke_plan_counted(self):
        path = self.tmp_path("j.jsonl")
        add_entry(path, entry(followed_plan=False))
        add_entry(path, entry())
        self.assertEqual(review(path)["plan_followed_pct"], 50.0)

    def test_format_review(self):
        path = self.tmp_path("j.jsonl")
        add_entry(path, entry())
        text = format_review(review(path))
        self.assertIn("Win rate", text)
        self.assertIn("BTC", text)


if __name__ == "__main__":
    unittest.main()
