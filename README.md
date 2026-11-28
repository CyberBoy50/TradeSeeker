# TradeSeeker

A crypto skill-pack CLI for **paper analysis only**. Five skills in one
tool: market-regime analysis, portfolio review, swing-opportunity
screening, trade planning with risk sizing, and a post-trade journal.

> **Paper analysis only.** TradeSeeker never connects to an exchange,
> never places orders, and never gives buy/sell recommendations.
> It is not financial advice. See [Disclaimer](#disclaimer).

## Credit — the original

TradeSeeker is inspired by
[**tradermonty/claude-trading-skills**](https://github.com/tradermonty/claude-trading-skills)
(MIT License, Copyright (c) 2026 TraderMonty) — a Claude Skills-based
trading workflow toolkit for equity investors: market-regime analysis,
portfolio review, dividend income, swing-opportunity screening, trade
planning, journaling and post-trade review, with machine-readable
workflow manifests. (Live check 2026-11-28: public repo, MIT license,
8,783 stars.)

TradeSeeker is an **independent, original implementation** built from
that concept only — no code or skill text was copied. The differences:

| Original | TradeSeeker |
| --- | --- |
| Equities (stocks, ETFs, dividends) | **Crypto only** (BTC, ETH, SOL, …) |
| Claude Skills + workflow manifests | Standalone Python CLI, stdlib only |
| Broker / paid data APIs optional | Local CSVs + free public prices (CoinGecko, no key) |
| Dividend income skill | Dropped — crypto has no dividends |
| Trade memory / postmortem | `journal` — post-trade review log |

## Install

Requires Python 3.9+. No third-party dependencies — standard library only.

```bash
git clone https://github.com/CyberBoy50/TradeSeeker.git
cd TradeSeeker
python3 -m tradeseeker --version
```

Optional install as a command:

```bash
pip install .
tradeseeker --version
```

## Quick start

```bash
# 1. Get free public prices (CoinGecko, no API key) — or use your own CSV
python3 -m tradeseeker fetch --symbol BTC --days 365 --output btc.csv

# 2. Market regime
python3 -m tradeseeker regime --csv btc.csv

# 3. Portfolio review
python3 -m tradeseeker portfolio --holdings examples/holdings.csv

# 4. Swing screen
python3 -m tradeseeker swing --csv BTC:examples/btc_prices.csv --csv ETH:examples/eth_prices.csv

# 5. Trade plan (paper)
python3 -m tradeseeker plan --symbol BTC --entry 95000 --stop 90000 \
  --target 105000 --account-size 10000 --risk-pct 1

# 6. Journal a closed paper trade, then review
python3 -m tradeseeker journal --journal journal.jsonl add \
  --symbol BTC --direction long --entry 90000 --exit 95000 --size 0.1 \
  --risk-amount 200 --lesson "Waited for the plan trigger."
python3 -m tradeseeker journal --journal journal.jsonl review
```

Every command also accepts `--json` for machine-readable output.

## The five skills

Skill guides live in `skills/<skill-name>/SKILL.md`.

### 1. `regime` — market-regime analysis

Trend (SMA20/50/200), RSI(14) momentum, annualised volatility
(365-day, crypto trades every day), ATR(14), 7/30/90-day changes and
max drawdown — computed locally from a price CSV or free public data.

Labels: `BULL_TREND`, `BEAR_TREND`, `SIDEWAYS`, `HIGH_VOLATILITY`,
`OVERBOUGHT_RANGE`, `OVERSOLD_RANGE`. A label describes the past;
it is not a prediction.

```bash
python3 -m tradeseeker regime --csv examples/btc_prices.csv
python3 -m tradeseeker regime --fetch ETH --days 180 --json
```

### 2. `portfolio` — portfolio review

From a local holdings CSV (`symbol,amount,avg_buy_price[,current_price]`),
optionally with a prices CSV (`symbol,price`).

Reports total cost/value, unrealised P&L per asset, allocation %,
concentration (top holding %, Herfindahl-Hirschman index) and warnings
(single asset ≥ 50%, HHI ≥ 0.50, any asset down ≥ 50% from cost).
Assets with no current price are valued at cost basis and flagged.

```bash
python3 -m tradeseeker portfolio --holdings examples/holdings.csv --prices examples/prices.csv
```

### 3. `swing` — swing-opportunity screening

Five transparent criteria, 100 points total. A score of 60+ "meets
screening criteria" — that is all it means.

| Criterion | Points | Rule |
| --- | --- | --- |
| trend_sma20_50 | 25 | Last close above SMA20 and SMA20 at/above SMA50 |
| momentum_rsi | 25 | RSI(14) inside 40–70 |
| near_high | 20 | Within 10% of the 20-day high |
| volatility_ok | 15 | Annualised volatility below 120% |
| volume_rising | 15 | Latest volume above its 20-day average |

```bash
python3 -m tradeseeker swing --csv BTC:examples/btc_prices.csv \
  --csv ETH:examples/eth_prices.csv --csv SOL:examples/sol_prices.csv
```

### 4. `plan` — trade-plan template with risk sizing

Position size is derived from risk, never from conviction. Risk per
trade is capped at 5% of the account. A long needs stop below entry
and target above entry (reversed for a short); invalid plans are
rejected, not silently fixed.

```bash
python3 -m tradeseeker plan --symbol BTC --direction long \
  --entry 95000 --stop 90000 --target 105000 \
  --account-size 10000 --risk-pct 1 \
  --thesis "Trend continuation on daily chart" \
  --invalidation "Daily close below 90000" \
  --save plan-btc.json
python3 -m tradeseeker plan --template   # blank template
```

Example output:

```
Trade plan (paper) — BTC long — 2026-11-28
  Entry: 95000.0   Stop-loss: 90000.0   Target: 105000.0
  Account: $10,000.00   Risk: 1.0% ($100.00)
  Position size: 0.02 units
  Risk:reward = 1:2.0   Potential reward: $200.00
  Max loss if stopped out: 1.0% of account
```

### 5. `journal` — post-trade review log

Local JSONL storage (one JSON object per line). Records closed paper
trades with P&L and R-multiple (P&L ÷ risk amount), then reviews win
rate, totals, averages, results by symbol, and recorded lessons.

```bash
python3 -m tradeseeker journal --journal journal.jsonl add \
  --symbol BTC --direction long --entry 90000 --exit 95000 --size 0.1 \
  --risk-amount 200 --lesson "Waited for the plan trigger."
python3 -m tradeseeker journal --journal journal.jsonl list
python3 -m tradeseeker journal --journal journal.jsonl review
```

## Input formats

**Price CSV** — `date,close[,high,low,volume]`, one row per day,
sorted by date (the tool sorts anyway). Dates as `YYYY-MM-DD`.

```csv
date,close,high,low,volume
2026-03-01,60120.50,60600.00,59800.00,1250.5
```

**Holdings CSV** — `symbol,amount,avg_buy_price[,current_price]`.

```csv
symbol,amount,avg_buy_price,current_price
BTC,0.25,60000,95000
ETH,2.0,2800,3400
```

**Prices CSV** — `symbol,price`.

**Free price fetch** — CoinGecko public API (`api.coingecko.com`,
no key, no account). Supported symbols: BTC, ETH, SOL, XRP, DOGE,
ADA, LINK, LTC, AVAX, DOT. Anything else: use a local CSV. If the
endpoint is unreachable, the tool says so and suggests a local CSV —
it never needs the network to work.

## Project layout

```
TradeSeeker/
├── tradeseeker/          # the CLI package (stdlib only)
│   ├── cli.py            # argparse entry point, subcommands
│   ├── common.py         # CSV loading, SMA/EMA/RSI/ATR/volatility/drawdown
│   ├── regime.py         # market-regime analysis
│   ├── portfolio.py      # portfolio review
│   ├── swing.py          # swing screening with transparent scoring
│   ├── plan.py           # trade-plan template + risk sizing
│   ├── journal.py        # post-trade review log (JSONL)
│   └── prices.py         # free public price fetch (CoinGecko, no key)
├── skills/               # one SKILL.md per skill (concept guides)
│   ├── market-regime/ crypto-portfolio/ swing-screener/
│   ├── trade-planner/ trade-journal/
├── examples/             # synthetic sample data (NOT real market data)
│   ├── btc_prices.csv  eth_prices.csv  sol_prices.csv
│   ├── holdings.csv  prices.csv  journal.jsonl
├── tests/                # unittest suite, offline fixtures + mocked HTTP
├── pyproject.toml
├── LICENSE               # MIT
└── README.md
```

## Tests

121 tests, standard library `unittest`, offline fixtures and mocked
HTTP — no network needed.

```bash
python3 -m unittest discover -s tests
# Ran 121 tests — OK
```

## Disclaimer

TradeSeeker is for education, research, and process improvement only.
It is not financial advice, not an investment advisory service, not a
signal service, and not a broker or execution platform. Crypto trading
involves risk, including loss of principal. Past performance, screens,
reports, and analysis do not guarantee future results. All trading
decisions are the user's responsibility.

## License

MIT License — see [LICENSE](LICENSE). Copyright (c) 2026 CyberBoy50.
