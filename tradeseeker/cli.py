"""TradeSeeker command-line interface (stdlib only)."""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

from . import __version__
from .common import load_holdings_csv, load_price_csv
from .journal import add_entry, format_review, list_entries, review
from .plan import blank_template, build_plan, format_plan, plan_to_json
from .portfolio import format_portfolio, load_prices_csv, review_portfolio
from .prices import fetch_prices
from .regime import analyse_regime, format_regime
from .swing import format_screen, screen

DISCLAIMER = "Paper analysis only. Not financial advice. No orders are placed."


def _emit(report: dict, text: str, as_json: bool) -> None:
    if as_json:
        print(json.dumps(report, indent=2))
    else:
        print(text)


def _price_series(args) -> object:
    """Resolve a price series from --csv or --fetch (exactly one)."""
    if args.csv and args.fetch:
        raise SystemExit("error: use either --csv or --fetch, not both")
    if args.fetch:
        return fetch_prices(args.fetch, days=args.days)
    if args.csv:
        return load_price_csv(args.csv, symbol=args.symbol)
    raise SystemExit("error: regime/swing need --csv FILE or --fetch SYMBOL")


def cmd_regime(args) -> int:
    series = _price_series(args)
    report = analyse_regime(series)  # type: ignore[arg-type]
    _emit(report, format_regime(report), args.json)
    return 0


def cmd_portfolio(args) -> int:
    holdings = load_holdings_csv(args.holdings)
    prices = load_prices_csv(args.prices) if args.prices else None
    report = review_portfolio(holdings, prices)
    _emit(report, format_portfolio(report), args.json)
    return 0


def cmd_swing(args) -> int:
    series_list = []
    for spec in args.csv:
        # Each --csv may be "SYMBOL:path" or just "path" (symbol from --symbol).
        if ":" in spec and Path(spec.split(":", 1)[1]).exists():
            symbol, path = spec.split(":", 1)
            series_list.append(load_price_csv(path, symbol=symbol))
        else:
            series_list.append(load_price_csv(spec, symbol=args.symbol))
    if args.fetch:
        for symbol in args.fetch:
            series_list.append(fetch_prices(symbol, days=args.days))
    if not series_list:
        raise SystemExit("error: swing needs at least one --csv FILE or --fetch SYMBOL")
    report = screen(series_list, min_score=args.min_score)
    _emit(report, format_screen(report), args.json)
    return 0


def cmd_plan(args) -> int:
    if args.template:
        template = blank_template(args.symbol)
        if args.json:
            print(json.dumps(template, indent=2))
        else:
            print("Blank trade-plan template (paper only):")
            print(json.dumps(template, indent=2))
        return 0
    missing = [n for n in ("entry", "stop_loss", "target", "account_size")
               if getattr(args, n) is None]
    if missing:
        raise SystemExit(f"error: plan needs --entry --stop --target --account-size (missing: {', '.join(missing)})")
    plan = build_plan(
        symbol=args.symbol,
        direction=args.direction,
        entry=args.entry,
        stop_loss=args.stop_loss,
        target=args.target,
        account_size=args.account_size,
        risk_pct=args.risk_pct,
        thesis=args.thesis or "",
        invalidation=args.invalidation or "",
    )
    if args.json:
        print(plan_to_json(plan))
    else:
        print(format_plan(plan))
    if args.save:
        Path(args.save).write_text(plan_to_json(plan) + "\n", encoding="utf-8")
        print(f"Saved to {args.save}")
    return 0


def cmd_journal(args) -> int:
    journal_path = args.journal
    if args.action == "add":
        entry = {
            "date": args.date,
            "symbol": args.symbol,
            "direction": args.direction,
            "entry": args.entry,
            "exit": args.exit,
            "size": args.size,
            "risk_amount": args.risk_amount,
            "setup": args.setup or "",
            "lesson": args.lesson or "",
            "followed_plan": not args.broke_plan,
        }
        stored = add_entry(journal_path, entry)
        print(f"Recorded: {stored['symbol']} {stored['direction']} "
              f"P&L ${stored['pnl']:,.2f} (R {stored['r_multiple']})")
        return 0
    if args.action == "list":
        entries = list_entries(journal_path)
        if args.json:
            print(json.dumps(entries, indent=2))
        elif not entries:
            print("Journal is empty.")
        else:
            for e in entries:
                print(f"{e['date']}  {e['symbol']:<6} {e['direction']:<5} "
                      f"entry {e['entry']} exit {e['exit']} size {e['size']} "
                      f"P&L ${e['pnl']:,.2f}")
        return 0
    summary = review(journal_path)
    _emit(summary, format_review(summary), args.json)
    return 0


def cmd_fetch(args) -> int:
    series = fetch_prices(args.symbol, days=args.days)
    out = Path(args.output)
    with open(out, "w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(["date", "close"])
        for bar in series.bars:
            writer.writerow([bar.date, bar.close])
    print(f"Wrote {len(series)} rows for {series.symbol} to {out}")
    print("Source: CoinGecko public API (free, no key). " + DISCLAIMER)
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="tradeseeker",
        description="TradeSeeker — crypto skill-pack CLI. Paper analysis only. "
                    "Never places orders. Not financial advice.",
    )
    parser.add_argument("--version", action="version", version=f"TradeSeeker {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("regime", help="Market-regime analysis for a crypto price series")
    p.add_argument("--csv", help="Price CSV (date,close[,high,low,volume])")
    p.add_argument("--fetch", metavar="SYMBOL", help="Fetch free public prices (e.g. BTC)")
    p.add_argument("--symbol", default="BTC", help="Symbol label for --csv (default BTC)")
    p.add_argument("--days", type=int, default=365, help="Days to fetch (default 365)")
    p.add_argument("--json", action="store_true", help="Output JSON")
    p.set_defaults(func=cmd_regime)

    p = sub.add_parser("portfolio", help="Portfolio review from a holdings CSV")
    p.add_argument("--holdings", required=True, help="Holdings CSV (symbol,amount,avg_buy_price[,current_price])")
    p.add_argument("--prices", help="Prices CSV (symbol,price) for current prices")
    p.add_argument("--json", action="store_true", help="Output JSON")
    p.set_defaults(func=cmd_portfolio)

    p = sub.add_parser("swing", help="Swing-opportunity screening (criteria only, no signals)")
    p.add_argument("--csv", action="append", default=[], help="Price CSV; repeatable, 'SYMBOL:path' or 'path'")
    p.add_argument("--fetch", action="append", default=[], metavar="SYMBOL", help="Fetch symbol; repeatable")
    p.add_argument("--symbol", default="BTC", help="Symbol label for plain --csv paths")
    p.add_argument("--days", type=int, default=365, help="Days to fetch (default 365)")
    p.add_argument("--min-score", type=int, default=60, help="Passing score out of 100 (default 60)")
    p.add_argument("--json", action="store_true", help="Output JSON")
    p.set_defaults(func=cmd_swing)

    p = sub.add_parser("plan", help="Trade-plan template with risk sizing (paper only)")
    p.add_argument("--symbol", default="BTC")
    p.add_argument("--direction", choices=["long", "short"], default="long")
    p.add_argument("--entry", type=float)
    p.add_argument("--stop", dest="stop_loss", type=float)
    p.add_argument("--target", type=float)
    p.add_argument("--account-size", type=float)
    p.add_argument("--risk-pct", type=float, default=1.0, help="Risk per trade, % of account (default 1, max 5)")
    p.add_argument("--thesis", default="")
    p.add_argument("--invalidation", default="")
    p.add_argument("--template", action="store_true", help="Print a blank plan template")
    p.add_argument("--save", help="Save the plan JSON to a file")
    p.add_argument("--json", action="store_true", help="Output JSON")
    p.set_defaults(func=cmd_plan)

    p = sub.add_parser("journal", help="Post-trade review log (paper trades)")
    p.add_argument("--journal", default="journal.jsonl", help="Journal file (default journal.jsonl)")
    p.add_argument("--json", action="store_true", help="Output JSON")
    jp = p.add_subparsers(dest="action", required=True)
    a = jp.add_parser("add", help="Record a closed paper trade")
    a.add_argument("--symbol", required=True)
    a.add_argument("--direction", choices=["long", "short"], required=True)
    a.add_argument("--entry", type=float, required=True)
    a.add_argument("--exit", type=float, required=True)
    a.add_argument("--size", type=float, required=True)
    a.add_argument("--date", default=None)
    a.add_argument("--risk-amount", type=float, default=None)
    a.add_argument("--setup", default="")
    a.add_argument("--lesson", default="")
    a.add_argument("--broke-plan", action="store_true", help="Mark that the plan was not followed")
    l = jp.add_parser("list", help="List recorded trades")
    r = jp.add_parser("review", help="Summarise win rate, P&L and lessons")
    p.set_defaults(func=cmd_journal)

    p = sub.add_parser("fetch", help="Download free public daily prices to a CSV")
    p.add_argument("--symbol", required=True, help="e.g. BTC, ETH, SOL")
    p.add_argument("--days", type=int, default=365)
    p.add_argument("--output", required=True, help="Output CSV path")
    p.set_defaults(func=cmd_fetch)

    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except (ValueError, RuntimeError, FileNotFoundError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
