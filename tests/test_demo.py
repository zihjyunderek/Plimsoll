"""The public demo runs end to end and is reproducible."""

from plimsoll import demo


def test_simulation_is_reproducible():
    assert demo.simulate(n_days=300).equals(demo.simulate(n_days=300))


def test_demo_tables():
    tables = demo.run(window=250)
    assert set(tables) == {"backtests", "components", "limits"}
    assert len(tables["backtests"]) == 10          # 5 methods x 2 levels
    assert abs(tables["components"]["share"].sum() - 1.0) < 1e-9
