"""Book-level risk: portfolio returns, Euler (component) VaR, historical stress windows."""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats


def weights_from_positions(quantities: pd.Series, prices: pd.Series) -> pd.Series:
    """Market-value weights of a book from quantities and last prices (same index)."""
    value = quantities * prices.reindex(quantities.index)
    if value.isna().any():
        raise ValueError(f"no price for {list(value[value.isna()].index)}")
    total = float(value.sum())
    if total <= 0:
        raise ValueError("book value must be positive")
    return value / total


def book_returns(asset_returns: pd.DataFrame, weights: pd.Series) -> pd.Series:
    """Daily returns of a book held at constant weights."""
    missing = set(weights.index) - set(asset_returns.columns)
    if missing:
        raise ValueError(f"no returns for {sorted(missing)}")
    return asset_returns[weights.index] @ weights


def component_var_normal(asset_returns: pd.DataFrame, weights: pd.Series, level: float) -> pd.DataFrame:
    """Euler allocation of normal VaR (Jorion, 2007, ch. 7): components sum to the book VaR.

    component_i = w_i * (Sigma w)_i / sigma_p * z, with mean zero.
    """
    cov = asset_returns[weights.index].cov().to_numpy()
    w = weights.to_numpy()
    sigma_p = float(np.sqrt(w @ cov @ w))
    z = stats.norm.ppf(level)
    marginal = cov @ w / sigma_p * z
    component = w * marginal
    out = pd.DataFrame({"weight": w, "marginal_var": marginal, "component_var": component}, index=weights.index)
    out["share"] = out["component_var"] / out["component_var"].sum()
    return out


def stress_windows(book: pd.Series, windows: dict[str, tuple[str, str]]) -> pd.DataFrame:
    """Cumulative return and worst drawdown of the book inside each named date window."""
    rows = []
    for name, (start, end) in windows.items():
        r = book.loc[start:end]
        if r.empty:
            raise ValueError(f"window {name} ({start} to {end}) has no data")
        wealth = (1.0 + r).cumprod()
        drawdown = float((wealth / wealth.cummax() - 1.0).min())
        rows.append({"scenario": name, "start": r.index[0], "end": r.index[-1], "days": len(r),
                     "cumulative_return": float(wealth.iloc[-1] - 1.0), "max_drawdown": drawdown})
    return pd.DataFrame(rows).set_index("scenario")
