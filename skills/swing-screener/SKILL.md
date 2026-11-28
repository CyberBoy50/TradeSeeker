# swing-screener

## Purpose
Screen crypto symbols against five transparent, stated criteria and
rank them by score. Screening only — never a buy/sell signal.

## Criteria (points out of 100)
| Criterion | Points | Rule |
| --- | --- | --- |
| trend_sma20_50 | 25 | Last close above SMA20 and SMA20 at/above SMA50 |
| momentum_rsi | 25 | RSI(14) inside 40–70 |
| near_high | 20 | Within 10% of the 20-day high |
| volatility_ok | 15 | Annualised volatility below 120% |
| volume_rising | 15 | Latest volume above its 20-day average |

A score of 60+ "meets screening criteria". Anything below does not.

## Steps
1. Prepare one price CSV per symbol (at least 21 rows each).
2. Run `python -m tradeseeker swing --csv BTC:btc.csv --csv ETH:eth.csv`.
3. Read the per-criterion breakdown — every point is explained.

## Rules
- A passing score is not a recommendation. It only means the symbol
  met the stated rules on past data.
- Never present screen results as signals, tips, or advice.
- If volume data is missing, that criterion scores 0 and says so.

## Output
Text report or `--json`. See `examples/btc_prices.csv`.
