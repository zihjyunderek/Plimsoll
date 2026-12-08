"""Backtest every VaR method on the TAIEX, 1990-2026: the engine on real, public data.

Run from the repository root:

    uv run python examples/taiex/run.py

Input: `taiex_close.csv`, the TAIEX daily close published by the Taiwan Stock Exchange
(trading statistics, FMTQIK), 1990-01-04 to 2026-11-27. Each method forecasts the next
day's 99% and 97.5% VaR from the 500 returns before it, and the forecasts are judged by the
same tests as the demo. Outputs, in `output/`:

- `summary.csv`: breaches and every test, by method and level
- `zones_by_year.csv`: the worst Basel zone each method reached in each year, at 99%
- `episodes.csv`: breaches of the 99% VaR in five stress episodes, against the number expected
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from plimsoll import backtest, var

HERE = Path(__file__).resolve().parent
OUT = HERE / "output"
WINDOW = 500
LEVELS = (0.99, 0.975)
EPISODES = {
    "1997-98 Asian crisis": ("1997-08-01", "1998-12-31"),
    "2000-01 tech bust": ("2000-03-01", "2001-10-31"),
    "2008 financial crisis": ("2008-05-01", "2009-03-31"),
    "2020 pandemic": ("2020-01-20", "2020-04-30"),
    "2022 rate shock": ("2022-01-01", "2022-10-31"),
}


def returns() -> pd.Series:
    """Simple daily returns of the TAIEX close."""
    px = pd.read_csv(HERE / "taiex_close.csv", parse_dates=["date"], index_col="date")["close"]
    if not px.index.is_monotonic_increasing or (px <= 0).any():
        raise ValueError("taiex_close.csv must be sorted by date with positive closes")
    return px.pct_change().dropna().rename("taiex")


def zone_by_year(h: pd.Series) -> pd.DataFrame:
    """Breaches in the trailing 250 days on each day, worst per year, as a Basel zone."""
    trailing = h.rolling(250).sum().dropna()
    worst = trailing.groupby(trailing.index.year).max().astype(int)
    zone = np.select([worst <= 4, worst <= 9], ["green", "yellow"], "red")
    return pd.DataFrame({"year": worst.index, "max_breaches_250": worst.values, "zone": zone})


def main() -> None:
    OUT.mkdir(exist_ok=True)
    r = returns()
    rows, zones, episodes = [], [], []
    for level in LEVELS:
        for method in var.METHODS:
            f = var.rolling(r, level, method, WINDOW)
            rows.append({"method": method, **backtest.summary(f["return"], f["var"], level, es=f["es"])})
            if level != 0.99:
                continue
            h = pd.Series(backtest.hits(f["return"], f["var"]), index=f.index)
            zones.append(zone_by_year(h).assign(method=method))
            for name, (start, end) in EPISODES.items():
                w = h.loc[start:end]
                episodes.append({"method": method, "episode": name, "days": len(w),
                                 "breaches": int(w.sum()), "expected": round(len(w) * (1 - level), 2)})
    pd.DataFrame(rows).round(6).to_csv(OUT / "summary.csv", index=False)
    pd.concat(zones)[["method", "year", "max_breaches_250", "zone"]].to_csv(OUT / "zones_by_year.csv", index=False)
    pd.DataFrame(episodes).to_csv(OUT / "episodes.csv", index=False)


if __name__ == "__main__":
    main()
