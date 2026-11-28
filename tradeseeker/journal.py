"""Post-trade journal: append, list and review closed paper trades.

Storage is a local JSONL file (one JSON object per line). No network.
"""

from __future__ import annotations

import json
from pathlib import Path

from .common import today_str

REQUIRED_FIELDS = ("symbol", "direction", "entry", "exit", "size")


def add_entry(journal_path: str | Path, entry: dict) -> dict:
    """Validate and append one journal entry. Returns the stored entry."""
    for field_name in REQUIRED_FIELDS:
        if field_name not in entry or entry[field_name] in (None, ""):
            raise ValueError(f"journal entry missing required field: {field_name}")
    direction = str(entry["direction"]).lower()
    if direction not in ("long", "short"):
        raise ValueError("direction must be 'long' or 'short'")
    try:
        entry_price = float(entry["entry"])
        exit_price = float(entry["exit"])
        size = float(entry["size"])
    except (TypeError, ValueError) as exc:
        raise ValueError("entry, exit and size must be numbers") from exc
    if size <= 0 or entry_price <= 0 or exit_price <= 0:
        raise ValueError("entry, exit and size must be positive")

    if direction == "long":
        pnl = (exit_price - entry_price) * size
    else:
        pnl = (entry_price - exit_price) * size
    risk = entry.get("risk_amount")
    r_multiple = None
    if risk is not None:
        try:
            risk = float(risk)
            if risk > 0:
                r_multiple = round(pnl / risk, 2)
        except (TypeError, ValueError):
            risk = None

    stored = {
        "date": str(entry.get("date") or today_str()),
        "symbol": str(entry["symbol"]).upper(),
        "direction": direction,
        "entry": entry_price,
        "exit": exit_price,
        "size": size,
        "pnl": round(pnl, 2),
        "r_multiple": r_multiple,
        "setup": str(entry.get("setup") or ""),
        "lesson": str(entry.get("lesson") or ""),
        "followed_plan": bool(entry.get("followed_plan", True)),
    }
    path = Path(journal_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(stored) + "\n")
    return stored


def list_entries(journal_path: str | Path) -> list[dict]:
    """Read all entries; returns [] when the file does not exist yet."""
    path = Path(journal_path)
    if not path.exists():
        return []
    entries: list[dict] = []
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                entries.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    return entries


def review(journal_path: str | Path) -> dict:
    """Summarise the journal: win rate, totals, averages, by symbol."""
    entries = list_entries(journal_path)
    if not entries:
        return {
            "trades": 0,
            "wins": 0,
            "losses": 0,
            "win_rate_pct": None,
            "total_pnl": 0.0,
            "avg_pnl": None,
            "avg_r_multiple": None,
            "plan_followed_pct": None,
            "by_symbol": {},
            "lessons": [],
        }
    wins = [e for e in entries if e.get("pnl", 0) > 0]
    losses = [e for e in entries if e.get("pnl", 0) < 0]
    total_pnl = sum(e.get("pnl", 0) for e in entries)
    r_values = [e["r_multiple"] for e in entries if e.get("r_multiple") is not None]
    followed = [e for e in entries if e.get("followed_plan")]
    by_symbol: dict[str, dict] = {}
    for e in entries:
        bucket = by_symbol.setdefault(e["symbol"], {"trades": 0, "total_pnl": 0.0})
        bucket["trades"] += 1
        bucket["total_pnl"] = round(bucket["total_pnl"] + e.get("pnl", 0), 2)
    return {
        "trades": len(entries),
        "wins": len(wins),
        "losses": len(losses),
        "win_rate_pct": round(len(wins) / len(entries) * 100, 1),
        "total_pnl": round(total_pnl, 2),
        "avg_pnl": round(total_pnl / len(entries), 2),
        "avg_r_multiple": round(sum(r_values) / len(r_values), 2) if r_values else None,
        "plan_followed_pct": round(len(followed) / len(entries) * 100, 1),
        "by_symbol": by_symbol,
        "lessons": [e["lesson"] for e in entries if e.get("lesson")],
    }


def format_review(summary: dict) -> str:
    if summary["trades"] == 0:
        return "Journal is empty — no closed trades recorded yet."
    lines = [
        "Journal review (paper trades)",
        f"  Trades: {summary['trades']}   Wins: {summary['wins']}   "
        f"Losses: {summary['losses']}   Win rate: {summary['win_rate_pct']}%",
        f"  Total P&L: ${summary['total_pnl']:,.2f}   Avg P&L: ${summary['avg_pnl']:,.2f}",
        f"  Avg R-multiple: {summary['avg_r_multiple']}",
        f"  Plan followed: {summary['plan_followed_pct']}%",
        "  By symbol:",
    ]
    for symbol, stats in sorted(summary["by_symbol"].items()):
        lines.append(f"    {symbol}: {stats['trades']} trades, ${stats['total_pnl']:,.2f}")
    if summary["lessons"]:
        lines.append("  Lessons recorded:")
        for lesson in summary["lessons"]:
            lines.append(f"    - {lesson}")
    return "\n".join(lines)
