# crypto-portfolio

## Purpose
Review a crypto portfolio from the user's own records: allocation,
concentration, and unrealised profit/loss.

## Inputs
- Holdings CSV: `symbol,amount,avg_buy_price[,current_price]`
- Optional prices CSV: `symbol,price` (used when `current_price`
  is not in the holdings file).

## Steps
1. Run `python -m tradeseeker portfolio --holdings holdings.csv
   --prices prices.csv`.
2. Check total value, allocation %, and unrealised P&L per asset.
3. Read the warnings: single-asset concentration above 50%,
   HHI at or above 0.50, any asset down 50%+ from cost.
4. Assets with no current price are valued at cost basis and flagged.

## Rules
- Holdings data is local only; nothing is sent anywhere.
- A concentration warning is a fact about the portfolio, not advice
  to buy or sell anything.

## Output
Text report or `--json`. See `examples/holdings.csv`.
