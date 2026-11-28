"""Shared helpers: CSV loading and local technical calculations.

All maths is computed locally from supplied data. No network access
happens in this module.
"""

from __future__ import annotations

import csv
import math
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path


@dataclass
class PriceBar:
    """One daily price observation."""

    date: str
    close: float
    high: float | None = None
    low: float | None = None
    volume: float | None = None


@dataclass
class PriceSeries:
    """An ordered series of daily closes for one symbol."""

    symbol: str
    bars: list[PriceBar] = field(default_factory=list)

    @property
    def closes(self) -> list[float]:
        return [b.close for b in self.bars]

    @property
    def dates(self) -> list[str]:
        return [b.date for b in self.bars]

    def __len__(self) -> int:
        return len(self.bars)


def load_price_csv(path: str | Path, symbol: str = "BTC") -> PriceSeries:
    """Load a price CSV with columns: date,close[,high,low,volume].

    ``date`` may be YYYY-MM-DD or any string that sorts chronologically
    (ISO dates sort correctly). Rows are sorted by date. Blank lines
    and rows with a non-numeric close are skipped.
    """
    rows: list[PriceBar] = []
    with open(path, newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        if reader.fieldnames is None:
            raise ValueError(f"{path}: empty CSV file")
        lowered = {name.strip().lower(): name for name in reader.fieldnames if name}
        if "date" not in lowered or "close" not in lowered:
            raise ValueError(
                f"{path}: CSV must have 'date' and 'close' columns, "
                f"found: {sorted(reader.fieldnames)}"
            )
        for raw in reader:
            try:
                close = float(raw[lowered["close"]])
            except (TypeError, ValueError):
                continue
            if close <= 0 or not math.isfinite(close):
                continue
            def _f(key: str) -> float | None:
                if key not in lowered or raw[lowered[key]] in (None, ""):
                    return None
                try:
                    value = float(raw[lowered[key]])
                except (TypeError, ValueError):
                    return None
                return value if math.isfinite(value) else None

            rows.append(
                PriceBar(
                    date=str(raw[lowered["date"]]).strip(),
                    close=close,
                    high=_f("high"),
                    low=_f("low"),
                    volume=_f("volume"),
                )
            )
    rows.sort(key=lambda b: b.date)
    if not rows:
        raise ValueError(f"{path}: no usable price rows found")
    return PriceSeries(symbol=symbol.upper(), bars=rows)


def load_holdings_csv(path: str | Path) -> list[dict]:
    """Load a holdings CSV: symbol,amount,avg_buy_price[,current_price].

    Returns a list of dicts with float values. Rows with bad numbers
    are skipped; a file with no usable rows raises ValueError.
    """
    holdings: list[dict] = []
    with open(path, newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        if reader.fieldnames is None:
            raise ValueError(f"{path}: empty CSV file")
        lowered = {name.strip().lower(): name for name in reader.fieldnames if name}
        for needed in ("symbol", "amount", "avg_buy_price"):
            if needed not in lowered:
                raise ValueError(
                    f"{path}: holdings CSV must have 'symbol', 'amount' and "
                    f"'avg_buy_price' columns, found: {sorted(reader.fieldnames)}"
                )
        for raw in reader:
            try:
                amount = float(raw[lowered["amount"]])
                avg_buy = float(raw[lowered["avg_buy_price"]])
            except (TypeError, ValueError):
                continue
            if amount <= 0 or avg_buy <= 0:
                continue
            current = None
            if "current_price" in lowered and raw[lowered["current_price"]] not in (None, ""):
                try:
                    current = float(raw[lowered["current_price"]])
                except (TypeError, ValueError):
                    current = None
            holdings.append(
                {
                    "symbol": str(raw[lowered["symbol"]]).strip().upper(),
                    "amount": amount,
                    "avg_buy_price": avg_buy,
                    "current_price": current,
                }
            )
    if not holdings:
        raise ValueError(f"{path}: no usable holdings rows found")
    return holdings


def sma(values: list[float], period: int) -> float | None:
    """Simple moving average of the last ``period`` values."""
    if period <= 0:
        raise ValueError("period must be positive")
    if len(values) < period:
        return None
    return sum(values[-period:]) / period


def ema(values: list[float], period: int) -> float | None:
    """Exponential moving average (Wilder-style seed = SMA of first period)."""
    if period <= 0:
        raise ValueError("period must be positive")
    if len(values) < period:
        return None
    k = 2.0 / (period + 1)
    current = sum(values[:period]) / period
    for value in values[period:]:
        current = value * k + current * (1 - k)
    return current


def daily_returns(closes: list[float]) -> list[float]:
    """Simple daily returns, length len(closes) - 1."""
    return [closes[i] / closes[i - 1] - 1.0 for i in range(1, len(closes))]


def stdev(values: list[float]) -> float | None:
    """Sample standard deviation; None when fewer than 2 values."""
    if len(values) < 2:
        return None
    mean = sum(values) / len(values)
    return math.sqrt(sum((v - mean) ** 2 for v in values) / (len(values) - 1))


def annualised_volatility(closes: list[float], trading_days: int = 365) -> float | None:
    """Annualised volatility from daily returns (crypto trades 365 days)."""
    rets = daily_returns(closes)
    sd = stdev(rets)
    if sd is None:
        return None
    return sd * math.sqrt(trading_days)


def rsi(closes: list[float], period: int = 14) -> float | None:
    """RSI (Wilder smoothing). Returns None when not enough data."""
    if period <= 0:
        raise ValueError("period must be positive")
    if len(closes) < period + 1:
        return None
    gains: list[float] = []
    losses: list[float] = []
    for i in range(1, period + 1):
        change = closes[i] - closes[i - 1]
        gains.append(max(change, 0.0))
        losses.append(max(-change, 0.0))
    avg_gain = sum(gains) / period
    avg_loss = sum(losses) / period
    for i in range(period + 1, len(closes)):
        change = closes[i] - closes[i - 1]
        avg_gain = (avg_gain * (period - 1) + max(change, 0.0)) / period
        avg_loss = (avg_loss * (period - 1) + max(-change, 0.0)) / period
    if avg_loss == 0:
        return 100.0 if avg_gain > 0 else 50.0
    rs = avg_gain / avg_loss
    return 100.0 - (100.0 / (1.0 + rs))


def atr(bars: list[PriceBar], period: int = 14) -> float | None:
    """Average True Range (Wilder). Needs high/low; None without them."""
    if len(bars) < 2 or any(b.high is None or b.low is None for b in bars):
        return None
    trs: list[float] = []
    for i, bar in enumerate(bars):
        high, low = bar.high, bar.low  # type: ignore[assignment]
        if i == 0:
            trs.append(high - low)
        else:
            prev_close = bars[i - 1].close
            trs.append(max(high - low, abs(high - prev_close), abs(low - prev_close)))
    if len(trs) < period:
        return None
    current = sum(trs[:period]) / period
    for tr in trs[period:]:
        current = (current * (period - 1) + tr) / period
    return current


def max_drawdown(closes: list[float]) -> dict:
    """Peak-to-trough drawdown: fraction, peak index, trough index."""
    if not closes:
        return {"drawdown": 0.0, "peak_index": 0, "trough_index": 0}
    peak = closes[0]
    peak_idx = 0
    worst = 0.0
    worst_peak = 0
    worst_trough = 0
    for i, value in enumerate(closes):
        if value > peak:
            peak = value
            peak_idx = i
        dd = (peak - value) / peak if peak else 0.0
        if dd > worst:
            worst = dd
            worst_peak = peak_idx
            worst_trough = i
    return {"drawdown": worst, "peak_index": worst_peak, "trough_index": worst_trough}


def pct_change(closes: list[float], periods: int) -> float | None:
    """Percentage change over the last ``periods`` steps."""
    if len(closes) < periods + 1:
        return None
    return closes[-1] / closes[-periods - 1] - 1.0


def today_str() -> str:
    return date.today().isoformat()
