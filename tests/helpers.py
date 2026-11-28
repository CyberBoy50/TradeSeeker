"""Shared test helpers: deterministic synthetic price series."""

import csv
import math
import os
import tempfile
from datetime import date, timedelta

from tradeseeker.common import PriceBar, PriceSeries


def make_series(symbol="BTC", closes=None, volumes=None, start="2026-01-01"):
    if closes is None:
        closes = [100.0 + i for i in range(60)]
    base = date.fromisoformat(start)
    bars = []
    for i, close in enumerate(closes):
        bars.append(
            PriceBar(
                date=(base + timedelta(days=i)).isoformat(),
                close=float(close),
                high=float(close) * 1.01,
                low=float(close) * 0.99,
                volume=(volumes[i] if volumes else 1000.0),
            )
        )
    return PriceSeries(symbol=symbol, bars=bars)


def uptrend(n=250, start_price=100.0, daily=0.004, noise=0.0):
    closes = []
    price = start_price
    for _ in range(n):
        price *= 1 + daily + noise
        closes.append(round(price, 4))
    return make_series(closes=closes)


def downtrend(n=250, start_price=100.0, daily=-0.004):
    return uptrend(n=n, start_price=start_price, daily=daily)


def flat(n=250, price=100.0):
    return make_series(closes=[price] * n)


def write_csv(path, rows, header=("date", "close", "high", "low", "volume")):
    with open(path, "w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(header)
        writer.writerows(rows)
    return path


class TempDirMixin:
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)

    def tmp_path(self, name):
        return os.path.join(self._tmp.name, name)
