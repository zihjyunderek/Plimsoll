"""A public demo on a synthetic book: no market data, no real positions.

Three assets follow GARCH(1,1) processes with Student-t shocks and a fixed correlation,
simulated from a fixed seed, so the demo is reproducible anywhere. The book is backtested
with every VaR method at 99% and 97.5%, allocated by component, and checked against limits.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from plimsoll import backtest, limits, portfolio, var

ASSETS = ("equity", "bond", "gold")
WEIGHTS = pd.Series({"equity": 0.6, "bond": 0.3, "gold": 0.1})
DEMO_LIMITS = {"var_99_1d": 0.025, "es_975_1d": 0.030}   # illustrative limits for the synthetic book


def simulate(n_days: int = 2500, seed: int = 20261201) -> pd.DataFrame:
    """Daily returns of the three assets on business days ending 2026-11-30."""
    rng = np.random.default_rng(seed)
    omega = np.array([2e-6, 2e-7, 1e-6])
    a = np.array([0.09, 0.05, 0.06])
    b = np.array([0.89, 0.93, 0.92])
    corr = np.array([[1.0, -0.2, 0.1], [-0.2, 1.0, 0.2], [0.1, 0.2, 1.0]])
    chol = np.linalg.cholesky(corr)
    nu = 5.0
    shocks = rng.standard_t(nu, size=(n_days, 3)) * np.sqrt((nu - 2.0) / nu) @ chol.T
    s2 = omega / (1.0 - a - b)
    out = np.empty((n_days, 3))
    for t in range(n_days):
        out[t] = np.sqrt(s2) * shocks[t]
        s2 = omega + a * out[t] ** 2 + b * s2
    index = pd.bdate_range(end="2026-11-30", periods=n_days)
    return pd.DataFrame(out, index=index, columns=list(ASSETS))


def run(window: int = 500) -> dict[str, pd.DataFrame]:
    """Backtests of every method, component VaR and limit use for the synthetic book."""
    assets = simulate()
    book = portfolio.book_returns(assets, WEIGHTS)
    rows = []
    for level in (0.99, 0.975):
        for method in var.METHODS:
            f = var.rolling(book, level, method, window)
            rec = backtest.summary(f["return"], f["var"], level, es=f["es"])
            rows.append({"method": method, **rec})
    tests = pd.DataFrame(rows)
    latest = book.iloc[-window:]
    now = {
        "var_99_1d": var.fhs(latest, 0.99).var,
        "es_975_1d": var.fhs(latest, 0.975).es,
    }
    return {
        "backtests": tests,
        "components": portfolio.component_var_normal(assets.iloc[-window:], WEIGHTS, 0.99),
        "limits": limits.utilisation(now, DEMO_LIMITS),
    }


def write(out_dir: Path) -> list[Path]:
    """Run the demo and write one CSV per table."""
    out_dir.mkdir(parents=True, exist_ok=True)
    paths = []
    for name, frame in run().items():
        p = out_dir / f"{name}.csv"
        frame.round(6).to_csv(p, index=name != "backtests")
        paths.append(p)
    return paths
