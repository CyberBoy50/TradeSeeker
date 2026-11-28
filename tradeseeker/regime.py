"""Market-regime analysis for BTC/ETH (and any crypto price series).

Labels are descriptive summaries of *past* price behaviour, computed
locally. They are not predictions and not buy/sell advice.
"""

from __future__ import annotations

from .common import (
    PriceSeries,
    annualised_volatility,
    atr,
    ema,
    max_drawdown,
    pct_change,
    rsi,
    sma,
)


def classify_regime(
    *,
    price_vs_sma50: float | None,
    sma50_vs_sma200: float | None,
    rsi14: float | None,
    volatility: float | None,
) -> str:
    """Classify the regime from already-computed indicators.

    Priority: extreme volatility first, then trend, then range.
    """
    if volatility is not None and volatility >= 1.20:
        return "HIGH_VOLATILITY"
    if (
        price_vs_sma50 is not None
        and sma50_vs_sma200 is not None
        and price_vs_sma50 > 0
        and sma50_vs_sma200 > 0
    ):
        return "BULL_TREND"
    if (
        price_vs_sma50 is not None
        and sma50_vs_sma200 is not None
        and price_vs_sma50 < 0
        and sma50_vs_sma200 < 0
    ):
        return "BEAR_TREND"
    if rsi14 is not None and rsi14 >= 70:
        return "OVERBOUGHT_RANGE"
    if rsi14 is not None and rsi14 <= 30:
        return "OVERSOLD_RANGE"
    return "SIDEWAYS"


def analyse_regime(series: PriceSeries) -> dict:
    """Analyse one price series and return a JSON-able report dict."""
    closes = series.closes
    if len(closes) < 2:
        raise ValueError(f"{series.symbol}: need at least 2 price rows for regime analysis")
    last = closes[-1]
    sma20 = sma(closes, 20)
    sma50 = sma(closes, 50)
    sma200 = sma(closes, 200)
    ema20 = ema(closes, 20)
    rsi14 = rsi(closes, 14)
    vol = annualised_volatility(closes)
    atr14 = atr(series.bars, 14)
    dd = max_drawdown(closes)

    price_vs_sma50 = (last / sma50 - 1.0) if sma50 else None
    sma50_vs_sma200 = (sma50 / sma200 - 1.0) if (sma50 and sma200) else None
    regime = classify_regime(
        price_vs_sma50=price_vs_sma50,
        sma50_vs_sma200=sma50_vs_sma200,
        rsi14=rsi14,
        volatility=vol,
    )

    # Descriptive posture label (educational framing, not a recommendation).
    if regime == "BULL_TREND":
        posture = "Trend is up on the measures used; risk controls still apply."
    elif regime == "BEAR_TREND":
        posture = "Trend is down on the measures used; caution is the historical lesson."
    elif regime == "HIGH_VOLATILITY":
        posture = "Volatility is extreme; smaller size and wider stops are the textbook response."
    elif regime in ("OVERBOUGHT_RANGE", "OVERSOLD_RANGE"):
        posture = "Momentum is stretched; mean-reversion risk is higher than usual."
    else:
        posture = "No clear trend; range-bound behaviour on the measures used."

    return {
        "symbol": series.symbol,
        "rows": len(closes),
        "first_date": series.dates[0],
        "last_date": series.dates[-1],
        "last_close": round(last, 4),
        "sma20": round(sma20, 4) if sma20 is not None else None,
        "sma50": round(sma50, 4) if sma50 is not None else None,
        "sma200": round(sma200, 4) if sma200 is not None else None,
        "ema20": round(ema20, 4) if ema20 is not None else None,
        "price_vs_sma50_pct": round(price_vs_sma50 * 100, 2) if price_vs_sma50 is not None else None,
        "sma50_vs_sma200_pct": round(sma50_vs_sma200 * 100, 2) if sma50_vs_sma200 is not None else None,
        "rsi14": round(rsi14, 2) if rsi14 is not None else None,
        "annualised_volatility": round(vol, 4) if vol is not None else None,
        "atr14": round(atr14, 4) if atr14 is not None else None,
        "atr14_pct_of_price": round(atr14 / last * 100, 2) if atr14 is not None else None,
        "change_7d_pct": _pct(pct_change(closes, 7)),
        "change_30d_pct": _pct(pct_change(closes, 30)),
        "change_90d_pct": _pct(pct_change(closes, 90)),
        "max_drawdown_pct": round(dd["drawdown"] * 100, 2),
        "regime": regime,
        "posture_note": posture,
        "confidence": "high" if len(closes) >= 200 else ("medium" if len(closes) >= 60 else "low"),
        "disclaimer": "Descriptive summary of past prices only. Not financial advice.",
    }


def _pct(value: float | None) -> float | None:
    return round(value * 100, 2) if value is not None else None


def format_regime(report: dict) -> str:
    """Human-readable text report."""
    lines = [
        f"Market regime — {report['symbol']}",
        f"  Period: {report['first_date']} to {report['last_date']} ({report['rows']} rows)",
        f"  Last close: {report['last_close']}",
        f"  Regime: {report['regime']}  (confidence: {report['confidence']})",
        f"  RSI(14): {report['rsi14']}",
        f"  Annualised volatility: "
        f"{report['annualised_volatility'] * 100:.1f}%"
        if report["annualised_volatility"] is not None
        else "  Annualised volatility: n/a",
        f"  SMA20 / SMA50 / SMA200: {report['sma20']} / {report['sma50']} / {report['sma200']}",
        f"  Price vs SMA50: {report['price_vs_sma50_pct']}%",
        f"  Change 7d / 30d / 90d: {report['change_7d_pct']}% / "
        f"{report['change_30d_pct']}% / {report['change_90d_pct']}%",
        f"  Max drawdown: {report['max_drawdown_pct']}%",
        f"  Note: {report['posture_note']}",
        f"  {report['disclaimer']}",
    ]
    return "\n".join(lines)
