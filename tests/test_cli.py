"""End-to-end CLI tests (offline; --fetch paths mocked)."""

import io
import json
import os
import unittest
from contextlib import redirect_stdout
from unittest import mock

from helpers import TempDirMixin, write_csv
from tradeseeker.cli import main


def btc_rows(n=250, start_price=60000.0):
    price = start_price
    rows = []
    for i in range(n):
        price *= 1.003
        rows.append([f"2026-01-{(i % 28) + 1:02d}" if False else f"2026-{(i // 28) + 1:02d}-{(i % 28) + 1:02d}",
                     f"{price:.2f}", f"{price * 1.01:.2f}", f"{price * 0.99:.2f}", "1000"])
    # Dates above are monotonic because (month, day) increases with i.
    return rows


class CliTest(TempDirMixin, unittest.TestCase):
    def run_cli(self, argv):
        buf = io.StringIO()
        with redirect_stdout(buf):
            try:
                code = main(argv)
            except SystemExit as exc:
                code = exc.code if isinstance(exc.code, int) else 1
        return code, buf.getvalue()

    def price_csv(self, name="btc.csv"):
        return write_csv(self.tmp_path(name), btc_rows())

    def test_regime_csv_text(self):
        code, out = self.run_cli(["regime", "--csv", self.price_csv()])
        self.assertEqual(code, 0)
        self.assertIn("Market regime", out)
        self.assertIn("BULL_TREND", out)

    def test_regime_csv_json(self):
        code, out = self.run_cli(["regime", "--csv", self.price_csv(), "--json"])
        data = json.loads(out)
        self.assertEqual(data["regime"], "BULL_TREND")
        self.assertEqual(data["rows"], 250)

    def test_regime_needs_source(self):
        code, out = self.run_cli(["regime"])
        self.assertEqual(code, 1)

    def test_regime_csv_and_fetch_conflict(self):
        code, out = self.run_cli(["regime", "--csv", self.price_csv(), "--fetch", "BTC"])
        self.assertEqual(code, 1)

    def test_regime_missing_file(self):
        code, out = self.run_cli(["regime", "--csv", self.tmp_path("nope.csv")])
        self.assertEqual(code, 1)

    def test_portfolio(self):
        holdings = write_csv(self.tmp_path("h.csv"), [
            ["BTC", "0.5", "60000", "90000"],
            ["ETH", "2", "3000", "3400"],
        ], header=("symbol", "amount", "avg_buy_price", "current_price"))
        code, out = self.run_cli(["portfolio", "--holdings", holdings])
        self.assertEqual(code, 0)
        self.assertIn("Portfolio review", out)
        self.assertIn("BTC", out)

    def test_portfolio_json(self):
        holdings = write_csv(self.tmp_path("h.csv"), [
            ["BTC", "0.5", "60000", "90000"],
        ], header=("symbol", "amount", "avg_buy_price", "current_price"))
        code, out = self.run_cli(["portfolio", "--holdings", holdings, "--json"])
        data = json.loads(out)
        self.assertEqual(data["total_value"], 45000.0)

    def test_swing(self):
        code, out = self.run_cli(["swing", "--csv", f"BTC:{self.price_csv()}"])
        self.assertEqual(code, 0)
        self.assertIn("Swing-opportunity screen", out)

    def test_swing_needs_source(self):
        code, out = self.run_cli(["swing"])
        self.assertEqual(code, 1)

    def test_plan(self):
        code, out = self.run_cli(["plan", "--symbol", "BTC", "--entry", "95000",
                                  "--stop", "90000", "--target", "105000",
                                  "--account-size", "10000", "--risk-pct", "1"])
        self.assertEqual(code, 0)
        self.assertIn("Position size", out)
        self.assertIn("0.02", out)

    def test_plan_template(self):
        code, out = self.run_cli(["plan", "--template"])
        self.assertEqual(code, 0)
        self.assertIn("checklist", out)

    def test_plan_invalid_rejected(self):
        code, out = self.run_cli(["plan", "--symbol", "BTC", "--entry", "95000",
                                  "--stop", "96000", "--target", "105000",
                                  "--account-size", "10000"])
        self.assertEqual(code, 1)

    def test_plan_save(self):
        dest = self.tmp_path("plan.json")
        code, out = self.run_cli(["plan", "--symbol", "BTC", "--entry", "100",
                                  "--stop", "90", "--target", "120",
                                  "--account-size", "1000", "--save", dest])
        self.assertEqual(code, 0)
        self.assertTrue(os.path.exists(dest))
        self.assertEqual(json.load(open(dest))["symbol"], "BTC")

    def test_journal_add_list_review(self):
        journal = self.tmp_path("j.jsonl")
        code, out = self.run_cli(["journal", "--journal", journal, "add",
                                  "--symbol", "BTC", "--direction", "long",
                                  "--entry", "90000", "--exit", "95000", "--size", "0.1",
                                  "--risk-amount", "200", "--lesson", "waited"])
        self.assertEqual(code, 0)
        self.assertIn("500.00", out)
        code, out = self.run_cli(["journal", "--journal", journal, "list"])
        self.assertIn("BTC", out)
        code, out = self.run_cli(["journal", "--journal", journal, "review"])
        self.assertIn("Win rate: 100.0%", out)

    def test_journal_review_empty(self):
        code, out = self.run_cli(["journal", "--journal", self.tmp_path("j.jsonl"), "review"])
        self.assertEqual(code, 0)
        self.assertIn("empty", out)

    def test_fetch_mocked(self):
        from test_prices import fake_response, prices_payload
        out_path = self.tmp_path("fetched.csv")
        with mock.patch("tradeseeker.cli.fetch_prices") as fake_fetch:
            from tradeseeker.common import PriceBar, PriceSeries
            bars = [PriceBar(date=f"2026-01-{i+1:02d}", close=100.0 + i) for i in range(10)]
            fake_fetch.return_value = PriceSeries(symbol="BTC", bars=bars)
            code, out = self.run_cli(["fetch", "--symbol", "BTC", "--days", "10",
                                      "--output", out_path])
        self.assertEqual(code, 0)
        self.assertTrue(os.path.exists(out_path))
        with open(out_path) as fh:
            self.assertEqual(len(fh.readlines()), 11)  # header + 10 rows

    def test_version_flag(self):
        with self.assertRaises(SystemExit) as ctx:
            main(["--version"])
        self.assertEqual(ctx.exception.code, 0)


if __name__ == "__main__":
    unittest.main()
