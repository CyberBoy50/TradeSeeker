"""Swing-opportunity screening with fully transparent scoring.

This is screening criteria only. A high score means "meets the stated
screening criteria", never "buy this". No buy/sell signals are produced.
"""

from __future__ import annotations

from .common import PriceSeries, rsi, sma

# Criterion weights (points out of 100). Kept in one place so the
# scoring is auditable from the output alone.
WEIGHTS = {
    "trend_sma20_50": 25,   # price above SMA20 and SMA50 above SMA20
    "momentum_rsi": 25,     # RSI(14) in the 40–70 band
    "near_high": 20,        # within 10% of the 20-day high
    "volatility_ok": 15,    # annualised volatility below 120%
    "volume_rising": 15,    # recent volume above its 20-day average
}


def score_series(series: PriceSeries) -> dict:
    """Score one price series against the screening criteria."""
    closes = series.closes
    if len(closes) < 21:
        raise ValueError(f"{series.symbol}: need at least 21 price rows to screen")
    last = closes[-1]
    sma20 = sma(closes, 20)
    sma50 = sma(closes, 50)
    rsi14 = rsi(closes, 14)
    high20 = max(closes[-20:])
    vol = None
    from .common import annualised_volatility

    vol = annualised_volatility(closes)

    criteria: list[dict] = []
    score = 0

    trend_ok = sma20 is not None and sma50 is not None and last > sma20 and sma20 >= sma50
    criteria.append(
        {
            "name": "trend_sma20_50",
            "points": WEIGHTS["trend_sma20_50"] if trend_ok else 0,
            "max_points": WEIGHTS["trend_sma20_50"],
            "met": bool(trend_ok),
            "detail": f"last {last:.2f} vs SMA20 {sma20:.2f}, SMA50 {sma50:.2f}",
        }
    )
    rsi_ok = rsi14 is not None and 40 <= rsi14 <= 70
    criteria.append(
        {
            "name": "momentum_rsi",
            "points": WEIGHTS["momentum_rsi"] if rsi_ok else 0,
            "max_points": WEIGHTS["momentum_rsi"],
            "met": bool(rsi_ok),
            "detail": f"RSI(14) {rsi14:.1f} (band 40–70)" if rsi14 is not None else "RSI(14) n/a",
        }
    )
    near_high = last >= high20 * 0.90
    criteria.append(
        {
            "name": "near_high",
            "points": WEIGHTS["near_high"] if near_high else 0,
            "max_points": WEIGHTS["near_high"],
            "met": bool(near_high),
            "detail": f"last {last:.2f} vs 20d high {high20:.2f} ({last / high20 * 100:.1f}%)",
        }
    )
    vol_ok = vol is not None and vol < 1.20
    criteria.append(
        {
            "name": "volatility_ok",
            "points": WEIGHTS["volatility_ok"] if vol_ok else 0,
            "max_points": WEIGHTS["volatility_ok"],
            "met": bool(vol_ok),
            "detail": f"annualised volatility {vol * 100:.1f}% (limit <120%)"
            if vol is not None
            else "volatility n/a",
        }
    )
    volumes = [b.volume for b in series.bars if b.volume is not None]
    if len(volumes) >= 21:
        avg_vol = sum(volumes[-21:-1]) / 20
        vol_rising = volumes[-1] > avg_vol
        detail = f"last volume {volumes[-1]:,.0f} vs 20d avg {avg_vol:,.0f}"
    else:
        vol_rising = False
        detail = "volume data not available — criterion not met"
    criteria.append(
        {
            "name": "volume_rising",
            "points": WEIGHTS["volume_rising"] if vol_rising else 0,
            "max_points": WEIGHTS["volume_rising"],
            "met": bool(vol_rising),
            "detail": detail,
        }
    )

    score = sum(c["points"] for c in criteria)
    return {
        "symbol": series.symbol,
        "score": score,
        "max_score": sum(WEIGHTS.values()),
        "verdict": "meets screening criteria" if score >= 60 else "does not meet screening criteria",
        "last_close": round(last, 4),
        "rsi14": round(rsi14, 2) if rsi14 is not None else None,
        "criteria": criteria,
    }


def screen(series_list: list[PriceSeries], min_score: int = 60) -> dict:
    """Screen several series, ranked by score descending."""
    results = [score_series(s) for s in series_list]
    results.sort(key=lambda r: r["score"], reverse=True)
    return {
        "screened": len(results),
        "min_score": min_score,
        "passing": [r for r in results if r["score"] >= min_score],
        "results": results,
        "weights": WEIGHTS,
        "disclaimer": (
            "Screening criteria only — a pass means the symbol met the stated "
            "rules, not that it should be bought or sold. Not financial advice."
        ),
    }


def format_screen(report: dict) -> str:
    lines = [
        "Swing-opportunity screen (criteria only — no buy/sell signals)",
        f"  Screened: {report['screened']}   Min score: {report['min_score']}   "
        f"Passing: {len(report['passing'])}",
        "",
    ]
    for r in report["results"]:
        lines.append(f"  {r['symbol']}: {r['score']}/{r['max_score']} — {r['verdict']}")
        for c in r["criteria"]:
            mark = "✓" if c["met"] else "✗"
            lines.append(f"    [{mark}] {c['name']}: {c['points']}/{c['max_points']} — {c['detail']}")
    lines.append(f"  {report['disclaimer']}")
    return "\n".join(lines)
