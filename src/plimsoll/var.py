"""Value-at-Risk and Expected Shortfall estimators, and one-step-ahead rolling forecasts.

| Method       | Reference                                                         |
| ------------ | ----------------------------------------------------------------- |
| `historical` | Historical simulation (Jorion, 2007, ch. 10)                      |
| `normal`     | Parametric normal (J.P. Morgan RiskMetrics Technical Document, 1996) |
| `student_t`  | Student-t, unit variance, moment-matched nu (Christoffersen, 2012) |
| `ewma`       | Normal VaR on the RiskMetrics EWMA variance, lambda = 0.94 (1996) |
| `fhs`        | Filtered historical simulation (Barone-Adesi, Giannopoulos & Vosper, 1999; Hull & White, 1998) |
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy import stats

METHODS = ("historical", "normal", "student_t", "ewma", "fhs")


@dataclass(frozen=True)
class Risk:
    """VaR and ES as positive losses at `level`."""

    var: float
    es: float
    level: float


def _clean(returns) -> np.ndarray:
    r = np.asarray(returns, dtype=float)
    if r.ndim != 1:
        raise ValueError("returns must be one-dimensional")
    if not np.all(np.isfinite(r)):
        raise ValueError("returns contain NaN or inf")
    if r.size < 2:
        raise ValueError("need at least two returns")
    return r


def _check_level(level: float) -> float:
    if not 0.5 < level < 1.0:
        raise ValueError(f"level must be in (0.5, 1), got {level}")
    return float(level)


def _tail(level: float) -> float:
    """1 - level without floating noise (1 - 0.95 is 0.05000000000000004)."""
    return round(1.0 - level, 12)


def historical(returns, level: float) -> Risk:
    """Empirical quantile of the returns; ES is the mean loss beyond it."""
    r, level = _clean(returns), _check_level(level)
    q = np.quantile(r, _tail(level), method="inverted_cdf")
    tail = r[r <= q]
    return Risk(var=float(-q), es=float(-tail.mean()), level=level)


def normal(returns, level: float, demean: bool = False) -> Risk:
    """Normal VaR and ES from the sample standard deviation (mean zero unless `demean`)."""
    r, level = _clean(returns), _check_level(level)
    mu = float(r.mean()) if demean else 0.0
    sigma = float(r.std(ddof=1))
    return normal_from_sigma(sigma, level, mu)


def normal_from_sigma(sigma: float, level: float, mu: float = 0.0) -> Risk:
    """Normal VaR and ES for a given volatility forecast."""
    z = stats.norm.ppf(level)
    var = z * sigma - mu
    es = sigma * stats.norm.pdf(z) / (1.0 - level) - mu
    return Risk(var=float(var), es=float(es), level=level)


def student_t(returns, level: float, nu: float | None = None, demean: bool = False) -> Risk:
    """Student-t VaR and ES scaled to the sample standard deviation.

    The t is rescaled to unit variance, so sigma keeps its meaning. If `nu` is None it is
    matched to the sample excess kurtosis k: nu = 6 / k + 4 (Christoffersen, 2012, ch. 6);
    with no excess kurtosis the distribution is treated as normal (nu = 1e6).
    """
    r, level = _clean(returns), _check_level(level)
    mu = float(r.mean()) if demean else 0.0
    sigma = float(r.std(ddof=1))
    if nu is None:
        k = float(stats.kurtosis(r, fisher=True, bias=False))
        nu = 6.0 / k + 4.0 if k > 6.0 / 1e6 else 1e6
    if nu <= 2:
        raise ValueError("nu must exceed 2 for a finite variance")
    scale = sigma * np.sqrt((nu - 2.0) / nu)
    q = stats.t.ppf(level, nu)
    var = scale * q - mu
    es = scale * stats.t.pdf(q, nu) / (1.0 - level) * (nu + q**2) / (nu - 1.0) - mu
    return Risk(var=float(var), es=float(es), level=level)


def ewma_variance(returns, lam: float = 0.94, init: int = 30) -> np.ndarray:
    """RiskMetrics EWMA variance forecasts: out[t] uses returns before t only.

    sigma2[t] = lam * sigma2[t-1] + (1 - lam) * r[t-1]**2, started at the mean square of
    the first `init` returns; out has the length of `returns` plus one, and out[-1] is the
    forecast for the next, unseen day.
    """
    r = _clean(returns)
    if not 0.0 < lam < 1.0:
        raise ValueError("lam must be in (0, 1)")
    init = min(init, r.size)
    out = np.empty(r.size + 1)
    out[0] = np.mean(r[:init] ** 2)
    for t in range(1, r.size + 1):
        out[t] = lam * out[t - 1] + (1.0 - lam) * r[t - 1] ** 2
    return out


def ewma(returns, level: float, lam: float = 0.94) -> Risk:
    """Normal VaR on the next-day EWMA volatility."""
    sigma = float(np.sqrt(ewma_variance(returns, lam)[-1]))
    return normal_from_sigma(sigma, _check_level(level))


def fhs(returns, level: float, lam: float = 0.94) -> Risk:
    """Filtered historical simulation: empirical quantile of EWMA-standardised returns,
    rescaled by the next-day EWMA volatility."""
    r, level = _clean(returns), _check_level(level)
    s2 = ewma_variance(r, lam)
    z = r / np.sqrt(s2[:-1])
    risk = historical(z, level)
    sigma_next = float(np.sqrt(s2[-1]))
    return Risk(var=risk.var * sigma_next, es=risk.es * sigma_next, level=level)


_ESTIMATORS = {"historical": historical, "normal": normal, "student_t": student_t, "ewma": ewma, "fhs": fhs}


def estimate(returns, level: float, method: str) -> Risk:
    """Dispatch to one estimator by name."""
    if method not in _ESTIMATORS:
        raise ValueError(f"unknown method {method!r}; expected one of {METHODS}")
    return _ESTIMATORS[method](returns, level)


def rolling(returns: pd.Series, level: float, method: str, window: int = 500) -> pd.DataFrame:
    """One-step-ahead forecasts: the row for day t uses the `window` returns before t.

    Returns:
        DataFrame indexed like `returns` from position `window` on, with columns
        `return`, `var`, `es`.
    """
    if not isinstance(returns, pd.Series):
        raise TypeError("returns must be a pandas Series")
    if len(returns) <= window:
        raise ValueError(f"need more than {window} returns, got {len(returns)}")
    values = _clean(returns.to_numpy())
    rows = []
    for t in range(window, len(values)):
        risk = estimate(values[t - window:t], level, method)
        rows.append((values[t], risk.var, risk.es))
    return pd.DataFrame(rows, index=returns.index[window:], columns=["return", "var", "es"])
