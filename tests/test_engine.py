"""Estimators, backtests and allocation against closed forms and their definitions."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest
from scipy import stats

from plimsoll import backtest, limits, portfolio, var


def test_historical_on_known_sample():
    r = np.arange(-50, 50) / 1000.0              # 100 returns from -0.050 to 0.049
    risk = var.historical(r, 0.95)
    assert risk.var == pytest.approx(0.046)      # 5th smallest return is -0.046
    assert risk.es == pytest.approx(0.048)       # mean of -0.050 ... -0.046


def test_normal_matches_closed_form():
    rng = np.random.default_rng(1)
    r = rng.normal(0, 0.01, 1000)
    s = r.std(ddof=1)
    risk = var.normal(r, 0.99)
    assert risk.var == pytest.approx(stats.norm.ppf(0.99) * s)
    assert risk.es == pytest.approx(s * stats.norm.pdf(stats.norm.ppf(0.99)) / 0.01)
    assert risk.es > risk.var


def test_student_t_tends_to_normal_for_large_nu():
    r = np.random.default_rng(2).normal(0, 0.01, 2000)
    assert var.student_t(r, 0.99, nu=1e6).var == pytest.approx(var.normal(r, 0.99).var, rel=1e-4)


def test_ewma_recursion_and_no_lookahead():
    r = np.array([0.01, -0.02, 0.03, 0.0])
    s2 = var.ewma_variance(r, lam=0.94, init=4)
    assert s2[0] == pytest.approx(np.mean(r**2))
    assert s2[2] == pytest.approx(0.94 * s2[1] + 0.06 * r[1] ** 2)
    changed = r.copy()
    changed[3] = 0.5
    assert np.allclose(var.ewma_variance(changed, init=3)[:4], var.ewma_variance(r, init=3)[:4])


def test_rolling_uses_only_the_past():
    idx = pd.bdate_range("2020-01-01", periods=300)
    r = pd.Series(np.random.default_rng(3).normal(0, 0.01, 300), index=idx)
    a = var.rolling(r, 0.99, "fhs", window=100)
    shocked = r.copy()
    shocked.iloc[200] = -0.5                     # a crash on day 200 ...
    b = var.rolling(shocked, 0.99, "fhs", window=100)
    pd.testing.assert_series_equal(a["var"].iloc[:101], b["var"].iloc[:101])   # ... cannot move forecasts up to day 200
    assert b["var"].iloc[101] > a["var"].iloc[101]                             # but moves the next one


def test_kupiec_known_value_and_zero_breaches():
    h = np.zeros(250, dtype=int)
    h[:5] = 1
    lr, p = backtest.kupiec(h, 0.99)
    expected = -2 * (245 * np.log(0.99) + 5 * np.log(0.01) - 245 * np.log(0.98) - 5 * np.log(0.02))
    assert lr == pytest.approx(expected)
    lr0, p0 = backtest.kupiec(np.zeros(250, dtype=int), 0.99)
    assert lr0 == pytest.approx(-2 * 250 * np.log(0.99))
    assert 0 < p0 < 1


def test_christoffersen_detects_clustering():
    spread = np.zeros(500, dtype=int)
    spread[::100] = 1
    clustered = np.zeros(500, dtype=int)
    clustered[200:205] = 1
    assert backtest.christoffersen(spread, 0.99).lr_ind < 1.0
    assert backtest.christoffersen(clustered, 0.99).p_ind < 0.01
    c = backtest.christoffersen(clustered, 0.99)
    assert c.lr_cc == pytest.approx(c.lr_uc + c.lr_ind)


def test_dq_rejects_a_bad_model_and_accepts_a_good_one():
    rng = np.random.default_rng(4)
    r = rng.normal(0, 0.01, 2000)
    good = np.full(2000, stats.norm.ppf(0.99) * 0.01)
    bad = np.full(2000, 0.5 * stats.norm.ppf(0.99) * 0.01)
    assert backtest.dynamic_quantile(backtest.hits(r, good), good, 0.99)[1] > 0.01
    assert backtest.dynamic_quantile(backtest.hits(r, bad), bad, 0.99)[1] < 0.001


@pytest.mark.parametrize("n,zone,plus", [(4, "green", 0.0), (5, "yellow", 0.40), (9, "yellow", 0.85), (10, "red", 1.0)])
def test_basel_traffic_light(n, zone, plus):
    h = np.zeros(250, dtype=int)
    h[:n] = 1
    tl = backtest.traffic_light(h)
    assert (tl.zone, tl.breaches, tl.plus_factor) == (zone, n, plus)


def test_fz0_prefers_the_true_model():
    rng = np.random.default_rng(5)
    y = rng.normal(0, 0.01, 20000)
    true = var.normal_from_sigma(0.01, 0.975)
    wrong = var.normal_from_sigma(0.02, 0.975)
    loss = lambda r: backtest.fz0_loss(y, np.full(y.size, r.var), np.full(y.size, r.es), 0.975).mean()
    assert loss(true) < loss(wrong)


def test_component_var_sums_to_book_var():
    rng = np.random.default_rng(6)
    assets = pd.DataFrame(rng.multivariate_normal([0, 0], [[1e-4, 2e-5], [2e-5, 4e-5]], 3000), columns=["a", "b"])
    w = pd.Series({"a": 0.7, "b": 0.3})
    comp = portfolio.component_var_normal(assets, w, 0.99)
    book_sigma = np.sqrt(w.to_numpy() @ assets.cov().to_numpy() @ w.to_numpy())
    assert comp["component_var"].sum() == pytest.approx(stats.norm.ppf(0.99) * book_sigma)
    assert comp["share"].sum() == pytest.approx(1.0)


def test_limit_statuses():
    u = limits.utilisation({"a": 0.5, "b": 0.9, "c": 1.2, "d": 0.3}, {"a": 1.0, "b": 1.0, "c": 1.0, "d": None})
    assert list(u["status"]) == ["within", "warning", "breach", "not set"]


def test_inputs_fail_fast():
    with pytest.raises(ValueError):
        var.historical([0.01, np.nan, 0.02], 0.99)
    with pytest.raises(ValueError):
        var.normal([0.01, 0.02], 0.3)


def test_student_t_is_wider_than_normal_at_99_for_fat_tails():
    r = np.random.default_rng(7).standard_t(5, 5000) * 0.01
    assert var.student_t(r, 0.99).var > var.normal(r, 0.99).var
