# trade-journal

## Purpose
Record every closed paper trade and review what actually happened:
win rate, total and average P&L, R-multiples, and lessons — so the
next plan is better than the last.

## Steps
1. Record a closed trade:
   `python -m tradeseeker journal --journal journal.jsonl add
   --symbol BTC --direction long --entry 90000 --exit 95000
   --size 0.1 --risk-amount 200 --lesson "..."`
2. List trades: `... journal --journal journal.jsonl list`.
3. Review: `... journal --journal journal.jsonl review`.

## Rules
- Storage is a local JSONL file (one JSON object per line). Nothing
  leaves the machine.
- `R-multiple` is P&L divided by the risk amount, when given.
- Review by symbol shows where results actually came from; a small
  sample proves nothing — say so when trade count is low.

## Output
Text report or `--json`. See `examples/journal.jsonl`.
