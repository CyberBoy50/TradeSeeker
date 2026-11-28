# market-regime

## Purpose
Describe the current crypto market regime from past price data, so
position sizing and expectations start from evidence instead of mood.

## Inputs
- A price CSV (`date,close[,high,low,volume]`) or free public prices
  via `tradeseeker fetch --symbol BTC --days 365 --output btc.csv`.

## Steps
1. Run `python -m tradeseeker regime --csv btc.csv` (or `--fetch BTC`).
2. Read the regime label: `BULL_TREND`, `BEAR_TREND`, `SIDEWAYS`,
   `HIGH_VOLATILITY`, `OVERBOUGHT_RANGE`, `OVERSOLD_RANGE`.
3. Read RSI(14), annualised volatility, SMA20/50/200 and max drawdown.
4. Treat the label as a description of the past, not a prediction.

## Rules
- Never use the regime label alone as a reason to buy or sell.
- `HIGH_VOLATILITY` means smaller size and wider stops in textbook
  risk practice — it is not a signal.
- Confidence is `low` under 60 rows, `medium` under 200, `high` above.

## Output
Text report or `--json`. See `examples/btc_prices.csv` for input format.
