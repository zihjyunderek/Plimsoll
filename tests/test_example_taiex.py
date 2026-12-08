"""The TAIEX example's yearly zones follow the Basel thresholds."""

import importlib.util
from pathlib import Path

import pandas as pd

SPEC = importlib.util.spec_from_file_location("taiex_run", Path(__file__).parents[1] / "examples" / "taiex" / "run.py")
run = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(run)


def test_zone_by_year_thresholds():
    days = pd.bdate_range("2020-01-01", periods=750)
    h = pd.Series(0, index=days)
    h.iloc[300:305] = 1        # five breaches in 2021: yellow
    h.iloc[600:610] = 1        # ten breaches in 2022: red
    z = run.zone_by_year(h).set_index("year")["zone"]
    assert z.loc[2020] == "green" and z.loc[2021] == "yellow" and z.loc[2022] == "red"


def test_returns_are_clean():
    r = run.returns()
    assert r.index.is_monotonic_increasing and r.notna().all() and len(r) == 9469
