"""VaR and ES backtests.

| Test                     | Reference                                   |
| ------------------------ | ------------------------------------------- |
| `kupiec`                 | Kupiec (1995), unconditional coverage       |
| `christoffersen`         | Christoffersen (1998), independence and conditional coverage |
| `dynamic_quantile`       | Engle & Manganelli (2004), DQ test          |
| `traffic_light`          | Basel Committee (1996), supervisory framework for backtesting |
| `fz0_loss`               | Patton, Ziegel & Chen (2019), FZ0 loss for joint (VaR, ES) |

These follow the papers. Three choices made for the G7-VaR thesis are not repeated here:
Kupiec is defined at zero breaches (0 * log 0 = 0), the Basel zones apply to the 99% level
only, and the DQ Wald test includes the intercept with chi-square degrees of freedom equal to
the number of regressors.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy import stats
from scipy.special import xlogy

# Basel (1996), Table 2: plus factor added to the multiplier by breaches in 250 days at 99%.
BASEL_PLUS_FACTOR = {5: 0.40, 6: 0.50, 7: 0.65, 8: 0.75, 9: 0.85}


def hits(returns, var) -> np.ndarray:
    """1 where the loss exceeds the VaR (return below -VaR), else 0."""
    r, v = np.asarray(returns, dtype=float), np.asarray(var, dtype=float)
    if r.shape != v.shape:
        raise ValueError("returns and var must have the same shape")
    return (r < -v).astype(int)


def _bernoulli_loglik(n0: int, n1: int, p: float) -> float:
    return float(xlogy(n0, 1.0 - p) + xlogy(n1, p))


def kupiec(h, level: float) -> tuple[float, float]:
    """Unconditional coverage: LR_uc and its chi-square(1) p-value."""
    h = np.asarray(h, dtype=int)
    t, x = h.size, int(h.sum())
    alpha = 1.0 - level
    lr = -2.0 * (_bernoulli_loglik(t - x, x, alpha) - _bernoulli_loglik(t - x, x, x / t))
    lr = max(lr, 0.0)
    return lr, float(stats.chi2.sf(lr, df=1))


@dataclass(frozen=True)
class Christoffersen:
    """LR statistics and p-values of the Christoffersen (1998) tests."""

    lr_uc: float
    lr_ind: float
    lr_cc: float
    p_uc: float
    p_ind: float
    p_cc: float


def christoffersen(h, level: float) -> Christoffersen:
    """Independence (first-order Markov) and conditional coverage = uc + ind."""
    h = np.asarray(h, dtype=int)
    lr_uc, p_uc = kupiec(h, level)
    prev, cur = h[:-1], h[1:]
    n00 = int(np.sum((prev == 0) & (cur == 0)))
    n01 = int(np.sum((prev == 0) & (cur == 1)))
    n10 = int(np.sum((prev == 1) & (cur == 0)))
    n11 = int(np.sum((prev == 1) & (cur == 1)))
    pi01 = n01 / (n00 + n01) if n00 + n01 else 0.0
    pi11 = n11 / (n10 + n11) if n10 + n11 else 0.0
    pi = (n01 + n11) / (n00 + n01 + n10 + n11)
    restricted = _bernoulli_loglik(n00 + n10, n01 + n11, pi)
    unrestricted = _bernoulli_loglik(n00, n01, pi01) + _bernoulli_loglik(n10, n11, pi11)
    lr_ind = max(-2.0 * (restricted - unrestricted), 0.0)
    lr_cc = lr_uc + lr_ind
    return Christoffersen(lr_uc, lr_ind, lr_cc, p_uc, float(stats.chi2.sf(lr_ind, 1)), float(stats.chi2.sf(lr_cc, 2)))


def dynamic_quantile(h, var, level: float, lags: int = 4) -> tuple[float, float]:
    """DQ test: regress Hit_t = h_t - alpha on a constant, `lags` lagged Hits and VaR_t.

    DQ = Hit' X (X'X)^-1 X' Hit / (alpha (1 - alpha)) ~ chi-square(k), k = lags + 2.
    """
    h = np.asarray(h, dtype=float)
    v = np.asarray(var, dtype=float)
    alpha = 1.0 - level
    hit = h - alpha
    t = hit.size
    if t <= lags + 2:
        raise ValueError("too few observations for the DQ test")
    cols = [np.ones(t - lags)] + [hit[lags - j:t - j] for j in range(1, lags + 1)] + [v[lags:]]
    x = np.column_stack(cols)
    y = hit[lags:]
    xtx_inv = np.linalg.pinv(x.T @ x)
    stat = float(y @ x @ xtx_inv @ x.T @ y / (alpha * (1.0 - alpha)))
    return stat, float(stats.chi2.sf(stat, df=x.shape[1]))


@dataclass(frozen=True)
class TrafficLight:
    """Basel zone of the last `window` days at 99%."""

    zone: str
    breaches: int
    plus_factor: float


def traffic_light(h, window: int = 250) -> TrafficLight:
    """Basel (1996) zones for 99% VaR over 250 days: green 0-4, yellow 5-9, red 10+."""
    h = np.asarray(h, dtype=int)
    if h.size < window:
        raise ValueError(f"need {window} observations, got {h.size}")
    n = int(h[-window:].sum())
    if n <= 4:
        return TrafficLight("green", n, 0.0)
    if n <= 9:
        return TrafficLight("yellow", n, BASEL_PLUS_FACTOR[n])
    return TrafficLight("red", n, 1.0)


def fz0_loss(returns, var, es, level: float) -> np.ndarray:
    """FZ0 loss of a (VaR, ES) forecast; lower is better, compare models by its mean.

    In return space v = -VaR and e = -ES (both negative, e <= v):
        L = -1/(alpha e) * 1{y <= v} (v - y) + v / e + log(-e) - 1.
    """
    y = np.asarray(returns, dtype=float)
    v, e = -np.asarray(var, dtype=float), -np.asarray(es, dtype=float)
    if np.any(e >= 0) or np.any(e > v + 1e-12):
        raise ValueError("FZ0 needs ES >= VaR > 0")
    alpha = 1.0 - level
    return -1.0 / (alpha * e) * (y <= v) * (v - y) + v / e + np.log(-e) - 1.0


def summary(returns, var, level: float, es=None) -> dict[str, float | int | str]:
    """Every test on one forecast series, as one flat record."""
    h = hits(returns, var)
    c = christoffersen(h, level)
    dq, p_dq = dynamic_quantile(h, var, level)
    out: dict[str, float | int | str] = {
        "level": level, "n": int(h.size), "breaches": int(h.sum()),
        "breach_rate": float(h.mean()), "expected_rate": 1.0 - level,
        "kupiec_lr": c.lr_uc, "kupiec_p": c.p_uc, "ind_lr": c.lr_ind, "ind_p": c.p_ind,
        "cc_lr": c.lr_cc, "cc_p": c.p_cc, "dq": dq, "dq_p": p_dq,
    }
    if abs(level - 0.99) < 1e-12 and h.size >= 250:
        tl = traffic_light(h)
        out.update({"basel_zone": tl.zone, "basel_breaches_250": tl.breaches})
    if es is not None:
        out["fz0_mean"] = float(np.mean(fz0_loss(returns, var, es, level)))
    return out
