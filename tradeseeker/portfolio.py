"""Portfolio review from a local holdings CSV.

Inputs are local only. ``current_price`` may come from the holdings
CSV itself or from a prices CSV (symbol,price). No exchange access.
"""

from __future__ import annotations

import csv
from pathlib import Path

CONCENTRATION_WARN_PCT = 50.0
HHI_HIGH = 0.50  # Herfindahl-Hirschman index above this = highly concentrated


def load_prices_csv(path: str | Path) -> dict[str, float]:
    """Load a simple prices CSV: symbol,price."""
    prices: dict[str, float] = {}
    with open(path, newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        if reader.fieldnames is None:
            raise ValueError(f"{path}: empty CSV file")
        lowered = {name.strip().lower(): name for name in reader.fieldnames if name}
        if "symbol" not in lowered or "price" not in lowered:
            raise ValueError(f"{path}: prices CSV must have 'symbol' and 'price' columns")
        for raw in reader:
            try:
                prices[str(raw[lowered["symbol"]]).strip().upper()] = float(raw[lowered["price"]])
            except (TypeError, ValueError):
                continue
    return prices


def review_portfolio(holdings: list[dict], prices: dict[str, float] | None = None) -> dict:
    """Review holdings. ``holdings`` rows come from load_holdings_csv."""
    prices = prices or {}
    rows: list[dict] = []
    total_cost = 0.0
    total_value = 0.0
    missing_prices: list[str] = []

    for h in holdings:
        price = h.get("current_price")
        if price is None:
            price = prices.get(h["symbol"])
        if price is None:
            missing_prices.append(h["symbol"])
            price = h["avg_buy_price"]  # fall back to cost so totals stay meaningful
        cost = h["amount"] * h["avg_buy_price"]
        value = h["amount"] * price
        total_cost += cost
        total_value += value
        rows.append(
            {
                "symbol": h["symbol"],
                "amount": h["amount"],
                "avg_buy_price": round(h["avg_buy_price"], 6),
                "current_price": round(price, 6),
                "cost": round(cost, 2),
                "value": round(value, 2),
                "unrealised_pnl": round(value - cost, 2),
                "unrealised_pnl_pct": round((value / cost - 1.0) * 100, 2) if cost else 0.0,
                "price_source": "holdings_csv" if h.get("current_price") is not None else (
                    "prices_csv" if h["symbol"] in prices else "cost_fallback"
                ),
            }
        )

    for row in rows:
        row["allocation_pct"] = round(row["value"] / total_value * 100, 2) if total_value else 0.0
    rows.sort(key=lambda r: r["value"], reverse=True)

    hhi = sum((r["value"] / total_value) ** 2 for r in rows) if total_value else 0.0
    top = rows[0] if rows else None

    warnings: list[str] = []
    if missing_prices:
        warnings.append(
            "No current price for: " + ", ".join(sorted(set(missing_prices)))
            + " — valued at cost basis as a fallback."
        )
    if top and top["allocation_pct"] >= CONCENTRATION_WARN_PCT:
        warnings.append(
            f"Concentration: {top['symbol']} is {top['allocation_pct']}% of the portfolio "
            f"(threshold {CONCENTRATION_WARN_PCT}%)."
        )
    if hhi >= HHI_HIGH:
        warnings.append(f"High concentration (HHI {hhi:.2f} >= {HHI_HIGH}).")
    losers = [r for r in rows if r["unrealised_pnl_pct"] <= -50.0]
    for loser in losers:
        warnings.append(f"{loser['symbol']} is down {loser['unrealised_pnl_pct']}% from cost basis.")

    return {
        "holdings": rows,
        "total_cost": round(total_cost, 2),
        "total_value": round(total_value, 2),
        "total_unrealised_pnl": round(total_value - total_cost, 2),
        "total_unrealised_pnl_pct": round((total_value / total_cost - 1.0) * 100, 2) if total_cost else 0.0,
        "num_assets": len(rows),
        "hhi": round(hhi, 4),
        "top_holding": top["symbol"] if top else None,
        "top_holding_pct": top["allocation_pct"] if top else 0.0,
        "warnings": warnings,
        "disclaimer": "Paper review of your own records only. Not financial advice.",
    }


def format_portfolio(report: dict) -> str:
    lines = [
        "Portfolio review",
        f"  Assets: {report['num_assets']}   Total cost: ${report['total_cost']:,.2f}"
        f"   Total value: ${report['total_value']:,.2f}",
        f"  Unrealised P&L: ${report['total_unrealised_pnl']:,.2f}"
        f" ({report['total_unrealised_pnl_pct']}%)",
        f"  Concentration (HHI): {report['hhi']}   Top holding: "
        f"{report['top_holding']} ({report['top_holding_pct']}%)",
        "",
        "  Symbol      Value ($)   Alloc %   P&L %",
    ]
    for row in report["holdings"]:
        lines.append(
            f"  {row['symbol']:<10} {row['value']:>11,.2f} {row['allocation_pct']:>8.2f}"
            f" {row['unrealised_pnl_pct']:>8.2f}"
        )
    if report["warnings"]:
        lines.append("")
        lines.append("  Warnings:")
        for w in report["warnings"]:
            lines.append(f"  - {w}")
    lines.append(f"  {report['disclaimer']}")
    return "\n".join(lines)
