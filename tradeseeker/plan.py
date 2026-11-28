"""Trade-plan template with risk sizing (paper only).

A plan is a written record of a hypothetical trade: entry, stop,
target, account size and risk per trade. Position size is derived
from risk, never from a prediction. No order is placed anywhere.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass

from .common import today_str


@dataclass
class TradePlan:
    symbol: str
    direction: str  # "long" or "short"
    entry: float
    stop_loss: float
    target: float
    account_size: float
    risk_pct: float
    position_size: float
    risk_amount: float
    reward_amount: float
    risk_reward: float
    max_loss_pct_of_account: float
    thesis: str = ""
    invalidation: str = ""
    date: str = ""
    status: str = "planned"

    def to_dict(self) -> dict:
        return asdict(self)


def build_plan(
    *,
    symbol: str,
    direction: str,
    entry: float,
    stop_loss: float,
    target: float,
    account_size: float,
    risk_pct: float,
    thesis: str = "",
    invalidation: str = "",
) -> TradePlan:
    """Build and validate a trade plan. Raises ValueError on bad inputs."""
    direction = direction.lower()
    if direction not in ("long", "short"):
        raise ValueError("direction must be 'long' or 'short'")
    for name, value in (
        ("entry", entry),
        ("stop_loss", stop_loss),
        ("target", target),
        ("account_size", account_size),
    ):
        if value <= 0:
            raise ValueError(f"{name} must be positive, got {value}")
    if not 0 < risk_pct <= 5:
        raise ValueError(f"risk_pct must be > 0 and <= 5, got {risk_pct}")
    if direction == "long":
        if stop_loss >= entry:
            raise ValueError("for a long, stop_loss must be below entry")
        if target <= entry:
            raise ValueError("for a long, target must be above entry")
        risk_per_unit = entry - stop_loss
        reward_per_unit = target - entry
    else:
        if stop_loss <= entry:
            raise ValueError("for a short, stop_loss must be above entry")
        if target >= entry:
            raise ValueError("for a short, target must be below entry")
        risk_per_unit = stop_loss - entry
        reward_per_unit = entry - target

    risk_amount = account_size * risk_pct / 100.0
    position_size = risk_amount / risk_per_unit
    reward_amount = position_size * reward_per_unit
    risk_reward = reward_per_unit / risk_per_unit

    return TradePlan(
        symbol=symbol.upper(),
        direction=direction,
        entry=entry,
        stop_loss=stop_loss,
        target=target,
        account_size=account_size,
        risk_pct=risk_pct,
        position_size=round(position_size, 8),
        risk_amount=round(risk_amount, 2),
        reward_amount=round(reward_amount, 2),
        risk_reward=round(risk_reward, 2),
        max_loss_pct_of_account=risk_pct,
        thesis=thesis,
        invalidation=invalidation,
        date=today_str(),
    )


def blank_template(symbol: str = "BTC") -> dict:
    """An empty plan template for the user to fill in by hand."""
    return {
        "symbol": symbol.upper(),
        "direction": "long | short",
        "entry": None,
        "stop_loss": None,
        "target": None,
        "account_size": None,
        "risk_pct": 1.0,
        "thesis": "",
        "invalidation": "What would prove this idea wrong?",
        "checklist": [
            "Regime checked (tradeseeker regime)",
            "Position size derived from risk, not from conviction",
            "Stop-loss written down before entry",
            "Journal entry planned for after exit",
        ],
        "note": "Paper plan only. No order is placed. Not financial advice.",
    }


def format_plan(plan: TradePlan) -> str:
    return "\n".join(
        [
            f"Trade plan (paper) — {plan.symbol} {plan.direction} — {plan.date}",
            f"  Entry: {plan.entry}   Stop-loss: {plan.stop_loss}   Target: {plan.target}",
            f"  Account: ${plan.account_size:,.2f}   Risk: {plan.risk_pct}% "
            f"(${plan.risk_amount:,.2f})",
            f"  Position size: {plan.position_size} units",
            f"  Risk:reward = 1:{plan.risk_reward}   "
            f"Potential reward: ${plan.reward_amount:,.2f}",
            f"  Max loss if stopped out: {plan.max_loss_pct_of_account}% of account",
            f"  Thesis: {plan.thesis or '(none written)'}",
            f"  Invalidation: {plan.invalidation or '(none written)'}",
            "  Paper plan only — no order placed. Not financial advice.",
        ]
    )


def plan_to_json(plan: TradePlan) -> str:
    return json.dumps(plan.to_dict(), indent=2)
