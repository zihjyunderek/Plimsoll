"""Command line: `plimsoll demo` and `plimsoll backtest`."""

from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

from plimsoll import backtest, demo, var


def _demo(args: argparse.Namespace) -> None:
    if args.out:
        for p in demo.write(Path(args.out)):
            print(f"wrote {p}")
        return
    with pd.option_context("display.width", 160, "display.max_columns", 30):
        for name, frame in demo.run().items():
            print(f"\n== {name}\n{frame.round(4)}")


def _backtest(args: argparse.Namespace) -> None:
    data = pd.read_csv(args.csv, index_col=0, parse_dates=True)
    if args.column not in data:
        raise SystemExit(f"column {args.column!r} not in {args.csv}")
    f = var.rolling(data[args.column].dropna(), args.level, args.method, args.window)
    rec = backtest.summary(f["return"], f["var"], args.level, es=f["es"])
    for k, v in rec.items():
        print(f"{k:>20}: {v}")


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="plimsoll", description="Risk engine: VaR, ES, backtests, limits.")
    sub = parser.add_subparsers(dest="command", required=True)
    d = sub.add_parser("demo", help="backtest every method on a synthetic book")
    d.add_argument("--out", help="write CSVs to this folder instead of printing")
    d.set_defaults(func=_demo)
    b = sub.add_parser("backtest", help="rolling VaR/ES backtest of one return column in a CSV")
    b.add_argument("csv")
    b.add_argument("--column", required=True)
    b.add_argument("--level", type=float, default=0.99)
    b.add_argument("--method", choices=var.METHODS, default="fhs")
    b.add_argument("--window", type=int, default=500)
    b.set_defaults(func=_backtest)
    args = parser.parse_args(argv)
    args.func(args)


if __name__ == "__main__":
    main()
