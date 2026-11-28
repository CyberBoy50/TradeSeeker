# trade-planner

## Purpose
Write a trade plan *before* any trade: entry, stop-loss, target,
account size, and risk per trade — then derive position size from
risk, never from conviction.

## Steps
1. Run `python -m tradeseeker plan --template` for a blank template.
2. Or build a plan:
   `python -m tradeseeker plan --symbol BTC --direction long
   --entry 95000 --stop 90000 --target 105000
   --account-size 10000 --risk-pct 1
   --thesis "..." --invalidation "..."`
3. Check risk:reward and the maximum loss if stopped out.
4. Save it with `--save plan.json` and review it after the trade.

## Rules
- Risk per trade is capped at 5% of the account by the tool.
- A long needs stop below entry and target above entry; a short
  needs the reverse. Invalid plans are rejected, not silently fixed.
- This is a paper plan. No order is placed anywhere.

## Output
Text report or `--json`. See `plan --help`.
