"""Limit utilisation: each risk number against its limit, with a status a desk can act on."""

from __future__ import annotations

import pandas as pd

WARNING_AT = 0.80   # utilisation from which a limit is flagged before it is breached


def utilisation(metrics: dict[str, float], limits: dict[str, float | None]) -> pd.DataFrame:
    """One row per limit: value, limit, utilisation and status.

    Status is "not set" for a null limit, "within" below 80%, "warning" from 80% to 100%,
    "breach" above 100%. Limits and metrics are positive magnitudes (losses, drawdowns).
    """
    rows = []
    for name, limit in limits.items():
        if name not in metrics:
            raise KeyError(f"no metric for limit {name!r}")
        value = float(metrics[name])
        if limit is None:
            rows.append({"limit": name, "value": value, "threshold": None, "utilisation": None, "status": "not set"})
            continue
        if limit <= 0:
            raise ValueError(f"limit {name!r} must be positive")
        u = value / float(limit)
        status = "breach" if u > 1.0 else "warning" if u >= WARNING_AT else "within"
        rows.append({"limit": name, "value": value, "threshold": float(limit), "utilisation": u, "status": status})
    return pd.DataFrame(rows).set_index("limit")
